"""Feature 4 routes — the AI co-pilot assistant (advice + action logging + live recompute)."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_locale
from app.db.session import get_db
from app.services import assistant_service, project_service

router = APIRouter(prefix="/api", tags=["assistant"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


class MessageRequest(BaseModel):
    message: str


class AssistantResponse(BaseModel):
    session_id: str
    reply: str
    intent: str
    provider: str | None
    applied_updates: list[dict]
    rejected_updates: list[dict]
    logged_actions: list[str]
    updated: bool
    stage_changed: bool
    summary: dict


@router.post("/projects/{project_id}/assistant/message", response_model=AssistantResponse)
def post_message(
    project_id: str,
    body: MessageRequest,
    locale: str = Depends(get_locale),
    db: Session = Depends(get_db),
):
    if not project_service.get_project(db, project_id):
        raise HTTPException(404, "Project not found")
    if not body.message.strip():
        raise HTTPException(400, "Empty message")
    return assistant_service.handle_message(db, project_id, body.message.strip(), locale)


@router.post("/projects/{project_id}/assistant/document", response_model=AssistantResponse)
async def post_document(
    project_id: str,
    file: UploadFile = File(...),
    locale: str = Depends(get_locale),
    db: Session = Depends(get_db),
):
    if not project_service.get_project(db, project_id):
        raise HTTPException(404, "Project not found")
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File too large (max 5 MB).")
    return assistant_service.handle_document(
        db, project_id, file.filename or "document", file.content_type, data, locale
    )


class HistoryMessage(BaseModel):
    id: str
    role: str
    content: str
    meta: dict
    created_at: str


@router.get("/projects/{project_id}/assistant/history", response_model=list[HistoryMessage])
def get_history(project_id: str, db: Session = Depends(get_db)):
    if not project_service.get_project(db, project_id):
        raise HTTPException(404, "Project not found")
    rows = assistant_service.get_history(db, project_id)
    return [
        HistoryMessage(
            id=r.id, role=r.role, content=r.content, meta=r.meta_json or {},
            created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]
