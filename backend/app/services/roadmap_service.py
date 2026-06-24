"""Feature 3 orchestration: build a grounded roadmap from the current diagnostic, and
ingest documents whose signals refine that roadmap."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine import documents as doc_engine
from app.engine import roadmap as roadmap_engine
from app.llm.roadmap_narrate import narrate
from app.models import ProjectDocument
from app.schemas.roadmap import Roadmap
from app.services import diagnostic_service, intake_service


def _document_signals(db: Session, project_id: str) -> list[str]:
    docs = db.scalars(
        select(ProjectDocument).where(ProjectDocument.project_id == project_id)
    ).all()
    signals: list[str] = []
    for d in docs:
        for s in d.signals_json or []:
            if s not in signals:
                signals.append(s)
    return signals


def build_for_session(
    db: Session, session_id: str, locale: str = "fr", with_llm: bool = True
) -> Roadmap:
    session = intake_service.get_session(db, session_id)
    if not session:
        raise ValueError("Session not found")

    facts, answers, answered_ids = intake_service.gather(db, session_id)
    # Reuse the deterministic diagnostic (no synthesis call needed here).
    diag = diagnostic_service.compute_diagnostic(
        project_id=session.project_id,
        facts=facts,
        answers=answers,
        answered_ids=answered_ids,
        locale=locale,
        generated=intake_service.get_generated(db, session_id),
        with_synthesis=False,
    )

    doc_signals = _document_signals(db, session.project_id)
    sector = facts.get("sector") or doc_engine.signals_to_sector(doc_signals)

    roadmap = roadmap_engine.build_roadmap(
        stage=diag.classification.stage,
        next_stage=(diag.classification.stage + 1) if diag.classification.stage < 6 else None,
        failed_floor=diag.classification.failed_floor,
        blockers=[b.model_dump() for b in diag.blockers],
        scoreboard=diag.scores,
        completeness=diag.profile.completeness,
        diagnostic_confidence=diag.classification.confidence,
        uncertain=diag.classification.uncertain,
        sector=sector,
        document_signals=doc_signals,
        locale=locale,
    )
    roadmap.session_id = session_id
    roadmap.project_id = session.project_id

    if with_llm:
        roadmap = narrate(roadmap)
    return roadmap


def ingest_document(
    db: Session,
    project_id: str,
    filename: str,
    content_type: str | None,
    data: bytes,
    locale: str = "fr",
) -> ProjectDocument:
    text = doc_engine.extract_text(filename, content_type, data)
    text = text[: doc_engine.MAX_CHARS]
    signals, used_llm = doc_engine.extract_signals(text, locale)

    doc = ProjectDocument(
        project_id=project_id,
        filename=filename,
        content_type=content_type,
        char_count=len(text),
        excerpt=text[:600] if text else None,
        signals_json=signals,
        extracted_with_llm=1 if used_llm else 0,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def list_documents(db: Session, project_id: str) -> list[ProjectDocument]:
    return list(
        db.scalars(
            select(ProjectDocument)
            .where(ProjectDocument.project_id == project_id)
            .order_by(ProjectDocument.created_at.desc())
        )
    )
