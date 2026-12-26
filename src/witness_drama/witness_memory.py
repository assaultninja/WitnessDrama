"""Stores what each witness saw, in one JSON file per save game."""
import json
import os

import services

from witness_drama import drama_config as config
from witness_drama.drama_log import log, log_error, mod_folder

MINUTES_PER_HOUR = 60
SEVERITY = {'cuddle': 1, 'kiss': 2, 'make_out': 3, 'woohoo': 4}

_events = []
_loaded_for = None


def _save_key():
    guid = services.get_persistence_service().get_save_slot_proto_guid()
    return str(guid) if guid else None


def _file_name(key):
    return os.path.join(mod_folder(), 'WitnessDrama_{}.json'.format(key))


def now_minutes():
    """Sim time as one number: minutes since the save began."""
    return int(services.time_service().sim_now.absolute_minutes())


def load():
    """Load this save's memories. Called every time a lot finishes loading."""
    global _events, _loaded_for
    _events = []
    _loaded_for = _save_key()
    if _loaded_for is None:
        log('No save id yet; memories will not be stored.')
        return
    name = _file_name(_loaded_for)
    if not os.path.exists(name):
        return
    try:
        with open(name, encoding='utf-8') as f:
            stored = json.load(f)
    except (OSError, ValueError):
        log_error('load')
        try:                                    # keep the damaged file
            os.replace(name, name + '.damaged')
        except OSError:
            log_error('load backup')
        return
    # If the player quit without saving, drop memories "from the future".
    now = now_minutes()
    _events = [e for e in stored if e['time'] <= now]
    for event in _events:
        for key in ('told', 'secret'):
            event[key] = [t for t in event.get(key, ()) if t['at'] <= now]
        if event.get('confronted_at', 0) > now:     # undone by not saving
            event['status'] = 'unresolved'
            for key in ('confronted', 'reply', 'decision', 'romance'):
                event.pop(key, None)
            event['confront_at'] = event.pop('confronted_at')


def save():
    if _loaded_for is None:
        return
    name = _file_name(_loaded_for)
    try:
        with open(name + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(_events, f, indent=1)
        os.replace(name + '.tmp', name)         # never leaves half a file
    except OSError:
        log_error('save')


def remember(witness_id, sim_a_id, sim_b_id, incident, relations, betrayed_ids,
             zone_id, observed=True):
    """Add a memory, or update a recent matching one. Returns (event, is_new)."""
    now = now_minutes()
    couple = sorted((sim_a_id, sim_b_id))
    for event in reversed(_events):
        if event['witness'] == witness_id and event['couple'] == couple \
                and now - event['last_seen'] <= \
                config.SAME_INCIDENT_SIM_HOURS * MINUTES_PER_HOUR:
            event['last_seen'] = now
            if observed and not event['observed']:
                event['observed'] = True
                event.pop('attitude', None)     # react to it afresh
            if SEVERITY[incident] > SEVERITY[event['incident']]:
                event['incident'] = incident
            save()
            return event, False
    event = {
        'id': max([e['id'] for e in _events] or [0]) + 1,
        'witness': witness_id,
        'couple': couple,
        'incident': incident,
        # who each participant is to the witness, e.g. {"123": "child"}
        'relations': {str(k): v for k, v in relations.items()},
        'betrayed': sorted(betrayed_ids),
        'zone': zone_id,
        'time': now,
        'last_seen': now,
        'observed': observed,           # False if another Sim told them
        'status': 'unresolved',         # later stages change this
        'told': [],                     # later stages: who the witness told
    }
    _events.append(event)
    save()
    return event, True


def all_events():
    return list(_events)


def clear():
    del _events[:]
    save()
