from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_locale
from app.db.session import get_db
from app.engine.taxonomy import stages
from app.models import DiagnosticResult
from app.schemas.diagnostic import DiagnosticResultOut
from app.services import diagnostic_service, intake_service
from sqlalchemy import select

router = APIRouter(prefix="/api", tags=["diagnostic"])


@router.post("/sessions/{session_id}/diagnose", response_model=DiagnosticResultOut)
def diagnose(session_id: str, locale: str = Depends(get_locale), db: Session = Depends(get_db)):
    if not intake_service.get_session(db, session_id):
        raise HTTPException(404, "Session not found")
    return diagnostic_service.run_and_persist(db, session_id, locale)


@router.get("/sessions/{session_id}/diagnostic", response_model=DiagnosticResultOut)
def get_diagnostic(session_id: str, locale: str = Depends(get_locale), db: Session = Depends(get_db)):
    """Re-derive the diagnostic from the current answers (idempotent read)."""
    session = intake_service.get_session(db, session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    facts, answers, answered_ids = intake_service.gather(db, session_id)
    out = diagnostic_service.compute_diagnostic(
        project_id=session.project_id,
        facts=facts,
        answers=answers,
        answered_ids=answered_ids,
        locale=locale,
        generated=intake_service.get_generated(db, session_id),
        with_synthesis=False,  # reuse the synthesis persisted at /diagnose (saves quota)
    )
    out.session_id = session_id
    # reuse the most recent persisted synthesis instead of regenerating
    persisted = db.scalars(
        select(DiagnosticResult)
        .where(DiagnosticResult.session_id == session_id)
        .order_by(DiagnosticResult.created_at.desc())
        .limit(1)
    ).first()
    if persisted and persisted.synthesis_text:
        out.synthesis = persisted.synthesis_text
    return out


@router.get("/taxonomy")
def get_taxonomy(locale: str = Depends(get_locale)):
    return [
        {
            "id": s["id"],
            "name": s["name"].get("ar" if locale == "ar" else "fr"),
            "floors": s["floors"],
        }
        for s in stages()
    ]
