"""Makes a witness walk up to the cheater, some time after seeing them."""
import random

import alarms
import services
import sims4.resources
from date_and_time import create_time_span
from interactions.context import InteractionContext
from interactions.interaction_finisher import FinishingType
from interactions.priority import Priority

from witness_drama import drama_config as config
from witness_drama import animations, drama_settings
from witness_drama import (
    branching_dialogue, positive_reactions, witness_detection, witness_memory)
from witness_drama.confrontation_lines import HEARD_LINES, LINES
from witness_drama.drama_log import log, log_error

# Closest relationships first: the witness confronts the Sim they are closest to.
PARTNERS = ('spouse', 'partner')
FAMILY = ('child', 'parent', 'sibling', 'grandchild', 'grandparent',
          'niece_or_nephew', 'aunt_or_uncle', 'cousin', 'relative')
CLOSENESS = PARTNERS + FAMILY + ('friend',)


def choose_target(event):
    """Return (sim id, relation) to approach, or None for near strangers."""
    if event.get('attitude') == 'attracted':
        crush = event['crush']
        return crush, event['relations'][str(crush)]
    known = [(CLOSENESS.index(relation), int(sim_id), relation)
             for sim_id, relation in event['relations'].items()
             if relation in CLOSENESS]
    return min(known)[1:] if known else None


def line_group(relation):
    if relation in PARTNERS:
        return 'partner'
    return 'family' if relation in FAMILY else 'friend'


def pending():
    for event in witness_memory.all_events():
        if event['status'] == 'unresolved' and 'attitude' not in event:
            positive_reactions.set_attitude(event)
    return [e for e in witness_memory.all_events()
            if e['status'] == 'unresolved' and choose_target(e)]


def make_all_due():
    """Used by the test command. Returns how many are waiting."""
    events = pending()
    for event in events:
        event['confront_at'] = witness_memory.now_minutes()
    witness_memory.save()
    director.quiet_until = 0
    return len(events)


def replay_all():
    """Used by the test command: let every confrontation happen again."""
    reopen()
    return make_all_due()


def set_mood(mood):
    """Used by the test command: choose how witnesses feel, then replay."""
    reopen()
    for event in witness_memory.all_events():
        positive_reactions.set_attitude(event, mood)
    make_all_due()
    return [e['attitude'] for e in pending()].count(mood)


def reopen():
    for event in witness_memory.all_events():
        if event['status'] == 'confronted':
            event['status'] = 'unresolved'
            for key in ('confronted', 'confronted_at', 'reply', 'decision',
                        'attitude', 'crush', 'romance', 'kiss_reaction'):
                event.pop(key, None)


def find_sim(sim_id):
    info = services.sim_info_manager().get(sim_id)
    return info.get_sim_instance() if info is not None else None


def busy_reason(sim):
    """Return why this Sim cannot take part right now, or None."""
    if sim is None:
        return 'not in this area'
    if not sim.sim_info.is_young_adult_or_older:
        return 'not an adult'
    if sim.sleeping:
        return 'asleep'
    if sim.is_dying:
        return 'dying'
    if sim.sim_info.is_dead and not sim.sim_info.is_selectable:
        return 'dead'               # a ghost in your household still counts
    if any(sim in w.couple for w in witness_detection.detector.watches.values()):
        return 'in an intimate moment'
    return None


def together(a, b):
    return a.level == b.level and \
        (a.position - b.position).magnitude() <= config.CONFRONT_DISTANCE


def walk_over(witness, target):
    """Start a normal chat so the witness walks over. None if it failed."""
    manager = services.get_instance_manager(sims4.resources.Types.INTERACTION)
    chat = next((c for c in manager.types.values()
                 if c.__name__ == config.WALK_OVER_INTERACTION), None)
    if chat is None:
        log('CONFRONT cannot find ' + config.WALK_OVER_INTERACTION)
        return None
    context = InteractionContext(
        witness, InteractionContext.SOURCE_SCRIPT, Priority.Critical)
    result = witness.push_super_affordance(chat, target, context)
    if not result:
        log('CONFRONT the game refused the chat: {}'.format(result))
        return None
    return result


def reopen_chat(witness_id, target_id):
    """Start the chat again after the game closed it. None if it failed."""
    witness, target = find_sim(witness_id), find_sim(target_id)
    if busy_reason(witness) or busy_reason(target):
        return None
    result = walk_over(witness, target)
    return result.interaction if result is not None else None


