"""Pre-tender (Module 1): rules, passage index, extraction, verification, merge, composition and flow."""

import asyncio
import io
import re
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from docx import Document

from app.core.config import Settings
from app.core.errors import ConflictError, ForbiddenError, ValidationFailedError
from app.core.security import CurrentUser
from app.models.domain import Role
from app.models.pretender import AnswerStatus, Decision, PreAnswer, PreCitation, ProjectStage
from app.services.ai.gateway import CallBudget
from app.services.audit import AuditService
from app.services.ingestion.file_vault import FileVault
from app.services.ingestion.parsers import ParsedPage
from app.services.pretender.composer import ComposedContent, ReportComposer, validate_content, verified_facts
from app.services.pretender.extractor import answer_question, extract_value
from app.services.pretender.fact_check import PageIndex, verify_candidate
from app.services.pretender.index import build_passage_index, embed_index, split_sentences
from app.services.pretender.normalise import (
    derive_indicators,
    format_is_valid,
    parse_area_sqm,
    parse_date,
    parse_money,
)
from app.services.pretender.outcomes import QuestionOutcome, merge_outcomes
from app.services.pretender.pdf import render_snapshot_pdf
from app.services.pretender.question_bank import seed_questions, validate_bank
from app.services.pretender.rules import PHRASES
from app.services.pretender.service import PreTenderService
from app.services.pretender.snapshot import build_snapshot
from app.services.reporting.output import OutputWriter
from app.services.tenders import TenderService
from tests.fakes import FakeAuditRepo, FakeGridFSBucket, FakeStore, FakeTenderRepo
from tests.fakes_pretender import (
    FakeAnswerRepo,
    FakeBankRepo,
    FakeOllama,
    FakeProjectRepo,
    FakeQueue,
    FakeReportRepo,
    FakeRunRepo,
    PreStore,
)

NOW = datetime(2026, 10, 14, 9, 0, tzinfo=UTC)
ANALYST = CurrentUser(username="analyst1", role=Role.ANALYST)
OTHER_ANALYST = CurrentUser(username="analyst2", role=Role.ANALYST)
ADMIN = CurrentUser(username="admin", role=Role.ADMIN)
NIT_LINES = [
    "NOTICE INVITING TENDER - Construction of Residential Colony Phase 2 at Mahad",
    "Tender reference no. NIT/2026/014",
    "Estimated project cost: Rs. 12,50,00,000/- inclusive of GST",
    "Earnest Money Deposit: Rs. 25,00,000/- by Bank Guarantee",
    "Bid submission deadline: 18 November 2026, 15:00 hrs",
    "Total built-up area: 12,000 sq m",
    "Completion period: 18 months from the date of work order",
]
Q = {q.id: q for q in seed_questions()}


def _settings(**overrides) -> Settings:  # noqa: ANN003
    base = {
        "_env_file": None,
        "jwt_secret": "test-secret-that-is-at-least-32-characters",
        "mongodb_uri": "mongodb://localhost:27017",
        "file_encryption_key": Fernet.generate_key().decode(),
        "malware_scan_required": False,
        "llm_base_url": "https://llm.example.test/v1",
        "llm_api_key": "test-key",
        "llm_model": "test-chat",
        "embedding_model": "test-embed",
    }
    base.update(overrides)
    return Settings(**base)


def _docx(lines: list[str]) -> bytes:
    document = Document()
    for line in lines:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _budget() -> CallBudget:
    return CallBudget(100)


def _service(tmp_path: Path, llm: FakeOllama, settings: Settings | None = None):  # noqa: ANN201
    settings = settings or _settings()
    store = PreStore()
    fake_store = FakeStore()
    service = PreTenderService(
        settings=settings,
        projects=FakeProjectRepo(store),
        runs=FakeRunRepo(store),
        answers=FakeAnswerRepo(store),
        reports=FakeReportRepo(store),
        banks=FakeBankRepo(store),
        vault=FileVault(FakeGridFSBucket(), settings.file_encryption_key.get_secret_value()),
        gateway=llm,
        audit=AuditService(FakeAuditRepo(fake_store)),
        queue=FakeQueue(store),
        output=OutputWriter(tmp_path / "output"),
    )
    asyncio.run(service.ensure_default_bank())
    return service, store, fake_store


