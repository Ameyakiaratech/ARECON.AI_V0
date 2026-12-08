"""Question generation for one tender.

For each domain of the approved bank, the LLM sees the pattern profile, example questions and
the tender's most relevant excerpts (redacted and guarded), then proposes new questions. Every
candidate must pass Gate 1 before it is answered.
"""

import logging
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from app.core.config import Settings
from app.models.domain import PatternProfile, QuestionSource, QuestionSpec
from app.schemas.llm import GeneratedQuestionsOutput
from app.services.ai.gateway import CallBudget, LLMGateway
from app.services.ai.prompts import SYSTEM_GENERATE, generate_user_prompt
from app.services.question_bank.answer_types import resolve_answer_type
from app.services.question_bank.gate1 import evaluate_candidate
from app.services.security.broker import TenderIndex
from app.services.security.excerpts import build_excerpts
from app.services.security.redactor import Redactor

logger = logging.getLogger(__name__)
EXAMPLES_PER_DOMAIN = 6


@dataclass
class GenerationOutcome:
    accepted: list[QuestionSpec] = field(default_factory=list)
    rejected: list[dict[str, Any]] = field(default_factory=list)


class QuestionGenerator:
    def __init__(self, *, gateway: LLMGateway, settings: Settings) -> None:
        self._gateway = gateway
        self._settings = settings

    async def generate(
        self,
        *,
        tender_id: str,
        bank_questions: list[QuestionSpec],
        profile: PatternProfile,
        index: TenderIndex,
        budget: CallBudget,
    ) -> GenerationOutcome:
        outcome = GenerationOutcome()
        sections_by_domain: dict[str, list[str]] = profile.structure.get("sections_by_domain", {})  # type: ignore[assignment]
        existing_texts = [q.question for q in bank_questions]

        for domain_no, domain in enumerate(sorted(sections_by_domain), start=1):
            sections = sections_by_domain[domain]
            examples = [q.question for q in bank_questions if q.domain == domain][:EXAMPLES_PER_DOMAIN]
            excerpts = await self._domain_excerpts(domain, profile, index, budget)
            result = await self._gateway.complete_json(
                system=SYSTEM_GENERATE,
                user=generate_user_prompt(
                    domain=domain,
                    patterns=profile.patterns,
                    style_rules=profile.style_rules,
                    sections=sections,
                    examples=examples,
                    excerpts=excerpts,
                    count=self._settings.generated_questions_per_domain,
                ),
                budget=budget,
                purpose=f"generate:{domain}",
            )
            try:
                batch = GeneratedQuestionsOutput.model_validate(result.payload or {})
            except ValidationError:
                outcome.rejected.append({"domain": domain, "reason": "output failed its contract"})
                continue

            candidates = batch.questions[: self._settings.generated_questions_per_domain]
            vectors = (
                await self._gateway.embed([c.question for c in candidates], budget=budget, task="query")
                if candidates
                else []
            )
            for seq, (candidate, vector) in enumerate(zip(candidates, vectors, strict=True), start=1):
                check = evaluate_candidate(
                    question=candidate.question,
                    section=candidate.section,
                    allowed_sections=set(sections),
                    existing_questions=existing_texts,
                    answerability_score=index.best_score(vector),
                    min_answerability=self._settings.answerability_min_score,
                    duplicate_threshold=self._settings.duplicate_similarity,
                )
                if not check.accepted:
                    outcome.rejected.append(
                        {"domain": domain, "question": candidate.question, "reasons": check.reasons}
                    )
                    continue
                spec = QuestionSpec(
                    question_id=f"GEN-{domain_no:02d}-{seq:02d}",
                    question=candidate.question.strip(),
                    domain=domain,
                    section=candidate.section,
                    answer_type=resolve_answer_type(candidate.answer_type, candidate.question),
                    source=QuestionSource.GENERATED,
                )
                outcome.accepted.append(spec)
                existing_texts.append(spec.question)
        logger.info(
            "question generation finished",
            extra={"tender_id": tender_id},
        )
        return outcome

    async def _domain_excerpts(
        self, domain: str, profile: PatternProfile, index: TenderIndex, budget: CallBudget
    ) -> list[str]:
        keywords = profile.domain_focus.get(domain) or []
        query = " ; ".join([domain, *keywords])
        vector = (await self._gateway.embed([query], budget=budget, task="query"))[0]
        scored = index.search(vector, self._settings.retrieval_top_k)
        mapping: dict[str, str] = {}
        redactor = Redactor(self._settings.mask_client_names)
        excerpts = build_excerpts(
            scored,
            max_chars=self._settings.max_excerpt_chars,
            redactor=redactor,
            mapping=mapping,
        )
        return [e.render() for e in excerpts]
