"""Whom a line is for: everyone, or only patients with a drain, say.

A line for some patients is left out of the copy for anyone else. The reviewer's choice counts.
Without one, the line's own first words decide, and only if they are clear.
"""

from __future__ import annotations

from typing import Literal, Optional, Union

from core.own_conditions import option_opening
from db.models import Option

EVERYONE = "everyone"
Audience = Union[Option, Literal["everyone"]]


def audience_of(option: Optional[Option]) -> Audience:
    return option or EVERYONE


def option_for(text: str, chosen: Optional[Audience]) -> Optional[Option]:
    """None if the line is for everyone. Without a choice, the words decide."""
    if chosen is None:
        return option_opening(text)
    return None if chosen == EVERYONE else Option(chosen)


def option_after_edit(old_text: str, old_option: Optional[Option], text: str) -> Optional[Option]:
    """For new words in a line whose readers nobody touched.

    What the old words decided goes with them. What a reviewer chose stays.
    """
    was_set_by_words = old_option is option_opening(old_text)
    return option_opening(text) if was_set_by_words else old_option
