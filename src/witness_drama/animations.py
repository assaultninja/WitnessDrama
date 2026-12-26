"""Makes Sims act out a scene with the game's own social animations."""
import services
import sims4.resources
from event_testing.results import TestResult
from interactions.aop import AffordanceObjectPair
from interactions.context import InteractionContext
from interactions.interaction_finisher import FinishingType
from interactions.priority import Priority
from interactions.utils.outcome import InteractionOutcomeSingle
from interactions.utils.outcome_enums import OutcomeResult

from witness_drama import drama_config as config
from witness_drama import positive_reactions, witness_memory
from witness_drama.drama_log import log, log_error

# Ways the game ends an action that did not get to play properly.
INTERRUPTED = ('KILLED', 'DISPLACED', 'RESET', 'SI_FINISHED', 'FAILED_TESTS',
               'TRANSITION_FAILURE', 'INTERACTION_INCOMPATIBILITY',
               'INTERACTION_QUEUE', 'PRIORITY', 'SOCIALS', 'LIABILITY')
HOSTILE = ('angry', 'cold', 'scold')     # these may go badly
ROMANTIC = ('tease', 'kiss', 'kiss_back', 'makeout')


def _allowed(kind, actor, other):
    """Romantic actions need two unrelated adults, the others two adults."""
    a, b = actor.sim_info, other.sim_info
    if kind in ROMANTIC:
        return positive_reactions.may_grow_closer(a, b) and \
            positive_reactions.may_grow_closer(b, a)
    return a.is_young_adult_or_older and b.is_young_adult_or_older


def _introduce(a, b):
    """The game blocks romance between Sims who never officially met."""
    manager = services.get_instance_manager(
        sims4.resources.Types.RELATIONSHIP_BIT)
    met = next((b for b in manager.types.values()
                if b.__name__ == 'has_met'), None)
    service = services.relationship_service()
    if met is not None and not service.has_bit(a.sim_id, b.sim_id, met):
        service.add_relationship_bit(a.sim_id, b.sim_id, met)
        log('ANIMATION introduced {} and {}'.format(a.sim_id, b.sim_id))


def _accepted_version(outcome):
    """Find the version of an action where the other Sim likes it, or None."""
    options = [getattr(outcome, '_success_actions', None)]
    for tested in getattr(outcome, '_tested_outcomes', None) or ():
        options += [o.outcome for o in tested.potential_outcomes]
    options += [o.outcome for o in
                getattr(outcome, '_fallback_outcomes', None) or ()]
    return next((o for o in options if o is not None
                 and o.outcome_result == OutcomeResult.SUCCESS
                 and o.animation_ref is not None), None)


def _make_welcome(action):
    """Stop the game from having this one action rejected.

    A rejected hug lowers friendship, which would spoil a kind talk. Only this
    action changes, not the game's own hugs. False if there is no such version.
    """
    old = action.outcome
    actions = _accepted_version(old)
    if actions is None:
        return isinstance(old, InteractionOutcomeSingle)    # cannot fail anyway
    new = InteractionOutcomeSingle(actions)
    new.interaction_cls_name = getattr(old, 'interaction_cls_name', None)
    action.outcome = new
    return True


def play(kind, actor, other, chat):
    """Make actor do this to other. Returns the action, or None.

    Actions the game allows come first. If its mood or score rules block them
    all, the forced one plays anyway, but never past our own adult and family
    check, because forcing also skips the game's checks.
    """
    if chat is None or chat.is_finishing or not _allowed(kind, actor, other):
        log('ANIMATION {} skipped: {}'.format(
            kind, 'no open chat' if chat is None or chat.is_finishing
            else 'not allowed for these Sims'))
        return None
    try:
        _introduce(actor, other)
    except Exception:
        log_error('introduce')
    manager = services.get_instance_manager(sims4.resources.Types.INTERACTION)
    names = config.ROMANCE_ACTIONS.get(kind) or config.SCENE_ACTIONS[kind]
    by_name = {c.__name__: c for c in manager.types.values()
               if c.__name__ in names}
    tries = [(n, False) for n in names] + [
        (config.ROMANCE_FORCED.get(kind, names[0]), True)]
    for name, forced in tries:
        if name not in by_name:
            continue
        context = InteractionContext(
            actor, InteractionContext.SOURCE_SCRIPT, Priority.Critical)
        try:
            pair = AffordanceObjectPair(
                by_name[name], other, chat.affordance, chat)
            if not forced:
                allowed = pair.test(context)
                if not allowed:
                    log('ANIMATION the game refused {}: {}'.format(name, allowed))
                    continue
            made = pair.interaction_factory(context)
            if made:
                action = made.interaction
                if kind not in HOSTILE and not _make_welcome(action) and forced:
                    log('ANIMATION {} could be rejected, skipped'.format(name))
                    continue
                if forced:      # the game tests again just before playing
                    action.test = lambda *_, **__: TestResult(True)
                made = pair.execute_interaction(action)
        except Exception:
            log_error('play ' + name)
            continue
        if made:
            log('ANIMATION {} {}'.format('forcing' if forced else 'playing', name))
            return action
        log('ANIMATION could not start {}: {}'.format(name, made))
    log('ANIMATION no animation was possible, text only')
    return None


