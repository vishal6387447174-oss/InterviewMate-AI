"""Validated data crossing the coaching engine and provider boundaries."""
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field

Score = Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]


class InterviewQuestion(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    question: str = Field(min_length=1, max_length=3000)
    category: str
    topic: str | None = None
    difficulty: str
    expected_concepts: list[str] = Field(default_factory=list)
    testing: list[str] = Field(default_factory=list)
    framework: list[str] = Field(default_factory=list)
    hints: list[str] = Field(default_factory=list)


class ProviderEvaluation(BaseModel):
    """Only the provider-authored fields; provenance is set by our server."""
    model_config = ConfigDict(extra="forbid")
    score: Score
    technical_accuracy: Score
    relevance: Score
    clarity: Score
    structure: Score
    completeness: Score
    communication: Score
    strengths: list[str] = Field(min_length=1, max_length=5)
    improvements: list[str] = Field(min_length=1, max_length=5)
    follow_up_question: str | None


class AnswerEvaluation(ProviderEvaluation):
    source: str = "offline"
    communication_metrics: dict[str, Any] = Field(default_factory=dict)
    source_note: str = ""
    attempt_comparison: dict[str, Any] | None = None