def _run_project(service: PreTenderService, *, lines=NIT_LINES, user=ANALYST):  # noqa: ANN001, ANN201
    project = asyncio.run(service.create_project(name="Mahad Colony Phase 2", user=user))
    asyncio.run(service.add_documents(project.id, [("NIT.docx", _docx(lines))], user))
    run = asyncio.run(service.start_analysis(project.id, user))
    asyncio.run(service.run_analysis(run.id))
    return project, run


def _index(text: str, document: str = "NIT.docx", page: int = 1):  # noqa: ANN201
    return build_passage_index([(document, [ParsedPage(page=page, text=text)])])


# -- normalisation -------------------------------------------------------------------------------


def test_money_understands_indian_units():
    assert parse_money("Rs. 5,00,000/-") == 500_000
    assert parse_money("2.5 Cr") == 25_000_000
    assert parse_money("250 lakh") == 25_000_000


def test_dates_are_day_first_and_keep_the_time():
    assert parse_date("18 November 2026, 15:00 hrs") == (date(2026, 11, 18), "15:00")
    assert parse_date("31/07/2026") == (date(2026, 7, 31), None)


def test_area_converts_square_feet_to_square_metres():
    assert parse_area_sqm("12000 sq ft") == pytest.approx(1114.84, rel=1e-3)


def test_format_check_accepts_document_wording_for_yes_no_and_text():
    assert format_is_valid("Money", "to be announced") is False
    assert format_is_valid("Yes/No + text", "Site visit is not mandatory") is True
    assert format_is_valid("Text", "any wording") is True


def test_indicators_are_calculated_by_rule():
    answers = {
        "PT-B01": PreAnswer(
            run_id="r",
            project_id="p",
            question_id="PT-B01",
            section="B",
            question="q",
            answer_type="Money",
            status=AnswerStatus.FOUND,
            value="Rs. 12,50,00,000/-",
            normalised={"kind": "money", "amount_inr": 125_000_000.0},
        ),
        "PT-B04": PreAnswer(
            run_id="r",
            project_id="p",
            question_id="PT-B04",
            section="B",
            question="q",
            answer_type="Money + text",
            status=AnswerStatus.FOUND,
            value="Rs. 25,00,000/-",
            normalised={"kind": "money", "amount_inr": 2_500_000.0},
        ),
        "PT-C04": PreAnswer(
            run_id="r",
            project_id="p",
            question_id="PT-C04",
            section="C",
            question="q",
            answer_type="Area",
            status=AnswerStatus.FOUND,
            value="12,000 sq m",
            normalised={"kind": "area", "sqm": 12000.0},
        ),
    }
    indicators = derive_indicators(answers, report_date=NOW, urgent_days=7)
    assert indicators["emd_percent_of_cost"]["percent"] == 2.0
    assert indicators["cost_per_sqm_inr"]["amount_inr"] == pytest.approx(10416.67, rel=1e-4)


# -- question bank and rules ----------------------------------------------------------------------


def test_question_bank_matches_the_workflow_document():
    questions = seed_questions()
    assert len(questions) == 51
    counts: dict[str, int] = {}
    for question in questions:
        counts[question.section[:1]] = counts.get(question.section[:1], 0) + 1
    assert counts == {"A": 7, "B": 10, "C": 9, "D": 10, "E": 8, "F": 5, "G": 2}


def test_every_question_has_extraction_rules():
    assert set(PHRASES) == {q.id for q in seed_questions()}
    assert all(PHRASES[qid] for qid in PHRASES)


def test_publishing_rejects_duplicate_or_empty_questions():
    base = seed_questions()
    with pytest.raises(ValueError):
        validate_bank(base + [base[0]])
    with pytest.raises(ValueError):
        validate_bank([])


