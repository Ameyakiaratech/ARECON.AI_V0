"""Grounding validator: the five checks of PDF section 7 applied to one LLM answer.

Only a result with ``passed=True`` may reach the verified answers. A ``not_found`` answer is
accepted as a result but is always flagged for the reviewer (safe failure).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from uuid import UUID

from app.models.domain import CheckOutcome, ChunkRecord, QuestionSpec
from app.schemas.llm import Answer
from app.services.grounding.rules import quote_matches, value_matches_type, values_match


@dataclass(frozen=True)
class EvidencePool:
    """Chunks that may be cited for one question. All of them belong to the current tender."""

    chunks: Mapping[UUID, ChunkRecord]
    corrigendum_ids: frozenset[UUID] = frozenset()


@dataclass(frozen=True)
class GroundingResult:
    checks: tuple[CheckOutcome, ...]
    flagged: bool = False
    flag_reason: str = ""
    passed: bool = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "passed", all(check.passed for check in self.checks))

    def failure_summary(self) -> str:
        return "; ".join(f"{c.name}: {c.reason}" for c in self.checks if not c.passed)


def validate_answer(
    answer: Answer, spec: QuestionSpec, pool: EvidencePool, quote_threshold: int
) -> GroundingResult:
    if answer.status == "not_found":
        checks = tuple(
            CheckOutcome(name=name, passed=True, reason="not_found")
            for name in ("schema", "citation", "quote", "values", "conflicts")
        )
        return GroundingResult(
            checks=checks,
            flagged=True,
            flag_reason="Not found in tender documents; reviewer to confirm",
        )

    value = answer.value or ""
    checks = (
        _check_schema(value, spec),
        _check_citations(answer, pool),
        _check_quotes(answer, pool, quote_threshold),
        _check_values(answer, value),
    )
    conflict, conflict_flag = _check_conflicts(answer, pool)
    return GroundingResult(
        checks=(*checks, conflict),
        flagged=conflict_flag is not None,
        flag_reason=conflict_flag or "",
    )


def _check_schema(value: str, spec: QuestionSpec) -> CheckOutcome:
    if value_matches_type(value, spec.answer_type):
        return CheckOutcome(name="schema", passed=True)
    return CheckOutcome(
        name="schema", passed=False, reason=f"value does not match answer type '{spec.answer_type}'"
    )


def _check_citations(answer: Answer, pool: EvidencePool) -> CheckOutcome:
    unknown = [str(c.chunk_id) for c in answer.citations if c.chunk_id not in pool.chunks]
    if unknown:
        return CheckOutcome(name="citation", passed=False, reason=f"unknown or foreign chunk ids: {unknown}")
    wrong_page = [
        f"{c.chunk_id} cited p.{c.page}, chunk is p.{pool.chunks[c.chunk_id].page}"
        for c in answer.citations
        if pool.chunks[c.chunk_id].page != c.page
    ]
    if wrong_page:
        return CheckOutcome(name="citation", passed=False, reason="; ".join(wrong_page))
    return CheckOutcome(name="citation", passed=True)


def _check_quotes(answer: Answer, pool: EvidencePool, threshold: int) -> CheckOutcome:
    failed = [
        str(c.chunk_id)
        for c in answer.citations
        if c.chunk_id in pool.chunks and not quote_matches(c.quote, pool.chunks[c.chunk_id].text, threshold)
    ]
    if failed:
        return CheckOutcome(name="quote", passed=False, reason=f"quote not found in chunk(s) {failed}")
    return CheckOutcome(name="quote", passed=True)


def _check_values(answer: Answer, value: str) -> CheckOutcome:
    quotes = [c.quote for c in answer.citations]
    if values_match(value, quotes):
        return CheckOutcome(name="values", passed=True)
    return CheckOutcome(name="values", passed=False, reason="numbers in value are not in the quotes")


def _check_conflicts(answer: Answer, pool: EvidencePool) -> tuple[CheckOutcome, str | None]:
    """Check 5: if a relevant corrigendum was retrieved, the answer must rely on it."""
    if not pool.corrigendum_ids:
        return CheckOutcome(name="conflicts", passed=True), None
    cited = {c.chunk_id for c in answer.citations}
    if cited & pool.corrigendum_ids:
        return (
            CheckOutcome(name="conflicts", passed=True, reason="latest corrigendum applied"),
            "Corrigendum applied; reviewer to confirm it supersedes the original",
        )
    return (
        CheckOutcome(
            name="conflicts",
            passed=False,
            reason="a relevant corrigendum was retrieved but not cited",
        ),
        None,
    )
