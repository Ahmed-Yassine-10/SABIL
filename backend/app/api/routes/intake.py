from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_locale
from app.db.session import get_db
from app.engine import branching
from app.schemas.intake import AnswerAck, AnswerSubmit, NextQuestion
from app.services import intake_service, project_service

router = APIRouter(prefix="/api", tags=["intake"])


class SessionOut(BaseModel):
    id: str
    project_id: str
    status: str
    resumed_answers: int  # how many facts carried over from prior sessions (memory)


@router.post("/projects/{project_id}/sessions", response_model=SessionOut)
def start_session(project_id: str, db: Session = Depends(get_db)):
    if not project_service.get_project(db, project_id):
        raise HTTPException(404, "Project not found")
    session = intake_service.start_session(db, project_id)
    _, _, answered_ids = intake_service.gather(db, session.id)
    return SessionOut(
        id=session.id,
        project_id=project_id,
        status=session.status,
        resumed_answers=len(answered_ids),
    )


@router.get("/sessions/{session_id}/next-question", response_model=NextQuestion | None)
def next_question(session_id: str, locale: str = Depends(get_locale), db: Session = Depends(get_db)):
    if not intake_service.get_session(db, session_id):
        raise HTTPException(404, "Session not found")
    # generate project-specific questions once sector + description are captured
    generated = intake_service.ensure_generated(db, session_id, locale)
    facts, _, answered_ids = intake_service.gather(db, session_id)
    return branching.next_question(facts, answered_ids, locale, extra_questions=generated)


@router.post("/sessions/{session_id}/answers", response_model=AnswerAck)
def submit_answer(
    session_id: str,
    body: AnswerSubmit,
    locale: str = Depends(get_locale),
    db: Session = Depends(get_db),
):
    if not intake_service.get_session(db, session_id):
        raise HTTPException(404, "Session not found")
    try:
        intake_service.record_answer(db, session_id, body.question_id, body.value)
    except ValueError as exc:
        raise HTTPException(400, str(exc))

    generated = intake_service.get_generated(db, session_id)
    facts, _, answered_ids = intake_service.gather(db, session_id)
    nxt = branching.next_question(facts, answered_ids, locale, extra_questions=generated)
    return AnswerAck(
        accepted=True,
        coverage=branching.coverage(answered_ids),
        completeness=branching.completeness(answered_ids),
        follow_up_hint=None,
        done=nxt is None,
    )
