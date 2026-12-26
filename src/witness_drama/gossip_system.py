"""Lets Sims who know about an affair tell people they are close to.

Gossip happens only between two Sims who are already standing together, and
never while one of the couple is in the same room. Every story starts from a
real sighting; what a Sim was told is stored with 'observed': False.
"""
import random

import alarms
import services
from date_and_time import create_time_span

from witness_drama import branching_dialogue, delayed_confrontation
from witness_drama import drama_config as config
from witness_drama import gossip_lines as lines
from witness_drama import drama_settings
from witness_drama import witness_detection, witness_memory
from witness_drama.drama_log import log, log_error

STRANGERS = ('acquaintance', 'household_member')


def knows(sim_id, couple):
    """True if this Sim saw or was told about this couple."""
    return any(e['couple'] == couple and (
        e['witness'] == sim_id or any(t['sim'] == sim_id for t in e['told']))
        for e in witness_memory.all_events())


def tellers(event):
    """Ids of Sims who may pass this story on."""
    quiet = {s['sim'] for s in event.get('secret', ())}
    ids = [event['witness']] + [t['sim'] for t in event['told'] if t['believed']]
    return [i for i in ids if i not in quiet]


def can_spread(event):
    return event['observed'] and len(event['told']) < config.GOSSIP_MAX_TOLD


def make_all_due():
    """Used by the test command. Returns how many stories can spread."""
    events = [e for e in witness_memory.all_events() if can_spread(e)]
    for event in events:
        event['gossip_at'] = witness_memory.now_minutes()
        event['gossip_sure'] = True
    witness_memory.save()
    return len(events)


def _private(teller, couple):
    """False if one of the couple is in the room and could overhear."""
    for sim_id in couple:
        sim = delayed_confrontation.find_sim(sim_id)
        if sim is not None and sim.level == teller.level and \
                witness_detection.room_of(sim) == witness_detection.room_of(teller):
            return False
    return True


def find_listener(event, teller):
    """Return the best Sim to tell right now, betrayed partners first."""
    found = []
    for sim in services.sim_info_manager().instanced_sims_gen():
        info = sim.sim_info
        if sim is teller or not info.is_human or \
                knows(info.sim_id, event['couple']) or \
                info.sim_id in event['couple']:
            continue
        if delayed_confrontation.busy_reason(sim) or \
                not delayed_confrontation.together(sim, teller) or \
                witness_detection.room_of(sim) != witness_detection.room_of(teller):
            continue
        betrayed = info.sim_id in event['betrayed']
        if betrayed or witness_detection.relation_to_witness(
                teller.sim_info, info) not in STRANGERS:
            found.append((not betrayed, info.sim_id, sim))
    return min(found, key=lambda f: f[:2])[2] if found else None


class Gossip:
    def __init__(self):
        self.alarm = None
        self.asking = False         # a choice window is open

    def start(self):
        if self.alarm is not None:
            try:
                alarms.cancel_alarm(self.alarm)
            except Exception:       # it belonged to the lot we just left
                log_error('cancel old gossip alarm')
        self.asking = False
        self.alarm = alarms.add_alarm(
            self, create_time_span(minutes=config.GOSSIP_CHECK_SIM_MINUTES),
            self._tick, repeating=True)

    def _tick(self, _):
        try:
            from witness_drama import slow_romance      # avoids a circle
            if not self.asking and not slow_romance.romance.scene and \
                    not delayed_confrontation.director.is_busy():
                self._look_for_gossip()
        except Exception:
            log_error('gossip')

    def _look_for_gossip(self):
        now = witness_memory.now_minutes()
        for event in witness_memory.all_events():
            if not can_spread(event) or \
                    now < event.get('gossip_at', event['time'] +
                                    config.GOSSIP_FIRST_HOURS * 60):
                continue
            for teller_id in tellers(event):
                teller = delayed_confrontation.find_sim(teller_id)
                if delayed_confrontation.busy_reason(teller) or \
                        not _private(teller, event['couple']):
                    continue
                listener = find_listener(event, teller)
                if listener is None or not drama_settings.may_act(
                        teller.sim_info, listener.sim_info):
                    continue
                event['gossip_at'] = now + config.GOSSIP_GAP_HOURS * 60
                sure = event.pop('gossip_sure', False)
                witness_memory.save()
                self._consider(event, teller.sim_info, listener.sim_info, sure)
                return

    def _consider(self, event, teller, listener, sure):
        names = self._names(event, teller, listener)
        if drama_settings.player_chooses(teller):
            self.asking = True

            def chosen(answer):
                self.asking = False
                if answer == 'yes':
                    tell(event['id'], teller, listener)
                elif answer == 'no':
                    keep_secret(event['id'], teller)

            branching_dialogue.ask(
                teller, lines.ASK_TITLE.format(**names),
                lines.ASK_TEXT.format(**names),
                [('yes', lines.ASK_YES.format(**names)),
                 ('no', lines.ASK_NO.format(**names))], chosen)
            return
        chance = config.GOSSIP_CHANCE.get(
            event.get('decision') if teller.sim_id == event['witness'] else None,
            config.GOSSIP_CHANCE_DEFAULT)
        if sure or random.randint(1, 100) <= chance:
            tell(event['id'], teller, listener)
        else:
            log('GOSSIP memory #{}: {} said nothing this time'.format(
                event['id'], teller.sim_id))

    @staticmethod
    def _names(event, teller, listener):
        return story_names(event, teller, listener)


