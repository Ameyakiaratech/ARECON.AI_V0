"""Strict output contracts for every LLM call. Anything that does not validate fails closed."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class Citation(BaseModel):
    """Citation exactly as the LLM returns it (document name is filled in by the application)."""

    chunk_id: UUID
    page: int = Field(ge=1)
    quote: str = Field(min_length=8, max_length=600)  # exact text copied from the excerpt


class Answer(BaseModel):
    question_id: str
    status: Literal["answered", "not_found"]
    value: str | None = None
    citations: list[Citation] = Field(default_factory=list)

    @model_validator(mode="after")
    def answered_needs_evidence(self) -> "Answer":
        if self.status == "answered" and (not self.value or not self.citations):
            raise ValueError("an answered question must have a value and at least one citation")
        if self.status == "not_found" and (self.value or self.citations):
            raise ValueError("a not_found answer must not carry a value or citations")
        return self


class PatternAnalysisOutput(BaseModel):
    patterns: list[str] = Field(default_factory=list, max_length=20)
    style_rules: list[str] = Field(default_factory=list, max_length=20)
    domain_focus: dict[str, list[str]] = Field(default_factory=dict)


class GeneratedCandidate(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    section: str = Field(min_length=1)
    answer_type: str = ""


class GeneratedQuestionsOutput(BaseModel):
    questions: list[GeneratedCandidate] = Field(default_factory=list)


class SummaryOutput(BaseModel):
    sentences: list[str] = Field(default_factory=list)
