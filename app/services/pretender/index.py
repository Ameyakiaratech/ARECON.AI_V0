"""Passage index: each document split into sentences, and every sentence and question embedded once per run.

Semantic matching (RAG) compares the meaning of each sentence with each question using nomic-embed-text
through the local gateway. A sentence is eligible when it matches a question's phrases or when its meaning
is close enough to the question. Values are still taken verbatim and verified (extractor.py), so semantic
matching decides where to look, never what the value is.

If the embedding model is unavailable the index is keyword-only and the run records that.
"""

import logging
import math
import re
from dataclasses import dataclass, field

from app.core.errors import AppError
from app.models.pretender import PreQuestion
from app.services.ai.gateway import CallBudget, LLMGateway
from app.services.ingestion.parsers import ParsedPage
from app.services.pretender.fact_check import PageIndex, normalise_ws

logger = logging.getLogger(__name__)
BREAK_CANDIDATE = re.compile(r"[.;!?]\s+(?=[A-Z])")
WORD_BEFORE = re.compile(r"([A-Za-z]+)$")
# A full stop after one of these does not end a sentence ("Tender reference no. SMP/2026/014").
ABBREVIATIONS = {
    "no",
    "nos",
    "rs",
    "sq",
    "mt",
    "etc",
    "dr",
    "shri",
    "smt",
    "vs",
    "approx",
    "mr",
    "ms",
    "st",
    "dept",
    "govt",
    "co",
    "ltd",
    "pvt",
    "cl",
    "clause",
    "sec",
    "sr",
    "pt",
    "fig",
    "al",
    "amt",
}


@dataclass(frozen=True)
class Sentence:
    sid: int
    document: str
    page: int
    text: str


@dataclass
class PassageIndex:
    sentences: list[Sentence]
    pages: PageIndex
    document_order: dict[str, int]
    scanned: set[tuple[str, int]] = field(default_factory=set)  # pages read by OCR
    sentence_vectors: list[list[float]] | None = None
    question_vectors: dict[str, list[float]] = field(default_factory=dict)

    @property
    def ranked(self) -> bool:
        """True when the embedding model compared meanings; False means keyword matching only."""
        return self.sentence_vectors is not None

    def similarity(self, sentence: Sentence, question_id: str) -> float:
        if self.sentence_vectors is None or question_id not in self.question_vectors:
            return 0.0
        return cosine(self.question_vectors[question_id], self.sentence_vectors[sentence.sid])


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def split_sentences(line: str) -> list[str]:
    """Splits a line into sentences, without breaking after abbreviations or inside amounts."""
    pieces: list[str] = []
    start = 0
    for match in BREAK_CANDIDATE.finditer(line):
        if match.group(0).startswith("."):
            word = WORD_BEFORE.search(line[: match.start()])
            if word and word.group(1).lower() in ABBREVIATIONS:
                continue
        pieces.append(line[start : match.start() + 1].strip())
        start = match.end()
    pieces.append(line[start:].strip())
    return [piece for piece in pieces if piece]


def build_passage_index(pages: list[tuple[str, list[ParsedPage]]]) -> PassageIndex:
    """Splits every page into sentences. Each sentence keeps its document and page for citation."""
    sentences: list[Sentence] = []
    page_text: dict[str, dict[int, str]] = {}
    scanned: set[tuple[str, int]] = set()
    document_order = {name: index for index, (name, _) in enumerate(pages)}
    for document, parsed in pages:
        for page in parsed:
            lines = [normalise_ws(line) for line in page.text.splitlines()]
            lines = [line for line in lines if line]
            if not lines:
                continue
            page_text.setdefault(document, {})[page.page] = "\n".join(lines)
            if page.ocr_confidence is not None:
                scanned.add((document, page.page))
            for line in lines:
                for piece in split_sentences(line):
                    sentences.append(
                        Sentence(sid=len(sentences), document=document, page=page.page, text=piece)
                    )
    return PassageIndex(
        sentences=sentences, pages=PageIndex(page_text), document_order=document_order, scanned=scanned
    )


def query_text(question: PreQuestion) -> str:
    """What the question asks, in its own words. Ranking on the wording alone measured more accurately."""
    return question.question


async def embed_index(
    index: PassageIndex, questions: list[PreQuestion], gateway: LLMGateway, budget: CallBudget
) -> None:
    """Embeds sentences (as documents) and questions (as queries). Failures keep matching keyword-only."""
    if not index.sentences:
        return
    try:
        index.sentence_vectors = await gateway.embed(
            [s.text for s in index.sentences], budget=budget, task="document"
        )
        vectors = await gateway.embed([query_text(q) for q in questions], budget=budget, task="query")
        index.question_vectors = {q.id: vector for q, vector in zip(questions, vectors, strict=True)}
    except AppError as exc:
        logger.warning(
            "pretender semantic matching unavailable; using keyword matching only",
            extra={"reason": exc.message},
        )
        index.sentence_vectors = None
        index.question_vectors = {}