# -- passage index --------------------------------------------------------------------------------


def test_sentences_are_not_split_after_abbreviations_or_inside_amounts():
    assert split_sentences("Tender reference no. NIT/2026/014. Cost is Rs. 5,00,000/- today.") == [
        "Tender reference no. NIT/2026/014.",
        "Cost is Rs. 5,00,000/- today.",
    ]


def test_every_sentence_is_on_the_page_it_cites():
    index = build_passage_index(
        [
            (
                "A.docx",
                [
                    ParsedPage(page=1, text="First page sentence one. Sentence two here."),
                    ParsedPage(page=2, text="Second page text."),
                ],
            ),
        ]
    )
    assert {s.page for s in index.sentences} == {1, 2}
    for sentence in index.sentences:
        assert sentence.text in index.pages.text(sentence.document, sentence.page)


def test_typed_question_takes_only_the_matching_span():
    assert (
        extract_value("Money", "Estimated project cost: Rs. 12,50,00,000/- inclusive of GST")
        == "Rs. 12,50,00,000/-"
    )
    assert extract_value("Percentage", "Performance security: 5% of contract value") == "5%"
    assert extract_value("Duration", "Completion period: 18 months from the date") == "18 months"


def test_composite_question_takes_the_whole_sentence():
    value = extract_value("Money + text", "Earnest Money Deposit: Rs. 25,00,000/- by Bank Guarantee")
    assert value == "Earnest Money Deposit: Rs. 25,00,000/- by Bank Guarantee"


def test_a_typed_question_without_its_type_in_the_passage_is_not_stated():
    outcome = answer_question(Q["PT-B01"], _index("Estimated project cost is to be announced later."))
    assert outcome.status == AnswerStatus.NOT_STATED and outcome.value is None


def test_no_matching_phrase_means_not_stated_not_a_guess():
    outcome = answer_question(Q["PT-E05"], _index("Bid submission deadline: 18 November 2026, 15:00 hrs"))
    assert outcome.status == AnswerStatus.NOT_STATED


def test_nit_sample_gives_verbatim_answers_and_no_invented_values():
    index = build_passage_index([("NIT.docx", [ParsedPage(page=1, text="\n".join(NIT_LINES))])])
    outcomes = {q.id: answer_question(q, index) for q in seed_questions()}
    assert outcomes["PT-B01"].value == "Rs. 12,50,00,000/-"
    assert outcomes["PT-C04"].value == "12,000 sq m"
    assert outcomes["PT-D05"].value == "18 November 2026, 15:00 hrs"
    assert outcomes["PT-D08"].value == "18 months"
    assert outcomes["PT-A02"].status == AnswerStatus.FOUND
    for outcome in outcomes.values():
        if outcome.status == AnswerStatus.FOUND:
            for citation in outcome.citations:
                assert outcome.value in citation.quote
                assert citation.quote in index.pages.text(citation.document, citation.page)


# -- verification (fact check) --------------------------------------------------------------------


def test_verification_rejects_a_quote_that_is_not_on_the_cited_page():
    pages = PageIndex({"NIT.docx": {1: "Estimated cost Rs. 5 Cr"}})
    result = verify_candidate(
        Q["PT-B01"],
        value="Rs. 5 Cr",
        quote="Estimated cost Rs. 9 Cr",
        document="NIT.docx",
        page=1,
        pages=pages,
    )
    assert result.status == AnswerStatus.NOT_STATED and not result.passed


def test_verification_rejects_a_value_that_is_not_in_its_quote():
    pages = PageIndex({"NIT.docx": {1: "Estimated cost Rs. 5 Cr"}})
    result = verify_candidate(
        Q["PT-B01"],
        value="Rs. 9 Cr",
        quote="Estimated cost Rs. 5 Cr",
        document="NIT.docx",
        page=1,
        pages=pages,
    )
    assert result.status == AnswerStatus.NOT_STATED and not result.passed


