"""The conversation during a confrontation, with choices for the player.

1. The confronted Sim replies  - the player picks if that Sim is theirs.
2. The witness decides         - the player picks if only the witness is theirs.
Anything the player does not control is chosen by weighted chance.
"""
import random

import services
from relationships.relationship_track import RelationshipTrack
from sims4.localization import LocalizationHelperTuning
from ui.ui_dialog import UiDialog, UiDialogResponse

from witness_drama import drama_config as config
from witness_drama import drama_settings
from witness_drama import witness_detection, witness_memory
from witness_drama.dialogue_lines import DECISIONS, REPLIES, SILENT
from witness_drama.drama_log import log, log_error

FIRST_BUTTON_ID = 20001


def _raw(text):
    return lambda *_, **__: LocalizationHelperTuning.get_raw_text(text)


def weighted(weights):
    names = sorted(weights)
    return random.choices(names, [weights[n] for n in names])[0]


def ask(owner, title, text, choices, on_choice):
    """Show a window with one button per (key, label). Closing gives None."""
    dialog = UiDialog.TunableFactory().default(
        owner, text=_raw(text), title=_raw(title))
    dialog.set_responses([
        UiDialogResponse(
            sort_order=n, dialog_response_id=FIRST_BUTTON_ID + n,
            text=_raw(label),
            ui_request=UiDialogResponse.UiDialogUiRequest.NO_REQUEST)
        for n, (_, label) in enumerate(choices)])

    def answered(result):
        try:
            number = (result.response or 0) - FIRST_BUTTON_ID
            on_choice(choices[number][0] if 0 <= number < len(choices) else None)
        except Exception:
            log_error('dialogue answer')

    dialog.show_dialog(on_response=answered)


class Conversation:
    def __init__(self, event_id, witness, target, group, other_name, opening,
                 heard=False, performance=None):
        self.performance = performance
        self.heard = heard          # was told about it, did not see it
        self.event_id = event_id
        self.witness = witness
        self.target = target
        self.group = group
        self.names = {'witness': witness.first_name,
                      'target': target.first_name, 'other': other_name}
        self.opening = opening
        self.title = '{witness} confronts {target}'.format(**self.names)
        self.reply = None

    def _choices(self, lines):
        return [(key, lines[key][self.group].format(**self.names))
                for key in lines]

    def _act(self, kind, sim_info):
        if self.performance is not None:
            self.performance.add(kind, sim_info.sim_id)

    def begin(self):
        self._act('angry', self.witness)
        if drama_settings.player_chooses(self.target):
            ask(self.target, self.title, self.opening,
                self._choices(REPLIES), self.on_reply)
        else:
            self.on_reply(weighted(config.REPLY_WEIGHTS))

    def on_reply(self, reply):
        self.reply = reply or 'silent'
        self._act(config.REPLY_ANIMATION[self.reply], self.target)
        if drama_settings.player_chooses(self.witness) and not drama_settings.player_chooses(self.target):
            text = '{}: {}\n\n{}'.format(
                self.names['witness'], self.opening, self._reply_text())
            ask(self.witness, self.title, text,
                self._choices(DECISIONS), self.on_decision)
        else:
            self.on_decision(None)

    def _reply_text(self):
        if self.reply == 'silent':
            return SILENT.format(**self.names)
        return '{}: {}'.format(
            self.names['target'],
            REPLIES[self.reply][self.group].format(**self.names))

    def on_decision(self, decision):
        if decision is None:
            decision = weighted(config.DECISION_WEIGHTS[
                'deny_heard' if self.heard and self.reply == 'deny'
                else self.reply])
        event = next((e for e in witness_memory.all_events()
                      if e['id'] == self.event_id), None)
        if event is None or event['status'] != 'confronted':
            log('TALK memory #{} no longer matches, ignored'.format(
                self.event_id))
            if self.performance is not None:
                self.performance.finish()
            return
        self._act(config.DECISION_ANIMATION[decision], self.witness)
        if self.performance is not None:
            self.performance.finish()
        event['reply'] = self.reply
        event['decision'] = decision
        witness_memory.save()
        self._apply(event, decision)
        lines = [self._reply_text(), '{}: {}'.format(
            self.names['witness'],
            DECISIONS[decision][self.group].format(**self.names))]
        if not (drama_settings.player_chooses(self.target) or drama_settings.player_chooses(self.witness)):
            lines.insert(0, '{}: {}'.format(
                self.names['witness'], self.opening))
        if not drama_settings.may_show(self.witness, self.target):
            return
        witness_detection.show_message(
            self.witness, self.title, '\n\n'.join(lines))

    def _apply(self, event, decision):
        friendship = config.REPLY_FRIENDSHIP[self.reply] + \
            config.DECISION_FRIENDSHIP[decision]
        # Romance only ever changes between existing partners.
        romance = config.DECISION_ROMANCE[decision] \
            if self.group == 'partner' else 0
        ids = (self.witness.sim_id, self.target.sim_id)
        service = services.relationship_service()
        if friendship:
            service.add_relationship_score(*ids, friendship)
        if romance:
            service.add_relationship_score(
                *ids, romance, RelationshipTrack.ROMANCE_TRACK)
        log('TALK memory #{}: reply {}, decision {}, friendship {:+d}, '
            'romance {:+d}'.format(
                event['id'], self.reply, decision, friendship, romance))
