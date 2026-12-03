"""Deterministic answer extraction: rules choose the passage, code takes the value verbatim from it.

For each question:
1. Eligible sentences are those containing one of the question's phrases (rules.py).
2. For a typed question (money, date, percentage, duration, area, number) the value is the exact span
   of that type inside the sentence. Composite types (for example "Money + text") and text-like types
   take the whole sentence as the value.
3. Each document keeps its best-scoring sentence. Score = matching phrases + semantic similarity (nomic).
4. Each candidate is verified against the page text (fact_check.verify_candidate) and combined across
   documents (outcomes.merge_outcomes).

No model writes or changes any value here.
"""

import re
from dataclasses import dataclass

from app.models.pretender import AnswerStatus, CheckResult, PreQuestion
from app.services.pretender.fact_check import CheckedAnswer, verify_candidate
from app.services.pretender.index import PassageIndex, Sentence
from app.services.pretender.normalise import primary_kind
from app.services.pretender.outcomes import QuestionOutcome, merge_outcomes
from app.services.pretender.rules import phrases_for

MAX_VALUE_CHARS = 300
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*"
_TIME = r"(?:,?\s*\d{1,2}[:.]\d{2}\s*(?:hrs|hours|am|pm)?)?"
SPANS: dict[str, re.Pattern[str]] = {
    "money": re.compile(
        r"(?:(?:rs\.?|inr|₹)\s*\d[\d,]*(?:\.\d+)?(?:\s*/-)?(?:\s*(?:crores?|cr|lakhs?|lacs?|lakh)\b)?"
        r"|\d[\d,]*(?:\.\d+)?\s*(?:crores?|cr|lakhs?|lacs?|lakh)\b)",
        re.IGNORECASE,
    ),
    "date": re.compile(
        rf"(?:\b\d{{1,2}}(?:st|nd|rd|th)?\s+{_MONTH}\.?,?\s+\d{{4}}\b|\b\d{{1,2}}[/.\-]\d{{1,2}}[/.\-]\d{{4}}\b){_TIME}",
        re.IGNORECASE,
    ),
    "percentage": re.compile(r"\d+(?:\.\d+)?\s*(?:%|per\s*cent|percent)", re.IGNORECASE),
    "duration": re.compile(r"\d+(?:\.\d+)?\s*(?:days?|months?|years?|yrs?)\b", re.IGNORECASE),
    "area": re.compile(
        r"\d[\d,]*(?:\.\d+)?\s*(?:sq\.?\s*m(?:tr|trs|etres?|eters?)?|sqm|sq\.?\s*mt|square\s*met(?:er|re)s?"
        r"|sq\.?\s*ft|sft|sq\.?\s*feet|square\s*feet)",
        re.IGNORECASE,
    ),
    "number": re.compile(r"\b\d+\b"),
}
TEXT_SEMANTIC_MIN = 0.75  # text answers found by meaning alone need at least this similarity
TEXT_SEMANTIC_MARGIN = 0.04  # ...and must beat the next-best sentence by this much
TYPED_KINDS = {"money", "date", "percentage", "duration", "area", "number"}


def _is_composite(answer_type: str) -> bool:
    return "+" in answer_type or "(" in answer_type


MIN_TEXT_WORDS = 4  # a text answer shorter than this is a heading or a label, not an answer


def extract_value(answer_type: str, sentence: str, after: int = 0) -> str | None:
    """The value for one sentence, or None when the sentence has no value of the required type.

    For typed values the value must come after the question's label (position `after`), so a figure that
    belongs to something else in the sentence (for example "2% of estimated cost") is not taken.
    """
    kind = primary_kind(answer_type)
    if kind in TYPED_KINDS:
        match = SPANS[kind].search(sentence, after)
        if match is None:
            return None
        if _is_composite(answer_type):
            return sentence[:MAX_VALUE_CHARS].strip()
        return match.group(0).strip()
    # text, category, list and yes/no: the sentence itself is the answer, in the document's own words
    if len(sentence.split()) < MIN_TEXT_WORDS and not re.search(r"\d", sentence):
        return None  # a heading such as "Name of Work" or "Tender Reference No." is not an answer
    if re.search(r"\bif (any|applicable|required)\b", sentence, re.IGNORECASE):
        return None  # a conditional statement ("if any") does not say that something happened
    return sentence[:MAX_VALUE_CHARS].strip()


@dataclass(frozen=True)
class Candidate:
    sentence: Sentence
    value: str
    score: float
    phrase_hits: int


def _is_typed(question: PreQuestion) -> bool:
    return primary_kind(question.answer_type) in TYPED_KINDS


def _score(
    sentence: Sentence, question: PreQuestion, index: PassageIndex, phrases: tuple[str, ...]
) -> tuple[int, float] | None:
    """(phrase hits, similarity) for an eligible sentence, or None.

    Typed values (amounts, dates, durations, areas, numbers) need the question's phrase in the sentence,
    because meaning alone cannot tell which number belongs to which label. Text answers may also be found by
    meaning, but only at a high similarity (see TEXT_SEMANTIC_MIN).
    """
    low = sentence.text.lower()
    hits = sum(1 for phrase in phrases if phrase in low)
    similarity = index.similarity(sentence, question.id)
    if hits == 0 and (_is_typed(question) or similarity < TEXT_SEMANTIC_MIN):
        return None
    return hits, similarity


def answer_question(question: PreQuestion, index: PassageIndex) -> QuestionOutcome:
    phrases = phrases_for(question.id)
    per_document: dict[str, list[Candidate]] = {}
    for sentence in index.sentences:
        scored = _score(sentence, question, index, phrases)
        if scored is None:
            continue
        low = sentence.text.lower()
        label_ends = [low.find(p) + len(p) for p in phrases if p in low]
        label_end = min(label_ends) if label_ends else 0  # meaning-only matches have no label to follow
        value = extract_value(question.answer_type, sentence.text, label_end)
        if value is None:
            continue
        hits, similarity = scored
        per_document.setdefault(sentence.document, []).append(
            Candidate(sentence, value, hits + similarity, hits)
        )

    best_per_document: dict[str, Candidate] = {}
    for document, candidates in per_document.items():
        candidates.sort(key=lambda c: c.score, reverse=True)
        best = candidates[0]
        # A semantic-only match must clearly beat the next sentence, or it is not trusted.
        runner_up = candidates[1].score if len(candidates) > 1 else 0.0
        if best.phrase_hits == 0 and best.score - runner_up < TEXT_SEMANTIC_MARGIN:
            continue
        best_per_document[document] = best

    checked: list[CheckedAnswer] = []
    for candidate in best_per_document.values():
        verified = verify_candidate(
            question,
            value=candidate.value,
            quote=candidate.sentence.text,
            document=candidate.sentence.document,
            page=candidate.sentence.page,
            pages=index.pages,
            scanned=(candidate.sentence.document, candidate.sentence.page) in index.scanned,
        )
        checked.append(verified)

    if not checked:
        return QuestionOutcome(
            question.id,
            AnswerStatus.NOT_STATED,
            checks=[CheckResult(name="passage", passed=True, reason="no passage contains a matching value")],
        )
    return merge_outcomes(question.id, checked, index.document_order)


def answer_all(questions: list[PreQuestion], index: PassageIndex) -> dict[str, QuestionOutcome]:
    outcomes: dict[str, QuestionOutcome] = {}
    for question in questions:
        outcomes[question.id] = answer_question(question, index)
    return outcomes
