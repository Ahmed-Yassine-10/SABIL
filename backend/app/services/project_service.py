from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ProfileSnapshot, Project


def create_project(db: Session, name: str, locale: str = "fr", owner_email: str | None = None) -> Project:
    project = Project(name=name, locale=locale, owner_email=owner_email)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def list_projects(db: Session) -> list[Project]:
    return list(db.scalars(select(Project).order_by(Project.created_at.desc())))


def get_project(db: Session, project_id: str) -> Project | None:
    return db.get(Project, project_id)


def latest_snapshot(db: Session, project_id: str) -> ProfileSnapshot | None:
    return db.scalars(
        select(ProfileSnapshot)
        .where(ProfileSnapshot.project_id == project_id)
        .order_by(ProfileSnapshot.version.desc())
        .limit(1)
    ).first()


def save_snapshot(
    db: Session, project_id: str, profile_json: dict, scores_json: dict | None = None
) -> ProfileSnapshot:
    prev = latest_snapshot(db, project_id)
    version = (prev.version + 1) if prev else 1
    snap = ProfileSnapshot(
        project_id=project_id, version=version, profile_json=profile_json, scores_json=scores_json
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    return snap
