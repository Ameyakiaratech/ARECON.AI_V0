import asyncio
import io
import json
from dataclasses import dataclass, field
from typing import Any

import openpyxl
import pytest

from app.core.errors import ValidationFailedError
from app.models.domain import (
    AnswerRecord,
    AnswerStatus,
    AnswerType,
    ChunkRecord,
    DocumentKind,
    PatternProfile,
    QuestionSource,
    QuestionSpec,
)
from app.services.ai.gateway import CallBudget, LLMResult
from app.services.evaluation import GoldAnswer, evaluate, matches_expected
from app.services.question_bank.answer_types import infer_answer_type, resolve_answer_type
from app.services.question_bank.gate1 import check_wording, evaluate_candidate, is_duplicate
from app.services.question_bank.generator import QuestionGenerator
from app.services.question_bank.importer import parse_question_workbook
from app.services.question_bank.pattern_analyzer import samples_by_domain, structure_summary
from app.services.security.broker import TenderIndex

HEADERS = [
    "ID",
    "Domain",
    "Question",
    "Section / Clause (as stated in report)",
    "Page - Report.pdf (3 pp)",
]


def _workbook(rows: list[list[Any]], headers: list[str] = HEADERS) -> bytes:
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Questions"
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def test_importer_parses_questions_sections_and_reference_pages():
    data = _workbook([["D1-001", "Bid Decision", "What is the bid security amount?", "3. Matrix", 7]])
    bank = parse_question_workbook(data)
    assert len(bank.questions) == 1
    assert bank.questions[0].question_id == "D1-001"
    assert bank.questions[0].answer_type == AnswerType.MONEY
    assert bank.reference_pages["D1-001"] == {"Report.pdf (3 pp)": 7}


def test_importer_reports_duplicate_ids_and_missing_cells():
    data = _workbook(
        [
            ["D1-001", "Bid", "What is the amount?", "3. Matrix", 1],
            ["D1-001", "Bid", "What is the date?", "3. Matrix", 2],
            ["D1-002", "", "What is the rating?", "3. Matrix", 3],
        ]
    )
    with pytest.raises(ValidationFailedError) as raised:
        parse_question_workbook(data)
    errors = raised.value.details["errors"]
    assert any("duplicate ID D1-001" in e for e in errors)
    assert any("missing Domain" in e for e in errors)


def test_importer_rejects_missing_required_columns():
    data = _workbook([["x"]], headers=["ID", "Question"])
    with pytest.raises(ValidationFailedError, match="missing columns"):
        parse_question_workbook(data)


def test_real_question_dataset_imports_cleanly(dataset_path):
    bank = parse_question_workbook(dataset_path.read_bytes())
    assert len(bank.questions) == 405
    assert len({q.domain for q in bank.questions}) == 8
    assert len({q.question_id for q in bank.questions}) == 405
    assert all(q.source == QuestionSource.DATASET for q in bank.questions)


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("What percentage does the raw score represent?", AnswerType.PERCENTAGE),
        ("What is the cumulative retention locked over the project life?", AnswerType.MONEY),
        ("What lead time applies to lifts and elevators?", AnswerType.DURATION),
        ("When is the deadline for submission?", AnswerType.DATE),
        ("How many blocks are proposed?", AnswerType.NUMBER),
        ("Does the report quantify the premium amount?", AnswerType.MONEY),
        ("Is the contract lump sum?", AnswerType.YES_NO),
        ("Which criterion carries the highest weighting?", AnswerType.TEXT),
    ],
)
def test_answer_type_inference(question, expected):
    assert infer_answer_type(question) == expected


def test_declared_answer_type_wins_when_valid():
    assert resolve_answer_type("date", "Which brand?") == AnswerType.DATE
    assert resolve_answer_type("bogus", "How many blocks?") == AnswerType.NUMBER


def test_gate1_wording_rules():
    assert check_wording("What is the bid security amount required for this tender?") == []
    assert "too short to be a specific question" in check_wording("Bid amount?")
    assert "not phrased as a question" in check_wording("Describe the bid security arrangement in detail")
    assert "too vague" in check_wording("Tell me something about the bid security arrangements?")
    assert "contains a redaction placeholder" in check_wording("Who is [[EMAIL_1]] for bid queries?")


def test_gate1_duplicate_detection_is_near_identical_match():
    existing = ["What is the bid security amount required for this tender?"]
    assert is_duplicate("What is the bid security amount required for this tender ?", existing, 0.85)
    assert not is_duplicate("Which bank issues the performance guarantee?", existing, 0.85)


def test_gate1_evaluate_candidate_combines_all_checks():
    accepted = evaluate_candidate(
        question="What is the defect liability period in months?",
        section="7. Contract",
        allowed_sections={"7. Contract"},
        existing_questions=["What is the bid security amount?"],
        answerability_score=0.6,
        min_answerability=0.25,
        duplicate_threshold=0.85,
    )
    assert accepted.accepted

    rejected = evaluate_candidate(
        question="What is the defect liability period in months?",
        section="9. Unknown",
        allowed_sections={"7. Contract"},
        existing_questions=[],
        answerability_score=0.1,
        min_answerability=0.25,
        duplicate_threshold=0.85,
    )
    assert not rejected.accepted
    assert "section is not in the report schema" in rejected.reasons
    assert any("not answerable" in r for r in rejected.reasons)


