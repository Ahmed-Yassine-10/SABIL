import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class DiagnosticSession(Base):
    __tablename__ = "diagnostic_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String, default="in_progress")  # in_progress|diagnosed
    started_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    # LLM-generated, project-specific questions (Dynamic Diagnostic)
    generated_questions_json: Mapped[list] = mapped_column(JSON, default=list)
    generated_done: Mapped[bool] = mapped_column(Boolean, default=False)

    project: Mapped["Project"] = relationship(back_populates="sessions")  # noqa: F821
    answers: Mapped[list["Answer"]] = relationship(  # noqa: F821
        back_populates="session", cascade="all, delete-orphan"
    )
    result: Mapped["DiagnosticResult | None"] = relationship(  # noqa: F821
        back_populates="session", cascade="all, delete-orphan", uselist=False
    )
