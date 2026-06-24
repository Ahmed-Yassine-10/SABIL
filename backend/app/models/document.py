import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ProjectDocument(Base):
    """A document uploaded by the entrepreneur (business plan, financials, certificate…).

    Feature 3 extracts lightweight *signals* from it that ground and refine the roadmap —
    e.g. a business plan present, financial projections present, a sector cue. The raw text
    is truncated and stored only for traceability; we never expose it back wholesale.
    """

    __tablename__ = "project_documents"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String, nullable=False)
    content_type: Mapped[str | None] = mapped_column(String, nullable=True)
    char_count: Mapped[int] = mapped_column(Integer, default=0)
    excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    signals_json: Mapped[list] = mapped_column(JSON, default=list)
    extracted_with_llm: Mapped[int] = mapped_column(Integer, default=0)  # 0/1
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    project: Mapped["Project"] = relationship()  # noqa: F821
