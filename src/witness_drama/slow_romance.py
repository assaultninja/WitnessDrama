"""An attracted witness and their crush: teasing, a kiss, then making out.

The next step only comes after the other Sim welcomed the last one. They can
always refuse. Both must be unrelated adults, checked again at every step.
"""
import random

import alarms
import services
import sims4.resources
from date_and_time import create_time_span
from interactions.aop import AffordanceObjectPair
from interactions.context import InteractionContext
from interactions.interaction_finisher import FinishingType
from interactions.priority import Priority
from relationships.relationship_track import RelationshipTrack

from witness_drama import branching_dialogue, delayed_confrontation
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


def _play(step, witness, target, chat):
    """Play the first animation the game allows. False if it allows none."""
    manager = services.get_instance_manager(sims4.resources.Types.INTERACTION)
    by_name = {c.__name__: c for c in manager.types.values()
               if c.__name__ in config.ROMANCE_ACTIONS[step]}
    for name in config.ROMANCE_ACTIONS[step]:
        action = by_name.get(name)
        if action is None:
            continue
        context = InteractionContext(
            witness, InteractionContext.SOURCE_SCRIPT, Priority.High)
        try:
            result = AffordanceObjectPair(
                action, target, chat.affordance, chat).test_and_execute(context)
        except Exception:
            log_error('play ' + name)
            continue
        if result:
            log('ROMANCE playing ' + name)
            return True
        log('ROMANCE the game refused {}: {}'.format(name, result))
    return False


class SlowRomance:
    def __init__(self):
        self.alarm = None
        self.clear()

    def clear(self):
        self.scene = None           # (event id, witness id, target id, step)
        self.chat = None
        self.asking = False
        self.give_up_at = 0
        self.end_chat_at = None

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
            if self.end_chat_at is not None:
                if now >= self.end_chat_at:
                    self._end_chat()
            elif self.asking:
                return
            elif self.scene:
                self._wait_for_chat(now)
            elif delayed_confrontation.director.active is None:
                self._begin_next(now)
        except Exception:
            log_error('romance')
            self._end_chat()

    def _end_chat(self):
        chat = self.chat
        self.clear()
        if chat is not None and not chat.is_finishing:
            chat.cancel(FinishingType.NATURAL,
                        cancel_reason_msg='Witness Drama romance over')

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
            result = delayed_confrontation.walk_over(witness, target)
            if result is None:
                event['romance']['next_at'] = \
                    now + config.CONFRONT_RETRY_SIM_MINUTES
                continue
            self.chat = result.interaction
            step = STEPS[event['romance']['step']]
            self.scene = (event['id'], event['witness'], event['crush'], step)
            self.give_up_at = now + config.CONFRONT_WALK_SIM_MINUTES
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
        if now > self.give_up_at or self.chat is None or \
                self.chat.is_finishing or \
                delayed_confrontation.busy_reason(witness) or \
                delayed_confrontation.busy_reason(target):
            event['romance']['next_at'] = now + config.CONFRONT_RETRY_SIM_MINUTES
            witness_memory.save()
            log('ROMANCE memory #{} {} postponed'.format(event_id, step))
            self._end_chat()
        elif delayed_confrontation.together(witness, target) and \
                self.chat.running:
            self._scene(event, witness, target, step)

    def _scene(self, event, witness, target, step):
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
        now = witness_memory.now_minutes()
        friendship, romance = config.ROMANCE_CHANGES[step][
            'accept' if accepted else 'refuse']
        if accepted:
            event['romance'] = {
                'step': event['romance']['step'] + 1, 'next_at': _later()}
            if not _play(step, witness, target, self.chat):
                log('ROMANCE no animation was possible, text only')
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
        if accepted:
            self.end_chat_at = now + config.ROMANCE_SCENE_SIM_MINUTES
        else:
            self._end_chat()


romance = SlowRomance()
