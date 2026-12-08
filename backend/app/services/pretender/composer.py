"""Report composition (workflow section 9.2).

The LLM receives only verified answers and derived indicators, and writes the narrative as JSON.
Every returned part is checked: numbers must come from the verified data, references must exist, and
bid advice is refused. A part that fails after one retry is replaced by template text built from the
verified figures, so the PDF is always produced.
"""

import re
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from app.models.pretender import AnswerStatus, FlagType
from app.services.ai.gateway import CallBudget, LLMGateway
from app.services.pretender.fact_check import numeric_tokens

MAX_HEADLINE_CHARS = 160
MAX_SUMMARY_CHARS = 700
MAX_NARRATIVE_CHARS = 700
MAX_FLAGS = 8
FORBIDDEN_ADVICE = re.compile(
    r"\b(should|must|recommend\w*|advis\w*|suggest\w*)\b[^.]{0,40}\b(bid|bidding|participat\w*|tender)\b"
    r"|\bno[- ]bid\b|\bgo[/ -]no[/ -]go\b|\bbid[/ ]no[- ]bid\b",
    re.IGNORECASE,
)

SYSTEM_COMPOSE = """You write the narrative of a pre-tender snapshot report from VERIFIED facts only.
Rules:
- Use only the facts provided. Do not add facts, numbers, dates, names or outside knowledge.
- Quote numbers and dates exactly as given in the facts.
- Never recommend or advise whether to bid or participate. The report is decision support only.
- Refer to facts by their id (for example PT-B01) in value_ref and refs. Never invent ids.
Return one JSON object and nothing else:
{"headline": string, "summary": string,
 "key_highlights": [{"label": string, "value_ref": string}],
 "sections": [{"id": string, "narrative": string}],
 "flags": [{"type": "risk" | "opportunity" | "missing", "text": string, "refs": [string]}]}"""


