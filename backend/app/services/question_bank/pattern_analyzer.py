"""Pattern analysis of the locked question bank.

Two parts: a deterministic structure summary (counts per domain, sections, answer types) and an
LLM description of the wording patterns, domain keywords and style rules. The result is stored
with the bank version and drives question generation for each tender.
"""

from collections import Counter, defaultdict
from typing import Any

from pydantic import ValidationError

from app.core.errors import LLMGatewayError, ValidationFailedError
from app.models.domain import PatternProfile, QuestionSpec
from app.schemas.llm import PatternAnalysisOutput
from app.services.ai.gateway import CallBudget, LLMGateway
from app.services.ai.prompts import SYSTEM_PATTERN, pattern_user_prompt

SAMPLES_PER_DOMAIN = 8


def structure_summary(questions: list[QuestionSpec]) -> dict[str, Any]:
    sections_by_domain: dict[str, set[str]] = defaultdict(set)
    for question in questions:
        sections_by_domain[question.domain].add(question.section)
    return {
        "question_count": len(questions),
        "domains": dict(Counter(q.domain for q in questions)),
        "answer_types": dict(Counter(q.answer_type.value for q in questions)),
        "sections_by_domain": {d: sorted(s) for d, s in sorted(sections_by_domain.items())},
    }


def samples_by_domain(
    questions: list[QuestionSpec], per_domain: int = SAMPLES_PER_DOMAIN
) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    for question in questions:
        grouped[question.domain].append(question.question)
    samples: dict[str, list[str]] = {}
    for domain, items in sorted(grouped.items()):
        step = max(1, len(items) // per_domain)
        samples[domain] = items[::step][:per_domain]
    return samples


def _as_text(item: object) -> str:
    """Small local models often wrap a pattern in an object; keep its readable text."""
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        for key in ("pattern", "description", "rule", "text", "name"):
            if isinstance(item.get(key), str):
                return item[key]
    return str(item)


def _normalise(payload: object) -> object:
    """Coerce a loosely formatted model reply into the strict contract (strings and string lists)."""
    if not isinstance(payload, dict):
        return payload
    domain_focus = payload.get("domain_focus") or {}
    return {
        "patterns": [_as_text(p) for p in payload.get("patterns") or []][:20],
        "style_rules": [_as_text(r) for r in payload.get("style_rules") or []][:20],
        "domain_focus": {
            str(domain): [_as_text(k) for k in (keywords if isinstance(keywords, list) else [keywords])][:8]
            for domain, keywords in (domain_focus.items() if isinstance(domain_focus, dict) else [])
        },
    }


class PatternAnalyzer:
    async def analyse(
        self, questions: list[QuestionSpec], *, gateway: LLMGateway, budget: CallBudget
    ) -> PatternProfile:
        structure = structure_summary(questions)
        result = await gateway.complete_json(
            system=SYSTEM_PATTERN,
            user=pattern_user_prompt(samples_by_domain(questions), structure),
            budget=budget,
            purpose="pattern_analysis",
        )
        if result.payload is None:
            raise LLMGatewayError("pattern analysis did not return valid JSON")
        try:
            output = PatternAnalysisOutput.model_validate(_normalise(result.payload))
        except ValidationError as exc:
            raise ValidationFailedError("pattern analysis output failed its contract") from exc
        return PatternProfile(
            structure=structure,
            patterns=output.patterns,
            style_rules=output.style_rules,
            domain_focus=output.domain_focus,
        )
