"""Feature 3 routes — grounded roadmap, knowledge-base retrieval, and document ingestion."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_locale
from app.db.session import get_db
from app.engine import retrieval
from app.engine.retrieval import RetrievalQuery
from app.schemas.roadmap import Roadmap
from app.services import intake_service, project_service, roadmap_service

router = APIRouter(prefix="/api", tags=["roadmap"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


@router.get("/sessions/{session_id}/roadmap", response_model=Roadmap)
def get_roadmap(
    session_id: str,
    with_llm: bool = True,
    locale: str = Depends(get_locale),
    db: Session = Depends(get_db),
):
    """Build a grounded, prioritised roadmap from the session's current diagnostic."""
    if not intake_service.get_session(db, session_id):
        raise HTTPException(404, "Session not found")
    return roadmap_service.build_for_session(db, session_id, locale, with_llm=with_llm)


# --- Knowledge base browse / search -------------------------------------------------

@router.get("/resources")
def list_resources(
    stage: int | None = None,
    sector: str | None = None,
    type: str | None = None,
):
    """Browse the standalone knowledge base (the reusable dataset, sauce #4)."""
    items = retrieval.load_resources()
    out = []
    for r in items:
        if stage is not None and stage not in r.get("target_stages", []):
            continue
        if sector and sector not in r.get("sectors", []) and "all" not in r.get("sectors", []):
            continue
        if type and r.get("type") != type:
            continue
        out.append({k: v for k, v in r.items() if not k.startswith("_")})
    return {"count": len(out), "total": len(items), "resources": out}


class SearchRequest(BaseModel):
    stage: int | None = None
    blocker_ids: list[str] = []
    weak_dimensions: list[str] = []
    sector: str | None = None
    free_text: str = ""
    top_k: int = 6


@router.post("/resources/search")
def search_resources(body: SearchRequest, locale: str = Depends(get_locale)):
    """Explainable retrieval against the KB — returns matches with per-signal breakdown."""
    q = RetrievalQuery(
        stage=body.stage,
        blocker_ids=body.blocker_ids,
        weak_dimensions=body.weak_dimensions,
        sector=body.sector,
        free_text=body.free_text,
    )
    results = retrieval.retrieve(q, top_k=body.top_k, locale=locale)
    return {"count": len(results), "results": [r.public() for r in results]}


# --- Document ingestion -------------------------------------------------------------

class DocumentOut(BaseModel):
    id: str
    filename: str
    content_type: str | None
    char_count: int
    signals: list[str]
    extracted_with_llm: bool


def _doc_out(d) -> DocumentOut:
    return DocumentOut(
        id=d.id,
        filename=d.filename,
        content_type=d.content_type,
        char_count=d.char_count,
        signals=d.signals_json or [],
        extracted_with_llm=bool(d.extracted_with_llm),
    )


@router.post("/projects/{project_id}/documents", response_model=DocumentOut)
async def upload_document(
    project_id: str,
    file: UploadFile = File(...),
    locale: str = Depends(get_locale),
    db: Session = Depends(get_db),
):
    """Upload a document (business plan, financials, certificate…). Signals are extracted
    and used to refine the roadmap. Failure-safe: a non-parseable file yields no signals
    rather than an error."""
    if not project_service.get_project(db, project_id):
        raise HTTPException(404, "Project not found")
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File too large (max 5 MB).")
    doc = roadmap_service.ingest_document(
        db, project_id, file.filename or "document", file.content_type, data, locale
    )
    return _doc_out(doc)


@router.get("/projects/{project_id}/documents", response_model=list[DocumentOut])
def list_documents(project_id: str, db: Session = Depends(get_db)):
    if not project_service.get_project(db, project_id):
        raise HTTPException(404, "Project not found")
    return [_doc_out(d) for d in roadmap_service.list_documents(db, project_id)]
