"""Adaptive branching engine.

This is the intelligence of the intake: given the facts collected so far, it decides
the *next* question. Questions whose `ask_if` expression does not pass against the current
profile are skipped entirely, so different profiles get meaningfully different sequences
(agri-food -> certification probe; traction claim -> evidence probe; etc.).

Ordering within the eligible set: phase ascending, then the least-covered dimension first
(an information-gain heuristic — ask about what we know least), then declared weight.
"""

from collections import Counter

from app.engine.questions import (
    all_fact_keys,
    all_questions,
    localized,
    max_questions,
    question_by_id,
)
from app.engine.safe_eval import build_names, evaluate
from app.schemas.common import DIMENSIONS
from app.schemas.intake import NextQuestion, QuestionOption


def _eligible(pool: list[dict], facts: dict, answered: set[str]) -> list[dict]:
    names = build_names(facts, list(all_fact_keys()), {})
    out = []
    for q in pool:
        if q["id"] in answered:
            continue
        if not evaluate(q.get("ask_if", ""), names):
            continue
        out.append(q)
    return out


def next_question(
    facts: dict,
    answered_ids: list[str],
    locale: str = "fr",
    extra_questions: list[dict] | None = None,
) -> NextQuestion | None:
    """Return the next adaptive question, or None when the intake is complete.

    `extra_questions` carries session-specific LLM-generated questions (Dynamic Diagnostic),
    merged into the same eligibility/ordering logic as the static bank.
    """
    answered = set(answered_ids)
    if len(answered) >= max_questions():
        return None

    pool = list(all_questions()) + list(extra_questions or [])
    candidates = _eligible(pool, facts, answered)
    if not candidates:
        return None

    pool_by_id = {q["id"]: q for q in pool}
    dim_answered = Counter(
        pool_by_id[a]["dimension"] for a in answered_ids if a in pool_by_id
    )

    candidates.sort(
        key=lambda q: (q["phase"], dim_answered.get(q["dimension"], 0), -q.get("weight", 0))
    )
    chosen = candidates[0]

    options = [
        QuestionOption(value=str(o["value"]), label=localized(o["label"], locale))
        for o in chosen.get("options", [])
    ]
    total_estimate = min(max_questions(), len(answered) + len(candidates))
    # generated questions surface their rationale as the help text
    help_text = localized(chosen.get("help"), locale) or localized(chosen.get("rationale"), locale)

    return NextQuestion(
        id=chosen["id"],
        dimension=chosen["dimension"],
        type=chosen["type"],
        text=localized(chosen["text"], locale),
        help=help_text,
        options=options,
        answered_count=len(answered),
        total_estimate=total_estimate,
    )


def coverage(answered_ids: list[str]) -> dict[str, float]:
    """Per-dimension answered ratio (answered in dim / total questions in dim)."""
    qbyid = question_by_id()
    total_per_dim = Counter(q["dimension"] for q in all_questions())
    answered_per_dim = Counter(
        qbyid[a]["dimension"] for a in answered_ids if a in qbyid
    )
    return {
        d: round(answered_per_dim.get(d, 0) / total_per_dim.get(d, 1), 3)
        for d in DIMENSIONS
    }


def completeness(answered_ids: list[str]) -> float:
    """Fraction of dimensions that have at least one answer (blended with volume)."""
    qbyid = question_by_id()
    dims_covered = {qbyid[a]["dimension"] for a in answered_ids if a in qbyid}
    breadth = len(dims_covered) / len(DIMENSIONS)
    volume = min(1.0, len(answered_ids) / max_questions())
    return round(0.6 * breadth + 0.4 * volume, 3)
