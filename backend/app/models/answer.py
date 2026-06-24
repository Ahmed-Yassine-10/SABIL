import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Answer(Base):
    """One row per answered question — the traceability ledger."""

    __tablename__ = "answers"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("diagnostic_sessions.id"), nullable=False, index=True
    )
    question_id: Mapped[str] = mapped_column(String, nullable=False)
    fact_key: Mapped[str] = mapped_column(String, nullable=False)
    value_json: Mapped[dict] = mapped_column(JSON, nullable=False)  # {"value": ...}
    answered_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    session: Mapped["DiagnosticSession"] = relationship(back_populates="answers")  # noqa: F821
