"""Cheat commands for testing. Open the cheat box with Ctrl+Shift+C."""
import services
import sims4.commands

from witness_drama import (
    __version__, delayed_confrontation, drama_settings, gossip_system, positive_reactions,
    slow_romance, witness_detection, witness_memory)
from witness_drama.drama_log import log, log_error


def _name(sim_id):
    info = services.sim_info_manager().get(sim_id)
    return '{} {}'.format(info.first_name, info.last_name) if info else 'Unknown Sim'


def _show_ready(command, events, describe, output):
    """Show and log who is ready, and why anyone still has to wait.

    describe(event) returns the text and the ids of the Sims who must be free.
    """
    try:
        log('COMMAND {} (version {}): {} ready'.format(
            command, __version__, len(events)))
        for event in events:
            text, sim_ids = describe(event)
            waiting = []
            for sim_id in sim_ids:
                reason = delayed_confrontation.busy_reason(
                    delayed_confrontation.find_sim(sim_id))
                if reason:
                    waiting.append('{} is {}'.format(_name(sim_id), reason))
            line = '  memory #{}: {}{}'.format(
                event['id'], text,
                ' | must wait: ' + ', '.join(waiting) if waiting else '')
            log('COMMAND ' + line)
            output(line)
    except Exception:
        log_error('log ' + command)


def _confrontation(event):
    target, _ = delayed_confrontation.choose_target(event)
    if event.get('attitude') == 'attracted':
        return '{} is attracted to {}'.format(
            _name(event['witness']), _name(target)), \
            [event['witness'], target]
    return '{} will talk to {} ({})'.format(
        _name(event['witness']), _name(target), event.get('attitude')), \
        [event['witness'], target]


def _romance(event):
    return '{} -> {}, next step: {}'.format(
        _name(event['witness']), _name(event['crush']),
        slow_romance.STEPS[event['romance']['step']]), \
        [event['witness'], event['crush']]


def _story(event):
    a, b = event['couple']
    return '{} can gossip about {} and {}'.format(
        _name(event['witness']), _name(a), _name(b)), [event['witness']]


