"""Reviewer request bodies (Gate 4)."""

from pydantic import BaseModel, Field

from app.schemas.llm import Citation as LLMCitation


class AnswerCorrection(BaseModel):
    """A reviewer action on one answer.

    Corrections must carry a value and citations that re-pass the grounding checks.
    """

    value: str | None = Field(default=None, max_length=1000)
    citations: list[LLMCitation] = Field(default_factory=list, max_length=10)
    excluded: bool | None = None
    confirmed: bool = False