def test_structure_and_samples_describe_the_bank():
    questions = [
        QuestionSpec(
            question_id=f"D1-{i:03d}",
            question=f"What is fact number {i} in the bid matrix?",
            domain="Bid" if i % 2 else "Finance",
            section="3. Matrix" if i % 3 else "5. Money",
            answer_type=AnswerType.TEXT,
            source=QuestionSource.DATASET,
        )
        for i in range(1, 21)
    ]
    structure = structure_summary(questions)
    assert structure["question_count"] == 20
    assert structure["sections_by_domain"]["Bid"] == ["3. Matrix", "5. Money"]
    assert structure["answer_types"] == {"text": 20}
    samples = samples_by_domain(questions, per_domain=4)
    assert set(samples) == {"Bid", "Finance"}
    assert len(samples["Bid"]) <= 4


def test_evaluation_scores_numbers_and_text():
    assert matches_expected("25,00,000", "Rs 25,00,000 payable")
    assert not matches_expected("25 lakh", "Rs 30 lakh")
    assert matches_expected("Mahad Colony", "Issued by Mahad Colony Board")


def test_evaluation_report_counts_missing_and_not_found():
    answer = AnswerRecord(
        tender_id="T1",
        question_id="D1-001",
        question="q",
        domain="d",
        section="s",
        answer_type=AnswerType.MONEY,
        source=QuestionSource.DATASET,
        status=AnswerStatus.VERIFIED,
        value="Rs 25,00,000",
    )
    not_found = answer.model_copy(
        update={"question_id": "D1-002", "status": AnswerStatus.NOT_FOUND, "value": None}
    )
    report = evaluate(
        [answer, not_found],
        [GoldAnswer("D1-001", "25,00,000"), GoldAnswer("D1-002", "5%"), GoldAnswer("D1-003", "x")],
    )
    assert report.total == 3
    assert report.correct == 1
    assert report.not_found == 1
    assert report.missing == 1
    assert report.accuracy == pytest.approx(1 / 3)


@dataclass
class _ScriptedGateway:
    """Scripted gateway: JSON per call, and deterministic vectors for embeddings."""

    responses: list[Any]
    prompts: list[str] = field(default_factory=list)

    async def complete_json(self, *, system: str, user: str, budget: CallBudget, purpose: str) -> LLMResult:
        budget.consume()
        self.prompts.append(user)
        payload = self.responses.pop(0)
        return LLMResult(payload=payload, raw=json.dumps(payload), prompt_tokens=0, completion_tokens=0)

    async def embed(
        self, texts: list[str], *, budget: CallBudget, task: str = "document"
    ) -> list[list[float]]:
        for _ in texts:
            budget.consume()
        return [[1.0, 0.0] for _ in texts]


def test_generator_keeps_only_candidates_that_pass_gate1(settings):
    profile = PatternProfile(
        structure={"sections_by_domain": {"Financial Exposure": ["5.1 Bid Security", "5.2 Retention"]}},
        patterns=["Asks for one specific figure per question"],
        style_rules=["Start with What or Which"],
        domain_focus={"Financial Exposure": ["security", "retention"]},
    )
    bank = [
        QuestionSpec(
            question_id="D2-001",
            question="What bid security percentage applies to the estimated cost?",
            domain="Financial Exposure",
            section="5.1 Bid Security",
            answer_type=AnswerType.PERCENTAGE,
            source=QuestionSource.DATASET,
        )
    ]
    chunk = ChunkRecord(
        tender_id="T1",
        chunk_id="00000000-0000-4000-8000-000000000001",
        document_name="RFP.pdf",
        document_kind=DocumentKind.ORIGINAL,
        page=2,
        text="Retention is held at ten percent of each running bill.",
        embedding=[1.0, 0.0],
    )
    gateway = _ScriptedGateway(
        responses=[
            {
                "questions": [
                    {
                        "question": "What retention percentage is held from each running bill?",
                        "section": "5.2 Retention",
                        "answer_type": "percentage",
                    },
                    {
                        "question": "What bid security percentage applies to the estimated cost?",
                        "section": "5.1 Bid Security",
                        "answer_type": "percentage",
                    },
                    {
                        "question": "Tell me something about retention?",
                        "section": "5.2 Retention",
                        "answer_type": "text",
                    },
                    {
                        "question": "What is the retention release date after completion?",
                        "section": "9.9 Not in schema",
                        "answer_type": "date",
                    },
                ]
            }
        ]
    )
    four_per_domain = settings.model_copy(update={"generated_questions_per_domain": 4})
    generator = QuestionGenerator(gateway=gateway, settings=four_per_domain)  # type: ignore[arg-type]
    outcome = asyncio.run(
        generator.generate(
            tender_id="T1",
            bank_questions=bank,
            profile=profile,
            index=TenderIndex([chunk]),
            budget=CallBudget(100),
        )
    )
    assert [q.question_id for q in outcome.accepted] == ["GEN-01-01"]
    assert outcome.accepted[0].source == QuestionSource.GENERATED
    assert outcome.accepted[0].answer_type == AnswerType.PERCENTAGE
    assert len(outcome.rejected) == 3
    assert any("duplicate" in " ".join(r["reasons"]) for r in outcome.rejected)
    assert any("section is not in the report schema" in r["reasons"] for r in outcome.rejected)


def test_generator_budget_is_shared_and_enforced(settings):
    from app.core.errors import BudgetExceededError

    profile = PatternProfile(structure={"sections_by_domain": {"D": ["S"]}})
    gateway = _ScriptedGateway(responses=[{"questions": []}])
    generator = QuestionGenerator(gateway=gateway, settings=settings)  # type: ignore[arg-type]
    with pytest.raises(BudgetExceededError):
        asyncio.run(
            generator.generate(
                tender_id="T1",
                bank_questions=[],
                profile=profile,
                index=TenderIndex([]),
                budget=CallBudget(0),
            )
        )
