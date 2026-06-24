"""Feature 2 — Explainable Multi-Dimensional Scoring engine.

Deterministic, fully decomposed, and traceable: facts -> graded criteria -> weighted
sub-scores -> composite scores with a non-averaging aggregation, plus anomaly detection,
improvement guidance, and score-evolution deltas.
"""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from app.engine.questions import all_fact_keys
from app.engine.safe_eval import build_names, evaluate
from app.schemas.scores import (
    Anomaly,
    CompositeScore,
    CriterionContribution,
    ImprovementGuidance,
    ScoreBoard,
    SubScore,
)

_RULES_DIR = Path(__file__).parent / "rules"


@lru_cache
def _model() -> dict:
    with open(_RULES_DIR / "scoring.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _loc(node: dict | None, locale: str) -> str:
    if not node:
        return ""
    return node.get("ar" if locale == "ar" else "fr", "")


def _level(value: float, cfg: dict) -> str:
    if value < cfg.get("weak_below", 40):
        return "weak"
    if value < cfg.get("strong_above", 70):
        return "moderate"
    return "strong"


def _criterion_fraction(crit: dict, facts: dict, names: dict) -> float | None:
    """Return the 0..1 fraction for a criterion, or None if its data is missing."""
    if "levels" in crit:
        val = facts.get(crit["fact"])
        if val is None:
            return None
        return float(crit["levels"].get(str(val), 0.0))
    if "thresholds" in crit:
        val = facts.get(crit["fact"])
        if val is None:
            return None
        frac = 0.0
        for thr, f in crit["thresholds"]:
            if val >= thr:
                frac = f
        return float(frac)
    if "when" in crit:
        evidence = crit.get("evidence", [])
        if evidence and all(facts.get(e) is None for e in evidence):
            return None
        return 1.0 if evaluate(crit["when"], names) else 0.0
    return None


def _compute_subscore(spec: dict, facts: dict, names: dict, locale: str) -> SubScore:
    contributions: list[CriterionContribution] = []
    present_weight = 0.0
    total_weight = 0.0
    weighted_frac = 0.0

    for crit in spec["criteria"]:
        w = float(crit.get("weight", 1.0))
        total_weight += w
        frac = _criterion_fraction(crit, facts, names)
        present = frac is not None
        f = frac if present else 0.0
        if present:
            present_weight += w
            weighted_frac += w * f
        contributions.append(
            CriterionContribution(
                key=crit["key"],
                label=_loc(crit.get("label"), locale),
                value=round(f * 100, 1),
                weight=w,
                contribution=0.0,  # filled after normalisation
                present=present,
                evidence_facts=[e for e in crit.get("evidence", []) if facts.get(e) is not None],
            )
        )

    value = (weighted_frac / present_weight * 100) if present_weight else 0.0
    confidence = (present_weight / total_weight) if total_weight else 0.0

    # normalise each present criterion's contribution to the sub-score points
    for c in contributions:
        if c.present and present_weight:
            c.contribution = round((c.weight / present_weight) * c.value, 1)

    return SubScore(
        key=spec["key"],
        label=_loc(spec.get("label"), locale),
        value=round(value, 1),
        weight=float(spec.get("weight", 0.0)),
        confidence=round(confidence, 3),
        fundamental=bool(spec.get("fundamental", False)),
        criteria=contributions,
        improvement=_loc(spec.get("improvement"), locale) or None,
    )


def _aggregate(subscores: list[SubScore], cfg: dict) -> float:
    """Composite = alpha * weighted_mean + (1-alpha) * min(fundamental sub-scores).

    Not a plain average: a weak fundamental sub-score pulls the composite down.
    """
    total_w = sum(s.weight for s in subscores) or 1.0
    weighted_mean = sum(s.value * s.weight for s in subscores) / total_w
    fundamentals = [s.value for s in subscores if s.fundamental] or [s.value for s in subscores]
    alpha = float(cfg.get("alpha", 0.65))
    return round(alpha * weighted_mean + (1 - alpha) * min(fundamentals), 1)


def _justify(composite_label: str, subscores: list[SubScore], value: float, locale: str) -> str:
    ordered = sorted(subscores, key=lambda s: s.value)
    weakest, strongest = ordered[0], ordered[-1]
    if locale == "ar":
        return (
            f"{composite_label}: {round(value)}/100. النقطة الأقوى هي «{strongest.label}» "
            f"({round(strongest.value)}/100)، بينما «{weakest.label}» ({round(weakest.value)}/100) "
            f"هي الأضعف وتسحب الدرجة المركّبة نحو الأسفل."
        )
    return (
        f"{composite_label} : {round(value)}/100. Le point fort est « {strongest.label} » "
        f"({round(strongest.value)}/100) ; « {weakest.label} » ({round(weakest.value)}/100) "
        f"est le maillon faible et tire le score composite vers le bas."
    )


def _improvement(subscores: list[SubScore], locale: str) -> ImprovementGuidance | None:
    """Highest-leverage gap = the sub-score with the largest weight x (100 - value)."""
    candidates = [s for s in subscores if s.improvement]
    if not candidates:
        return None
    target = max(candidates, key=lambda s: s.weight * (100 - s.value))
    return ImprovementGuidance(subscore=target.label, action=target.improvement or "")


def _anomalies(facts: dict, names: dict, locale: str) -> list[Anomaly]:
    out: list[Anomaly] = []
    for a in _model().get("anomalies", []):
        if evaluate(a["when"], names):
            out.append(
                Anomaly(id=a["id"], severity=a.get("severity", "medium"), message=_loc(a["message"], locale))
            )
    return out


def compute_scoreboard(
    facts: dict[str, Any], locale: str = "fr", previous: dict | None = None
) -> ScoreBoard:
    model = _model()
    cfg = model.get("aggregation", {})

    composites: list[CompositeScore] = []
    score_vars: dict[str, Any] = {}

    prev_map = {c["key"]: c for c in (previous or {}).get("composites", [])} if previous else {}

    for comp in model["composites"]:
        # subscore namespace uses facts only
        sub_names = build_names(facts, list(all_fact_keys()), {})
        subs = [_compute_subscore(s, facts, sub_names, locale) for s in comp["subscores"]]
        value = _aggregate(subs, cfg)
        confidence = round(sum(s.confidence for s in subs) / len(subs), 3) if subs else 0.0
        score_vars[f"score_{comp['key']}"] = value
        for s in subs:
            score_vars[f"sub_{s.key}"] = s.value

        prev = prev_map.get(comp["key"])
        delta = round(value - prev["value"], 1) if prev and "value" in prev else None

        composites.append(
            CompositeScore(
                key=comp["key"],
                label=_loc(comp.get("label"), locale),
                value=value,
                level=_level(value, cfg),
                confidence=confidence,
                fundamental=bool(comp.get("fundamental", False)),
                subscores=subs,
                justification=_justify(_loc(comp.get("label"), locale), subs, value, locale),
                improvement=_improvement(subs, locale),
                delta=delta,
            )
        )

    # overall = mean of composites, with the same fundamental-gated philosophy
    overall = _aggregate(
        [
            SubScore(
                key=c.key, label=c.label, value=c.value, weight=1.0,
                confidence=c.confidence, fundamental=c.fundamental,
            )
            for c in composites
        ],
        cfg,
    )
    prev_overall = (previous or {}).get("overall")
    overall_delta = round(overall - prev_overall, 1) if prev_overall is not None else None

    # anomaly namespace = facts + composite/sub scores
    anomaly_names = build_names(facts, list(all_fact_keys()), score_vars)
    anomalies = _anomalies(facts, anomaly_names, locale)

    return ScoreBoard(
        composites=composites,
        overall=overall,
        overall_level=_level(overall, cfg),
        overall_delta=overall_delta,
        anomalies=anomalies,
    )
