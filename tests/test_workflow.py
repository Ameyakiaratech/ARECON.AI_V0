"""End-to-end workflow with in-memory repositories and a scripted LLM.

Covers: Gate 0 storage -> parse -> index -> question generation (Gate 1) -> grounded answering
(redaction, retry, safe failure) -> Gate 3 summaries -> Gate 4 review and approval -> report.
"""

import asyncio
import io
from datetime import UTC, datetime

import openpyxl
import pytest

from app.core.errors import ConflictError, ValidationFailedError
from app.models.domain import (
    AnswerStatus,
    AnswerType,
    PatternProfile,
    QuestionSource,
    QuestionSpec,
    StoredFile,
    TenderDocument,
    TenderStatus,
)
from app.schemas.llm import Citation as LLMCitation
from app.schemas.review import AnswerCorrection
from app.services.answering import GroundedAnswerer
from app.services.audit import AuditService
from app.services.ingestion.file_vault import FileVault
from app.services.pipeline import TenderPipeline
from app.services.question_bank.generator import QuestionGenerator
from app.services.reporting.model import build_report_model
from app.services.reporting.output import OutputWriter
from app.services.reporting.render import render_html
from app.services.reporting.service import ReportService
from app.services.review import ReviewService
from app.services.security.broker import ReadOnlyTenderBroker
from app.services.summaries import SectionSummariser
from tests.fakes import (
    FakeAnswerRepo,
    FakeAuditRepo,
    FakeBankRepo,
    FakeChunkReadRepo,
    FakeChunkRepo,
    FakeGridFSBucket,
    FakeReportRepo,
    FakeStore,
    FakeSummaryRepo,
    FakeTenderQuestionRepo,
    FakeTenderRepo,
    ScriptedLLM,
    active_bank,
)

TENDER_ID = "tender-e2e-001"
EMAIL = "procurement@arecon.in"
SECTIONS = {
    "Bid Decision & Governance": ["3. Bid / No-Bid Decision Matrix"],
    "Financial Exposure & Cash Flow": ["5.1 Bid Security"],
    "Schedule & Mobilisation": ["6. Schedule"],
}


def _notice_xlsx() -> bytes:
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Notice"
    for row in [
        ["Bid Security", "The bid security is Rs 25,00,000 payable by 12/03/2026 to the Employer."],
        ["Bid Matrix", "Scope clarity carries the highest weighting with a raw score of 9."],
        ["Schedule", "The contract duration is 18 months from the date of award."],
        ["Contact", f"Queries to {EMAIL} during office hours only."],
    ]:
        sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


BANK = [
    QuestionSpec(
        question_id="D1-001",
        question="Which criterion carries the highest weighting in the matrix?",
        domain="Bid Decision & Governance",
        section="3. Bid / No-Bid Decision Matrix",
        answer_type=AnswerType.TEXT,
        source=QuestionSource.DATASET,
    ),
    QuestionSpec(
        question_id="D2-001",
        question="What is the bid security amount required for this tender?",
        domain="Financial Exposure & Cash Flow",
        section="5.1 Bid Security",
        answer_type=AnswerType.MONEY,
        source=QuestionSource.DATASET,
    ),
    QuestionSpec(
        question_id="D2-002",
        question="When is the bid security payable?",
        domain="Financial Exposure & Cash Flow",
        section="5.1 Bid Security",
        answer_type=AnswerType.DATE,
        source=QuestionSource.DATASET,
    ),
    QuestionSpec(
        question_id="D3-001",
        question="How many months is the contract duration?",
        domain="Schedule & Mobilisation",
        section="6. Schedule",
        answer_type=AnswerType.NUMBER,
        source=QuestionSource.DATASET,
    ),
]