def chat_of(sim, chat):
    """The other Sim's own side of the same chat, needed for them to act."""
    try:
        group = chat.social_group
        return next((si for si in group.get_sis_registered_for_sim(sim) or ()
                     if not si.is_finishing), None)
    except Exception:
        log_error('find their side of the chat')
        return None


def log_end(action):
    """Record how an animation ended, as proof that it really played."""
    if action is not None:
        log('ANIMATION ended: finished {}, type {}, outcome {}'.format(
            action.is_finishing, getattr(action, 'finishing_type', None),
            getattr(action, 'global_outcome_result', None)))


def was_interrupted(action):
    if getattr(action, 'global_outcome_result', None) is not None:
        return False                # it got as far as its result, so it played
    ending = str(getattr(action, 'finishing_type', '')).split('.')[-1]
    return action.is_finishing and ending in INTERRUPTED


class Performance:
    """Plays the parts of one talk in order, then ends the chat."""

    def __init__(self, chat, witness, target, reopen):
        self.chat = chat
        self.reopen = reopen        # starts a new chat, or returns None
        self.restarts = config.CHAT_RESTARTS
        self.reopened_at = None
        self.sims = {witness.sim_id: witness, target.sim_id: target}
        self.witness_id = witness.sim_id
        self.parts = []             # (kind, actor id), still to play
        self.current = None         # the part being played
        self.action = None
        self.replays = config.SCENE_REPLAYS
        self.failed = False         # the last part never played properly
        self.closing = False
        self.over = False
        self.part_until = 0
        log('SCENE begins, friendship {}'.format(self._friendship()))
        self.end_at = witness_memory.now_minutes() + \
            config.SCENE_MAX_SIM_MINUTES

    def _friendship(self):
        return services.relationship_service().get_relationship_score(
            *self.sims)

    def add(self, kind, actor_id):
        if kind and not self.over:
            self.parts.append((kind, actor_id))
            self.tick()

    def finish(self):
        """No more parts are coming. End once the last one has played."""
        self.closing = True
        self.tick()

    @property
    def idle(self):
        return not self.parts and self.action is None

    def tick(self):
        if self.over:
            return
        now = witness_memory.now_minutes()
        if now >= self.end_at:
            self.stop()
            return
        if self.action is not None:
            if not self.action.is_finishing and now < self.part_until:
                return
            log_end(self.action)
            interrupted = was_interrupted(self.action)
            self.action = None
            self.failed = interrupted
            if interrupted and self.replays > 0:
                self.replays -= 1
                log('ANIMATION {} was interrupted, playing it again'.format(
                    self.current[0]))
                self.parts.insert(0, self.current)
                return              # give the game a moment
        if self.parts and (self.chat is None or self.chat.is_finishing):
            if self.reopened_at == now:
                return              # one try per Sim minute
            self.reopened_at = now
            if self.restarts <= 0:
                log('ANIMATION the chat kept closing, text only')
                self.parts = []
                self.failed = True
            else:
                self.restarts -= 1
                log('ANIMATION the chat had closed, opening it again')
                self.chat = self.reopen()
                return
        if self.parts and not self.chat.running:
            return                  # they are still getting into position
        while self.parts and self.action is None:
            self.current = kind, actor_id = self.parts.pop(0)
            actor = self.sims[actor_id]
            other = next(s for i, s in self.sims.items() if i != actor_id)
            side = self.chat if actor_id == self.witness_id \
                else chat_of(actor, self.chat)
            self.action = play(kind, actor, other, side)
            self.failed = self.action is None
            self.part_until = now + config.SCENE_PART_SIM_MINUTES
        if self.closing and self.action is None:
            self.stop()

    def stop(self):
        """End our chat, or the Sims may drift into flirting or joking."""
        self.over = True
        log('SCENE over, friendship {}'.format(self._friendship()))
        if self.chat is None or self.chat.is_finishing:
            return
        try:
            self.chat.cancel(FinishingType.NATURAL,
                             cancel_reason_msg='Witness Drama talk over')
        except Exception:
            log_error('end chat')