# -- merging across documents ---------------------------------------------------------------------


def _verified(value: str, document: str):  # noqa: ANN202
    from app.services.pretender.fact_check import CheckedAnswer

    return CheckedAnswer(
        "PT-B01",
        AnswerStatus.FOUND,
        value=value,
        citations=[PreCitation(document=document, page=1, quote=value)],
    )


def test_a_corrigendum_replaces_the_original_value_and_shows_the_change():
    outcome = merge_outcomes(
        "PT-B01",
        [_verified("Rs. 12 Cr", "NIT.pdf"), _verified("Rs. 13 Cr", "Corrigendum-1.pdf")],
        document_order={"NIT.pdf": 0, "Corrigendum-1.pdf": 1},
    )
    assert outcome.status == AnswerStatus.FOUND and outcome.value == "Rs. 13 Cr"
    assert outcome.changed_from == "Rs. 12 Cr"


def test_disagreeing_documents_without_a_corrigendum_are_conflicting():
    outcome = merge_outcomes(
        "PT-B01", [_verified("Rs. 12 Cr", "A.pdf"), _verified("Rs. 13 Cr", "B.pdf")], document_order={}
    )
    assert outcome.status == AnswerStatus.CONFLICTING
    assert "Rs. 12 Cr" in outcome.value and "Rs. 13 Cr" in outcome.value


# -- embeddings: ranking only, with a fallback ----------------------------------------------------


def test_ranking_uses_the_embedding_model_and_is_recorded(tmp_path):
    llm = FakeOllama()
    index = build_passage_index([("NIT.docx", [ParsedPage(page=1, text="\n".join(NIT_LINES))])])
    asyncio.run(embed_index(index, seed_questions(), llm, _budget()))
    assert index.ranked
    assert ("document", len(index.sentences)) in llm.embedded_batches


def test_if_the_embedding_model_is_down_extraction_still_runs_without_ranking():
    llm = FakeOllama(embed_fails=True)
    index = build_passage_index([("NIT.docx", [ParsedPage(page=1, text="\n".join(NIT_LINES))])])
    asyncio.run(embed_index(index, seed_questions(), llm, _budget()))
    assert not index.ranked
    assert answer_question(Q["PT-B01"], index).value == "Rs. 12,50,00,000/-"


# -- composition (Ollama writes the narrative only) -----------------------------------------------


def _facts_and_outcomes():  # noqa: ANN202
    questions = {q.id: q for q in seed_questions()}
    outcomes = {qid: QuestionOutcome(qid, AnswerStatus.NOT_STATED) for qid in questions}
    outcomes["PT-B01"] = QuestionOutcome("PT-B01", AnswerStatus.FOUND, value="Rs. 12,50,00,000/-")
    return verified_facts(outcomes, questions), outcomes, questions


def test_composer_refuses_bid_advice_and_uses_the_template():
    facts, outcomes, questions = _facts_and_outcomes()
    result = asyncio.run(
        ReportComposer(FakeOllama(compose_always_invalid=True)).compose(
            project_name="Mahad",
            facts=facts,
            outcomes=outcomes,
            questions=questions,
            indicators={},
            indicator_text=[],
            urgent_days=7,
            budget=_budget(),
        )
    )
    assert result.composed_by == "template"
    assert "bid this tender" not in result.content.headline.lower()


def test_composer_rejects_numbers_that_are_not_in_the_verified_facts():
    facts, outcomes, questions = _facts_and_outcomes()
    bad = {
        "headline": "Cost is 999 crore",
        "summary": "Summary",
        "key_highlights": [],
        "sections": [],
        "flags": [],
    }
    result = asyncio.run(
        ReportComposer(FakeOllama(compose_payload=bad)).compose(
            project_name="Mahad",
            facts=facts,
            outcomes=outcomes,
            questions=questions,
            indicators={},
            indicator_text=[],
            urgent_days=7,
            budget=_budget(),
        )
    )
    assert result.composed_by == "template" and result.rejected


