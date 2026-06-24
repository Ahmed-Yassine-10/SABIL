"""Shared test helpers: turn a flat `facts` dict into engine inputs, and simulate intake."""

from datetime import datetime, timezone

from app.engine.branching import next_question
from app.engine.questions import fact_to_question, question_by_id
from app.services.diagnostic_service import compute_diagnostic
from app.services.intake_service import _coerce


def build_inputs(facts: dict) -> tuple[dict, dict, list[str]]:
    f2q = fact_to_question()
    answers: dict[str, dict] = {}
    answered_ids: list[str] = []
    for fact_key, value in facts.items():
        qid = f2q.get(fact_key)
        if qid and value is not None:
            answers[fact_key] = {
                "question_id": qid,
                "value": value,
                "answered_at": datetime.now(timezone.utc),
            }
            answered_ids.append(qid)
    return dict(facts), answers, answered_ids


def diagnose_facts(facts: dict, locale: str = "fr"):
    f, answers, answered_ids = build_inputs(facts)
    return compute_diagnostic("test-project", f, answers, answered_ids, locale)


def _default_for(qtype: str):
    return {"bool": False, "number": 0, "multi_choice": []}.get(qtype, "none")


def simulate_intake(persona_facts: dict) -> list[str]:
    """Drive the branching engine end-to-end, answering from persona_facts; return the
    ordered list of question ids actually asked."""
    qbyid = question_by_id()
    facts: dict = {}
    answered: list[str] = []
    sequence: list[str] = []
    # hard stop well above the question budget to avoid any infinite loop in a test
    for _ in range(50):
        nq = next_question(facts, answered)
        if nq is None:
            break
        sequence.append(nq.id)
        q = qbyid[nq.id]
        raw = persona_facts.get(q["fact"], _default_for(q["type"]))
        facts[q["fact"]] = _coerce(q["type"], raw)
        answered.append(nq.id)
    return sequence
