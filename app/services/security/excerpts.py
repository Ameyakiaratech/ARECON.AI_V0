"""Minimise & redact pipeline for one LLM prompt: top-k chunks, token cap, guard, masking."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.models.domain import ChunkRecord
from app.services.security.broker import ScoredChunk
from app.services.security.prompt_guard import sanitise_excerpt, wrap_excerpt
from app.services.security.redactor import Redactor


@dataclass(frozen=True)
class Excerpt:
    chunk: ChunkRecord
    body: str  # sanitised and masked text; this is what the LLM sees

    def render(self) -> str:
        return wrap_excerpt(
            chunk_id=self.chunk.chunk_id,
            page=self.chunk.page,
            document_name=self.chunk.document_name,
            body=self.body,
        )


def build_excerpts(
    scored: Sequence[ScoredChunk], *, max_chars: int, redactor: Redactor, mapping: dict[str, str]
) -> list[Excerpt]:
    """Build excerpts in rank order until the character budget is spent.

    The first excerpt is truncated if it alone exceeds the budget, so the prompt is never empty
    when relevant text exists.
    """
    excerpts: list[Excerpt] = []
    used = 0
    for item in scored:
        clean, _removed = sanitise_excerpt(item.chunk.text)
        masked = redactor.redact(clean, mapping)
        remaining = max_chars - used
        if remaining <= 0:
            break
        if len(masked) > remaining:
            if excerpts:
                break
            masked = masked[:remaining]
        excerpts.append(Excerpt(chunk=item.chunk, body=masked))
        used += len(masked)
    return excerpts
