"""OCR for scanned pre-tender documents (RapidOCR, runs locally, no system install).

Only pages without a text layer are OCR'd, so digital PDFs take the fast path. The Module 2 parser and
its settings are not used here, so the existing tender analysis is unchanged.
"""

import io
import logging
import re
import threading
from typing import Any

from app.core.config import Settings
from app.core.errors import FileRejectedError
from app.services.ingestion.parsers import (
    MIN_DOCUMENT_TEXT_CHARS,
    MIN_PAGE_TEXT_CHARS,
    ParsedPage,
    parse_document,
)

logger = logging.getLogger(__name__)
RENDER_DPI = 300
MIN_OCR_CONFIDENCE = 0.60  # mean line confidence below this means the scan is too poor to rely on
MONTHS = (
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
)
_ENGINE: Any = None
_ENGINE_LOCK = threading.Lock()


def _engine() -> Any:
    """RapidOCR loads its models once per process."""
    global _ENGINE
    with _ENGINE_LOCK:
        if _ENGINE is None:
            from rapidocr_onnxruntime import RapidOCR

            _ENGINE = RapidOCR()
        return _ENGINE


def repair_month_names(text: str) -> str:
    """Joins month names that OCR split ('Nove mber' -> 'November'); only exact month pieces are joined."""

    def join(match: re.Match[str]) -> str:
        pieces = match.group(0)
        candidate = pieces.replace(" ", "")
        for month in MONTHS:
            if candidate.lower() == month:
                return month.capitalize()
        return pieces

    pattern = re.compile(r"\b(?:[A-Za-z]{1,4} ){1,2}[A-Za-z]{1,4}\b")
    return pattern.sub(join, text)


def _lines_from_boxes(result: list[Any]) -> tuple[str, float]:
    """Reading order: rows top to bottom (boxes whose tops are close share a row), then left to right."""
    boxes = []
    for box, text, score in result:
        top = min(point[1] for point in box)
        left = min(point[0] for point in box)
        height = max(point[1] for point in box) - top
        boxes.append((top, left, height, text, float(score)))
    boxes.sort(key=lambda b: (b[0], b[1]))
    rows: list[list[tuple[float, float, float, str, float]]] = []
    for item in boxes:
        if rows and abs(rows[-1][0][0] - item[0]) <= max(item[2], 1) * 0.6:
            rows[-1].append(item)
        else:
            rows.append([item])
    lines = []
    scores = []
    for row in rows:
        row.sort(key=lambda b: b[1])
        lines.append(" ".join(b[3].strip() for b in row if b[3].strip()))
        scores.extend(b[4] for b in row)
    text = repair_month_names("\n".join(line for line in lines if line))
    confidence = sum(scores) / len(scores) if scores else 0.0
    return text, confidence


def ocr_image(png: bytes) -> tuple[str, float]:
    import numpy as np
    from PIL import Image

    image = np.array(Image.open(io.BytesIO(png)).convert("RGB"))
    try:
        result, _ = _engine()(image)
    except Exception:  # RapidOCR rejects some unusable images (for example, a page with almost no content)
        logger.warning("OCR could not read a page image")
        return "", 0.0
    if not result:
        return "", 0.0
    return _lines_from_boxes(result)


HEADER_LABELS = {
    "#",
    "s. no",
    "sr. no",
    "sr no",
    "s.no",
    "no",
    "sr",
    "id",
    "milestone",
    "particular",
    "particulars",
    "module",
    "event",
    "role",
    "criterion",
    "parameter",
    "item",
    "step",
    "description",
    "name",
}


def _table_row_lines(page: object) -> list[str]:
    """Each table row as 'Label: value', so a value stays on the same line as its label.

    PDF tables otherwise come out as one cell per line, and the value is then separated from its label.
    """
    from app.services.pretender.fact_check import normalise_ws

    try:
        tables = page.find_tables()  # type: ignore[attr-defined]
    except Exception:  # some pages have no table structure; the text layer is still used
        return []
    lines: list[str] = []
    for table in tables.tables:
        for index, row in enumerate(table.extract()):
            cells = [normalise_ws((cell or "").replace("\n", " ")) for cell in row]
            cells = [cell for cell in cells if cell]
            if len(cells) < 2:
                continue
            if len(cells) == 2 and re.fullmatch(r"[A-Za-z0-9]{1,2}\.?", cells[0]):
                continue  # a section index such as "7 | Commercial Terms" is a heading, not a fact
            if index == 0 and cells[0].lower().rstrip(".") in HEADER_LABELS:
                continue  # a heading row is not a fact
            if len(cells) >= 3 and re.fullmatch(r"[A-Za-z0-9]{1,2}\.?", cells[0]):
                cells = cells[1:]  # the first column is a serial number, not the label
            lines.append(f"{cells[0]}: {' '.join(cells[1:])}")
    return lines


def parse_pretender_document(extension: str, data: bytes, settings: Settings) -> list[ParsedPage]:
    """Text for every page. Digital pages use their text layer; scanned pages are OCR'd."""
    if extension != "pdf":
        return parse_document(extension, data, settings)  # DOCX and XLSX already carry their text
    import pymupdf

    pages: list[ParsedPage] = []
    with pymupdf.open(stream=data, filetype="pdf") as document:
        for number, page in enumerate(document, start=1):
            text = repair_month_names(page.get_text("text").strip())
            rows = _table_row_lines(page)
            if rows:
                text = f"{text}\n" + "\n".join(rows)
            confidence: float | None = None
            if len(text) < MIN_PAGE_TEXT_CHARS:
                png = page.get_pixmap(dpi=RENDER_DPI).tobytes("png")
                text, confidence = ocr_image(png)
                if confidence < MIN_OCR_CONFIDENCE and text:
                    logger.warning("low OCR confidence on page", extra={"page": number})
            pages.append(ParsedPage(page=number, text=text, ocr_confidence=confidence))
    if sum(len(p.text) for p in pages) < MIN_DOCUMENT_TEXT_CHARS:
        raise FileRejectedError("no readable text could be found; upload a clearer copy of the document")
    scanned = [p.ocr_confidence for p in pages if p.ocr_confidence is not None]
    if scanned and sum(scanned) / len(scanned) < MIN_OCR_CONFIDENCE:
        raise FileRejectedError("the scan is too unclear to read reliably; upload a clearer copy")
    return pages
