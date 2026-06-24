"""Perception-reality gap detection.

Compares the entrepreneur's self-declared maturity stage against the system's
classification and flags the specific dimensions causing any divergence. This is a
core differentiator of the product, not an afterthought.
"""

from typing import Any

from app.engine.taxonomy import stage_name, stages
from app.schemas.common import DIMENSIONS
from app.schemas.diagnostic import Gap

_DIM_LABEL = {
    "market": {"fr": "validation marché", "ar": "تأكيد السوق"},
    "product": {"fr": "maturité produit", "ar": "نضج المنتج"},
    "business_model": {"fr": "modèle économique", "ar": "نموذج العمل"},
    "team_org": {"fr": "équipe / organisation", "ar": "الفريق / التنظيم"},
    "finance_legal": {"fr": "finance / juridique", "ar": "المالية / القانونية"},
}


def _loc(d: dict, locale: str) -> str:
    return d.get("ar" if locale == "ar" else "fr")


def _floors_for(stage_id: int) -> dict:
    for s in stages():
        if s["id"] == stage_id:
            return s["floors"]
    return {}


def detect_gaps(
    facts: dict[str, Any],
    dim_scores: dict[str, float],
    classified_stage: int,
    locale: str = "fr",
) -> list[Gap]:
    raw = facts.get("self_stage")
    try:
        self_stage = int(raw) if raw is not None else None
    except (TypeError, ValueError):
        self_stage = None

    if self_stage is None:
        return []

    delta = self_stage - classified_stage
    gaps: list[Gap] = []

    sname = stage_name(self_stage, locale)
    cname = stage_name(classified_stage, locale)

    if delta > 0:
        direction = "overestimation"
        severity = "high" if delta >= 2 else "medium"
        expl = {
            "fr": f"Vous vous estimez en « {sname} » mais le diagnostic situe le projet en "
            f"« {cname} » : un écart de {delta} étape(s).",
            "ar": f"تعتبر نفسك في «{sname}» لكن التشخيص يضع المشروع في «{cname}»: "
            f"فجوة قدرها {delta} مرحلة/مراحل.",
        }
        gaps.append(
            Gap(
                dimension="overall",
                declared=self_stage,
                computed=float(classified_stage),
                severity=severity,
                direction=direction,
                explanation=_loc(expl, locale),
            )
        )
        # specific dimensions below the self-declared stage's floor
        for d, need in _floors_for(self_stage).items():
            have = dim_scores.get(d, 0)
            if have < need:
                dlabel = _loc(_DIM_LABEL[d], locale)
                dexpl = {
                    "fr": f"Sur « {dlabel} », le niveau atteint ({have}/4) reste sous le "
                    f"seuil attendu ({need}/4) pour l'étape revendiquée.",
                    "ar": f"في «{dlabel}»، المستوى المحقق ({have}/4) أقل من العتبة "
                    f"المتوقعة ({need}/4) للمرحلة المُدّعاة.",
                }
                gaps.append(
                    Gap(
                        dimension=d,
                        declared=self_stage,
                        computed=float(have),
                        severity="high" if need - have >= 2 else "medium",
                        direction="overestimation",
                        explanation=_loc(dexpl, locale),
                    )
                )
    elif delta < 0:
        expl = {
            "fr": f"Vous vous sous-estimez : déclaré « {sname} », le projet est en réalité "
            f"plus avancé (« {cname} »). Le travail déjà accompli n'est pas valorisé.",
            "ar": f"أنت تقلل من تقدير نفسك: المعلن «{sname}»، لكن المشروع في الواقع أكثر "
            f"تقدمًا («{cname}»). العمل المنجز لا يُقدَّر حق قدره.",
        }
        gaps.append(
            Gap(
                dimension="overall",
                declared=self_stage,
                computed=float(classified_stage),
                severity="medium",
                direction="underestimation",
                explanation=_loc(expl, locale),
            )
        )
    # delta == 0 -> aligned, no gap surfaced
    return gaps


# Ensure DIMENSIONS import is referenced (keeps the dimension contract explicit).
assert set(_DIM_LABEL) == set(DIMENSIONS)