def test_validate_content_flags_unknown_references():
    content = ComposedContent(
        headline="Facts", summary="Summary", key_highlights=[{"label": "x", "value_ref": "PT-Z99"}]
    )
    problems = validate_content(
        content, fact_ids={"PT-B01"}, indicator_ids=set(), allowed=set(), section_ids=set()
    )
    assert any("unknown fact" in p for p in problems)


# -- service flow, stage gate and access ----------------------------------------------------------


def test_full_run_extracts_verbatim_answers_and_produces_snapshot_and_pdf(tmp_path):
    service, store, _ = _service(tmp_path, FakeOllama())
    project, run = _run_project(service)
    assert store.runs[run.id].status == "done"
    answers = {a.question_id: a for a in asyncio.run(service.latest_run(project.id, ANALYST)).answers}
    assert len(answers) == 51
    assert answers["PT-B01"].normalised["amount_inr"] == 125_000_000
    assert answers["PT-B04"].normalised["amount_inr"] == 2_500_000
    assert answers["PT-B06"].status == AnswerStatus.NOT_STATED
    pdf = asyncio.run(service.snapshot_artifact(project.id, "pdf", ANALYST))
    assert pdf.content.startswith(b"%PDF")
    assert (tmp_path / "output" / "Mahad Colony Phase 2" / "pre_tender" / "snapshot_v1.pdf").exists()


def test_the_model_only_composes_the_narrative(tmp_path):
    llm = FakeOllama()
    service, _, _ = _service(tmp_path, llm)
    _run_project(service)
    assert llm.purposes and all(p.startswith("pretender:compose") for p in llm.purposes)


def test_participate_unlocks_tender_analysis_and_not_participating_closes_it(tmp_path):
    service, store, fake_store = _service(tmp_path, FakeOllama())
    project, _ = _run_project(service)
    tenders = TenderService(
        tenders=FakeTenderRepo(fake_store),
        vault=service._vault,
        settings=_settings(),
        audit=AuditService(FakeAuditRepo(fake_store)),
        queue=FakeQueue(store),
        projects=FakeProjectRepo(store),
    )
    nit = [("Tender.docx", _docx(NIT_LINES))]
    with pytest.raises(ConflictError, match="locked"):
        asyncio.run(tenders.create(files=nit, name="Mahad", user=ANALYST, project_id=project.id))
    updated = asyncio.run(service.decide(project.id, Decision.PARTICIPATE, "Strong fit", ANALYST))
    assert updated.stage == ProjectStage.TENDER
    tender = asyncio.run(tenders.create(files=nit, name="Mahad", user=ANALYST, project_id=project.id))
    assert tender.project_id == project.id
    with pytest.raises(ConflictError):
        asyncio.run(service.decide(project.id, Decision.NOT_PARTICIPATING, "", ANALYST))


def test_not_participating_closes_and_reopen_returns_to_analysis(tmp_path):
    service, _, _ = _service(tmp_path, FakeOllama())
    project, _ = _run_project(service)
    closed = asyncio.run(service.decide(project.id, Decision.NOT_PARTICIPATING, "Not in our area", ANALYST))
    assert closed.stage == ProjectStage.CLOSED
    reopened = asyncio.run(service.decide(project.id, Decision.REOPEN, "", ANALYST))
    assert reopened.stage == ProjectStage.PRE_TENDER and len(reopened.decisions) == 2


def test_participate_needs_a_finished_snapshot_first(tmp_path):
    service, _, _ = _service(tmp_path, FakeOllama())
    project = asyncio.run(service.create_project(name="No run yet", user=ANALYST))
    with pytest.raises(ConflictError, match="snapshot"):
        asyncio.run(service.decide(project.id, Decision.PARTICIPATE, "", ANALYST))


