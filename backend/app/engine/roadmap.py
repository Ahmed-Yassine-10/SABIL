"""Deterministic roadmap builder — Feature 3.

Turns a diagnostic (stage, ranked blockers, unmet next-stage floors, weak Feature-2 scores)
into an ordered, actionable roadmap where **every step is grounded** in real resources
retrieved from the knowledge base. The ordering and the step set are rule-based and
traceable; Gemini (roadmap_narrate) only adds an optional prose overview on top.

The seam to Feature 1/2 is the diagnostic finding itself: a step exists because of a
specific blocker / failed floor / weak score, and it cites resources whose join keys
(`addresses_blockers`, `target_stages`, `target_dimensions`) match that finding.
"""

from __future__ import annotations

from app.engine import retrieval
from app.engine.retrieval import RetrievalQuery
from app.schemas.roadmap import Roadmap, RoadmapStep, ResourceRef

# Blocker `domain` (blockers.yaml) -> one of the five diagnostic dimensions.
_DOMAIN_TO_DIM = {
    "legal": "finance_legal",
    "financial": "finance_legal",
    "market": "market",
    "technical": "product",
    "organisational": "team_org",
    "team": "team_org",
}

# Feature-2 composite key -> closest diagnostic dimension (for retrieval).
_COMPOSITE_TO_DIM = {
    "market": "market",
    "commercial_offer": "business_model",
    "innovation": "product",
    "scalability": "team_org",
    "green": "business_model",
}

_PHASE = {
    "blocker_structural": "immediate",
    "blocker_info": "short_term",
    "stage_floor": "short_term",
    "score_improvement": "growth",
}

_NEXT_STEP_VERB = {
    "fr": "Lever",
    "ar": "تجاوز",
}


def _to_ref(rr) -> ResourceRef:
    res = rr.resource
    return ResourceRef(
        id=res.get("id", ""),
        name=res.get("name", ""),
        type=res.get("type", ""),
        provider=res.get("provider", ""),
        description=res.get("description", ""),
        url=res.get("url"),
        target_stages=res.get("target_stages", []),
        target_dimensions=res.get("target_dimensions", []),
        addresses_blockers=res.get("addresses_blockers", []),
        sectors=res.get("sectors", []),
        eligibility=res.get("eligibility"),
        language=res.get("language", []),
        relevance=rr.score,
        confidence=rr.confidence,
        reasons=rr.reasons,
    )


def _localized(fr: str, ar: str, locale: str) -> str:
    return ar if locale == "ar" else fr


