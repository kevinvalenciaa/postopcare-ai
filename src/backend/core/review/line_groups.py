"""The group a line goes in, such as "Call 911". Its own words set the least urgent one.

A reviewer can choose a more urgent group, and a less urgent one only if the words don't clearly
send the patient for help: "Chest pain is an emergency" and "Call us with questions".
"""

from __future__ import annotations

from typing import Optional

from core.action_words import action_level_of, least_urgent_level
from core.checks.warning_signs import URGENCY
from core.wording import same_words
from db.models import ActionLevel

_FOR_HELP = (ActionLevel.call_911, ActionLevel.call_clinic)


class GroupNotChosen(ValueError):
    """New words give no reason for the group of a line, and the reviewer hasn't chosen one."""


def group_for(text: str, chosen: Optional[ActionLevel]) -> ActionLevel:
    """The chosen group, unless the words ask for more. Empty: nobody chose, so the words do."""
    if chosen is None:
        return action_level_of(text, None)
    return _more_urgent(chosen, least_urgent_level(text, chosen))


def group_after_edit(old_text: str, old_group: ActionLevel, text: str) -> ActionLevel:
    """For new words in a line whose group nobody touched. It can move up, never down."""
    for suggested in (None, old_group):
        was_set_by_words = old_group is action_level_of(old_text, suggested)
        if was_set_by_words:
            return _more_urgent(old_group, action_level_of(text, suggested))
    return _more_urgent(old_group, group_for(text, old_group))  # a reviewer moved it


def must_choose_group(old_text: str, old_group: ActionLevel, text: str) -> bool:
    """Whether new words no longer send for help in a line that did. Only a person may lower it."""
    is_reworded = not same_words(old_text, text)
    sends_for_help = action_level_of(text, None) in _FOR_HELP
    return is_reworded and old_group in _FOR_HELP and not sends_for_help


def groups_to_choose_from(text: str) -> list[ActionLevel]:
    return [level for level in ActionLevel if group_for(text, level) is level]


def _more_urgent(first: ActionLevel, second: ActionLevel) -> ActionLevel:
    return max(first, second, key=URGENCY.__getitem__)