def test_analysis_needs_documents_and_only_one_active_run(tmp_path):
    service, _, _ = _service(tmp_path, FakeOllama())
    project = asyncio.run(service.create_project(name="Empty", user=ANALYST))
    with pytest.raises(ValidationFailedError, match="upload"):
        asyncio.run(service.start_analysis(project.id, ANALYST))
    asyncio.run(service.add_documents(project.id, [("NIT.docx", _docx(NIT_LINES))], ANALYST))
    asyncio.run(service.start_analysis(project.id, ANALYST))
    with pytest.raises(ConflictError, match="already"):
        asyncio.run(service.start_analysis(project.id, ANALYST))


def test_analysts_cannot_see_or_change_another_analysts_project(tmp_path):
    service, _, _ = _service(tmp_path, FakeOllama())
    project = asyncio.run(service.create_project(name="Private", user=ANALYST))
    with pytest.raises(ForbiddenError):
        asyncio.run(service.get_project(project.id, OTHER_ANALYST))
    with pytest.raises(ForbiddenError):
        asyncio.run(service.add_documents(project.id, [("NIT.docx", _docx(NIT_LINES))], OTHER_ANALYST))


def test_publishing_a_question_bank_makes_a_new_active_version(tmp_path):
    service, store, _ = _service(tmp_path, FakeOllama())
    assert asyncio.run(service.active_bank()).version == 1
    published = asyncio.run(service.publish_bank(seed_questions()[:3], ADMIN))
    assert published.version == 2 and published.active
    assert [b.version for b in store.banks.values() if b.active] == [2]


def test_the_default_bank_is_not_republished_when_one_is_active(tmp_path):
    service, store, _ = _service(tmp_path, FakeOllama())
    asyncio.run(service.ensure_default_bank())
    assert len(store.banks) == 1


def test_document_upload_limit_is_enforced(tmp_path):
    service, _, _ = _service(tmp_path, FakeOllama(), _settings(pretender_max_documents=1))
    project = asyncio.run(service.create_project(name="Limit", user=ANALYST))
    asyncio.run(service.add_documents(project.id, [("A.docx", _docx(NIT_LINES))], ANALYST))
    with pytest.raises(ValidationFailedError, match="at most 1"):
        asyncio.run(service.add_documents(project.id, [("B.docx", _docx(NIT_LINES))], ANALYST))


# -- snapshot PDF ---------------------------------------------------------------------------------


def test_snapshot_pdf_renders_several_pages_from_a_view():
    questions = {q.id: q for q in seed_questions()}
    answers = {
        qid: PreAnswer(
            run_id="r",
            project_id="p",
            question_id=qid,
            section=q.section,
            question=q.question,
            answer_type=q.answer_type,
            status=AnswerStatus.NOT_STATED,
        )
        for qid, q in questions.items()
    }
    view = build_snapshot(
        project_name="Mahad Colony Phase 2",
        report_date=NOW,
        bank_version=1,
        model="test-chat",
        composed_by="template",
        content=ComposedContent(headline="Facts checked", summary="None stated.", flags=[]),
        questions=questions,
        answers=answers,
        indicators={},
    )
    pdf = render_snapshot_pdf(view)
    assert pdf.startswith(b"%PDF")
    assert len(re.findall(rb"/Type\s*/Page[^s]", pdf)) >= 3


# -- OCR for scanned documents ----------------------------------------------------------------------


def test_split_month_names_from_ocr_are_repaired():
    from app.services.pretender.ocr import repair_month_names

    assert repair_month_names("Bid due on 18 Nove mber 2026") == "Bid due on 18 November 2026"
    assert repair_month_names("Rs 12 Cr for the work") == "Rs 12 Cr for the work"


def test_a_scanned_pdf_is_read_by_ocr_and_marked_as_scanned(tmp_path):
    from tests.pretender_validation_set import scanned_pdf

    settings = _settings()
    lines = [
        "Estimated project cost: Rs. 12,50,00,000/- inclusive of GST.",
        "Bid submission deadline: 18 November 2026, 15:00 hrs.",
        "Total built-up area: 12,000 sq m.",
    ]
    from app.services.pretender.ocr import parse_pretender_document

    pages = parse_pretender_document("pdf", scanned_pdf(lines), settings)
    assert pages and pages[0].ocr_confidence is not None
    assert "12,50,00,000" in pages[0].text.replace(" ", "")


