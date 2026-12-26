"""An attracted witness and their crush: teasing, a kiss, then making out.

The kiss is a surprise: nobody is asked first. The other Sim then scolds, turns
shy or kisses back. A scolding ends the story. The other steps can be refused.
Both must be unrelated adults, checked again at every step.
"""
import random

import alarms
import services
from date_and_time import create_time_span
from interactions.interaction_finisher import FinishingType
from relationships.relationship_track import RelationshipTrack

from witness_drama import animations, branching_dialogue
from witness_drama import delayed_confrontation
from witness_drama import drama_config as config
from witness_drama import positive_reactions, romance_lines
from witness_drama import drama_settings
from witness_drama import witness_detection, witness_memory
from witness_drama.drama_log import log, log_error

STEPS = ('tease', 'kiss', 'makeout')


def begin_story(event, reply):
    """Called after an attracted witness opened up and got an answer."""
    if reply == 'decline':
        return
    event['romance'] = {'step': 0, 'next_at': _later()}


def _later():
    return witness_memory.now_minutes() + 60 * random.randint(
        config.ROMANCE_MIN_HOURS, config.ROMANCE_MAX_HOURS)


def waiting():
    return [e for e in witness_memory.all_events()
            if e.get('romance') and e['romance']['step'] < len(STEPS)
            and e.get('crush')]


def make_all_due():
    """Used by the test command. Returns how many stories are waiting."""
    events = waiting()
    for event in events:
        event['romance']['next_at'] = witness_memory.now_minutes()
    witness_memory.save()
    return len(events)


def make_kiss_due():
    """Used by the test command: every attracted witness kisses next."""
    now = witness_memory.now_minutes()
    events = [e for e in witness_memory.all_events()
              if e.get('attitude') == 'attracted' and e.get('crush')]
    for event in events:
        event['status'] = 'confronted'      # skip the opening talk
        event['romance'] = {'step': STEPS.index('kiss'), 'next_at': now}
    witness_memory.save()
    return len(events)


