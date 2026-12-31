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

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.guides import NoRecoverySheet, report_no_recovery_sheet
from api.guides import router as guides_router
from api.line_groups import router as line_groups_router
from api.live_ai import report_limit_reached
from api.patient_copies import OtherVersionOpen, report_other_version
from api.patient_copies import router as patient_copies_router
from api.patient_guides import router as patient_guides_router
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
from api.typed_text import PatientDetailsFound, report_patient_details
from core.licences import RewordingNotAllowed
from core.public_demo import demo_rules
from core.review.line_groups import GroupNotChosen
from core.review.listed_items import ItemsInNoLine
from db.ended_guides import GuideHasEnded
from db.guides import ExampleIsFixed
from db.live_guides import LimitReached
from db.models import get_session, init_db
from ingestion.example_guides import shipped_examples
from ingestion.example_updater import update_examples

logging.basicConfig(level=logging.INFO)

_PAGES_ON_THIS_COMPUTER = ["http://localhost:3000", "http://127.0.0.1:3000"]


def pages_that_may_call() -> list[str]:
    """In the public demo, also the ones at the address that is in the patient links."""
    public_address = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
    is_public = demo_rules() is not None and public_address != ""
    return [*_PAGES_ON_THIS_COMPUTER, public_address] if is_public else _PAGES_ON_THIS_COMPUTER


app = FastAPI(title="PostOpCare API", version="0.1.0")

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


@app.get("/api/health")
def health():
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