@sims4.commands.Command('drama.status', command_type=sims4.commands.CommandType.Live)
def drama_status(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    text = 'Witness Drama {} is running. Memories: {}'.format(
        __version__, len(witness_memory.all_events()))
    output(text)
    log('COMMAND drama.status: ' + text)


@sims4.commands.Command('drama.list', command_type=sims4.commands.CommandType.Live)
def drama_list(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    for e in witness_memory.all_events()[-15:]:
        a, b = e['couple']
        output('#{} day {} {:02d}:{:02d} - {} {} {} ({}) and {} ({}): {}'.format(
            e['id'], e['time'] // 1440, e['time'] % 1440 // 60, e['time'] % 60,
            _name(e['witness']),
            'saw' if e['observed'] else 'heard about', _name(a), e['relations'][str(a)],
            _name(b), e['relations'][str(b)], e['incident']) +
            ' [{}]'.format(', '.join(
                [e['status']] + [e[k] for k in ('reply', 'decision') if k in e])))
        if e['told']:
            output('   told: ' + ', '.join('{}{}'.format(
                _name(t['sim']), '' if t['believed'] else ' (doubted it)')
                for t in e['told']))
    output('End of list.')


@sims4.commands.Command('drama.confront', command_type=sims4.commands.CommandType.Live)
def drama_confront(_connection=None):
    """For testing: stop waiting and confront as soon as possible."""
    count = delayed_confrontation.make_all_due()
    output = sims4.commands.CheatOutput(_connection)
    output(
        '{} confrontation(s) ready. Let the game run.'.format(count))
    _show_ready('drama.confront', delayed_confrontation.pending(), _confrontation, output)


@sims4.commands.Command('drama.again', command_type=sims4.commands.CommandType.Live)
def drama_again(_connection=None):
    """For testing: repeat confrontations that already happened."""
    count = delayed_confrontation.replay_all()
    output = sims4.commands.CheatOutput(_connection)
    output(
        '{} confrontation(s) ready again. Let the game run.'.format(count))
    _show_ready('drama.again', delayed_confrontation.pending(), _confrontation, output)


@sims4.commands.Command('drama.mood', command_type=sims4.commands.CommandType.Live)
def drama_mood(mood: str = '', _connection=None):
    """For testing: drama.mood attracted / supportive / hurt"""
    output = sims4.commands.CheatOutput(_connection)
    if mood not in positive_reactions.ATTITUDES:
        output('Use: drama.mood attracted, supportive or hurt')
        return
    count = delayed_confrontation.set_mood(mood)
    output('{} witness(es) are now {}. Let the game run.'.format(count, mood))
    _show_ready('drama.mood ' + mood, [
        e for e in delayed_confrontation.pending()
        if e.get('attitude') == mood], _confrontation, output)


@sims4.commands.Command('drama.romance', command_type=sims4.commands.CommandType.Live)
def drama_romance(_connection=None):
    """For testing: play the next step of each romance without waiting."""
    count = slow_romance.make_all_due()
    output = sims4.commands.CheatOutput(_connection)
    output(
        '{} romance(s) ready for the next step. Let the game run.'.format(count))
    _show_ready('drama.romance', slow_romance.waiting(), _romance, output)


@sims4.commands.Command('drama.kiss', command_type=sims4.commands.CommandType.Live)
def drama_kiss(_connection=None):
    """For testing: go straight to the surprise kiss."""
    count = slow_romance.make_kiss_due()
    output = sims4.commands.CheatOutput(_connection)
    output(
        '{} surprise kiss(es) ready. Let the game run.'.format(count) if count
        else 'Nobody is attracted yet. Use drama.mood attracted first.')
    _show_ready('drama.kiss', [
        e for e in slow_romance.waiting()
        if e.get('attitude') == 'attracted'], _romance, output)


@sims4.commands.Command('drama.settings', command_type=sims4.commands.CommandType.Live)
def drama_show_settings(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    for name, (_, meaning) in drama_settings.OPTIONS.items():
        output('{} is {}: {}'.format(
            name, 'ON' if drama_settings.get(name) else 'OFF', meaning))
    output('Change one with: drama.set npc_stories off')


@sims4.commands.Command('drama.set', command_type=sims4.commands.CommandType.Live)
def drama_set(name: str = '', value: str = '', _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    if name not in drama_settings.OPTIONS or value.lower() not in ('on', 'off'):
        output('Use: drama.set <name> on/off. Names: {}'.format(
            ', '.join(drama_settings.OPTIONS)))
        return
    drama_settings.change(name, value.lower() == 'on')
    output('{} is now {}.'.format(name, value.upper()))


@sims4.commands.Command('drama.gossip', command_type=sims4.commands.CommandType.Live)
def drama_gossip(_connection=None):
    """For testing: let witnesses gossip as soon as they stand with a friend."""
    count = gossip_system.make_all_due()
    output = sims4.commands.CheatOutput(_connection)
    output(
        '{} stories ready to spread. Let the game run.'.format(count))
    _show_ready('drama.gossip', [
        e for e in witness_memory.all_events()
        if gossip_system.can_spread(e)], _story, output)


@sims4.commands.Command('drama.pairs', command_type=sims4.commands.CommandType.Live)
def drama_pairs(_connection=None):
    """List nearby pairs whose kiss would count, and who is off the lot."""
    output = sims4.commands.CheatOutput(_connection)
    sims = list(services.sim_info_manager().instanced_sims_gen())
    for i, a in enumerate(sims):
        for b in sims[i + 1:]:
            if a.sim_info.is_human and b.sim_info.is_human and \
                    witness_detection.check_affair(a.sim_info, b.sim_info)[0]:
                away = [s.sim_info.first_name for s in (a, b)
                        if not s.is_on_active_lot()]
                output('{} + {}{}'.format(
                    _name(a.sim_id), _name(b.sim_id),
                    ' (off the lot: {})'.format(', '.join(away)) if away else ''))
    output('End of valid test pairs.')


@sims4.commands.Command('drama.why', command_type=sims4.commands.CommandType.Live)
def drama_why(_connection=None):
    """Explain the latest decisions, to help find problems."""
    output = sims4.commands.CheatOutput(_connection)
    for line in witness_detection.recent_checks:
        output(line)
    output('End of recent checks.')


@sims4.commands.Command('drama.clear', command_type=sims4.commands.CommandType.Live)
def drama_clear(_connection=None):
    witness_memory.clear()
    sims4.commands.CheatOutput(_connection)('All memories cleared for this save.')
