"""Keep the public demo within its daily limit. Without the demo, nothing is counted.

Every endpoint that asks the model counts a live guide first, and refuses for all other reasons
before that.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Optional

from fastapi import Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from api.shared import DatabaseSession
from api.visitors import visitor_address
from core.public_demo import PUBLIC_DEMO, DemoRules, demo_rules
from db import live_guides
from db.live_guides import CountedGuide, Limit, LimitReached
from db.models import utc_now

REASONS = {
    Limit.visitor: (
        f"You’ve had your live AI for today: {PUBLIC_DEMO.live_guides_per_visitor} guide or AI "
        "check for each visitor. You can use it again tomorrow."
    ),
    Limit.everyone: (
        f"Today’s live AI is used up: {PUBLIC_DEMO.live_guides_a_day} guides or AI checks for all "
        "visitors together. There are new ones tomorrow."
    ),
}


@dataclass(frozen=True)
class LiveAi:
    """What one visitor may still ask the model today."""

    session: Session
    address: str
    rules: Optional[DemoRules]

    @property
    def limit_reached(self) -> Optional[Limit]:
        if self.rules is None:
            return None
        return live_guides.limit_reached(self.session, self.rules, self.address, utc_now().date())

    def count_one(self) -> Optional[CountedGuide]:
        """Call this right before the model is asked, with no change waiting in the session."""
        if self.rules is None:
            return None
        return live_guides.count_live_guide(
            self.session, self.rules, self.address, utc_now().date()
        )

    def let_visitor_go_on(self, counted: Optional[CountedGuide]) -> None:
        if counted is not None:
            live_guides.let_visitor_go_on(self.session, counted)


def _live_ai(request: Request, session: DatabaseSession) -> LiveAi:
    return LiveAi(session, visitor_address(request), demo_rules())


LiveAiToday = Annotated[LiveAi, Depends(_live_ai)]


def report_limit_reached(_request: Request, error: LimitReached) -> JSONResponse:
    return JSONResponse(status_code=429, content={"detail": REASONS[error.limit]})
