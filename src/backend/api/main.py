"""FastAPI composition root for the PostOpCare backend.

Endpoints:
  GET  /api/health                        — readiness probe
  GET  /api/procedures                    — list procedures
  GET  /api/patient-guides/{slug}         — what a patient link shows (api/patient_guides.py)
  /api/guides                             — draft guides from a clinic's sheet (api/guides.py)
  /api/guides/{id}                        — review, change and approve one (api/reviews.py)
  POST /api/guides/line-group             — where a typed line will go (api/line_groups.py)
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from api.guides import router as guides_router
from api.line_groups import router as line_groups_router
from api.patient_guides import router as patient_guides_router
from api.reviews import ChangeRefused, report_refusal, report_wording_not_allowed
from api.reviews import router as reviews_router
from api.typed_text import PatientDetailsFound, report_patient_details
from core.licences import RewordingNotAllowed
from db.models import Procedure, get_session, init_db

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="PostOpCare API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(guides_router)
app.include_router(reviews_router)
app.include_router(line_groups_router)
app.include_router(patient_guides_router)
app.add_exception_handler(ChangeRefused, report_refusal)
app.add_exception_handler(PatientDetailsFound, report_patient_details)
app.add_exception_handler(RewordingNotAllowed, report_wording_not_allowed)


@app.on_event("startup")
def _startup():
    init_db()


class ProcedureOut(BaseModel):
    id: str
    name: str
    specialty: str
    description: Optional[str] = None


@app.get("/api/health")
def health():
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


@app.get("/api/procedures", response_model=list[ProcedureOut])
def list_procedures():
    session = get_session()
    try:
        rows = session.query(Procedure).order_by(Procedure.specialty, Procedure.name).all()
        return [
            ProcedureOut(id=p.slug, name=p.name, specialty=p.specialty, description=p.description)
            for p in rows
        ]
    finally:
        session.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
