import asyncio
import io
import zipfile

import pytest

from app.core.errors import FileRejectedError
from app.models.domain import DocumentKind
from app.services.ingestion.chunker import build_chunk_records, chunk_pages, detect_document_kind
from app.services.ingestion.gate0 import ScanVerdict, sanitise_filename, validate_upload
from app.services.ingestion.parsers import ParsedPage, parse_document


def _docx_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
    return buffer.getvalue()


PDF_BYTES = b"%PDF-1.4\n" + b"tender text " * 20


def test_gate0_accepts_valid_pdf_when_scanner_not_required(settings):
    upload = asyncio.run(validate_upload("Tender Notice.pdf", PDF_BYTES, settings))
    assert upload.name == "Tender_Notice.pdf"
    assert upload.extension == "pdf"
    assert upload.scan == ScanVerdict.SKIPPED


def test_gate0_rejects_disallowed_extension(settings):
    with pytest.raises(FileRejectedError, match="not allowed"):
        asyncio.run(validate_upload("run.exe", b"MZ...", settings))


def test_gate0_rejects_content_that_does_not_match_extension(settings):
    with pytest.raises(FileRejectedError, match="does not match"):
        asyncio.run(validate_upload("notice.pdf", b"<html>not a pdf</html>", settings))


def test_gate0_rejects_empty_and_oversized_files(settings):
    with pytest.raises(FileRejectedError, match="empty"):
        asyncio.run(validate_upload("a.pdf", b"", settings))
    small = settings.model_copy(update={"max_upload_mb": 1})
    with pytest.raises(FileRejectedError, match="limit"):
        asyncio.run(validate_upload("a.pdf", PDF_BYTES + b"x" * (1024 * 1024), small))


def test_gate0_validates_office_package_structure(settings):
    upload = asyncio.run(validate_upload("boq.docx", _docx_bytes(), settings))
    assert upload.extension == "docx"
    with pytest.raises(FileRejectedError, match="corrupt"):
        asyncio.run(validate_upload("boq.docx", b"PK\x03\x04 not really a zip", settings))
    with pytest.raises(FileRejectedError, match="not a valid"):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("word/document.xml", "<w/>")
        asyncio.run(validate_upload("boq.docx", buffer.getvalue(), settings))


def test_gate0_fails_closed_when_scanner_is_required_but_missing(settings):
    strict = settings.model_copy(update={"malware_scan_required": True})
    with pytest.raises(FileRejectedError, match="required"):
        asyncio.run(validate_upload("a.pdf", PDF_BYTES, strict))


def test_sanitise_filename_strips_paths_and_unsafe_characters():
    assert sanitise_filename("../../etc/My Tender #1.pdf") == "My_Tender__1.pdf"


def test_chunks_never_cross_page_boundaries():
    pages = [
        ParsedPage(page=1, text=" ".join(f"a{i}" for i in range(10))),
        ParsedPage(page=2, text=" ".join(f"b{i}" for i in range(4))),
    ]
    chunks = chunk_pages(pages, words=4, overlap=1)
    for chunk in chunks:
        prefixes = {word[0] for word in chunk.text.split()}
        assert len(prefixes) == 1  # every chunk stays inside one page's words
    page_one = [c for c in chunks if c.page == 1]
    assert page_one[0].text == "a0 a1 a2 a3"
    assert page_one[1].text.startswith("a3")  # one word of overlap


def test_chunk_size_and_overlap_are_validated():
    with pytest.raises(ValueError):
        chunk_pages([ParsedPage(page=1, text="x y z")], words=3, overlap=3)


def test_corrigenda_are_detected_from_name_or_opening_text():
    assert detect_document_kind("Corrigendum-2.pdf", "") == DocumentKind.CORRIGENDUM
    assert detect_document_kind("RFP.pdf", "Addendum No. 3 to the tender") == DocumentKind.CORRIGENDUM
    assert detect_document_kind("RFP.pdf", "Invitation for bids") == DocumentKind.ORIGINAL


def test_chunk_records_carry_document_kind_and_page():
    records = build_chunk_records(
        tender_id="T1",
        document_name="Corrigendum.pdf",
        pages=[ParsedPage(page=3, text="revised figures apply")],
        words=50,
        overlap=5,
    )
    assert len(records) == 1
    assert records[0].page == 3
    assert records[0].document_kind == DocumentKind.CORRIGENDUM


def test_text_quality_gate_rejects_empty_documents(settings):
    with pytest.raises(FileRejectedError, match="no extractable text"):
        parse_document("xlsx", _xlsx_bytes([[None]]), settings)


def test_xlsx_parser_keeps_sheet_index_as_page(settings):
    rows = [["Item", "Qty", "Unit"]] + [[f"Cement grade {i}", 500 + i, "bags"] for i in range(4)]
    pages = parse_document("xlsx", _xlsx_bytes(rows), settings)
    assert pages[0].page == 1
    assert "Cement grade 0 | 500 | bags" in pages[0].text


def _xlsx_bytes(rows: list[list[object]]) -> bytes:
    import openpyxl

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "BOQ"
    for row in rows:
        sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
