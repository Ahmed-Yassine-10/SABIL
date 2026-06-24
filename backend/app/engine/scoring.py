"""Deterministic scoring and maturity classification — the auditable source of truth.

Facts -> per-dimension scores (0..4) with attached evidence and a localized rationale.
Dimension scores -> classified stage (highest stage whose floors are all met).
Also computes confidence/uncertainty so the system can surface doubt rather than hide it.
"""

from collections import Counter
from datetime import datetime, timezone
from typing import Any

from app.engine.questions import all_fact_keys, all_questions, fact_to_question, question_by_id
from app.engine.safe_eval import build_names, evaluate
from app.engine.taxonomy import dimension_rules, stages
from app.schemas.common import DIMENSIONS
from app.schemas.profile import DimensionState, Evidence


def _total_per_dim() -> Counter:
    return Counter(q["dimension"] for q in all_questions())


def _answered_per_dim(answered_ids: list[str]) -> Counter:
    qbyid = question_by_id()
    return Counter(qbyid[a]["dimension"] for a in answered_ids if a in qbyid)


def compute_dimensions(
    facts: dict[str, Any],
    answers: dict[str, dict],
    answered_ids: list[str],
    locale: str = "fr",
) -> dict[str, DimensionState]:
    names = build_names(facts, list(all_fact_keys()), {})
    total = _total_per_dim()
    answered = _answered_per_dim(answered_ids)
    f2q = fact_to_question()

    result: dict[str, DimensionState] = {}
    for dim, spec in dimension_rules().items():
        best_score = 0.0
        best_evidence_keys: list[str] = []
        best_rationale: dict | None = None
        for rule in spec["rules"]:
            if evaluate(rule["when"], names) and rule["score"] > best_score:
                best_score = float(rule["score"])
                best_evidence_keys = rule.get("evidence", [])
                best_rationale = rule.get("because")

        evidence: list[Evidence] = []
        for fk in best_evidence_keys:
            if facts.get(fk) is not None:
                a = answers.get(fk, {})
                evidence.append(
                    Evidence(
                        question_id=a.get("question_id", f2q.get(fk, "")),
                        fact_key=fk,
                        value=facts.get(fk),
                        answered_at=a.get("answered_at") or datetime.now(timezone.utc),
                    )
                )

        conf = min(1.0, answered.get(dim, 0) / total.get(dim, 1)) if total.get(dim) else 0.0
        rationale = {}
        if best_rationale:
            rationale[locale] = best_rationale.get("ar" if locale == "ar" else "fr")

        result[dim] = DimensionState(
            score=best_score, confidence=round(conf, 3), evidence=evidence, rationale=rationale
        )
    # guarantee all five present
    for d in DIMENSIONS:
        result.setdefault(d, DimensionState())
    return result


def classify(dim_scores: dict[str, float]) -> tuple[int, dict | None]:
    """Return (classified_stage, failed_floor) where failed_floor explains the next gate."""
    classified = 1
    for stage in stages():
        floors = stage["floors"]
        if all(dim_scores.get(d, 0) >= floors[d] for d in floors):
            classified = stage["id"]

    failed: dict | None = None
    next_stage = next((s for s in stages() if s["id"] == classified + 1), None)
    if next_stage:
        gaps = {
            d: {"have": dim_scores.get(d, 0), "need": need}
            for d, need in next_stage["floors"].items()
            if dim_scores.get(d, 0) < need
        }
        if gaps:
            failed = {"next_stage": next_stage["id"], "dimensions": gaps}
    return classified, failed


def overall_confidence(dimensions: dict[str, DimensionState], completeness: float) -> float:
    if not dimensions:
        return 0.0
    mean_conf = sum(d.confidence for d in dimensions.values()) / len(dimensions)
    return round(0.7 * mean_conf + 0.3 * completeness, 3)


def is_uncertain(confidence: float, completeness: float, failed_floor: dict | None) -> bool:
    if confidence < 0.55 or completeness < 0.5:
        return True
    # Near a boundary: blocked from the next stage by a single dimension, off by exactly 1.
    if failed_floor and len(failed_floor.get("dimensions", {})) == 1:
        only = next(iter(failed_floor["dimensions"].values()))
        if only["need"] - only["have"] <= 1:
            return True
    return False
