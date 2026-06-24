from pydantic import BaseModel


class ResourceRef(BaseModel):
    """A knowledge-base resource surfaced as grounding for a roadmap step."""

    id: str
    name: str
    type: str
    provider: str
    description: str
    url: str | None = None
    target_stages: list[int] = []
    target_dimensions: list[str] = []
    addresses_blockers: list[str] = []
    sectors: list[str] = []
    eligibility: str | None = None
    language: list[str] = []
    # retrieval metadata (explainability)
    relevance: float = 0.0
    confidence: float = 0.0
    reasons: list[str] = []


class RoadmapStep(BaseModel):
    id: str
    phase: str  # immediate | short_term | growth
    priority: int  # 1 = highest
    dimension: str | None = None
    origin: str  # blocker | stage_floor | score_improvement
    origin_ref: str | None = None  # e.g. the blocker id or dimension
    title: str  # localized
    why: str  # localized — the diagnostic finding that motivates this step
    confidence: float  # 0..1 — surfaced explicitly (sauce #5)
    resources: list[ResourceRef] = []


class Roadmap(BaseModel):
    session_id: str | None = None
    project_id: str | None = None
    stage: int
    next_stage: int | None
    locale: str = "fr"
    confidence: float  # overall roadmap confidence (driven by diagnostic completeness)
    uncertain: bool
    uncertainty_note: str | None = None
    generated_with_llm: bool = False
    narrative: str | None = None  # optional Gemini overview (failure-safe)
    steps: list[RoadmapStep] = []
    document_signals: list[str] = []  # signals injected from uploaded documents
    kb_size: int = 0
