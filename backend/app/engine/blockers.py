"""Blocker identification and ranking.

Blockers fire from declarative rules over facts + dimension scores. Each is classified
as a structural gap or merely missing information, and ranked by
severity x proximity x confidence so the most advancement-critical issues surface first.
"""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from app.engine.questions import all_fact_keys
from app.engine.safe_eval import build_names, evaluate
from app.schemas.diagnostic import Blocker

_RULES_DIR = Path(__file__).parent / "rules"


@lru_cache
def _load() -> dict:
    with open(_RULES_DIR / "blockers.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _loc(d: dict, locale: str) -> str:
    return d.get("ar" if locale == "ar" else "fr")


def detect_blockers(
    facts: dict[str, Any],
    dim_scores: dict[str, float],
    failed_floor: dict | None,
    overall_conf: float,
    locale: str = "fr",
) -> list[Blocker]:
    data = _load()
    weights = data.get("severity_weights", {})
    # namespace: facts + dimension scores (referenced by dimension name) exposed to rules
    names = build_names(facts, list(all_fact_keys()), dict(dim_scores))

    # which dimensions gate the immediate next stage (for proximity boosting)
    proximate_dims = set((failed_floor or {}).get("dimensions", {}).keys())

    out: list[Blocker] = []
    for b in data["blockers"]:
        if not evaluate(b["when"], names):
            continue
        sev_weight = weights.get(b["severity"], 1.0)
        proximity = 1.5 if b.get("dimension") in proximate_dims else 1.0
        # missing-information blockers are inherently lower-confidence signals
        conf_factor = max(0.3, overall_conf) if b["kind"] == "structural_gap" else 0.5
        rank = round(sev_weight * proximity * conf_factor, 3)

        out.append(
            Blocker(
                id=b["id"],
                domain=b["domain"],
                title=_loc(b["title"], locale),
                kind=b["kind"],
                rank_score=rank,
                explanation=_loc(b["explanation"], locale),
                evidence_facts=[fk for fk in b.get("evidence_facts", []) if facts.get(fk) is not None],
            )
        )

    out.sort(key=lambda x: x.rank_score, reverse=True)
    return out
