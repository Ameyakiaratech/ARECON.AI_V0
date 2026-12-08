"""Deterministic answer-type inference from question wording (used when the dataset has no type column)."""

import re

from app.models.domain import AnswerType

_RULES: tuple[tuple[re.Pattern[str], AnswerType], ...] = (
    (re.compile(r"\b(percent|percentage|%)"), AnswerType.PERCENTAGE),
    (re.compile(r"\b(date|deadline|by when|when)\b"), AnswerType.DATE),
    (re.compile(r"\b(how many|number of|count of)\b"), AnswerType.NUMBER),
    (re.compile(r"\b(lead time|duration|days?|months?|weeks?|period)\b"), AnswerType.DURATION),
    (
        re.compile(
            r"\b(amount|cost|value|price|exposure|retention|rs|crore|lakh|premium|penalty|bg|"
            r"guarantee|payment|budget|contribution|worth|cash)\b"
        ),
        AnswerType.MONEY,
    ),
    (re.compile(r"^(does|do|is|are|was|were|has|have|can|will|did)\b"), AnswerType.YES_NO),
)


def infer_answer_type(question: str) -> AnswerType:
    lowered = question.lower().strip()
    for pattern, answer_type in _RULES:
        if pattern.search(lowered):
            return answer_type
    return AnswerType.TEXT


def resolve_answer_type(raw: str, question: str) -> AnswerType:
    """Use the declared type when it is valid, otherwise infer it from the wording."""
    try:
        return AnswerType(raw.strip().lower())
    except ValueError:
        return infer_answer_type(question)
