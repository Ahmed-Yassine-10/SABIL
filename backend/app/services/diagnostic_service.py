"""Diagnostic orchestration: runs the deterministic engine, optionally consults Gemini
for a boundary tie-break and the synthesis, and persists results + a profile snapshot."""

from typing import Any

from sqlalchemy.orm import Session

from app.engine import branching, scoring
from app.engine.blockers import detect_blockers
from app.engine.gaps import detect_gaps
from app.engine.scores import compute_scoreboard
from app.engine.taxonomy import stage_name
from app.llm.classify_assist import tiebreak
from app.llm.synthesize import synthesize
from app.models import DiagnosticResult
from app.schemas.diagnostic import DiagnosticResultOut, DynamicInsight, StageInfo
from app.schemas.profile import ProjectProfile
from app.services import intake_service, project_service


def _self_stage(facts: dict) -> int | None:
    raw = facts.get("self_stage")
    try:
        return int(raw) if raw is not None else None
    except (TypeError, ValueError):
        return None


def _dynamic_insights(facts: dict, generated: list[dict], locale: str) -> list[DynamicInsight]:
    out: list[DynamicInsight] = []
    for q in generated or []:
        answer = facts.get(q["fact"])
        if answer is None or answer == "":
            continue
        text = (q.get("text") or {}).get("ar" if locale == "ar" else "fr", "")
        rationale = (q.get("rationale") or {}).get("ar" if locale == "ar" else "fr")
        out.append(
            DynamicInsight(
                question=text,
                answer=str(answer),
                rationale=rationale or None,
                dimension=q.get("dimension", "market"),
            )
        )
    return out


def compute_diagnostic(
    project_id: str,
    facts: dict[str, Any],
    answers: dict[str, dict],
    answered_ids: list[str],
    locale: str = "fr",
    previous_stage: int | None = None,
    version: int = 1,
    generated: list[dict] | None = None,
    with_synthesis: bool = True,
    previous_scores: dict | None = None,
) -> DiagnosticResultOut:
    """Pure computation (no DB writes). Reused by /diagnose and /demo/replay_change.

    `with_synthesis=False` skips the LLM synthesis call — used by the read-only and replay
    paths to conserve API quota (synthesis is generated once at /diagnose and persisted).
    """
    dimensions = scoring.compute_dimensions(facts, answers, answered_ids, locale)
    dim_scores = {d: s.score for d, s in dimensions.items()}

    classified, failed_floor = scoring.classify(dim_scores)
    completeness = branching.completeness(answered_ids)
    confidence = scoring.overall_confidence(dimensions, completeness)
    uncertain = scoring.is_uncertain(confidence, completeness, failed_floor)

    provenance: dict[str, Any] = {"method": "rule"}

    # LLM tie-break ONLY at an uncertain single-dimension boundary off by one.
    if uncertain and failed_floor and len(failed_floor.get("dimensions", {})) == 1:
        only = next(iter(failed_floor["dimensions"].values()))
        if only["need"] - only["have"] <= 1:
            candidates = [classified, classified + 1]
            payload = {
                "facts": facts,
                "dimension_scores": dim_scores,
                "candidate_stages": candidates,
            }
            tb = tiebreak(payload, candidates, locale)
            if tb:
                classified = tb["stage"]
                provenance = {
                    "method": "llm_assisted",
                    "rationale": tb["rationale"],
                    "cited_fields": tb["cited_fields"],
                }

    gaps = detect_gaps(facts, dim_scores, classified, locale)
    blockers = detect_blockers(facts, dim_scores, failed_floor, confidence, locale)
    self_declared = _self_stage(facts)
    insights = _dynamic_insights(facts, generated or [], locale)

    # Feature 2 — explainable multi-dimensional scoring (with score-evolution deltas)
    scoreboard = compute_scoreboard(facts, locale, previous=previous_scores)

    profile = ProjectProfile(
        project_id=project_id,
        locale=locale,
        facts=facts,
        dimensions=dimensions,
        self_declared_stage=self_declared,
        classified_stage=classified,
        completeness=completeness,
        uncertain=uncertain,
        version=version,
    )

    synth_payload = {
        "classified_stage": classified,
        "stage_name": stage_name(classified, locale),
        "self_declared_stage": self_declared,
        "confidence": confidence,
        "dimension_scores": dim_scores,
        "gaps": [g.model_dump() for g in gaps],
        "blockers": [b.model_dump() for b in blockers[:3]],
        "project_specific_answers": [
            {"q": ins.question, "a": ins.answer} for ins in insights
        ],
        "scores": {
            "overall": scoreboard.overall,
            **{c.key: c.value for c in scoreboard.composites},
        },
        "anomalies": [a.message for a in scoreboard.anomalies],
    }
    synthesis = synthesize(synth_payload, locale) if with_synthesis else None

    classification = StageInfo(
        stage=classified,
        name=stage_name(classified, locale),
        confidence=confidence,
        uncertain=uncertain,
        failed_floor=failed_floor,
        provenance=provenance["method"],
    )

    return DiagnosticResultOut(
        session_id="",  # filled by caller
        project_id=project_id,
        classification=classification,
        self_declared_stage=self_declared,
        profile=profile,
        gaps=gaps,
        blockers=blockers,
        synthesis=synthesis,
        dynamic_insights=insights,
        scores=scoreboard.model_dump(),
        previous_stage=previous_stage,
    )


def run_and_persist(db: Session, session_id: str, locale: str = "fr") -> DiagnosticResultOut:
    session = intake_service.get_session(db, session_id)
    if not session:
        raise ValueError("Session not found")

    facts, answers, answered_ids = intake_service.gather(db, session_id)
    prev = project_service.latest_snapshot(db, session.project_id)
    previous_stage = prev.profile_json.get("classified_stage") if prev else None
    previous_scores = prev.scores_json if prev else None
    version = (prev.version + 1) if prev else 1

    out = compute_diagnostic(
        project_id=session.project_id,
        facts=facts,
        answers=answers,
        answered_ids=answered_ids,
        locale=locale,
        previous_stage=previous_stage,
        version=version,
        generated=list(session.generated_questions_json or []),
        previous_scores=previous_scores,
    )
    out.session_id = session_id

    # persist snapshot (contextual memory + score evolution) + diagnostic result
    project_service.save_snapshot(
        db, session.project_id, out.profile.model_dump(mode="json"), scores_json=out.scores
    )

    result = DiagnosticResult(
        session_id=session_id,
        classified_stage=out.classification.stage,
        self_declared_stage=out.self_declared_stage,
        confidence=out.classification.confidence,
        profile_json=out.profile.model_dump(mode="json"),
        gaps_json=[g.model_dump() for g in out.gaps],
        blockers_json=[b.model_dump() for b in out.blockers],
        provenance_json={"method": out.classification.provenance},
        synthesis_text=out.synthesis,
    )
    db.add(result)
    session.status = "diagnosed"
    db.commit()
    return out
