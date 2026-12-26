"""On/off settings changed in the game with: drama.set <name> on/off

Saved beside the mod in WitnessDrama_settings.json, for every save game.
"""
import json
import os

from witness_drama.drama_log import log_error, mod_folder

# name: (default, explanation)
OPTIONS = {
    'npc_stories': (True, 'Sims you do not play act on their own'),
    'npc_messages': (True, 'show pop-ups about Sims you do not play'),
    'try_messages': (True, 'show which romantic actions failed, and why'),
    'my_choices': (True, 'ask you what your own Sims do; off = they decide'),
}
_values = {}


def _file_name():
    return os.path.join(mod_folder(), 'WitnessDrama_settings.json')


def load():
    _values.clear()
    try:
        if os.path.exists(_file_name()):
            with open(_file_name(), encoding='utf-8') as f:
                stored = json.load(f)
            _values.update({k: v for k, v in stored.items()
                            if k in OPTIONS and isinstance(v, bool)})
    except (OSError, ValueError, AttributeError):
        log_error('load settings')          # keep playing with the defaults


def get(name):
    return _values.get(name, OPTIONS[name][0])


def change(name, value):
    _values[name] = value
    try:
        with open(_file_name(), 'w', encoding='utf-8') as f:
            json.dump(_values, f, indent=1)
    except OSError:
        log_error('save settings')


def player_chooses(sim_info):
    """True if the player should be asked what this Sim does."""
    return sim_info.is_selectable and get('my_choices')


def _npcs_only(a, b):
    return not (a.is_selectable or b.is_selectable)


def may_act(a, b):
    """False if these are both NPCs and their stories are switched off."""
    return get('npc_stories') or not _npcs_only(a, b)


def may_show(a, b):
    """False if this pop-up is only about NPCs and those are switched off."""
    return get('npc_messages') or not _npcs_only(a, b)
