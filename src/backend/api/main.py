"""FastAPI composition root for the PostOpCare backend.

Endpoints:
  GET  /api/health                        — readiness probe
  GET  /api/surgeries                     — the list of surgeries (api/surgeries.py)
  GET  /api/surgeries/{id}                — one of them, with the published pages on it
  POST /api/surgeries/search              — find one by a typed name
  GET  /api/patient-guides/{slug}         — what a patient link shows (api/patient_guides.py)
  /api/guides                             — start a draft guide (api/guides.py)
  /api/guides/{id}                        — review, change and approve one (api/reviews.py)
  /api/guides/{id}/copy                   — fit an approved one to a patient (api/patient_copies.py)
  POST /api/guides/line-group             — where a typed line will go (api/line_groups.py)
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.allowed_pages import pages_that_may_call
from api.guides import NoRecoverySheet, report_no_recovery_sheet
from api.guides import router as guides_router
from api.line_groups import router as line_groups_router
from api.live_ai import report_limit_reached
from api.patient_copies import OtherVersionOpen, report_other_version
from api.patient_copies import router as patient_copies_router
from api.patient_guides import router as patient_guides_router
from api.request_queue import RequestQueue
from api.reviews import (
    ChangeRefused,
    report_example_is_fixed,
    report_group_not_chosen,
    report_items_in_no_line,
    report_refusal,
    report_wording_not_allowed,
)
from api.reviews import router as reviews_router
from api.shared import report_guide_has_ended
from api.surgeries import router as surgeries_router
from api.typed_text import (
    PatientDetailsFound,
    TextNotRead,
    report_patient_details,
    report_text_not_read,
)
from api.whole_requests import WholeRequests
from core.licences import RewordingNotAllowed
from core.review.line_groups import GroupNotChosen
from core.review.listed_items import ItemsInNoLine
from db.ended_guides import GuideHasEnded
from db.guides import ExampleIsFixed
from db.live_guides import LimitReached
from db.models import MOST_CONNECTIONS, get_session, init_db
from ingestion.example_guides import shipped_examples
from ingestion.example_updater import update_examples

logging.basicConfig(level=logging.INFO)

ONLY_THIS_COMPUTER = "127.0.0.1"
# Our pages wait ten seconds for a guide. That leaves three to read it after the longest wait.
LONGEST_WAIT_SECONDS = 7
# Several times what a page sends when every line of a long guide changes at once.
MOST_BYTES_IN_A_REQUEST = 1_000_000
HEALTH = "/api/health"

app = FastAPI(title="PostOpCare API", version="0.1.0")

# The last one added is the first to get a request.
app.add_middleware(
    RequestQueue,
    at_once=MOST_CONNECTIONS,
    longest_wait_seconds=LONGEST_WAIT_SECONDS,
    never_waiting={HEALTH},
)
app.add_middleware(WholeRequests, most_bytes=MOST_BYTES_IN_A_REQUEST)
# In front of both, so that the browser may also read what they answer.
app.add_middleware(
    CORSMiddleware,
    allow_origins=pages_that_may_call(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(guides_router)
app.include_router(reviews_router)
app.include_router(line_groups_router)
app.include_router(patient_copies_router)
app.include_router(patient_guides_router)
app.include_router(surgeries_router)
app.add_exception_handler(ChangeRefused, report_refusal)
app.add_exception_handler(PatientDetailsFound, report_patient_details)
app.add_exception_handler(TextNotRead, report_text_not_read)
app.add_exception_handler(NoRecoverySheet, report_no_recovery_sheet)
app.add_exception_handler(RewordingNotAllowed, report_wording_not_allowed)
app.add_exception_handler(GroupNotChosen, report_group_not_chosen)
app.add_exception_handler(OtherVersionOpen, report_other_version)
app.add_exception_handler(ExampleIsFixed, report_example_is_fixed)
app.add_exception_handler(ItemsInNoLine, report_items_in_no_line)
app.add_exception_handler(LimitReached, report_limit_reached)
app.add_exception_handler(GuideHasEnded, report_guide_has_ended)


@app.on_event("startup")
def _startup():
    init_db()
    with get_session() as session:
        update_examples(session, shipped_examples())
        session.commit()


@app.get(HEALTH)
async def health():
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


def serve() -> None:
    """There is no sign-in, so whoever reaches the API can spend money with the owner's key."""
    host = os.getenv("API_HOST") or ONLY_THIS_COMPUTER
    uvicorn.run("api.main:app", host=host, port=8000, reload=True)


if __name__ == "__main__":
    serve()
