"""Gate 1 - question validation.

A question is accepted only if it maps to a report section, is specific, is not a duplicate, and
can be answered from the tender (retrieval score above threshold). Pure logic except the caller
supplies the answerability score.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from rapidfuzz import fuzz

MIN_WORDS = 6
QUESTION_STARTS = (
    "what", "which", "how", "when", "who", "where", "does", "do", "is", "are", "was", "were",
    "has", "have", "can", "will", "did", "by when",
)  # fmt: skip
VAGUE_TERMS = (
    "anything",
    "something",
    "tell me about",
    "any information",
    "everything",
    "in general",
)
WORD_RE = re.compile(r"\w+")
WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class CandidateCheck:
    question: str
    section: str
    answerability_score: float
    accepted: bool
    reasons: list[str] = field(default_factory=list)


def _normalise(text: str) -> str:
    return WHITESPACE_RE.sub(" ", text).strip().lower()


def check_wording(text: str) -> list[str]:
    reasons: list[str] = []
    lowered = _normalise(text)
    if len(WORD_RE.findall(text)) < MIN_WORDS:
        reasons.append("too short to be a specific question")
    if not (lowered.endswith("?") or lowered.startswith(QUESTION_STARTS)):
        reasons.append("not phrased as a question")
    if any(term in lowered for term in VAGUE_TERMS):
        reasons.append("too vague")
    if "[[" in text:
        reasons.append("contains a redaction placeholder")
    return reasons


def is_duplicate(text: str, existing: Iterable[str], threshold: float) -> bool:
    candidate = _normalise(text)
    return any(fuzz.ratio(candidate, _normalise(other)) / 100 >= threshold for other in existing)


def evaluate_candidate(
    *,
    question: str,
    section: str,
    allowed_sections: set[str],
    existing_questions: Iterable[str],
    answerability_score: float,
    min_answerability: float,
    duplicate_threshold: float,
) -> CandidateCheck:
    reasons: list[str] = []
    if section not in allowed_sections:
        reasons.append("section is not in the report schema")
    reasons.extend(check_wording(question))
    if is_duplicate(question, existing_questions, duplicate_threshold):
        reasons.append("duplicate of an existing question")
    if answerability_score < min_answerability:
        reasons.append(f"not answerable from this tender (best match {answerability_score:.2f})")
    return CandidateCheck(
        question=question,
        section=section,
        answerability_score=answerability_score,
        accepted=not reasons,
        reasons=reasons,
    )
