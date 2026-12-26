"""The group a line goes in, such as "Call 911". Its own words set the least urgent one.

A reviewer can choose a more urgent group, never a less urgent one. core.action_words allows one
exception: "Call us with questions" names no warning sign, so it can be plain advice.
"""

from __future__ import annotations

from typing import Optional

from core.action_words import action_level_of
from core.checks.warning_signs import URGENCY
from db.models import ActionLevel


def group_for(text: str, chosen: Optional[ActionLevel]) -> ActionLevel:
    """The chosen group, unless the words ask for more. Empty: nobody chose, so the words do."""
    return _more_urgent(chosen or ActionLevel.none, action_level_of(text, chosen))


def group_after_edit(old_text: str, old_group: ActionLevel, text: str) -> ActionLevel:
    """For new words in a line whose group nobody touched. It can move up, never down."""
    was_set_by_words = old_group is action_level_of(old_text, None)
    chosen = None if was_set_by_words else old_group
    return _more_urgent(old_group, group_for(text, chosen))


def groups_to_choose_from(text: str) -> list[ActionLevel]:
    return [level for level in ActionLevel if group_for(text, level) is level]


def _more_urgent(first: ActionLevel, second: ActionLevel) -> ActionLevel:
    return max(first, second, key=URGENCY.__getitem__)