class Director:
    """Runs at most one confrontation at a time."""

    def __init__(self):
        self.alarm = None
        self.reset()

    def reset(self):
        self.active = None          # (event, witness id, target id, relation)
        self.chat = None            # the chat we started, so we can end it
        self.performance = None     # the talk being acted out
        self.restarts = 0
        self.give_up_at = 0
        self.quiet_until = 0
        self.last_reason = {}       # event id -> last logged reason

    def is_busy(self):
        return self.active is not None or self.performance is not None

    def start(self):
        if self.alarm is not None:
            try:
                alarms.cancel_alarm(self.alarm)
            except Exception:       # it belonged to the lot we just left
                log_error('cancel old confrontation alarm')
        self.reset()
        self.alarm = alarms.add_alarm(
            self, create_time_span(minutes=config.CONFRONT_CHECK_SIM_MINUTES),
            self._tick, repeating=True)

    def _tick(self, _):
        try:
            if self.performance is not None:
                self.performance.tick()
                if self.performance.over:
                    self.performance = None
            elif self.active:
                self._continue()
            else:
                self._begin_next()
        except Exception:
            log_error('confrontation')
            self.active = self.performance = None
            self._end_chat()
            self.quiet_until = witness_memory.now_minutes() + 60

    def _explain(self, event, reason):
        if self.last_reason.get(event['id']) != reason:
            self.last_reason[event['id']] = reason
            log('CONFRONT memory #{} waiting: {}'.format(event['id'], reason))

    def _begin_next(self):
        from witness_drama import slow_romance          # avoids a circle
        if slow_romance.romance.scene:
            return
        now = witness_memory.now_minutes()
        events, planned = pending(), False
        for event in events:
            if 'confront_at' not in event:
                event['confront_at'] = now + 60 * random.randint(
                    config.CONFRONT_MIN_HOURS, config.CONFRONT_MAX_HOURS)
                planned = True
        if planned:
            witness_memory.save()
        if now < self.quiet_until:
            return
        for event in sorted(events, key=lambda e: e['confront_at']):
            if event['confront_at'] > now:
                return
            target_id, relation = choose_target(event)
            witness, target = find_sim(event['witness']), find_sim(target_id)
            reason = busy_reason(witness)
            if reason:
                self._explain(event, 'witness is ' + reason)
                continue
            reason = busy_reason(target)
            if reason:
                self._explain(event, 'the other Sim is ' + reason)
                continue
            if not drama_settings.may_act(witness.sim_info, target.sim_info):
                self._explain(event, 'NPC stories are switched off')
                continue
            near = together(witness, target)
            # The chat is needed even when they are close, for the animations.
            result = walk_over(witness, target)
            if result is None and not near:
                event['confront_at'] = now + config.CONFRONT_RETRY_SIM_MINUTES
                continue
            self.chat = result.interaction if result is not None else None
            log('CONFRONT memory #{} started, {}'.format(
                event['id'], 'already together' if near else 'walking over'))
            self.active = (event, event['witness'], target_id, relation)
            self.give_up_at = now + config.CONFRONT_WALK_SIM_MINUTES
            self.restarts = config.CHAT_RESTARTS
            self._continue()
            return

    def _end_chat(self):
        """Stop our chat, or the Sims may drift into flirting or joking."""
        chat, self.chat = self.chat, None
        if chat is None or chat.is_finishing:
            return
        try:
            chat.cancel(FinishingType.NATURAL,
                        cancel_reason_msg='Witness Drama confrontation over')
        except Exception:
            log_error('end chat')

    def _continue(self):
        event, witness_id, target_id, relation = self.active
        now = witness_memory.now_minutes()
        witness, target = find_sim(witness_id), find_sim(target_id)
        reason = busy_reason(witness) or busy_reason(target)
        near = not reason and together(witness, target)
        if reason or (now > self.give_up_at and not near):
            log('CONFRONT memory #{} postponed: {}'.format(
                event['id'], reason or 'could not reach them in time'))
            event['confront_at'] = now + config.CONFRONT_RETRY_SIM_MINUTES
            witness_memory.save()
            self.active = None
            self._end_chat()
        elif near and (self.chat is None or self.chat.running or
                       self.chat.is_finishing or now > self.give_up_at):
            self.active = None
            self.quiet_until = now + config.CONFRONT_GAP_SIM_MINUTES
            self.performance = animations.Performance(
                self.chat, witness, target,
                lambda: reopen_chat(witness_id, target_id))
            self.chat = None
            self._confront(event, witness.sim_info, target.sim_info, relation)
        elif self.chat is not None and self.chat.is_finishing and \
                self.restarts > 0:
            self.restarts -= 1
            log('CONFRONT memory #{}: the chat closed on the way, trying '
                'again'.format(event['id']))
            self.chat = reopen_chat(witness_id, target_id)

    def _confront(self, event, witness, target, relation):
        # Save first, so an error below can never repeat the same scene.
        event['status'] = 'confronted'
        event['confronted'] = target.sim_id
        event['confronted_at'] = witness_memory.now_minutes()
        witness_memory.save()
        other_id = next(i for i in event['couple'] if i != target.sim_id)
        other = services.sim_info_manager().get(other_id)
        other_name = other.first_name if other else 'them'
        if event.get('attitude', 'hurt') != 'hurt':
            positive_reactions.begin(
                event, witness, target, other_name, self.performance)
            return
        group = line_group(relation)
        change = -config.CONFRONT_FRIENDSHIP_LOSS[group] * \
            witness_memory.SEVERITY[event['incident']]
        services.relationship_service().add_relationship_score(
            witness.sim_id, target.sim_id, change)
        log('CONFRONT memory #{}: {} confronted {} ({}), friendship {}'.format(
            event['id'], witness.sim_id, target.sim_id, relation, change))
        table = LINES if event['observed'] else HEARD_LINES
        opening = random.choice(table[group]).format(
            witness=witness.first_name, target=target.first_name,
            other=other_name)
        branching_dialogue.Conversation(
            event['id'], witness, target, group, other_name, opening,
            heard=not event['observed'],
            performance=self.performance).begin()


director = Director()
