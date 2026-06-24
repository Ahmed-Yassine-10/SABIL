"""Live event-chain demo endpoint (secret sauce #1).

Edit one intake answer and get the full before/after diagnostic in a single call,
plus a `changed_fields` list that drives the UI highlight. Non-destructive: it does NOT
persist, so the presenter can replay freely.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Any

from app.api.deps import get_locale
from app.db.session import get_db
from app.engine.questions import question_by_id
from app.schemas.diagnostic import DiagnosticResultOut
from app.services import diagnostic_service, intake_service

router = APIRouter(prefix="/api/demo", tags=["demo"])


class ReplayRequest(BaseModel):
    session_id: str
    question_id: str
    new_value: Any


class ReplayResponse(BaseModel):
    before: DiagnosticResultOut
    after: DiagnosticResultOut
    changed_fields: list[str]


def _coerce(question_type: str, value: Any) -> Any:
    return intake_service._coerce(question_type, value)  # reuse the same coercion


def _diff(before: DiagnosticResultOut, after: DiagnosticResultOut) -> list[str]:
    changed: list[str] = []
    if before.classification.stage != after.classification.stage:
        changed.append("stage")
    if round(before.classification.confidence, 2) != round(after.classification.confidence, 2):
        changed.append("confidence")
    for d in after.profile.dimensions:
        b = before.profile.dimensions.get(d)
        a = after.profile.dimensions[d]
        if b and b.score != a.score:
            changed.append(f"dimension:{d}")
    if {g.dimension for g in before.gaps} != {g.dimension for g in after.gaps}:
        changed.append("gaps")
    if {bl.id for bl in before.blockers} != {bl.id for bl in after.blockers}:
        changed.append("blockers")
    # Feature 2 — score changes
    if before.scores and after.scores:
        if round(before.scores["overall"]) != round(after.scores["overall"]):
            changed.append("score:overall")
        before_c = {c["key"]: c["value"] for c in before.scores["composites"]}
        after_c = {c["key"]: c["value"] for c in after.scores["composites"]}
        for k, v in after_c.items():
            if round(before_c.get(k, 0)) != round(v):
                changed.append(f"score:{k}")
    return changed


@router.post("/replay_change", response_model=ReplayResponse)
def replay_change(
    body: ReplayRequest, locale: str = Depends(get_locale), db: Session = Depends(get_db)
):
    session = intake_service.get_session(db, body.session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    q = question_by_id().get(body.question_id)
    if not q:
        raise HTTPException(400, f"Unknown question_id: {body.question_id}")

    facts, answers, answered_ids = intake_service.gather(db, body.session_id)

    generated = intake_service.get_generated(db, body.session_id)
    before = diagnostic_service.compute_diagnostic(
        session.project_id, facts, answers, answered_ids, locale,
        generated=generated, with_synthesis=False,
    )
    before.session_id = body.session_id

    # apply the change in-memory only
    new_facts = dict(facts)
    new_facts[q["fact"]] = _coerce(q["type"], body.new_value)
    new_answered = answered_ids if body.question_id in answered_ids else [*answered_ids, body.question_id]

    after = diagnostic_service.compute_diagnostic(
        session.project_id, new_facts, answers, new_answered, locale,
        generated=generated, with_synthesis=False,
    )
    after.session_id = body.session_id

    return ReplayResponse(before=before, after=after, changed_fields=_diff(before, after))
