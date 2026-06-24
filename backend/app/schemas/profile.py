from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.common import DIMENSIONS


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Evidence(BaseModel):
    """A single collected data point supporting a dimension score (traceability)."""

    question_id: str
    fact_key: str
    value: Any
    answered_at: datetime = Field(default_factory=_now)


class DimensionState(BaseModel):
    score: float = 0.0  # 0..4
    confidence: float = 0.0  # 0..1 — low when few/ambiguous answers feed this dimension
    evidence: list[Evidence] = Field(default_factory=list)
    rationale: dict[str, str] = Field(default_factory=dict)  # localized "why this score"


class ProjectProfile(BaseModel):
    """The shared project profile — the contract reused by Features 2 (scoring) & 3 (RAG)."""

    project_id: str
    locale: str = "fr"
    facts: dict[str, Any] = Field(default_factory=dict)
    dimensions: dict[str, DimensionState] = Field(
        default_factory=lambda: {d: DimensionState() for d in DIMENSIONS}
    )
    self_declared_stage: int | None = None
    classified_stage: int | None = None
    completeness: float = 0.0  # fraction of expected dimension coverage
    uncertain: bool = False
    version: int = 1
    updated_at: datetime = Field(default_factory=_now)

    def ensure_dimensions(self) -> None:
        for d in DIMENSIONS:
            self.dimensions.setdefault(d, DimensionState())
