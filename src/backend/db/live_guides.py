"""Count the live guides of the public demo.

One is counted, and stored, before the model is asked. Whatever happens then, it stays counted.
"""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import date
from enum import StrEnum, auto
from typing import Optional

from sqlalchemy import delete, update
from sqlalchemy.orm import Session

from core.public_demo import DemoRules
from db.guides import begin_change
from db.models import DemoDay, LiveGuide, LiveGuideState


class Limit(StrEnum):
    visitor = auto()
    everyone = auto()


@dataclass(frozen=True)
class CountedGuide:
    """The day belongs to it: ids start again when the guides of the day before go."""

    id: int
    day: date


class LimitReached(Exception):
    def __init__(self, limit: Limit) -> None:
        super().__init__(limit)
        self.limit = limit


def limit_reached(
    session: Session, rules: DemoRules, address: str, today: date
) -> Optional[Limit]:
    """What keeps this visitor from a live guide now, if anything does."""
    day = session.get(DemoDay, today)
    return _limit_reached(day, rules, _visitor(day, address)) if day else None


def count_live_guide(
    session: Session, rules: DemoRules, address: str, today: date
) -> CountedGuide:
    """Commits, so it counts for everyone else before the model is asked.

    Raises:
        LimitReached: Nothing was counted, and the model must not be asked.
    """
    begin_change(session)
    day = session.get(DemoDay, today) or _start(session, today)
    visitor = _visitor(day, address)
    if limit := _limit_reached(day, rules, visitor):
        session.rollback()
        raise LimitReached(limit)
    live_guide = _waiting(day, visitor)
    if live_guide:
        live_guide.state = LiveGuideState.went_on
    else:
        live_guide = LiveGuide(visitor=visitor, state=LiveGuideState.counted)
        day.live_guides.append(live_guide)
    session.flush()
    counted = CountedGuide(live_guide.id, today)
    session.commit()
    return counted


def let_visitor_go_on(session: Session, counted: CountedGuide) -> None:
    """The model took the sheet for something else. The visitor may try again, but only once."""
    session.execute(
        update(LiveGuide)
        .where(
            LiveGuide.id == counted.id,
            LiveGuide.day == counted.day,
            LiveGuide.state == LiveGuideState.counted,
        )
        .values(state=LiveGuideState.may_go_on)
    )
    session.commit()


def _start(session: Session, today: date) -> DemoDay:
    """The days before go, with their salt. After that nobody can tell who a visitor was."""
    session.execute(delete(DemoDay).where(DemoDay.day < today))
    day = DemoDay(day=today, salt=secrets.token_hex(16))
    session.add(day)
    return day


def _limit_reached(day: DemoDay, rules: DemoRules, visitor: str) -> Optional[Limit]:
    if _waiting(day, visitor):
        return None
    used_by_visitor = sum(each.visitor == visitor for each in day.live_guides)
    if used_by_visitor >= rules.live_guides_per_visitor:
        return Limit.visitor
    if len(day.live_guides) >= rules.live_guides_a_day:
        return Limit.everyone
    return None


def _waiting(day: DemoDay, visitor: str) -> Optional[LiveGuide]:
    """One that was counted, and that the visitor may go on with."""
    return next(
        (
            each
            for each in day.live_guides
            if each.visitor == visitor and each.state is LiveGuideState.may_go_on
        ),
        None,
    )


def _visitor(day: DemoDay, address: str) -> str:
    return hashlib.sha256(f"{day.salt} {address}".encode()).hexdigest()
