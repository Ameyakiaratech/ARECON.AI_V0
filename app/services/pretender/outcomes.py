"""Combining verified candidates into one outcome per question (workflow section 8.2).

Rules:
- Every document contributes at most one candidate (its best-scoring passage).
- One distinct value across documents: found.
- A corrigendum or addendum disagrees: the latest such document wins and the earlier value is kept as
  `changed_from`.
- Any other disagreement: conflicting, with every value shown with its source.
"""

import re
from dataclasses import dataclass, field

from app.models.pretender import AnswerStatus, CheckResult, PreCitation
from app.services.pretender.fact_check import CheckedAnswer, normalise_ws

AMENDMENT_RE = re.compile(r"corrigend|addend|amend", re.IGNORECASE)


@dataclass
class QuestionOutcome:
    question_id: str
    status: AnswerStatus
    value: str | None = None
    citations: list[PreCitation] = field(default_factory=list)
    checks: list[CheckResult] = field(default_factory=list)
    changed_from: str | None = None


def is_amendment(document: str) -> bool:
    return bool(AMENDMENT_RE.search(document))


def unique_citations(citations: list[PreCitation]) -> list[PreCitation]:
    seen: set[tuple[str, int, str]] = set()
    unique: list[PreCitation] = []
    for citation in citations:
        key = (citation.document, citation.page, citation.quote)
        if key not in seen:
            seen.add(key)
            unique.append(citation)
    return unique


def merge_outcomes(
    question_id: str, results: list[CheckedAnswer], document_order: dict[str, int]
) -> QuestionOutcome:
    found = [r for r in results if r.status == AnswerStatus.FOUND]
    checks = [check for r in results for check in r.checks][:20]
    if not found:
        return QuestionOutcome(question_id, AnswerStatus.NOT_STATED, checks=checks)

    distinct: dict[str, CheckedAnswer] = {}
    for result in found:
        distinct.setdefault(normalise_ws(result.value or "").lower(), result)
    if len(distinct) == 1:
        only = next(iter(distinct.values()))
        citations = unique_citations([c for r in found for c in r.citations])
        return QuestionOutcome(question_id, AnswerStatus.FOUND, only.value, citations, checks)

    amendments = [r for r in found if any(is_amendment(c.document) for c in r.citations)]
    if amendments:
        latest = max(amendments, key=lambda r: max(document_order.get(c.document, -1) for c in r.citations))
        superseded = [r.value for r in found if r is not latest and r.value and r.value != latest.value]
        return QuestionOutcome(
            question_id,
            AnswerStatus.FOUND,
            latest.value,
            unique_citations(latest.citations),
            checks,
            changed_from=" | ".join(dict.fromkeys(v for v in superseded if v)) or None,
        )

    values = list(dict.fromkeys(r.value for r in found if r.value))
    citations = unique_citations([c for r in found for c in r.citations])
    return QuestionOutcome(
        question_id,
        AnswerStatus.CONFLICTING,
        " | ".join(values),
        citations,
        checks
        + [CheckResult(name="conflict", passed=False, reason="different values in different documents")],
    )
