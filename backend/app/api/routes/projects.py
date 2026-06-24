from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.common import Locale
from app.services import project_service

router = APIRouter(prefix="/api/projects", tags=["projects"])


class ProjectCreate(BaseModel):
    name: str
    locale: Locale = Locale.fr
    owner_email: str | None = None


class ProjectOut(BaseModel):
    id: str
    name: str
    locale: str
    latest_stage: int | None = None
    latest_version: int | None = None


def _to_out(db: Session, project) -> ProjectOut:
    snap = project_service.latest_snapshot(db, project.id)
    return ProjectOut(
        id=project.id,
        name=project.name,
        locale=project.locale,
        latest_stage=snap.profile_json.get("classified_stage") if snap else None,
        latest_version=snap.version if snap else None,
    )


@router.post("", response_model=ProjectOut)
def create_project(body: ProjectCreate, db: Session = Depends(get_db)):
    p = project_service.create_project(db, body.name, body.locale.value, body.owner_email)
    return _to_out(db, p)


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return [_to_out(db, p) for p in project_service.list_projects(db)]


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: str, db: Session = Depends(get_db)):
    p = project_service.get_project(db, project_id)
    if not p:
        raise HTTPException(404, "Project not found")
    return _to_out(db, p)
