"""Witnesses who take the news kindly, or fall for one of the couple.

Each memory gets an 'attitude': hurt, supportive or attracted.
Betrayed partners are always hurt (they can still forgive afterwards).
Attraction needs two unrelated adults; those checks are fixed in code.
"""
import random

import services
from relationships.relationship_track import RelationshipTrack

from witness_drama import branching_dialogue
from witness_drama import drama_config as config
from witness_drama import positive_lines as lines
from witness_drama import drama_settings
from witness_drama import witness_detection, witness_memory
from witness_drama.drama_log import log

ATTITUDES = ('hurt', 'supportive', 'attracted')


def may_be_attracted(witness, other):
    """True for two unrelated adults who are not already partners."""
    if not (witness.is_young_adult_or_older and other.is_young_adult_or_older):
        return False
    if config.ATTRACTION_OPPOSITE_GENDER_ONLY and \
            witness.gender == other.gender:
        return False
    # if witness_detection.are_related(witness, other):
    #     return False
    return witness_detection.relation_to_witness(witness, other) not in (
        'spouse', 'partner')


def may_grow_closer(witness, other):
    """Like may_be_attracted, but they may have become partners since."""
    return True
#witness.is_young_adult_or_older and other.is_young_adult_or_older \
        # and not witness_detection.are_related(witness, other)


def is_cheating(info, event):
    """True if one of the betrayed Sims in this memory is this Sim's partner."""
    partners = {p.sim_id for p in
                info.get_significant_other_sim_info(return_all=True) or ()}
    partners.add(info.spouse_sim_id)
    return any(i in partners for i in event['betrayed'])


def are_fellow_witnesses(sim_id, other_id):
    """True if these two both saw the same couple's affair.

    Only real sightings count, not stories they heard as gossip.
    """
    def couples_seen_by(witness_id):
        return {frozenset(e['couple']) for e in witness_memory.all_events()
                if e['witness'] == witness_id and e['observed']}
    return bool(couples_seen_by(sim_id) & couples_seen_by(other_id))


def crush_of(event):
    """Return the id of the Sim this witness could fall for, or None."""
    manager = services.sim_info_manager()
    witness = manager.get(event['witness'])
    if witness is None or event['witness'] in event['betrayed']:
        return None
    options = [i for i in event['couple'] if manager.get(i) is not None
            #    and is_cheating(manager.get(i), event)
               and not are_fellow_witnesses(event['witness'], i)
               and may_be_attracted(witness, manager.get(i))]
    return random.choice(options) if options else None


def set_attitude(event, wanted=None):
    """Choose an attitude, or apply the wanted one if it is allowed."""
    event.pop('crush', None)
    event['attitude'] = 'hurt'
    if event['witness'] in event['betrayed'] or not event['observed']:
        return
    if wanted is None:
        roll = random.randint(1, 100)
        if roll <= config.ATTRACTED_CHANCE:
            wanted = 'attracted'
        elif roll <= config.ATTRACTED_CHANCE + config.SUPPORTIVE_CHANCE:
            wanted = 'supportive'
        else:
            return
    if wanted == 'attracted':
        crush = crush_of(event)
        if crush is None:
            return
        event['crush'] = crush
    event['attitude'] = wanted


def begin(event, witness, target, other_name, performance):
    """Play the scene once both Sims are standing together."""
    attitude = event['attitude']
    if attitude == 'attracted' and not may_be_attracted(witness, target):
        log('KIND memory #{}: attraction no longer possible'.format(event['id']))
        performance.finish()
        return
    acting = config.KIND_ANIMATION[attitude]
    performance.add(acting['opening'], witness.sim_id)
    names = {'witness': witness.first_name, 'target': target.first_name,
             'other': other_name}
    title = '{witness} opens up to {target}'.format(**names)
    opening = random.choice(lines.OPENINGS[attitude]).format(**names)
    replies = {k: v.format(**names) for k, v in lines.REPLIES[attitude].items()}

    def answered(reply):
        current = next((e for e in witness_memory.all_events()
                        if e['id'] == event['id']), None)
        if current is None or current['status'] != 'confronted':
            performance.finish()
            return
        reply = reply or 'friendly'
        performance.add(acting[reply], target.sim_id)
        performance.finish()
        current['reply'] = reply
        current['decision'] = attitude
        if attitude == 'attracted':
            from witness_drama import slow_romance      # avoids a circle
            slow_romance.begin_story(current, reply)
        witness_memory.save()
        friendship = config.KIND_FRIENDSHIP[attitude][reply]
        romance = config.ATTRACTED_ROMANCE[reply] \
            if attitude == 'attracted' else 0
        service = services.relationship_service()
        ids = (witness.sim_id, target.sim_id)
        if friendship:
            service.add_relationship_score(*ids, friendship)
        if romance:
            service.add_relationship_score(
                *ids, romance, RelationshipTrack.ROMANCE_TRACK)
        log('KIND memory #{}: {} is {} towards {}, reply {}, friendship {:+d}, '
            'romance {:+d}'.format(event['id'], ids[0], attitude, ids[1],
                                   reply, friendship, romance))
        text = '{}: {}'.format(names['target'], replies[reply])
        if not drama_settings.player_chooses(target):
            text = '{}: {}\n\n{}'.format(names['witness'], opening, text)
        if drama_settings.may_show(witness, target):
            witness_detection.show_message(witness, title, text)

    if drama_settings.player_chooses(target):
        branching_dialogue.ask(
            target, title, opening, list(replies.items()), answered)
    else:
        weights = config.KIND_REPLY_WEIGHTS[attitude]
        answered(branching_dialogue.weighted(weights))
