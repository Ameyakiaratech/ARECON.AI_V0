"""Read-only, tender-scoped retrieval (the security-layer broker).

The broker reads chunks through ``ChunkReadRepository`` (read-only Atlas identity) and never
writes. ``TenderIndex`` is an in-memory vector index scoped to exactly one tender.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

import numpy as np
from numpy.typing import NDArray

from app.db.repositories import ChunkReadRepository
from app.models.domain import ChunkRecord


@dataclass(frozen=True)
class ScoredChunk:
    chunk: ChunkRecord
    score: float


def _normalise_rows(matrix: NDArray[np.float32]) -> NDArray[np.float32]:
    norms = np.linalg.norm(matrix, axis=-1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


class TenderIndex:
    def __init__(self, chunks: Sequence[ChunkRecord]) -> None:
        self._chunks = [c for c in chunks if c.embedding]
        if not self._chunks:
            self._matrix: NDArray[np.float32] = np.zeros((0, 0), dtype=np.float32)
            return
        dimensions = {len(c.embedding) for c in self._chunks}
        if len(dimensions) != 1:
            raise ValueError("chunk embeddings have inconsistent dimensions")
        self._matrix = _normalise_rows(np.asarray([c.embedding for c in self._chunks], dtype=np.float32))

    def __len__(self) -> int:
        return len(self._chunks)

    def search(self, vector: Sequence[float], k: int) -> list[ScoredChunk]:
        if not self._chunks or k <= 0:
            return []
        query = _normalise_rows(np.asarray(vector, dtype=np.float32))
        scores = self._matrix @ query
        k = min(k, len(self._chunks))
        top = np.argsort(-scores)[:k]
        return [ScoredChunk(self._chunks[i], float(scores[i])) for i in top]

    def best_score(self, vector: Sequence[float]) -> float:
        hits = self.search(vector, 1)
        return hits[0].score if hits else 0.0


class ReadOnlyTenderBroker:
    def __init__(self, chunks: ChunkReadRepository) -> None:
        self._chunks = chunks

    async def load_index(self, tender_id: str) -> TenderIndex:
        return TenderIndex(await self._chunks.find_for_tender(tender_id))

    async def fetch_chunks(self, tender_id: str, chunk_ids: list[UUID]) -> dict[UUID, ChunkRecord]:
        return await self._chunks.find_by_ids(tender_id, chunk_ids)
