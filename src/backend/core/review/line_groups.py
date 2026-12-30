"""The group a line goes in, such as "Call 911". Its own words set the least urgent one.

A reviewer can choose a more urgent group, and a less urgent one only if the words don't clearly
send the patient for help: "Chest pain is an emergency" and "Call us with questions".
"""

from __future__ import annotations

from typing import Optional

from core.action_words import action_level_of, least_urgent_level
from core.checks.warning_signs import URGENCY
from db.models import ActionLevel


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


def groups_to_choose_from(text: str) -> list[ActionLevel]:
    return [level for level in ActionLevel if group_for(text, level) is level]


def _more_urgent(first: ActionLevel, second: ActionLevel) -> ActionLevel:
    return max(first, second, key=URGENCY.__getitem__)
