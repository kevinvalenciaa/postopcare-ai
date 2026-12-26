"""FastAPI composition root for PostOpCare RAG backend.

Endpoints:
  GET  /api/health                        — readiness probe
  GET  /api/procedures                    — list procedures
  POST /api/generate-section              — single section (RAG)
  POST /api/generate-handout              — full multi-section draft (persists, has no public link)
  GET  /api/patient-guides/{slug}         — what a patient link shows (api/patient_guides.py)
  /api/guides                             — draft guides from a clinic's sheet (api/guides.py)
  /api/guides/{id}                        — review, change and approve one (api/reviews.py)
  POST /api/guides/line-group             — where a typed line will go (api/line_groups.py)
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from nanoid import generate as generate_nanoid
from openai import OpenAIError
from pydantic import BaseModel, Field

from api.guides import router as guides_router
from api.line_groups import router as line_groups_router
from api.patient_guides import router as patient_guides_router
from api.reviews import ChangeRefused, report_refusal, report_wording_not_allowed
from api.reviews import router as reviews_router
from api.typed_text import PatientDetailsFound, report_patient_details
from core.licences import RewordingNotAllowed
from core.llm_client import UnusableReplyError
from core.rag_pipeline import generate_handout_section
from db.models import (
    Citation,
    Document,
    Handout,
    HandoutSection,
    Procedure,
    get_session,
    init_db,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SLUG_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
SLUG_SIZE = 12

app = FastAPI(title="PostOpCare RAG API", version="0.1.0")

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


@app.exception_handler(UnusableReplyError)
def _report_unusable_reply(_request: Request, error: UnusableReplyError) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(error)})


SECTION_ORDER = [
    ("overview", "Overview"),
    ("pain_management", "Pain Management"),
    ("activity_restrictions", "Activity Restrictions"),
    ("wound_care", "Wound Care"),
    ("warning_signs", "Warning Signs"),
    ("follow_up", "Follow-Up Care"),
]


class ProcedureOut(BaseModel):
    id: str
    name: str
    specialty: str
    description: Optional[str] = None


class GenerateSectionRequest(BaseModel):
    procedure_id: str = Field(..., description="Procedure slug, e.g. 'total-knee-replacement'")
    section: str = Field(..., description="Prompt template name, e.g. 'pain_management'")
    top_k: int = 5


class CitationOut(BaseModel):
    id: int
    authors: str = ""
    title: str = ""
    journal: str = ""
    year: int = 0
    pmid: Optional[str] = None


class SectionOut(BaseModel):
    id: str
    type: str
    title: str
    content: str
    citationIds: list[int]


class HandoutOut(BaseModel):
    id: str
    procedure: str
    generatedAt: str
    title: str
    sections: list[SectionOut]
    citations: list[CitationOut]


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


@app.post("/api/generate-section")
def generate_section(req: GenerateSectionRequest):
    try:
        result = generate_handout_section(req.procedure_id, req.section, top_k=req.top_k)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result.to_dict()


def _new_slug() -> str:
    return generate_nanoid(SLUG_ALPHABET, SLUG_SIZE)


def _ensure_document(session, source_id: str, snippet: str) -> Document:
    """Find or create a Document row for a citation source. Stub-creates rows for
    chunk source_ids that haven't been ingested into the documents table yet."""
    if not source_id:
        source_id = "unknown"
    doc = session.query(Document).filter_by(source_id=source_id).first()
    if doc:
        return doc
    doc = Document(
        source_type="rag-snippet",
        source_id=source_id,
        title=snippet[:200] if snippet else None,
        raw_text=snippet,
    )
    session.add(doc)
    session.flush()
    return doc


def _persist_handout(
    session,
    procedure: Procedure,
    sections: list[SectionOut],
    citations: list[CitationOut],
    citation_source_by_id: dict[int, tuple[str, str]],
    model_version: str,
) -> Handout:
    """Insert handout + sections + citations. Returns the saved Handout."""
    for _ in range(5):
        slug = _new_slug()
        if not session.query(Handout).filter_by(slug=slug).first():
            break
    else:
        raise RuntimeError("Could not allocate a unique slug after 5 attempts")

    handout = Handout(
        procedure_id=procedure.id,
        slug=slug,
        model_version=model_version,
        status="published",
        published=True,
    )
    session.add(handout)
    session.flush()

    for section in sections:
        section_row = HandoutSection(
            handout_id=handout.id,
            section_name=section.type,
            body_md=section.content,
            body_html=None,
        )
        session.add(section_row)
        session.flush()
        for cid in section.citationIds:
            source_id, snippet = citation_source_by_id.get(cid, ("unknown", ""))
            doc = _ensure_document(session, source_id, snippet)
            session.add(Citation(
                section_id=section_row.id,
                document_id=doc.id,
                inline_number=cid,
                snippet=snippet,
            ))
    session.commit()
    session.refresh(handout)
    return handout


@app.post("/api/generate-handout", response_model=HandoutOut)
def generate_handout(req: GenerateSectionRequest):
    """Generate all sections, persist to DB, return DTO."""
    session = get_session()
    try:
        proc = session.query(Procedure).filter_by(slug=req.procedure_id).first()
        if not proc:
            raise HTTPException(status_code=404, detail=f"Unknown procedure {req.procedure_id}")

        sections_out: list[SectionOut] = []
        citation_meta: dict[str, dict] = {}
        citation_source_by_id: dict[int, tuple[str, str]] = {}
        answering_models: list[str] = []

        for section_type, section_title in SECTION_ORDER:
            try:
                r = generate_handout_section(req.procedure_id, section_type, top_k=req.top_k)
            except ValueError as e:
                logger.warning("Skipping section %s: %s", section_type, e)
                continue
            except (OpenAIError, RuntimeError) as e:
                # Left unhandled, this response would lack CORS headers and the
                # browser would hide it from the page.
                logger.exception("Could not write section %s", section_type)
                raise HTTPException(
                    status_code=502,
                    detail=f"The AI model could not write the {section_title} section. The API log has the cause.",
                ) from e
            section_citation_ids: list[int] = []
            for c in r.citations:
                sid = c.get("source_id") or "unknown"
                snippet = c.get("snippet", "")
                if sid not in citation_meta:
                    cid = len(citation_meta) + 1
                    citation_meta[sid] = {"id": cid}
                    citation_source_by_id[cid] = (sid, snippet)
                section_citation_ids.append(citation_meta[sid]["id"])
            sections_out.append(SectionOut(
                id=str(uuid.uuid4()),
                type=section_type.replace("_", "-"),
                title=next((t for s, t in SECTION_ORDER if s == section_type), section_type),
                content=r.text,
                citationIds=sorted(set(section_citation_ids)),
            ))
            answering_models.append(r.model)

        citations_out = [
            CitationOut(id=meta["id"], title=citation_source_by_id.get(meta["id"], ("", ""))[1][:120])
            for meta in sorted(citation_meta.values(), key=lambda m: m["id"])
        ]

        # Usually one name. OpenAI can move a model to a new version between sections.
        model_version = ", ".join(dict.fromkeys(answering_models))
        handout = _persist_handout(
            session, proc, sections_out, citations_out, citation_source_by_id, model_version
        )

        return HandoutOut(
            id=str(handout.id),
            procedure=req.procedure_id,
            generatedAt=handout.generated_at.replace(tzinfo=timezone.utc).isoformat(),
            title=f"After Your {proc.name}: Recovery Guide",
            sections=sections_out,
            citations=citations_out,
        )
    finally:
        session.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
