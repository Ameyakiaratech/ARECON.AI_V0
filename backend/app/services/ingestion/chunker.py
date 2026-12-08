"""Chunking with page references. Chunks never span two pages, so every citation page is exact."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from uuid import uuid4

from app.models.domain import ChunkRecord, DocumentKind
from app.services.ingestion.parsers import ParsedPage

CORRIGENDUM_RE = re.compile(r"corrigend|addend|amendment", re.IGNORECASE)


@dataclass(frozen=True)
class TextChunk:
    page: int
    text: str


def chunk_pages(pages: Sequence[ParsedPage], *, words: int, overlap: int) -> list[TextChunk]:
    if overlap >= words:
        raise ValueError("overlap must be smaller than the chunk size")
    step = words - overlap
    chunks: list[TextChunk] = []
    for page in pages:
        tokens = page.text.split()
        for start in range(0, len(tokens), step):
            window = tokens[start : start + words]
            chunks.append(TextChunk(page=page.page, text=" ".join(window)))
            if start + words >= len(tokens):
                break
    return chunks


def detect_document_kind(document_name: str, first_page_text: str) -> DocumentKind:
    """Corrigenda and addenda are identified from the file name and the opening text of the document."""
    sample = f"{document_name} {first_page_text[:500]}"
    return DocumentKind.CORRIGENDUM if CORRIGENDUM_RE.search(sample) else DocumentKind.ORIGINAL


def build_chunk_records(
    *, tender_id: str, document_name: str, pages: Sequence[ParsedPage], words: int, overlap: int
) -> list[ChunkRecord]:
    kind = detect_document_kind(document_name, pages[0].text if pages else "")
    return [
        ChunkRecord(
            tender_id=tender_id,
            chunk_id=uuid4(),
            document_name=document_name,
            document_kind=kind,
            page=chunk.page,
            text=chunk.text,
        )
        for chunk in chunk_pages(pages, words=words, overlap=overlap)
    ]
