from pydantic import BaseModel, Field


class CriterionContribution(BaseModel):
    key: str
    label: str  # localized
    value: float  # 0..100 (fraction * 100)
    weight: float  # relative weight within the sub-score
    contribution: float  # weight-normalised points added to the sub-score (0..100)
    present: bool  # was the underlying fact answered?
    evidence_facts: list[str] = []


class SubScore(BaseModel):
    key: str
    label: str  # localized
    value: float  # 0..100
    weight: float  # relative weight within the composite
    confidence: float  # 0..1 — fraction of criteria with data
    fundamental: bool = False
    criteria: list[CriterionContribution] = Field(default_factory=list)
    improvement: str | None = None  # localized action if this sub-score is weak


class ImprovementGuidance(BaseModel):
    subscore: str
    action: str  # localized


class CompositeScore(BaseModel):
    key: str
    label: str  # localized
    value: float  # 0..100
    level: str  # weak | moderate | strong
    confidence: float  # 0..1
    fundamental: bool = False
    subscores: list[SubScore] = Field(default_factory=list)
    justification: str  # localized plain-language explanation
    improvement: ImprovementGuidance | None = None
    delta: float | None = None  # change vs previous version (score evolution)


class Anomaly(BaseModel):
    id: str
    severity: str  # high | medium | low
    message: str  # localized


class ScoreBoard(BaseModel):
    composites: list[CompositeScore]
    overall: float  # 0..100
    overall_level: str
    overall_delta: float | None = None
    anomalies: list[Anomaly] = Field(default_factory=list)
