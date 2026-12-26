"""Finds the mod's folder and writes a small log file there."""
import os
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


def log(message):
    try:
        name = os.path.join(mod_folder(), 'WitnessDrama.log')
        with open(name, 'a', encoding='utf-8') as f:
            f.write('{} {}\n'.format(time.strftime('%Y-%m-%d %H:%M:%S'), message))
    except OSError:
        pass                                    # a log must never break the game


def log_error(where):
    """Call inside an 'except' block to record what went wrong."""
    log('ERROR in {}\n{}'.format(where, traceback.format_exc()))