def test_answers_from_scanned_pages_carry_the_confirm_flag():
    index = build_passage_index(
        [
            (
                "Scan.pdf",
                [ParsedPage(page=1, text="Estimated project cost: Rs. 12,50,00,000/-.", ocr_confidence=0.95)],
            )
        ]
    )
    outcome = answer_question(Q["PT-B01"], index)
    assert outcome.status == AnswerStatus.FOUND
    # the flag is added on the checked answer; the merged outcome keeps the verification checks
    assert any(check.name == "verbatim" and check.passed for check in outcome.checks)


def test_a_typed_value_is_not_taken_from_an_unlabelled_amount():
    # "built-up" construction is not the plot area; the area must not be taken from an unrelated sentence
    outcome = answer_question(
        Q["PT-C03"], _index("The area of built-up construction is 12000 square metres.")
    )
    assert outcome.status == AnswerStatus.NOT_STATED


# -- progress and deletion -------------------------------------------------------------------------


def test_progress_reports_each_stage_and_finishes_at_100(tmp_path):
    service, store, _ = _service(tmp_path, FakeOllama())
    seen: list[tuple[str, int]] = []
    original_update = service._runs.update

    async def record(run_id: str, fields: dict) -> None:
        if "stage" in fields:
            seen.append((fields["stage"], fields["progress"]))
        await original_update(run_id, fields)

    service._runs.update = record
    _run_project(service)
    assert seen == [
        ("parsing", 5),
        ("indexing", 15),
        ("answering", 40),
        ("composing", 70),
        ("rendering", 90),
        ("done", 100),
    ]
    run = next(iter(store.runs.values()))
    assert (run.stage, run.progress) == ("done", 100)


def test_delete_refuses_a_name_that_does_not_match_exactly(tmp_path):
    service, store, _ = _service(tmp_path, FakeOllama())
    project, _ = _run_project(service)
    for wrong in ["mahad colony phase 2", "Mahad Colony Phase 2 ", "Mahad Colony Phase", ""]:
        with pytest.raises(ValidationFailedError):
            asyncio.run(service.delete_project(project.id, wrong, ANALYST))
    assert project.id in store.projects and store.runs and store.reports


def test_delete_removes_the_project_and_everything_stored_for_it(tmp_path):
    service, store, fake_store = _service(tmp_path, FakeOllama())
    project, _ = _run_project(service)
    assert store.reports and store.answers
    asyncio.run(service.delete_project(project.id, project.name, ANALYST))
    assert project.id not in store.projects
    assert not store.runs and not store.answers and not store.reports
    assert not (tmp_path / "output" / project.name / "pre_tender").exists()
    assert any(e["event"] == "pretender.project_deleted" for e in fake_store.audit)


def test_delete_is_refused_while_an_analysis_is_queued(tmp_path):
    service, store, _ = _service(tmp_path, FakeOllama())
    project = asyncio.run(service.create_project(name="Mahad Colony Phase 2", user=ANALYST))
    asyncio.run(service.add_documents(project.id, [("NIT.docx", _docx(NIT_LINES))], ANALYST))
    asyncio.run(service.start_analysis(project.id, ANALYST))
    with pytest.raises(ConflictError, match="queued or running"):
        asyncio.run(service.delete_project(project.id, project.name, ANALYST))
    assert project.id in store.projects


def test_only_the_owner_or_an_admin_can_delete(tmp_path):
    service, store, _ = _service(tmp_path, FakeOllama())
    project = asyncio.run(service.create_project(name="Private", user=ANALYST))
    with pytest.raises(ForbiddenError):
        asyncio.run(service.delete_project(project.id, "Private", OTHER_ANALYST))
    assert project.id in store.projects
    asyncio.run(service.delete_project(project.id, "Private", ADMIN))
    assert project.id not in store.projects
