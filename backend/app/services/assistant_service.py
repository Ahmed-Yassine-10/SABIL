"""AI co-pilot orchestration (Feature 4).

Flow for every user message (or uploaded document):
  1. resolve the project's working session,
  2. build the live diagnostic context,
  3. ask the LLM (Gemini → Groq failover) for advice + structured fact updates,
  4. validate each update against the fact catalog and write it to the answers ledger,
  5. recompute the diagnostic + scores, persist a new versioned snapshot (score evolution),
  6. log the turn (advice + applied updates + deltas) and return everything to the UI.

Because updates flow through the same answers ledger the intake uses, every downstream
endpoint (diagnostic, scores, roadmap) reflects them automatically — the score truly changes
and the roadmap truly regenerates, with no special-casing.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine import documents as doc_engine
from app.engine import fact_catalog
from app.engine import fact_extraction
from app.engine.taxonomy import stage_name
from app.llm import assistant as assistant_llm
from app.models import AssistantMessage, DiagnosticSession
from app.services import diagnostic_service, intake_service, project_service, roadmap_service


def resolve_session(db: Session, project_id: str) -> DiagnosticSession:
    """Use the project's most recent session, creating one if none exists yet."""
    sess = db.scalars(
        select(DiagnosticSession)
        .where(DiagnosticSession.project_id == project_id)
        .order_by(DiagnosticSession.started_at.desc())
        .limit(1)
    ).first()
    if sess:
        return sess
    return intake_service.start_session(db, project_id)


def _summary(diag) -> dict[str, Any]:
    scores = diag.scores or {}
    return {
        "stage": diag.classification.stage,
        "stage_name": diag.classification.name,
        "confidence": round(diag.classification.confidence, 2),
        "overall": round(scores.get("overall", 0)),
        "overall_delta": (
            round(scores["overall_delta"]) if scores.get("overall_delta") is not None else None
        ),
        "composite_deltas": [
            {"key": c["key"], "label": c["label"], "value": round(c["value"]), "delta": c.get("delta")}
            for c in scores.get("composites", [])
        ],
    }


def _context(db: Session, session_id: str, locale: str, diag) -> dict[str, Any]:
    scores = diag.scores or {}
    return {
        "stage": diag.classification.stage,
        "stage_name": diag.classification.name,
        "overall_score": round(scores.get("overall", 0)),
        "composites": [
            {"label": c["label"], "value": round(c["value"]), "level": c["level"]}
            for c in scores.get("composites", [])
        ],
        "top_blockers": [b.title for b in diag.blockers[:3]],
        "gaps": [g.explanation for g in diag.gaps[:2]],
    }


def _diagnose(db: Session, session_id: str, locale: str, previous_scores: dict | None):
    session = intake_service.get_session(db, session_id)
    facts, answers, answered_ids = intake_service.gather(db, session_id)
    out = diagnostic_service.compute_diagnostic(
        project_id=session.project_id,
        facts=facts,
        answers=answers,
        answered_ids=answered_ids,
        locale=locale,
        generated=intake_service.get_generated(db, session_id),
        with_synthesis=False,
        previous_scores=previous_scores,
    )
    out.session_id = session_id
    return out


def _apply_updates(
    db: Session, session_id: str, proposed: list[dict]
) -> tuple[list[dict], list[dict]]:
    """Validate + write each proposed fact update. Returns (applied, rejected)."""
    applied: list[dict] = []
    rejected: list[dict] = []
    cat = fact_catalog.catalog()
    for u in proposed:
        fact = u.get("fact")
        value = u.get("value")
        ok, coerced, reason = fact_catalog.validate_update(fact, value)
        if not ok:
            rejected.append({"fact": fact, "value": value, "reason": reason})
            continue
        qid = cat[fact]["question_id"]
        intake_service.record_answer(db, session_id, qid, coerced)
        applied.append({"fact": fact, "value": coerced, "note": u.get("note")})
    return applied, rejected


_FACT_LABEL = {
    "legal_status": {"fr": "statut juridique", "ar": "الوضع القانوني"},
    "business_model_defined": {"fr": "modèle économique défini", "ar": "نموذج العمل محدّد"},
    "pricing_defined": {"fr": "tarification définie", "ar": "التسعير محدّد"},
    "has_financials": {"fr": "prévisions financières", "ar": "التوقعات المالية"},
    "has_pitch_deck": {"fr": "pitch deck", "ar": "ملف العرض"},
    "seeking_funding": {"fr": "recherche de financement", "ar": "البحث عن تمويل"},
    "gtm_plan": {"fr": "plan de lancement", "ar": "خطة الإطلاق"},
    "claims_traction": {"fr": "traction commerciale", "ar": "جذب تجاري"},
    "customer_interviews": {"fr": "entretiens clients", "ar": "مقابلات العملاء"},
    "paying_customers": {"fr": "clients payants", "ar": "عملاء يدفعون"},
    "monthly_revenue": {"fr": "revenu mensuel", "ar": "الإيراد الشهري"},
    "mvp_status": {"fr": "état du produit (MVP)", "ar": "حالة المنتج"},
    "has_food_cert": {"fr": "agrément sanitaire", "ar": "الترخيص الصحي"},
}


