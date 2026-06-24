import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False)
    owner_email: Mapped[str | None] = mapped_column(String, nullable=True)
    locale: Mapped[str] = mapped_column(String, default="fr", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    sessions: Mapped[list["DiagnosticSession"]] = relationship(  # noqa: F821
        back_populates="project", cascade="all, delete-orphan"
    )
    snapshots: Mapped[list["ProfileSnapshot"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", order_by="ProfileSnapshot.version"
    )


class ProfileSnapshot(Base):
    """Versioned snapshot of the shared ProjectProfile — enables contextual memory."""

    __tablename__ = "profile_snapshots"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    profile_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    scores_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # F2 scoreboard
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    project: Mapped["Project"] = relationship(back_populates="snapshots")
