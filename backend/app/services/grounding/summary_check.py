"""Gate 3: every number and name in a section summary must exist in the verified evidence."""

import re

from app.services.grounding.rules import normalise, numeric_tokens

CAPITALISED_PHRASE_RE = re.compile(r"\b[A-Z][A-Za-z&.\-]*(?:\s+[A-Z][A-Za-z&.\-]*)*")
STOPWORDS = {
    "The", "This", "These", "That", "A", "An", "In", "On", "For", "Of", "As", "It", "At", "By",
    "And", "Or", "Total", "No", "Yes", "Not", "Section", "Tender", "Report", "Overall",
}  # fmt: skip


def unsupported_reasons(sentence: str, evidence_text: str) -> list[str]:
    reasons: list[str] = []
    missing_numbers = numeric_tokens(sentence) - numeric_tokens(evidence_text)
    if missing_numbers:
        reasons.append(f"numbers not in evidence: {sorted(missing_numbers)}")

    evidence_lower = normalise(evidence_text)
    stripped = sentence.lstrip()
    for phrase in CAPITALISED_PHRASE_RE.findall(sentence):
        words = phrase.split()
        if len(words) == 1 and stripped.startswith(phrase):
            continue  # sentence-initial capital is grammatical, not a name
        meaningful = " ".join(w for w in words if w not in STOPWORDS)
        if meaningful and meaningful.lower() not in evidence_lower:
            reasons.append(f"name not in evidence: {meaningful}")
    return reasons


def split_supported(sentences: list[str], evidence_text: str) -> tuple[list[str], list[str]]:
    """Return (supported sentences, unsupported sentences)."""
    supported: list[str] = []
    unsupported: list[str] = []
    for sentence in sentences:
        text = sentence.strip()
        if not text:
            continue
        (unsupported if unsupported_reasons(text, evidence_text) else supported).append(text)
    return supported, unsupported
