from pydantic import BaseModel

from app.schemas.profile import ProjectProfile


class Gap(BaseModel):
    dimension: str
    declared: int | None
    computed: float
    severity: str  # low|medium|high
    direction: str  # overestimation|underestimation|aligned
    explanation: str  # localized one-sentence "why"


class Blocker(BaseModel):
    id: str
    domain: str
    title: str  # localized
    kind: str  # structural_gap|missing_information
    rank_score: float
    explanation: str  # localized
    evidence_facts: list[str] = []


class StageInfo(BaseModel):
    stage: int
    name: str  # localized
    confidence: float
    uncertain: bool
    failed_floor: dict | None = None  # which dimension floor blocked the next stage
    provenance: str = "rule"  # rule|llm_assisted


class DynamicInsight(BaseModel):
    """A project-specific (LLM-generated) question and the entrepreneur's answer."""

    question: str
    answer: str
    rationale: str | None = None
    dimension: str


class DiagnosticResultOut(BaseModel):
    session_id: str
    project_id: str
    classification: StageInfo
    self_declared_stage: int | None
    profile: ProjectProfile
    gaps: list[Gap]
    blockers: list[Blocker]
    synthesis: str | None
    dynamic_insights: list[DynamicInsight] = []
    previous_stage: int | None = None  # for contextual-memory diff
    # Reserved seams for Feature 2 / Feature 3 (kept null until those features land).
    scores: dict | None = None
    roadmap: list | None = None
