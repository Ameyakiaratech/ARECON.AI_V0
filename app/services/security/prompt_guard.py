"""Prompt guard: strips instruction-like text from tender excerpts and wraps them as quoted data."""

import html
import re
from uuid import UUID

INJECTION_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"ignore\s+(all\s+|any\s+|the\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|rules?)",
        r"disregard\s+(all\s+|the\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?)",
        r"forget\s+(all\s+|your\s+)?(previous|prior)\s+instructions?",
        r"you\s+are\s+now\b",
        r"new\s+instructions?\s*:",
        r"system\s+prompt",
        r"(reveal|print|show)\s+(your|the)\s+(system|hidden)\s+(prompt|instructions?)",
        r"</?\s*excerpts?[^>]*>",
        r"`{3,}",
    )
]


def sanitise_excerpt(text: str) -> tuple[str, int]:
    """Remove instruction-like phrases. Returns (clean_text, number_of_removals)."""
    removed = 0
    for pattern in INJECTION_PATTERNS:
        text, count = pattern.subn("", text)
        removed += count
    return text.strip(), removed


def wrap_excerpt(*, chunk_id: UUID, page: int, document_name: str, body: str) -> str:
    """Wrap an excerpt in fixed delimiters. The document name is escaped so it cannot break out."""
    name = html.escape(document_name, quote=True)
    return f'<excerpt id="{chunk_id}" page="{page}" document="{name}">\n{body}\n</excerpt>'