class SlowRomance:
    def __init__(self):
        self.alarm = None
        self.clear()

    def clear(self):
        self.scene = None           # (event id, witness id, target id, step)
        self.chat = None
        self.asking = False
        self.kissing = False        # the surprise kiss is being acted out
        self.show = None            # the animations.Performance
        self.restarts = 0
        self.give_up_at = 0

    def start(self):
        if self.alarm is not None:
            try:
                alarms.cancel_alarm(self.alarm)
            except Exception:       # it belonged to the lot we just left
                log_error('cancel old romance alarm')
        self.clear()
        self.alarm = alarms.add_alarm(
            self, create_time_span(minutes=config.ROMANCE_CHECK_SIM_MINUTES),
            self._tick, repeating=True)

    def _tick(self, _):
        try:
            now = witness_memory.now_minutes()
            if self.show is not None:
                self._watch_show(now)
            elif self.asking:
                return
            elif self.scene:
                self._wait_for_chat(now)
            elif not delayed_confrontation.director.is_busy():
                self._begin_next(now)
        except Exception:
            log_error('romance')
            self._end_chat()

    def _end_chat(self):
        chat, show = self.chat, self.show
        self.clear()
        if show is not None and not show.over:
            show.stop()
        if chat is not None and not chat.is_finishing:
            chat.cancel(FinishingType.NATURAL,
                        cancel_reason_msg='Witness Drama romance over')

    def _surprise_kiss(self, event, witness, target):
        """Nobody is asked. The reaction comes after the kiss."""
        if not positive_reactions.may_grow_closer(
                witness.sim_info, target.sim_info):
            self._end_chat()
            return
        if self._hate(witness, target):
            self._slap(event, witness, target)
            return
        event['romance']['next_at'] = _later()      # if we get interrupted
        witness_memory.save()
        self.kissing = True
        self._act('kiss', witness, target)

    @staticmethod
    def _hate(witness, target):
        service = services.relationship_service()
        ids = (witness.sim_id, target.sim_id)
        friendship = service.get_relationship_score(*ids) or 0
        romance = service.get_relationship_score(
            *ids, RelationshipTrack.ROMANCE_TRACK) or 0
        log('ROMANCE before the kiss: friendship {:.0f}, romance {:.0f}'.format(
            friendship, romance))
        return min(friendship, romance) <= config.HATE_SCORE

    def _slap(self, event, witness, target):
        """They hate each other: a slap instead of a kiss, and it is over."""
        event.pop('romance')
        event['kiss_reaction'] = 'slap'
        witness_memory.save()
        self._act('slap', witness, target)
        self.show.add('angry', target.sim_id)
        self.show.finish()
        friendship, romance = config.SLAP_CHANGES
        service = services.relationship_service()
        ids = (witness.sim_id, target.sim_id)
        service.add_relationship_score(*ids, friendship)
        service.add_relationship_score(
            *ids, romance, RelationshipTrack.ROMANCE_TRACK)
        log('ROMANCE memory #{} slap instead of a kiss, friendship {:+d}, '
            'romance {:+d}'.format(event['id'], friendship, romance))
        if drama_settings.may_show(witness.sim_info, target.sim_info):
            words = romance_lines.SLAP
            other = services.sim_info_manager().get(next(
                i for i in event['couple'] if i != target.sim_id))
            names = {'witness': witness.sim_info.first_name,
                     'target': target.sim_info.first_name,
                     'other': other.first_name if other else 'someone else'}
            witness_detection.show_message(
                witness.sim_info, words['title'].format(**names),
                '\n\n'.join(
                    random.choice(words[k]) for k in ('text', 'after'))
                .format(**names))

    def _act(self, kind, witness, target):
        """The witness does this, in a show that also closes the chat."""
        ids = (witness.sim_id, target.sim_id)
        self.show = animations.Performance(
            self.chat, witness, target,
            lambda: delayed_confrontation.reopen_chat(*ids))
        self.chat = None
        self.show.add(kind, witness.sim_id)

    def _watch_show(self, now):
        self.show.tick()
        if self.kissing and (self.show.idle or self.show.over):
            self.kissing = False
            if self.show.failed or self.show.over:
                # No kiss was seen, so nobody reacts. Try again later.
                event = self._event()
                if event is not None:
                    event['romance']['next_at'] = \
                        now + config.CONFRONT_RETRY_SIM_MINUTES
                    witness_memory.save()
                log('ROMANCE memory #{} kiss postponed: it did not play'
                    .format(self.scene[0]))
                self._end_chat()
            else:
                self._react()
        elif self.show.over:
            self._end_chat()

    def _react(self):
        event = self._event()
        witness = delayed_confrontation.find_sim(self.scene[1])
        target = delayed_confrontation.find_sim(self.scene[2])
        if event is None or witness is None or target is None:
            self._end_chat()
            return
        ids = (witness.sim_id, target.sim_id)
        service = services.relationship_service()
        score = max(0, int(service.get_relationship_score(
            *ids, RelationshipTrack.ROMANCE_TRACK) or 0))
        weights = dict(config.KISS_REACTIONS)
        weights['kiss_back'] += score
        weights['scold'] = max(5, weights['scold'] - score)
        reaction = branching_dialogue.weighted(weights)
        if reaction == 'scold':
            event.pop('romance')
        else:
            event['romance'] = {
                'step': event['romance']['step'] + 1, 'next_at': _later()}
        event['kiss_reaction'] = reaction
        witness_memory.save()
        friendship, romance = config.KISS_CHANGES[reaction]
        service.add_relationship_score(*ids, friendship)
        service.add_relationship_score(
            *ids, romance, RelationshipTrack.ROMANCE_TRACK)
        log('ROMANCE memory #{} kiss: {}, friendship {:+d}, romance {:+d}'
            .format(event['id'], reaction, friendship, romance))
        self.show.add(reaction, target.sim_id)
        self.show.finish()
        if drama_settings.may_show(witness.sim_info, target.sim_info):
            words = romance_lines.SCENES['kiss']
            names = {'witness': witness.sim_info.first_name,
                     'target': target.sim_info.first_name}
            witness_detection.show_message(
                witness.sim_info, words['title'].format(**names),
                '\n\n'.join((random.choice(words['text']), words[reaction]))
                .format(**names))

    def _begin_next(self, now):
        for event in waiting():
            if event['romance']['next_at'] > now:
                continue
            witness = delayed_confrontation.find_sim(event['witness'])
            target = delayed_confrontation.find_sim(event['crush'])
            if delayed_confrontation.busy_reason(witness) or \
                    delayed_confrontation.busy_reason(target):
                continue
            if not drama_settings.may_act(witness.sim_info, target.sim_info):
                continue
            if not positive_reactions.may_grow_closer(
                    witness.sim_info, target.sim_info):
                event.pop('romance')
                witness_memory.save()
                log('ROMANCE memory #{} ended: not allowed'.format(event['id']))
                continue
            if positive_reactions.are_fellow_witnesses(
                    event['witness'], event['crush']):
                event.pop('romance')        # a story from before this rule
                witness_memory.save()
                log('ROMANCE memory #{} ended: both are witnesses of the same '
                    'affair'.format(event['id']))
                continue
            result = delayed_confrontation.walk_over(witness, target)
            if result is None:
                event['romance']['next_at'] = \
                    now + config.CONFRONT_RETRY_SIM_MINUTES
                continue
            self.chat = result.interaction
            step = STEPS[event['romance']['step']]
            self.scene = (event['id'], event['witness'], event['crush'], step)
            self.give_up_at = now + config.CONFRONT_WALK_SIM_MINUTES
            self.restarts = config.CHAT_RESTARTS
            log('ROMANCE memory #{} {} started'.format(event['id'], step))
            return

    def _event(self):
        return next((e for e in witness_memory.all_events()
                     if e['id'] == self.scene[0] and e.get('romance')), None)

    def _wait_for_chat(self, now):
        event_id, witness_id, target_id, step = self.scene
        event = self._event()
        if event is None:
            self._end_chat()
            return
        witness = delayed_confrontation.find_sim(witness_id)
        target = delayed_confrontation.find_sim(target_id)
        reason = delayed_confrontation.busy_reason(witness) or \
            delayed_confrontation.busy_reason(target)
        closed = self.chat is None or self.chat.is_finishing
        if not reason and closed and self.restarts > 0 and \
                now <= self.give_up_at:
            self.restarts -= 1
            log('ROMANCE memory #{}: the chat closed early, trying again'
                .format(event_id))
            self.chat = delayed_confrontation.reopen_chat(witness_id, target_id)
            return
        if reason or closed or now > self.give_up_at:
            event['romance']['next_at'] = now + config.CONFRONT_RETRY_SIM_MINUTES
            witness_memory.save()
            log('ROMANCE memory #{} {} postponed: {}'.format(
                event_id, step, reason or (
                    'the chat kept closing' if closed
                    else 'could not reach them in time')))
            self._end_chat()
        elif delayed_confrontation.together(witness, target) and \
                self.chat.running:
            self._scene(event, witness, target, step)

    def _scene(self, event, witness, target, step):
        if step == 'kiss':
            self._surprise_kiss(event, witness, target)
            return
        words = romance_lines.SCENES[step]
        names = {'witness': witness.sim_info.first_name,
                 'target': target.sim_info.first_name}
        title = words['title'].format(**names)
        text = random.choice(words['text']).format(**names)

        def answered(answer):
            self.asking = False
            if self.scene is None:      # the lot was left meanwhile
                return
            self._finish(witness, target, step, answer == 'accept',
                         title, text, words, names)

        if drama_settings.player_chooses(target.sim_info):
            self.asking = True
            branching_dialogue.ask(
                target.sim_info, title, text,
                [(k, words[k].format(**names)) for k in ('accept', 'refuse')],
                answered)
        else:
            score = services.relationship_service().get_relationship_score(
                witness.sim_id, target.sim_id, RelationshipTrack.ROMANCE_TRACK)
            chance = min(90, config.ROMANCE_BASE_CHANCE[step] + int(score))
            answered('accept' if random.randint(1, 100) <= chance else 'refuse')

    def _finish(self, witness, target, step, accepted, title, text, words, names):
        event = self._event()
        if event is None or not positive_reactions.may_grow_closer(
                witness.sim_info, target.sim_info):
            self._end_chat()
            return
        friendship, romance = config.ROMANCE_CHANGES[step][
            'accept' if accepted else 'refuse']
        if accepted:
            event['romance'] = {
                'step': event['romance']['step'] + 1, 'next_at': _later()}
            self._act(step, witness, target)
            self.show.finish()
        elif step == 'makeout':
            event['romance']['next_at'] = _later()  # "not today", not "never"
        else:
            event.pop('romance')
        witness_memory.save()
        service = services.relationship_service()
        ids = (witness.sim_id, target.sim_id)
        if friendship:
            service.add_relationship_score(*ids, friendship)
        if romance:
            service.add_relationship_score(
                *ids, romance, RelationshipTrack.ROMANCE_TRACK)
        log('ROMANCE memory #{} {}: {}, friendship {:+d}, romance {:+d}'.format(
            event['id'], step, 'accepted' if accepted else 'refused',
            friendship, romance))
        ending = words['accepted' if accepted else 'refused'].format(**names)
        if not drama_settings.player_chooses(target.sim_info):
            ending = text + '\n\n' + ending
        if drama_settings.may_show(witness.sim_info, target.sim_info):
            witness_detection.show_message(witness.sim_info, title, ending)
        if not accepted:
            self._end_chat()


romance = SlowRomance()