class KeyHighlight(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    value_ref: str


class SectionNarrative(BaseModel):
    id: str
    narrative: str = Field(min_length=1, max_length=MAX_NARRATIVE_CHARS)


class ComposedFlag(BaseModel):
    type: FlagType
    text: str = Field(min_length=1, max_length=240)
    refs: list[str] = Field(default_factory=list)


class ComposedContent(BaseModel):
    headline: str = Field(min_length=1, max_length=MAX_HEADLINE_CHARS)
    summary: str = Field(min_length=1, max_length=MAX_SUMMARY_CHARS)
    key_highlights: list[KeyHighlight] = Field(default_factory=list)
    sections: list[SectionNarrative] = Field(default_factory=list)
    flags: list[ComposedFlag] = Field(default_factory=list)


@dataclass(frozen=True)
class VerifiedFact:
    question_id: str
    section: str
    question: str
    value: str


@dataclass
class ComposeResult:
    content: ComposedContent
    composed_by: Literal["llm", "template"]
    rejected: list[str]


def verified_facts(outcomes: dict[str, Any], questions: dict[str, Any]) -> list[VerifiedFact]:
    facts = []
    for question_id, outcome in outcomes.items():
        if outcome.status == AnswerStatus.FOUND and outcome.value:
            question = questions[question_id]
            facts.append(VerifiedFact(question_id, question.section, question.question, outcome.value))
    return facts


def allowed_numbers(facts: list[VerifiedFact], indicator_text: list[str], counts: list[int]) -> set[str]:
    allowed: set[str] = set()
    for fact in facts:
        allowed.update(numeric_tokens(fact.value))
    for text in indicator_text:
        allowed.update(numeric_tokens(text))
    allowed.update(str(c) for c in counts)
    return allowed


def _text_pieces(content: ComposedContent) -> list[str]:
    pieces = [content.headline, content.summary]
    pieces += [s.narrative for s in content.sections]
    pieces += [f.text for f in content.flags]
    return pieces


def _numbers_supported(text: str, allowed: set[str]) -> bool:
    return all(token in allowed for token in numeric_tokens(text))


def validate_content(
    content: ComposedContent,
    *,
    fact_ids: set[str],
    indicator_ids: set[str],
    allowed: set[str],
    section_ids: set[str],
) -> list[str]:
    """Problems found in composed content. An empty list means it may be used."""
    problems: list[str] = []
    for piece in _text_pieces(content):
        if FORBIDDEN_ADVICE.search(piece):
            problems.append("contains bid or participation advice")
        if not _numbers_supported(piece, allowed):
            problems.append("contains a number that is not in the verified facts")
    for highlight in content.key_highlights:
        if highlight.value_ref not in fact_ids | indicator_ids:
            problems.append(f"highlight refers to an unknown fact {highlight.value_ref}")
    for flag in content.flags:
        if any(ref not in fact_ids | indicator_ids for ref in flag.refs):
            problems.append(f"flag refers to unknown facts {flag.refs}")
    for section in content.sections:
        if section.id not in section_ids:
            problems.append(f"narrative for unknown section {section.id}")
    return problems


def template_content(
    *,
    project_name: str,
    facts: list[VerifiedFact],
    outcomes: dict[str, Any],
    questions: dict[str, Any],
    indicators: dict[str, Any],
    urgent_days: int,
) -> ComposedContent:
    """Report text built only from the verified figures. Used when the LLM output fails the checks."""
    total = len(outcomes)
    found = len(facts)
    headline = f"{project_name}: {found} of {total} key facts found in the documents"
    summary = (
        f"The uploaded documents state {found} of {total} screening facts. Any fact that the documents "
        "do not state is shown as 'Not stated in documents' and is never estimated."
    )
    sections: list[SectionNarrative] = []
    by_section: dict[str, list[VerifiedFact]] = {}
    for fact in facts:
        by_section.setdefault(fact.section, []).append(fact)
    for section_name, section_facts in by_section.items():
        section_total = sum(1 for qid in outcomes if questions[qid].section == section_name)
        sections.append(
            SectionNarrative(
                id=section_name.split(".")[0],
                narrative=f"{len(section_facts)} of {section_total} facts in this section are stated.",
            )
        )
    highlights = [
        KeyHighlight(label=label, value_ref=ref)
        for label, ref in (
            ("Estimated project cost", "PT-B01"),
            ("Bid submission deadline", "PT-D05"),
            ("EMD / bid security", "PT-B04"),
        )
        if any(f.question_id == ref for f in facts)
    ]
    flags = _rule_flags(outcomes, indicators, urgent_days)
    return ComposedContent(
        headline=headline[:MAX_HEADLINE_CHARS],
        summary=summary,
        key_highlights=highlights,
        sections=sections,
        flags=flags[:MAX_FLAGS],
    )


def _rule_flags(outcomes: dict[str, Any], indicators: dict[str, Any], urgent_days: int) -> list[ComposedFlag]:
    flags: list[ComposedFlag] = []
    for question_id in ("PT-D05", "PT-B01", "PT-C04"):
        outcome = outcomes.get(question_id)
        if outcome is None or outcome.status != AnswerStatus.FOUND:
            label = {
                "PT-D05": "bid submission deadline",
                "PT-B01": "estimated cost",
                "PT-C04": "built-up area",
            }
            flags.append(
                ComposedFlag(
                    type=FlagType.MISSING,
                    text=f"The {label[question_id]} is not stated in the documents.",
                    refs=[question_id],
                )
            )
    deadline = indicators.get("days_to_bid_deadline")
    if deadline and deadline.get("urgent"):
        flags.append(
            ComposedFlag(
                type=FlagType.RISK,
                text=f"The bid deadline is within {urgent_days} days.",
                refs=["PT-D05"],
            )
        )
    for question_id, text in (
        ("PT-F01", "Onerous or unusual conditions are stated."),
        ("PT-F02", "Restrictions on bidding or sub-contracting are stated."),
        ("PT-F03", "Site constraints are stated."),
    ):
        outcome = outcomes.get(question_id)
        if outcome is not None and outcome.status == AnswerStatus.FOUND:
            flags.append(ComposedFlag(type=FlagType.RISK, text=text, refs=[question_id]))
    for question_id, outcome in outcomes.items():
        if outcome.status == AnswerStatus.CONFLICTING:
            flags.append(
                ComposedFlag(type=FlagType.RISK, text="Documents state different values.", refs=[question_id])
            )
        elif outcome.changed_from:
            flags.append(
                ComposedFlag(
                    type=FlagType.RISK, text="A corrigendum changed a stated value.", refs=[question_id]
                )
            )
    return flags


class ReportComposer:
    def __init__(self, gateway: LLMGateway) -> None:
        self._gateway = gateway

    async def compose(
        self,
        *,
        project_name: str,
        facts: list[VerifiedFact],
        outcomes: dict[str, Any],
        questions: dict[str, Any],
        indicators: dict[str, Any],
        indicator_text: list[str],
        urgent_days: int,
        budget: CallBudget,
    ) -> ComposeResult:
        fact_ids = {f.question_id for f in facts}
        indicator_ids = set(indicators)
        section_ids = {f.section.split(".")[0] for f in facts}
        allowed = allowed_numbers(facts, indicator_text, [len(outcomes), len(facts), len(section_ids)])
        payload = {
            "facts": [
                {"id": f.question_id, "section": f.section, "question": f.question, "value": f.value}
                for f in facts
            ],
            "indicators": indicator_text,
        }
        rejected: list[str] = []
        content: ComposedContent | None = None
        user = f"VERIFIED FACTS (JSON)\n{payload}"
        for attempt in range(2):
            result = await self._gateway.complete_json(
                system=SYSTEM_COMPOSE,
                user=user
                if attempt == 0
                else user + f"\nThe previous response was rejected: {rejected}. Fix it.",
                budget=budget,
                purpose=f"pretender:compose:{attempt + 1}",
            )
            try:
                candidate = ComposedContent.model_validate(result.payload)
            except (ValidationError, TypeError):
                rejected = ["response did not match the report schema"]
                continue
            problems = validate_content(
                candidate,
                fact_ids=fact_ids,
                indicator_ids=indicator_ids,
                allowed=allowed,
                section_ids=section_ids,
            )
            if not problems:
                content = candidate
                break
            rejected = problems

        template = template_content(
            project_name=project_name,
            facts=facts,
            outcomes=outcomes,
            questions=questions,
            indicators=indicators,
            urgent_days=urgent_days,
        )
        if content is None:
            return ComposeResult(content=template, composed_by="template", rejected=rejected)

        # Flags built by rules are always kept; the LLM's flags are added only when they passed the checks.
        rule_flags = _rule_flags(outcomes, indicators, urgent_days)
        merged_flags = (rule_flags + content.flags)[:MAX_FLAGS]
        content = content.model_copy(update={"flags": merged_flags})
        return ComposeResult(content=content, composed_by="llm", rejected=rejected)
