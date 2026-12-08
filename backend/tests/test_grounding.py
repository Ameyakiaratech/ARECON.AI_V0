from uuid import uuid4

from app.models.domain import (
    AnswerType,
    ChunkRecord,
    DocumentKind,
    QuestionSource,
    QuestionSpec,
)
from app.schemas.llm import Answer, Citation
from app.services.grounding.rules import (
    numeric_tokens,
    quote_matches,
    value_matches_type,
    values_match,
)
from app.services.grounding.summary_check import split_supported
from app.services.grounding.validator import EvidencePool, validate_answer

CHUNK_TEXT = (
    "The bid security shall be 2 percent of the estimated cost, which is Rs 25,00,000, "
    "payable on or before 12/03/2026 to the Employer."
)


def _chunk(text: str = CHUNK_TEXT, page: int = 4, kind: DocumentKind = DocumentKind.ORIGINAL) -> ChunkRecord:
    return ChunkRecord(
        tender_id="T1",
        chunk_id=uuid4(),
        document_name="RFP.pdf",
        document_kind=kind,
        page=page,
        text=text,
    )


def _spec(answer_type: AnswerType = AnswerType.MONEY) -> QuestionSpec:
    return QuestionSpec(
        question_id="D2-001",
        question="What bid security amount is required?",
        domain="Financial Exposure & Cash Flow",
        section="5.1 Bid Security",
        answer_type=answer_type,
        source=QuestionSource.DATASET,
    )


def _answer(chunk: ChunkRecord, *, value: str, quote: str, page: int | None = None) -> Answer:
    return Answer(
        question_id="D2-001",
        status="answered",
        value=value,
        citations=[Citation(chunk_id=chunk.chunk_id, page=page or chunk.page, quote=quote)],
    )


def test_numeric_tokens_strip_indian_thousand_separators():
    assert numeric_tokens("Rs 25,00,000 at 2.5%") == {"2500000", "2.5"}


def test_quote_matches_exact_and_fuzzy_but_rejects_paraphrase():
    assert quote_matches("bid security shall be 2 percent", CHUNK_TEXT, 90)
    assert quote_matches("bid security shall be 2 per cent", CHUNK_TEXT, 90)
    assert not quote_matches("performance guarantee is ten percent", CHUNK_TEXT, 90)


def test_values_match_requires_every_number_in_the_quote():
    assert values_match("Rs 25,00,000", ["Rs 25,00,000 payable"])
    assert not values_match("Rs 2.5 crore", ["Rs 25 lakh"])


def test_value_type_checks():
    assert value_matches_type("2%", AnswerType.PERCENTAGE)
    assert not value_matches_type("two percent", AnswerType.PERCENTAGE)
    assert value_matches_type("12/03/2026", AnswerType.DATE)
    assert value_matches_type("1 March 2026", AnswerType.DATE)
    assert not value_matches_type("approximately ten crore", AnswerType.MONEY)
    assert value_matches_type("Yes, it does", AnswerType.YES_NO)
    assert not value_matches_type("maybe", AnswerType.YES_NO)


def test_valid_answer_passes_all_checks():
    chunk = _chunk()
    pool = EvidencePool(chunks={chunk.chunk_id: chunk})
    answer = _answer(chunk, value="Rs 25,00,000", quote="which is Rs 25,00,000, payable on or before")
    result = validate_answer(answer, _spec(), pool, 90)
    assert result.passed
    assert not result.flagged


def test_wrong_page_fails_citation_check():
    chunk = _chunk(page=4)
    pool = EvidencePool(chunks={chunk.chunk_id: chunk})
    answer = _answer(chunk, value="Rs 25,00,000", quote="which is Rs 25,00,000", page=9)
    result = validate_answer(answer, _spec(), pool, 90)
    assert not result.passed
    assert any(c.name == "citation" and not c.passed for c in result.checks)


def test_foreign_chunk_fails_citation_check():
    chunk = _chunk()
    other = _chunk()
    pool = EvidencePool(chunks={chunk.chunk_id: chunk})
    answer = _answer(other, value="Rs 25,00,000", quote="which is Rs 25,00,000")
    result = validate_answer(answer, _spec(), pool, 90)
    assert any(c.name == "citation" and not c.passed for c in result.checks)


def test_value_not_supported_by_quote_fails_values_check():
    chunk = _chunk()
    pool = EvidencePool(chunks={chunk.chunk_id: chunk})
    answer = _answer(chunk, value="Rs 30,00,000", quote="which is Rs 25,00,000, payable")
    result = validate_answer(answer, _spec(), pool, 90)
    assert any(c.name == "values" and not c.passed for c in result.checks)


def test_retrieved_but_uncited_corrigendum_fails_conflict_check():
    chunk = _chunk()
    corrigendum = _chunk(
        text="Corrigendum 1: bid security revised to Rs 30,00,000.", kind=DocumentKind.CORRIGENDUM
    )
    pool = EvidencePool(
        chunks={chunk.chunk_id: chunk, corrigendum.chunk_id: corrigendum},
        corrigendum_ids=frozenset({corrigendum.chunk_id}),
    )
    answer = _answer(chunk, value="Rs 25,00,000", quote="which is Rs 25,00,000, payable")
    result = validate_answer(answer, _spec(), pool, 90)
    assert any(c.name == "conflicts" and not c.passed for c in result.checks)


def test_citing_the_corrigendum_passes_and_is_flagged_for_review():
    chunk = _chunk()
    corrigendum = _chunk(
        text="Corrigendum 1: bid security revised to Rs 30,00,000.", kind=DocumentKind.CORRIGENDUM
    )
    pool = EvidencePool(
        chunks={chunk.chunk_id: chunk, corrigendum.chunk_id: corrigendum},
        corrigendum_ids=frozenset({corrigendum.chunk_id}),
    )
    answer = _answer(
        corrigendum, value="Rs 30,00,000", quote="revised to Rs 30,00,000.", page=corrigendum.page
    )
    result = validate_answer(answer, _spec(), pool, 90)
    assert result.passed
    assert result.flagged


def test_not_found_is_accepted_but_always_flagged():
    pool = EvidencePool(chunks={})
    answer = Answer(question_id="D2-001", status="not_found")
    result = validate_answer(answer, _spec(), pool, 90)
    assert result.passed
    assert result.flagged


def test_summary_gate_removes_sentences_with_unsupported_numbers_or_names():
    evidence = "Bid security is Rs 25,00,000 payable to Mahad Colony Board."
    supported, unsupported = split_supported(
        [
            "Bid security is Rs 25,00,000.",
            "The bid security is Rs 30,00,000.",
            "Payment is due to Mahad Colony Board.",
            "Payment is due to Arecon Holdings.",
        ],
        evidence,
    )
    assert supported == ["Bid security is Rs 25,00,000.", "Payment is due to Mahad Colony Board."]
    assert len(unsupported) == 2