class _Harness:
    def __init__(self, settings, tmp_path) -> None:  # noqa: ANN001
        self.settings = settings.model_copy(update={"generated_questions_per_domain": 1})
        self.store = FakeStore()
        self.bucket = FakeGridFSBucket()
        self.vault = FileVault(self.bucket, settings.file_encryption_key.get_secret_value())
        self.output_root = tmp_path / "output"
        self.settings_output = self.output_root
        self.llm = ScriptedLLM(SECTIONS)
        self.audit = AuditService(FakeAuditRepo(self.store))  # type: ignore[arg-type]
        self.broker = ReadOnlyTenderBroker(FakeChunkReadRepo(self.store))  # type: ignore[arg-type]

        vault_id = asyncio.run(
            self.vault.put("notice.xlsx", _notice_xlsx(), kind="tender_document", tender_id=TENDER_ID)
        )
        now = datetime.now(UTC)
        self.store.tenders[TENDER_ID] = TenderDocument(
            id=TENDER_ID,
            name="Mahad Colony Notice",
            status=TenderStatus.QUEUED,
            created_by="analyst1",
            created_at=now,
            updated_at=now,
            files=[
                StoredFile(
                    file_id="f1",
                    name="notice.xlsx",
                    extension="xlsx",
                    size_bytes=10,
                    sha256="0" * 64,
                    vault_id=vault_id,
                )
            ],
        )
        self.store.bank_questions = list(BANK)
        self.store.active_bank = active_bank(
            PatternProfile(
                structure={"sections_by_domain": SECTIONS},
                patterns=["one figure per question"],
                style_rules=["start with What or Which"],
                domain_focus={"Financial Exposure & Cash Flow": ["bid security", "retention"]},
            )
        )

        s = self.settings
        self.pipeline = TenderPipeline(
            settings=s,
            tenders=FakeTenderRepo(self.store),  # type: ignore[arg-type]
            chunks=FakeChunkRepo(self.store),  # type: ignore[arg-type]
            broker=self.broker,
            bank=FakeBankRepo(self.store),  # type: ignore[arg-type]
            tender_questions=FakeTenderQuestionRepo(self.store),  # type: ignore[arg-type]
            answers=FakeAnswerRepo(self.store),  # type: ignore[arg-type]
            summaries=FakeSummaryRepo(self.store),  # type: ignore[arg-type]
            vault=self.vault,
            gateway=self.llm,  # type: ignore[arg-type]
            answerer=GroundedAnswerer(gateway=self.llm, settings=s, audit=self.audit),  # type: ignore[arg-type]
            generator=QuestionGenerator(gateway=self.llm, settings=s),  # type: ignore[arg-type]
            summariser=SectionSummariser(gateway=self.llm, settings=s),  # type: ignore[arg-type]
            audit=self.audit,
        )
        self.review = ReviewService(
            tenders=FakeTenderRepo(self.store),  # type: ignore[arg-type]
            answers=FakeAnswerRepo(self.store),  # type: ignore[arg-type]
            summaries=FakeSummaryRepo(self.store),  # type: ignore[arg-type]
            broker=self.broker,
            settings=s,
            audit=self.audit,
        )
        self.reports = ReportService(
            tenders=FakeTenderRepo(self.store),  # type: ignore[arg-type]
            answers=FakeAnswerRepo(self.store),  # type: ignore[arg-type]
            summaries=FakeSummaryRepo(self.store),  # type: ignore[arg-type]
            reports=FakeReportRepo(self.store),  # type: ignore[arg-type]
            vault=self.vault,
            output=OutputWriter(self.output_root),
            settings=s,
            audit=self.audit,
        )


@pytest.fixture
def harness(settings, tmp_path):  # noqa: ANN001, ANN201
    return _Harness(settings, tmp_path)


def test_full_workflow_from_ingestion_to_review(harness):
    asyncio.run(harness.pipeline.run(TENDER_ID))
    store = harness.store

    tender = store.tenders[TENDER_ID]
    assert tender.status == TenderStatus.REVIEW, tender.error
    assert tender.question_bank_version == 1

    generated = store.tender_questions[TENDER_ID]
    assert len(generated) == 3  # one per domain in the locked bank
    assert all(q.source == QuestionSource.GENERATED for q in generated)

    answers = {a.question_id: a for a in store.answers.values() if a.tender_id == TENDER_ID}
    assert set(answers) == {q.question_id for q in BANK} | {q.question_id for q in generated}

    amount = answers["D2-001"]
    assert amount.status == AnswerStatus.VERIFIED
    assert amount.value is not None and "25,00,000" in amount.value
    assert amount.citations[0].document_name == "notice.xlsx"
    assert amount.citations[0].page == 1

    not_found = answers["D2-002"]
    assert not_found.status == AnswerStatus.NOT_FOUND
    assert not_found.flagged
    assert not_found.attempts == 2  # one automatic retry, then safe failure


def test_pii_is_masked_in_every_prompt_sent_to_the_llm(harness):
    asyncio.run(harness.pipeline.run(TENDER_ID))
    prompts = [e["payload"]["prompt"] for e in harness.store.audit if e["event"] == "llm.answer_attempt"]
    assert prompts, "answer attempts must be audited"
    assert all(EMAIL not in prompt for prompt in prompts)
    assert any("[[EMAIL_" in prompt for prompt in prompts)


def test_summaries_only_keep_facts_supported_by_verified_answers(harness):
    asyncio.run(harness.pipeline.run(TENDER_ID))
    summaries = {s.section: s for s in harness.store.summaries[TENDER_ID]}
    bid_security = summaries["5.1 Bid Security"]
    assert bid_security.sentences == ["The section records the evidence reviewed from the notice."]
    assert bid_security.removed_sentences == 1  # the invented "999 items" sentence