def build_roadmap(
    *,
    stage: int,
    next_stage: int | None,
    failed_floor: dict | None,
    blockers: list[dict],
    scoreboard: dict | None,
    completeness: float,
    diagnostic_confidence: float,
    uncertain: bool,
    sector: str | None = None,
    document_signals: list[str] | None = None,
    locale: str = "fr",
    max_steps: int = 6,
) -> Roadmap:
    document_signals = document_signals or []
    free_text = " ".join(document_signals)
    steps: list[RoadmapStep] = []
    seen_dims: set[str] = set()
    grounded_count = 0

    def _retrieve(blocker_ids, dims, target_stage):
        q = RetrievalQuery(
            stage=target_stage,
            blocker_ids=blocker_ids or [],
            weak_dimensions=dims or [],
            sector=sector,
            free_text=free_text,
        )
        return retrieval.retrieve(q, top_k=3, locale=locale)

    # 1) Ranked blockers first — these gate progress (highest priority).
    for b in blockers[:4]:
        dim = _DOMAIN_TO_DIM.get(b.get("domain", ""), None)
        structural = b.get("kind") == "structural_gap"
        rr = _retrieve([b["id"]], [dim] if dim else [], stage)
        if rr:
            grounded_count += 1
        title = _localized(
            f"{_NEXT_STEP_VERB['fr']} : {b.get('title', b['id'])}",
            f"{_NEXT_STEP_VERB['ar']}: {b.get('title', b['id'])}",
            locale,
        )
        steps.append(
            RoadmapStep(
                id=f"blocker:{b['id']}",
                phase=_PHASE["blocker_structural" if structural else "blocker_info"],
                priority=0,  # assigned after sort
                dimension=dim,
                origin="blocker",
                origin_ref=b["id"],
                title=title,
                why=b.get("explanation", ""),
                confidence=min(1.0, diagnostic_confidence + 0.1) if rr else diagnostic_confidence * 0.6,
                resources=[_to_ref(r) for r in rr],
            )
        )
        if dim:
            seen_dims.add(dim)

    # 2) Unmet next-stage floors — the concrete path to the next stage.
    if failed_floor and next_stage:
        for dim, gap in (failed_floor.get("dimensions") or {}).items():
            if dim in seen_dims:
                continue
            rr = _retrieve([], [dim], next_stage)
            if rr:
                grounded_count += 1
            need, have = gap.get("need"), gap.get("have")
            why = _localized(
                f"Le palier de l'étape {next_stage} exige {dim} ≥ {need} (actuel : {have}).",
                f"يتطلب الانتقال للمرحلة {next_stage} أن يبلغ {dim} ≥ {need} (الحالي: {have}).",
                locale,
            )
            title = _localized(
                f"Atteindre le palier {dim} pour l'étape {next_stage}",
                f"بلوغ عتبة {dim} للمرحلة {next_stage}",
                locale,
            )
            steps.append(
                RoadmapStep(
                    id=f"floor:{dim}",
                    phase=_PHASE["stage_floor"],
                    priority=0,
                    dimension=dim,
                    origin="stage_floor",
                    origin_ref=dim,
                    title=title,
                    why=why,
                    confidence=diagnostic_confidence,
                    resources=[_to_ref(r) for r in rr],
                )
            )
            seen_dims.add(dim)

    # 3) Weak Feature-2 composite scores — growth-phase improvements.
    for c in (scoreboard or {}).get("composites", []):
        if c.get("level") != "weak":
            continue
        dim = _COMPOSITE_TO_DIM.get(c.get("key"), None)
        if not dim or dim in seen_dims:
            continue
        rr = _retrieve([], [dim], stage)
        if rr:
            grounded_count += 1
        improvement = (c.get("improvement") or {}).get("action") if c.get("improvement") else None
        why = improvement or _localized(
            f"Le score « {c.get('label')} » est faible ({round(c.get('value', 0))}/100).",
            f"درجة « {c.get('label')} » ضعيفة ({round(c.get('value', 0))}/100).",
            locale,
        )
        title = _localized(
            f"Renforcer : {c.get('label')}",
            f"تعزيز: {c.get('label')}",
            locale,
        )
        steps.append(
            RoadmapStep(
                id=f"score:{c.get('key')}",
                phase=_PHASE["score_improvement"],
                priority=0,
                dimension=dim,
                origin="score_improvement",
                origin_ref=c.get("key"),
                title=title,
                why=why,
                confidence=c.get("confidence", diagnostic_confidence),
                resources=[_to_ref(r) for r in rr],
            )
        )
        seen_dims.add(dim)

    # Order: immediate > short_term > growth, then by step confidence desc.
    phase_rank = {"immediate": 0, "short_term": 1, "growth": 2}
    steps.sort(key=lambda s: (phase_rank.get(s.phase, 3), -s.confidence, s.id))
    steps = steps[:max_steps]
    for i, s in enumerate(steps, start=1):
        s.priority = i

    # Overall roadmap confidence: blend diagnostic confidence, coverage completeness,
    # and how many steps actually found grounded resources.
    coverage = (grounded_count / len(steps)) if steps else 0.0
    overall_conf = round(0.5 * diagnostic_confidence + 0.3 * completeness + 0.2 * coverage, 3)
    note = None
    if uncertain or completeness < 0.6:
        note = _localized(
            "Diagnostic encore incomplet : cette feuille de route est indicative et s'affinera "
            "à mesure que vous répondez ou téléversez des documents.",
            "التشخيص لا يزال غير مكتمل: خارطة الطريق هذه استرشادية وستتحسّن كلما أجبت أو رفعت وثائق.",
            locale,
        )

    return Roadmap(
        stage=stage,
        next_stage=next_stage,
        locale=locale,
        confidence=overall_conf,
        uncertain=uncertain or completeness < 0.6,
        uncertainty_note=note,
        steps=steps,
        document_signals=document_signals,
        kb_size=len(retrieval.load_resources()),
    )
