"""Intake orchestration: sessions, the answers ledger, and value coercion."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine.questions import question_by_id
from app.llm.generate_questions import generate_questions
from app.models import Answer, DiagnosticSession
from app.services import project_service


def _coerce(question_type: str, value: Any) -> Any:
    """Normalise an incoming answer value to the type the rule engine expects."""
    if value is None:
        return None
    if question_type == "number":
        try:
            f = float(value)
            return int(f) if f.is_integer() else f
        except (TypeError, ValueError):
            return None
    if question_type == "bool":
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in {"true", "1", "yes", "oui", "نعم"}
    if question_type == "multi_choice":
        return list(value) if isinstance(value, (list, tuple)) else [value]
    return value  # single_choice / scale / text kept as-is (string)


def start_session(db: Session, project_id: str) -> DiagnosticSession:
    """Create a session; seed prior facts from the latest snapshot (contextual memory)."""
    session = DiagnosticSession(project_id=project_id)
    db.add(session)
    db.commit()
    db.refresh(session)

    snap = project_service.latest_snapshot(db, project_id)
    if snap:
        prior_facts = snap.profile_json.get("facts", {})
        qbyid = question_by_id()
        f2q = {q["fact"]: qid for qid, q in qbyid.items()}
        for fact_key, value in prior_facts.items():
            qid = f2q.get(fact_key)
            if qid and value is not None:
                db.add(
                    Answer(
                        session_id=session.id,
                        question_id=qid,
                        fact_key=fact_key,
                        value_json={"value": value},
                    )
                )
        db.commit()
    return session


def get_session(db: Session, session_id: str) -> DiagnosticSession | None:
    return db.get(DiagnosticSession, session_id)


def get_generated(db: Session, session_id: str) -> list[dict]:
    s = db.get(DiagnosticSession, session_id)
    return list(s.generated_questions_json or []) if s else []


def ensure_generated(db: Session, session_id: str, locale: str = "fr") -> list[dict]:
    """Generate project-specific questions once sector + description are known.

    Marks the session as generated only after a real attempt, so the (potentially slow)
    LLM call runs at most once per session. Returns the current generated list either way.
    """
    s = db.get(DiagnosticSession, session_id)
    if not s:
        return []
    if s.generated_done:
        return list(s.generated_questions_json or [])

    facts, _, _ = gather(db, session_id)
    sector = facts.get("sector")
    description = facts.get("project_description")
    if not (sector and description):
        return list(s.generated_questions_json or [])  # not ready; try again later

    generated = generate_questions(str(sector), str(description), locale)
    s.generated_questions_json = generated
    s.generated_done = True
    db.commit()
    return generated


def _combined_lookup(db: Session, session_id: str) -> dict:
    lookup = dict(question_by_id())
    for q in get_generated(db, session_id):
        lookup[q["id"]] = q
    return lookup


def gather(db: Session, session_id: str) -> tuple[dict, dict, list[str]]:
    """Return (facts, answers_map, answered_ids) for a session."""
    rows = db.scalars(
        select(Answer).where(Answer.session_id == session_id).order_by(Answer.answered_at)
    ).all()
    facts: dict[str, Any] = {}
    answers: dict[str, dict] = {}
    answered_ids: list[str] = []
    for r in rows:
        val = r.value_json.get("value")
        facts[r.fact_key] = val
        answers[r.fact_key] = {
            "question_id": r.question_id,
            "value": val,
            "answered_at": r.answered_at,
        }
        answered_ids.append(r.question_id)
    return facts, answers, answered_ids


def record_answer(db: Session, session_id: str, question_id: str, value: Any) -> None:
    q = _combined_lookup(db, session_id).get(question_id)
    if not q:
        raise ValueError(f"Unknown question_id: {question_id}")
    coerced = _coerce(q["type"], value)
    fact_key = q["fact"]

    existing = db.scalars(
        select(Answer).where(
            Answer.session_id == session_id, Answer.question_id == question_id
        )
    ).first()
    if existing:
        existing.value_json = {"value": coerced}
    else:
        db.add(
            Answer(
                session_id=session_id,
                question_id=question_id,
                fact_key=fact_key,
                value_json={"value": coerced},
            )
        )
    db.commit()
