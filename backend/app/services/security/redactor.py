"""Minimise & redact: masks personal data and configured client names before text reaches the LLM.

Masked tokens are restored by the application when the LLM answer is validated, so reviewers
see the real values in citations while the provider only ever sees placeholders.
"""

import re

DEFAULT_PATTERNS: dict[str, str] = {
    "EMAIL": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "PHONE": r"(?:\+91[\s-]?|\b0)?[6-9]\d{4}[\s-]?\d{5}\b",
    "PAN": r"\b[A-Z]{5}\d{4}[A-Z]\b",
}


class Redactor:
    def __init__(self, client_names: list[str] | None = None) -> None:
        self._patterns: list[tuple[str, re.Pattern[str]]] = [
            (label, re.compile(pattern)) for label, pattern in DEFAULT_PATTERNS.items()
        ]
        for name in client_names or []:
            if name.strip():
                self._patterns.append(("CLIENT", re.compile(re.escape(name.strip()), re.IGNORECASE)))

    def redact(self, text: str, mapping: dict[str, str]) -> str:
        """Replace sensitive spans with tokens. ``mapping`` collects token -> original text."""
        for label, pattern in self._patterns:

            def _replace(match: re.Match[str], label: str = label) -> str:
                token = f"[[{label}_{len(mapping) + 1}]]"
                mapping[token] = match.group(0)
                return token

            text = pattern.sub(_replace, text)
        return text


def restore(text: str, mapping: dict[str, str]) -> str:
    for token, original in mapping.items():
        text = text.replace(token, original)
    return text