def _degraded_reply(applied: list[dict], locale: str) -> str:
    """Deterministic reply used when no LLM is reachable — never a dead end."""
    ar = locale == "ar"
    if applied:
        items = ", ".join(
            f"{_FACT_LABEL.get(u['fact'], {}).get('ar' if ar else 'fr', u['fact'])} = {u['value']}"
            for u in applied
        )
        if ar:
            return (
                f"تم الحفظ: {items}. أُعيد حساب درجاتك وخارطة طريقك تلقائيًا. "
                "(المساعد الذكي مشغول مؤقتًا، لكن تحديثاتك طُبِّقت.)"
            )
        return (
            f"Enregistré : {items}. Vos scores et votre feuille de route ont été recalculés. "
            "(L'assistant IA est momentanément saturé, mais vos mises à jour ont bien été appliquées.)"
        )
    if ar:
        return (
            "لم أتعرّف على إجراء قابل للحفظ في رسالتك، والمساعد الذكي مشغول مؤقتًا. "
            "جرّب صياغة واضحة مثل: « سجّلت شركتي » أو « حدّدت نموذج العمل »، أو ارفع وثيقة."
        )
    return (
        "Je n'ai pas reconnu d'action enregistrable et l'assistant IA est momentanément saturé. "
        "Essayez une formulation claire, par ex. « j'ai enregistré ma société » ou « j'ai défini "
        "mon business model », ou téléversez un document."
    )


def _history(db: Session, project_id: str) -> list[dict]:
    rows = db.scalars(
        select(AssistantMessage)
        .where(AssistantMessage.project_id == project_id)
        .order_by(AssistantMessage.created_at)
    ).all()
    return [{"role": r.role, "content": r.content} for r in rows]


def _process(
    db: Session, project_id: str, user_content: str, locale: str, kind: str, extra_meta: dict
) -> dict[str, Any]:
    session = resolve_session(db, project_id)

    # state BEFORE the change (also the context the LLM reasons over)
    prev_snap = project_service.latest_snapshot(db, project_id)
    prev_scores = prev_snap.scores_json if prev_snap else None
    before = _diagnose(db, session.id, locale, previous_scores=None)
    context = _context(db, session.id, locale, before)
    history = _history(db, project_id)

    # LLM: advice + structured updates
    result = assistant_llm.converse(user_content, locale, context, history)

    # Merge with the deterministic extractor so affirmations still move the scores even when
    # the LLM is unavailable or misses a signal. LLM proposals win on conflicts.
    merged: dict[str, dict] = {u["fact"]: u for u in fact_extraction.extract_facts(user_content)}
    for u in result["fact_updates"]:
        merged[u["fact"]] = u
    applied, rejected = _apply_updates(db, session.id, list(merged.values()))

    # If the LLM was down, still give a useful, specific acknowledgement.
    if result["provider"] is None:
        result["reply"] = _degraded_reply(applied, locale)
        result["intent"] = "log_action" if applied else "advice"

    # state AFTER the change (deltas vs the prior persisted snapshot)
    after = _diagnose(db, session.id, locale, previous_scores=prev_scores) if applied else before
    if applied:
        project_service.save_snapshot(
            db, project_id, after.profile.model_dump(mode="json"), scores_json=after.scores
        )

    meta = {
        "intent": result["intent"],
        "provider": result["provider"],
        "applied_updates": applied,
        "rejected_updates": rejected,
        "logged_actions": result["logged_actions"],
        "kind": kind,
        "updated": bool(applied),
        "summary_before": _summary(before),
        "summary_after": _summary(after),
        **extra_meta,
    }

    db.add(AssistantMessage(project_id=project_id, session_id=session.id, role="user", content=user_content,
                            meta_json={"kind": kind, **extra_meta}))
    db.add(AssistantMessage(project_id=project_id, session_id=session.id, role="assistant",
                            content=result["reply"], meta_json=meta))
    db.commit()

    return {
        "session_id": session.id,
        "reply": result["reply"],
        "intent": result["intent"],
        "provider": result["provider"],
        "applied_updates": applied,
        "rejected_updates": rejected,
        "logged_actions": result["logged_actions"],
        "updated": bool(applied),
        "summary": _summary(after),
        "stage_changed": before.classification.stage != after.classification.stage,
    }


def handle_message(db: Session, project_id: str, message: str, locale: str = "fr") -> dict[str, Any]:
    return _process(db, project_id, message, locale, kind="message", extra_meta={})


def handle_document(
    db: Session, project_id: str, filename: str, content_type: str | None, data: bytes, locale: str = "fr"
) -> dict[str, Any]:
    # Store the document + its lightweight signals (reuses the Feature 3 ingestion), then let
    # the co-pilot read the extracted text to pull structured fact updates from it.
    doc = roadmap_service.ingest_document(db, project_id, filename, content_type, data, locale)
    text = doc.excerpt or ""
    full = doc_engine.extract_text(filename, content_type, data)[: 4000]
    user_content = f"[Document téléversé : {filename}]\n{full or text}".strip()
    extra = {"document_id": doc.id, "filename": filename, "signals": doc.signals_json or []}
    return _process(db, project_id, user_content, locale, kind="document", extra_meta=extra)


def get_history(db: Session, project_id: str) -> list[AssistantMessage]:
    return list(
        db.scalars(
            select(AssistantMessage)
            .where(AssistantMessage.project_id == project_id)
            .order_by(AssistantMessage.created_at)
        )
    )
