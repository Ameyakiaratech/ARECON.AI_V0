"""Document parsers. Each returns pages of text so every chunk keeps a page reference for citations."""

import io
import logging
from dataclasses import dataclass

from app.core.config import Settings
from app.core.errors import FileRejectedError

logger = logging.getLogger(__name__)

MIN_PAGE_TEXT_CHARS = 20
MIN_DOCUMENT_TEXT_CHARS = 50
DOCX_BLOCK_LINES = 40  # DOCX has no fixed pagination; lines are grouped into logical pages


@dataclass(frozen=True)
class ParsedPage:
    page: int
    text: str
    ocr_confidence: float | None = None


def parse_document(extension: str, data: bytes, settings: Settings) -> list[ParsedPage]:
    """Parse and apply the text-quality half of Gate 0 (extractable text or OCR confidence)."""
    match extension:
        case "pdf":
            pages = _parse_pdf(data, settings)
        case "docx":
            pages = _parse_docx(data)
        case "xlsx":
            pages = _parse_xlsx(data)
        case _:
            raise FileRejectedError(f"no parser for '.{extension}'")
    _enforce_text_quality(pages, settings)
    return pages


def _enforce_text_quality(pages: list[ParsedPage], settings: Settings) -> None:
    total_chars = sum(len(p.text) for p in pages)
    if total_chars < MIN_DOCUMENT_TEXT_CHARS:
        raise FileRejectedError("no extractable text (enable OCR for scanned documents)")
    ocr_scores = [p.ocr_confidence for p in pages if p.ocr_confidence is not None]
    if ocr_scores and sum(ocr_scores) / len(ocr_scores) < settings.ocr_min_confidence:
        raise FileRejectedError(f"OCR confidence below threshold ({settings.ocr_min_confidence:.0f}%)")


def _parse_pdf(data: bytes, settings: Settings) -> list[ParsedPage]:
    import fitz  # PyMuPDF

    pages: list[ParsedPage] = []
    with fitz.open(stream=data, filetype="pdf") as document:
        for index, page in enumerate(document, start=1):
            text = page.get_text("text").strip()
            confidence: float | None = None
            if len(text) < MIN_PAGE_TEXT_CHARS and settings.ocr_enabled:
                text, confidence = _ocr_page(page, settings)
            pages.append(ParsedPage(page=index, text=text, ocr_confidence=confidence))
    return pages


def _ocr_page(page: object, settings: Settings) -> tuple[str, float]:
    import pytesseract
    from PIL import Image

    if settings.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
    pixmap = page.get_pixmap(dpi=300)  # type: ignore[attr-defined]
    image = Image.open(io.BytesIO(pixmap.tobytes("png")))
    result = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    words: list[str] = []
    confidences: list[float] = []
    for word, conf in zip(result["text"], result["conf"], strict=False):
        score = float(conf)
        if word.strip() and score >= 0:
            words.append(word)
            confidences.append(score)
    mean = sum(confidences) / len(confidences) if confidences else 0.0
    return " ".join(words), mean


def _parse_docx(data: bytes) -> list[ParsedPage]:
    from docx import Document

    document = Document(io.BytesIO(data))
    lines = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                lines.append(" | ".join(cells))
    pages: list[ParsedPage] = []
    for start in range(0, len(lines), DOCX_BLOCK_LINES):
        block = lines[start : start + DOCX_BLOCK_LINES]
        pages.append(ParsedPage(page=start // DOCX_BLOCK_LINES + 1, text="\n".join(block)))
    return pages


def _parse_xlsx(data: bytes) -> list[ParsedPage]:
    import openpyxl

    workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    try:
        pages: list[ParsedPage] = []
        for index, sheet in enumerate(workbook.worksheets, start=1):
            rows = []
            for row in sheet.iter_rows(values_only=True):
                values = [str(v).strip() for v in row if v is not None and str(v).strip()]
                if values:
                    rows.append(" | ".join(values))
            pages.append(ParsedPage(page=index, text=f"Sheet: {sheet.title}\n" + "\n".join(rows)))
        return pages
    finally:
        workbook.close()
