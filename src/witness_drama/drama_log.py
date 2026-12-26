"""Finds the mod's folder and writes a small log file there."""
import os
import re
import time
import traceback


def mod_folder():
    """Return the real folder that contains the .ts4script file."""
    path = os.path.abspath(__file__)
    while path and not path.lower().endswith('.ts4script'):
        parent = os.path.dirname(path)
        if parent == path:                      # not running from an archive
            return os.path.dirname(os.path.abspath(__file__))
        path = parent
    return os.path.dirname(path)


def sim_name(sim_id):
    import services                             # only exists inside the game
    info = services.sim_info_manager().get(int(sim_id))
    return '{} {}'.format(info.first_name, info.last_name) if info \
        else 'Unknown Sim {}'.format(sim_id)


def _memory_names(match):
    """Turn 'memory #2' into 'memory #2 [who it is about]'."""
    from witness_drama import witness_memory    # avoids a circle
    event = next((e for e in witness_memory.all_events()
                  if e['id'] == int(match.group(1))), None)
    if event is None:
        return match.group(0)
    if event.get('crush'):
        about = '{} -> {}'.format(
            sim_name(event['witness']), sim_name(event['crush']))
    else:
        about = '{} about {} + {}'.format(
            sim_name(event['witness']), *map(sim_name, event['couple']))
    return '{} [{}]'.format(match.group(0), about)


def with_names(message):
    """Replace Sim ids by names. If that fails, keep the message as it was."""
    try:
        # 'Name [id]' already has its name, so leave that id alone.
        text = re.sub(r'(?<!\w \[)(?<![\w.])\d{12,}\b(?!\.\d)', lambda m: sim_name(m.group(0)),
                      message)
        if not text.startswith('COMMAND'):      # those already have names
            text = re.sub(r'memory #(\d+)', _memory_names, text)
        return text
    except Exception:
        return message


def log(message):
    message = with_names(str(message))
    try:
        name = os.path.join(mod_folder(), 'WitnessDrama.log')
        with open(name, 'a', encoding='utf-8') as f:
            f.write('{} {}\n'.format(time.strftime('%Y-%m-%d %H:%M:%S'), message))
    except OSError:
        pass                                    # a log must never break the game


def log_error(where):
    """Call inside an 'except' block to record what went wrong."""
    log('ERROR in {}\n{}'.format(where, traceback.format_exc()))
