from typing import Any

from pydantic import BaseModel


class QuestionOption(BaseModel):
    value: str
    label: str  # already localized for the request locale


class NextQuestion(BaseModel):
    id: str
    dimension: str
    type: str  # single_choice|multi_choice|scale_1_5|number|bool|text
    text: str  # localized
    help: str | None = None  # localized
    options: list[QuestionOption] = []
    answered_count: int
    total_estimate: int


class AnswerSubmit(BaseModel):
    question_id: str
    value: Any


class AnswerAck(BaseModel):
    accepted: bool
    coverage: dict[str, float]  # per-dimension answered ratio
    completeness: float
    follow_up_hint: str | None = None  # optional LLM-suggested probe (localized)
    done: bool  # no more questions
