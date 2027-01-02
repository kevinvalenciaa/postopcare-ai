"""Show which group a line will go in and whom it will be for, before it is saved.

POST /api/guides/line-group

It saves nothing. The text goes in the body, because an address ends up in logs.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter

from api.shared import CamelModel
from api.typed_text import ReadableText, TypedText
from core.review.audiences import Audience, audience_of, option_after_edit, option_for
from core.review.line_groups import (
    group_after_edit,
    group_for,
    groups_to_choose_from,
    must_choose_group,
)
from db.models import ActionLevel, Option

router = APIRouter()


class LineBefore(CamelModel):
    text: ReadableText
    action_level: ActionLevel
    option: Optional[Option] = None


class TypedLineIn(CamelModel):
    text: TypedText
    before: Optional[LineBefore] = None  # empty: a new line


class LineGroupOut(CamelModel):
    group: ActionLevel  # if the reviewer leaves it alone
    choices: list[ActionLevel]
    must_choose: bool  # the reviewer can't leave it alone
    audience: Audience  # if the reviewer leaves it alone


@router.post("/api/guides/line-group", response_model=LineGroupOut)
def show_line_group(line: TypedLineIn) -> LineGroupOut:
    return LineGroupOut(
        group=_untouched_group(line),
        choices=groups_to_choose_from(line.text),
        must_choose=_must_choose(line),
        audience=audience_of(_untouched_option(line)),
    )


def _untouched_group(line: TypedLineIn) -> ActionLevel:
    if line.before is None:
        return group_for(line.text, chosen=None)
    return group_after_edit(line.before.text, line.before.action_level, line.text)


def _must_choose(line: TypedLineIn) -> bool:
    before = line.before
    return before is not None and must_choose_group(before.text, before.action_level, line.text)


def _untouched_option(line: TypedLineIn) -> Optional[Option]:
    if line.before is None:
        return option_for(line.text, chosen=None)
    return option_after_edit(line.before.text, line.before.option, line.text)