def story_names(event, teller, listener):
    manager = services.sim_info_manager()
    a, b = (manager.get(i) for i in event['couple'])
    return {'teller': teller.first_name, 'listener': listener.first_name,
            'a': a.first_name if a else 'someone',
            'b': b.first_name if b else 'someone'}


def _find_event(event_id):
    return next((e for e in witness_memory.all_events()
                 if e['id'] == event_id), None)


def keep_secret(event_id, teller):
    event = _find_event(event_id)
    if event is None:
        return
    event.setdefault('secret', []).append(
        {'sim': teller.sim_id, 'at': witness_memory.now_minutes()})
    witness_memory.save()
    log('GOSSIP memory #{}: {} will keep it secret'.format(
        event_id, teller.sim_id))


def tell(event_id, teller, listener):
    event = _find_event(event_id)
    if event is None or knows(listener.sim_id, event['couple']):
        return
    names = story_names(event, teller, listener)
    kind = 'betrayed' if listener.sim_id in event['betrayed'] else 'other'
    believed = random.randint(1, 100) <= config.GOSSIP_BELIEVE_CHANCE[kind]
    event['told'].append({
        'sim': listener.sim_id, 'by': teller.sim_id, 'believed': believed,
        'at': witness_memory.now_minutes()})
    service = services.relationship_service()
    if not believed:
        service.add_relationship_score(
            teller.sim_id, listener.sim_id, -config.GOSSIP_DOUBT_LOSS)
    else:
        manager = services.sim_info_manager()
        infos = [i for i in map(manager.get, event['couple']) if i is not None]
        relations = {i.sim_id: witness_detection.relation_to_witness(listener, i)
                     for i in infos}
        if kind == 'betrayed' and len(infos) == 2:
            # They will confront their partner later, like a witness would.
            witness_memory.remember(
                listener.sim_id, *event['couple'], event['incident'], relations,
                event['betrayed'], services.current_zone_id(), observed=False)
        else:
            loss = config.GOSSIP_OPINION_LOSS * \
                witness_memory.SEVERITY[event['incident']]
            for sim_id, relation in relations.items():
                if relation not in STRANGERS:
                    service.add_relationship_score(
                        listener.sim_id, sim_id, -loss)
    witness_memory.save()
    log('GOSSIP memory #{}: {} told {} ({}), believed: {}'.format(
        event_id, teller.sim_id, listener.sim_id, kind, believed))
    if not drama_settings.may_show(teller, listener):
        return
    witness_detection.show_message(
        teller, '{teller} tells {listener}'.format(**names),
        '{}: {}\n\n{}: {}'.format(
            names['teller'], random.choice(lines.TELL[kind]).format(**names),
            names['listener'],
            (lines.BELIEVED if believed else lines.DOUBTED)[kind].format(**names)))


gossip = Gossip()
