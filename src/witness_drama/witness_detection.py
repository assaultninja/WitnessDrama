"""Notices affairs and works out who really saw them."""
from functools import wraps

import alarms
import build_buy
import services
import tag
from date_and_time import create_time_span
from event_testing.test_events import TestEvent
from interactions import ParticipantType
from interactions.utils.outcome_enums import OutcomeResult
from sims4.localization import LocalizationHelperTuning
from ui.ui_dialog_notification import UiDialogNotification
from zone import Zone

from witness_drama import drama_config as config
from witness_drama import __version__, drama_settings, witness_memory
from witness_drama.drama_log import log, log_error

recent_checks = []          # last few decisions, shown by the cheat command


def _note(name, result):
    line = '{}: {}'.format(name, result)
    if config.LOG_DECISIONS and line not in recent_checks[-1:]:
        log('CHECK ' + line)
    recent_checks.append(line)
    del recent_checks[:-12]


def _who(info):
    return '{} {} [{}]'.format(info.first_name, info.last_name, info.sim_id)


def _note_event(name, incident, couple, result):
    """Log one event with its type, both Sims' ids and the Sim time."""
    now = witness_memory.now_minutes()
    _note(name, '{} | {} + {} | day {} {:02d}:{:02d} | {}'.format(
        incident, _who(couple[0].sim_info), _who(couple[1].sim_info),
        now // 1440, now % 1440 // 60, now % 60, result))


# ---------------------------------------------------------------- incident

def _has_tag(interaction, *tag_names):
    tags = interaction.affordance.get_category_tags() or ()
    wanted = [getattr(tag.Tag, n, None) for n in tag_names]
    return any(t is not None and t in tags for t in wanted)


def classify(interaction):
    """Return 'woohoo', 'make_out', 'kiss', 'cuddle' or None."""
    name = interaction.affordance.__name__.lower()
    if any(word in name for word in config.IGNORE_WORDS):
        return None
    if any(word in name for word in config.MAKE_OUT_WORDS):
        return 'make_out'
    if any(word in name for word in config.KISS_WORDS):
        return 'kiss'
    if any(word in name for word in config.CUDDLE_WORDS):
        return 'cuddle'
    # Woohoo "mixers" are only conversations about it, so skip those.
    if name.startswith('mixer'):
        return None
    if any(word in name for word in config.WOOHOO_WORDS) or _has_tag(
            interaction, 'Interaction_Woohoo', 'Interaction_TryForBaby'):
        return 'woohoo'
    return None


def find_couple(interaction):
    """Return the two Sims taking part, or None if that is not certain."""
    actor = interaction.sim
    for kind in (ParticipantType.TargetSim, ParticipantType.SocialGroup,
                 ParticipantType.AllSims):
        others = {s for s in interaction.get_participants(kind)
                  if getattr(s, 'is_sim', False) and s is not actor}
        if len(others) == 1:
            return actor, others.pop()
    return None


def are_related(info_a, info_b):
    """True for any relatives, using the game's own family checks."""
    if services.family_tree_service().is_relationship_incest(
            info_a.sim_id, info_b.sim_id):
        return True
    if not info_a.incest_prevention_test(info_b):
        return True
    return info_b.sim_id in set(info_a.genealogy.get_family_sim_ids_gen())


def betrayed_partners(info_a, info_b):
    """Ids of partners being cheated on. Empty means it is not an affair."""
    couple = (info_a.sim_id, info_b.sim_id)
    result = set()
    for info in (info_a, info_b):
        for partner in info.get_significant_other_sim_info(return_all=True):
            if partner.sim_id not in couple:
                result.add(partner.sim_id)
    return result


def check_affair(info_a, info_b):
    """Return (betrayed partner ids, reason it was rejected)."""
    if not (info_a.is_young_adult_or_older and info_b.is_young_adult_or_older):
        return None, 'not both adults'
    if are_related(info_a, info_b):
        return None, 'relatives are not supported'
    betrayed = betrayed_partners(info_a, info_b)
    if not betrayed:
        return None, 'nobody is being cheated on'
    return betrayed, None


# ---------------------------------------------------------------- witness

def room_of(sim):
    return build_buy.get_room_id(sim.zone_id, sim.position, sim.level)


def why_not_witness(sim, couple):
    """Return None if this Sim can see the couple, otherwise the reason."""
    if sim in couple:
        return 'is one of the couple'
    if not sim.sim_info.is_human:
        return 'not human'
    if not sim.sim_info.is_young_adult_or_older:
        return 'not an adult'
    if sim.sleeping:
        return 'asleep'
    reason = 'too far away'
    for target in couple:
        offset = target.position - sim.position
        if offset.magnitude() > config.MAX_WITNESS_DISTANCE:
            continue
        if sim.level != target.level or room_of(sim) != room_of(target):
            reason = 'in another room'
            continue
        facing = sim.forward.x * offset.x + sim.forward.z * offset.z
        if facing <= 0:
            reason = 'facing away'
        elif not sim.can_see(target):
            reason = 'view is blocked'
        else:
            return None
    return reason


def can_witness(sim, couple):
    """True only if this Sim is adult, awake, close, facing and has a view."""
    return why_not_witness(sim, couple) is None


def relation_to_witness(witness, other):
    """What 'other' is to the witness: child, parent, sibling, friend..."""
    manager = services.sim_info_manager()
    oid = other.sim_id
    if any(p.sim_id == oid for p in
           witness.get_significant_other_sim_info(return_all=True)):
        return 'spouse' if witness.spouse_sim_id == oid else 'partner'

    def ids(info, method):
        found = set(getattr(info.genealogy, method)()) if info else set()
        return found - {None, 0}        # unknown relatives must not match

    parents = ids(witness, 'get_parent_sim_ids_gen')
    siblings = ids(witness, 'get_siblings_sim_ids_gen')
    if oid in ids(witness, 'get_children_sim_ids_gen'):
        return 'child'
    if oid in parents:
        return 'parent'
    if oid in siblings:
        return 'sibling'
    if oid in ids(witness, 'get_grandparent_sim_ids_gen'):
        return 'grandparent'
    if witness.sim_id in ids(other, 'get_grandparent_sim_ids_gen'):
        return 'grandchild'
    other_parents = ids(other, 'get_parent_sim_ids_gen')
    if other_parents & siblings:
        return 'niece_or_nephew'
    if parents & ids(other, 'get_siblings_sim_ids_gen'):
        return 'aunt_or_uncle'
    for parent_id in parents:
        if other_parents & ids(manager.get(parent_id),
                               'get_siblings_sim_ids_gen'):
            return 'cousin'
    if oid in ids(witness, 'get_family_sim_ids_gen'):
        return 'relative'
    score = services.relationship_service().get_relationship_score(
        witness.sim_id, oid)
    if score >= config.FRIEND_SCORE:
        return 'friend'
    if witness.household_id == other.household_id:
        return 'household_member'
    return 'acquaintance'


# ---------------------------------------------------------------- watching

class Watch:
    """Follows one intimate interaction until it ends."""

    def __init__(self, interaction, couple, incident, betrayed):
        self.interaction = interaction
        self.couple = couple
        self.incident = incident
        self.betrayed = betrayed
        self.seen_by = {}
        self.missed_by = {}         # Sim -> latest reason, for the log
        self.checks_left = \
            config.MAX_WATCH_SIM_MINUTES // config.CHECK_EVERY_SIM_MINUTES
        self.look()
        self.alarm = alarms.add_alarm(
            self, create_time_span(minutes=config.CHECK_EVERY_SIM_MINUTES),
            self._tick, repeating=True)

    def look(self):
        for sim in services.sim_info_manager().instanced_sims_gen():
            if sim.sim_id in self.seen_by or sim in self.couple:
                continue
            try:
                reason = why_not_witness(sim, self.couple)
            except Exception:           # one odd Sim must not stop the rest
                log_error('checking ' + _who(sim.sim_info))
                reason = 'check failed, see log'
            if reason is None:
                self.seen_by[sim.sim_id] = sim.sim_info
                self.missed_by.pop(_who(sim.sim_info), None)
            else:
                self.missed_by[_who(sim.sim_info)] = reason

    def _tick(self, _):
        try:
            self.checks_left -= 1
            if self.interaction.is_finishing or self.checks_left <= 0:
                self.finish()
            else:
                self.look()
        except Exception:
            log_error('watch')
            self.stop()

    def stop(self):
        alarms.cancel_alarm(self.alarm)
        detector.watches.pop(id(self.interaction), None)

    def finish(self):
        self.stop()
        name = self.interaction.affordance.__name__
        if self.interaction.global_outcome_result == OutcomeResult.FAILURE:
            _note_event(name, self.incident, self.couple,
                        'rejected by the other Sim, ignored')
            return
        _note_event(name, self.incident, self.couple, 'seen by {}: {}'.format(
            len(self.seen_by),
            ', '.join(_who(i) for i in self.seen_by.values()) or 'nobody'))
        for who, reason in self.missed_by.items():
            if reason != 'too far away':
                _note(name, '{} did not see it: {}'.format(who, reason))
        info_a, info_b = (s.sim_info for s in self.couple)
        for witness in self.seen_by.values():
            relations = {i.sim_id: relation_to_witness(witness, i)
                         for i in (info_a, info_b)}
            event, is_new = witness_memory.remember(
                witness.sim_id, info_a.sim_id, info_b.sim_id, self.incident,
                relations, self.betrayed, services.current_zone_id())
            log('{} {}'.format('Recorded' if is_new else 'Updated', event))
            if is_new:
                if config.SHOW_TEST_NOTIFICATIONS:
                    notify(witness, info_a, info_b, self.incident)


def show_message(info, title, text):
    """Show a pop-up notification with this Sim's picture."""
    raw = LocalizationHelperTuning.get_raw_text
    dialog = UiDialogNotification.TunableFactory().default(
        info, text=lambda *_, **__: raw(text),
        title=lambda *_, **__: raw(title))
    dialog.show_dialog()


def notify(witness, info_a, info_b, incident):
    text = '{} {} saw {} and {}: {}.'.format(
        witness.first_name, witness.last_name, info_a.first_name,
        info_b.first_name, incident.replace('_', ' '))
    show_message(witness, 'Witness Drama test', text)


class Detector:
    """The game calls handle_event whenever any interaction starts."""

    def __init__(self):
        self.watches = {}

    def handle_event(self, sim_info, event, resolver):
        try:
            interaction = resolver.interaction
            if interaction is None or id(interaction) in self.watches:
                return
            incident = classify(interaction)
            name = interaction.affordance.__name__
            if incident is None:
                if any(w in name.lower() for w in config.LOG_UNKNOWN_WORDS):
                    couple = find_couple(interaction)
                    _note(name, 'not on the list of intimate acts' + (
                        ' | {} + {}'.format(*(_who(s.sim_info) for s in couple))
                        if couple else ''))
                return
            if any(w in name.lower() for w in config.HIDDEN_PLACE_WORDS):
                _note(name, 'hidden from view, ignored')
                return
            couple = find_couple(interaction)
            if couple is None:
                _note(name, 'could not identify exactly two Sims')
                return
            betrayed, reason = check_affair(*(s.sim_info for s in couple))
            if reason:
                _note_event(name, incident, couple, reason)
                return
            self.watches[id(interaction)] = Watch(
                interaction, couple, incident, betrayed)
        except Exception:
            log_error('handle_event')


detector = Detector()


def start():
    """Runs after every loading screen."""
    detector.watches.clear()
    drama_settings.load()
    witness_memory.load()
    services.get_event_manager().register_single_event(
        detector, TestEvent.InteractionStart)
    from witness_drama import (                         # avoids a circle
        delayed_confrontation, gossip_system, slow_romance)
    delayed_confrontation.director.start()
    gossip_system.gossip.start()
    slow_romance.romance.start()
    log('Witness Drama {} started, {} memories loaded'.format(
        __version__, len(witness_memory.all_events())))


def _add_start_hook(original):
    @wraps(original)
    def wrapper(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        try:
            start()
        except Exception:
            log_error('start')
        return result
    return wrapper


Zone.on_loading_screen_animation_finished = _add_start_hook(
    Zone.on_loading_screen_animation_finished)