def test_gate4_blocks_approval_until_flagged_answers_are_reviewed(harness):
    asyncio.run(harness.pipeline.run(TENDER_ID))
    reviewer = "reviewer1"

    with pytest.raises(ConflictError, match="flagged answer"):
        asyncio.run(harness.review.approve(TENDER_ID, reviewer=reviewer))

    chunk = harness.store.chunks[TENDER_ID][0]
    correction = AnswerCorrection(
        value="12/03/2026",
        citations=[
            LLMCitation(chunk_id=chunk.chunk_id, page=1, quote="payable by 12/03/2026 to the Employer")
        ],
    )
    corrected = asyncio.run(harness.review.review_answer(TENDER_ID, "D2-002", correction, reviewer=reviewer))
    assert corrected.status == AnswerStatus.VERIFIED
    assert corrected.reviewer_corrected
    assert corrected.reviewed_by == reviewer

    approved = asyncio.run(harness.review.approve(TENDER_ID, reviewer=reviewer))
    assert approved.status == TenderStatus.APPROVED
    assert approved.approved_by == reviewer


def test_correction_with_unsupported_quote_is_rejected(harness):

    asyncio.run(harness.pipeline.run(TENDER_ID))
    chunk = harness.store.chunks[TENDER_ID][0]
    bad = AnswerCorrection(
        value="12/03/2026",
        citations=[LLMCitation(chunk_id=chunk.chunk_id, page=1, quote="this sentence is not in the notice")],
    )
    with pytest.raises(ValidationFailedError, match="grounding"):
        asyncio.run(harness.review.review_answer(TENDER_ID, "D2-002", bad, reviewer="reviewer1"))
    assert harness.store.answers[(TENDER_ID, "D2-002")].status == AnswerStatus.NOT_FOUND


def test_report_renders_only_after_approval_and_contains_sources(harness):
    asyncio.run(harness.pipeline.run(TENDER_ID))
    with pytest.raises(ConflictError, match="approved"):
        asyncio.run(harness.reports.render(TENDER_ID, "docx", actor="analyst1"))

    chunk = harness.store.chunks[TENDER_ID][0]
    correction = AnswerCorrection(
        value="12/03/2026",
        citations=[
            LLMCitation(chunk_id=chunk.chunk_id, page=1, quote="payable by 12/03/2026 to the Employer")
        ],
    )
    asyncio.run(harness.review.review_answer(TENDER_ID, "D2-002", correction, reviewer="reviewer1"))
    asyncio.run(harness.review.approve(TENDER_ID, reviewer="reviewer1"))

    artifact = asyncio.run(harness.reports.render(TENDER_ID, "docx", actor="analyst1"))
    assert artifact.content.startswith(b"PK")  # DOCX is a zip container
    assert artifact.media_type.endswith("wordprocessingml.document")
    assert artifact.filename.endswith("_report_v1.docx")
    assert len(artifact.sha256) == 64
    stored = harness.store.reports[-1]
    assert stored.format == "docx"
    ciphertext = harness.bucket.files[stored.vault_id]
    assert not ciphertext.startswith(b"PK")  # encrypted at rest in the database
    assert asyncio.run(harness.vault.get(stored.vault_id)) == artifact.content
    folder = harness.output_root / "Mahad Colony Notice"
    assert (folder / "report_v1.docx").read_bytes() == artifact.content
    assert (folder / "analysis_v1.xlsx").exists()
    assert (folder / "analysis_v1.json").exists()
    assert "Mahad Colony Notice" in harness.store.tenders[TENDER_ID].output_folder


def test_html_report_shows_citations_and_safe_failure_wording(harness):
    asyncio.run(harness.pipeline.run(TENDER_ID))
    answers = asyncio.run(FakeAnswerRepo(harness.store).list_for_tender(TENDER_ID))
    summaries = asyncio.run(FakeSummaryRepo(harness.store).list_for_tender(TENDER_ID))
    now = datetime.now(UTC)
    tender = harness.store.tenders[TENDER_ID].model_copy(
        update={"approved_by": "reviewer1", "approved_at": now}
    )
    model = build_report_model(tender=tender, answers=answers, summaries=summaries, generated_at=now)
    html = render_html(model, chart_png=None)
    assert "notice.xlsx, p. 1" in html
    assert "Not found in tender documents" in html
    dashboard = model.dashboard
    assert dashboard.total_questions == len(answers)
    assert dashboard.answered + dashboard.not_found == dashboard.total_questions
    assert "STRICTLY CONFIDENTIAL" in html
    assert "#1F3864" in html  # reference palette applied
    assert "3. 3." not in html  # source section numbers must not be prefixed twice
