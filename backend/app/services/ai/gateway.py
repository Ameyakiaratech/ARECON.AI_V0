"""LLM gateway: the single exit from the application to model providers.

Two OpenAI-compatible endpoints are used, configured independently:
* chat (answers, generation, summaries, pattern analysis) - apinex by default;
* embeddings - local Ollama (nomic-embed-text) by default.

API keys are only sent in the Authorization header and are never logged or put in error messages.
"""

import asyncio
import json
import logging
import re
from dataclasses import dataclass
from typing import Any, Literal

import httpx

from app.core.config import Settings
from app.core.errors import BudgetExceededError, LLMGatewayError, LLMNotConfiguredError

logger = logging.getLogger(__name__)

EMBEDDING_BATCH_SIZE = 64
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = 3
CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)
NOMIC_PREFIXES = {"document": "search_document: ", "query": "search_query: "}
EmbeddingTask = Literal["document", "query"]


@dataclass(frozen=True)
class LLMResult:
    payload: Any | None  # parsed JSON, or None when the model did not return valid JSON
    raw: str
    prompt_tokens: int
    completion_tokens: int


class CallBudget:
    """Per-job cap on provider calls (cost control)."""

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self.used = 0

    def consume(self) -> None:
        if self.used >= self._limit:
            raise BudgetExceededError(f"LLM call budget of {self._limit} exhausted for this job")
        self.used += 1


def apply_embedding_prefix(model: str, text: str, task: EmbeddingTask) -> str:
    """nomic-embed-text expects task prefixes for best retrieval quality; other models get raw text."""
    if model.startswith("nomic-embed-text"):
        return NOMIC_PREFIXES[task] + text
    return text


class LLMGateway:
    def __init__(
        self,
        settings: Settings,
        *,
        chat_transport: httpx.AsyncBaseTransport | None = None,
        embedding_transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._semaphore = asyncio.Semaphore(settings.llm_concurrency)
        self._chat = httpx.AsyncClient(
            base_url=settings.llm_base_url.rstrip("/"),
            timeout=settings.llm_timeout_seconds,
            transport=chat_transport,
        )
        self._embed = httpx.AsyncClient(
            base_url=settings.embedding_base_url.rstrip("/"),
            timeout=settings.llm_timeout_seconds,
            transport=embedding_transport,
        )

    async def close(self) -> None:
        await self._chat.aclose()
        await self._embed.aclose()

    def _require_chat(self) -> dict[str, str]:
        """Chat needs a base URL and a model. An API key is optional (local Ollama needs none)."""
        missing = [
            name
            for name, value in (
                ("LLM_BASE_URL", self._settings.llm_base_url),
                ("LLM_MODEL", self._settings.llm_model),
            )
            if not value
        ]
        if missing:
            raise LLMNotConfiguredError(f"LLM gateway not configured: missing {', '.join(missing)}")
        key = self._settings.llm_api_key.get_secret_value() if self._settings.llm_api_key else ""
        return {"Authorization": f"Bearer {key}"} if key else {}

    def _require_embedding(self) -> dict[str, str]:
        missing = [
            name
            for name, value in (
                ("EMBEDDING_BASE_URL", self._settings.embedding_base_url),
                ("EMBEDDING_MODEL", self._settings.embedding_model),
            )
            if not value
        ]
        if missing:
            raise LLMNotConfiguredError(f"embedding gateway not configured: missing {', '.join(missing)}")
        if self._settings.embedding_api_key and self._settings.embedding_api_key.get_secret_value():
            return {"Authorization": f"Bearer {self._settings.embedding_api_key.get_secret_value()}"}
        return {}

    async def complete_json(
        self, *, system: str, user: str, budget: CallBudget, purpose: str, model: str | None = None
    ) -> LLMResult:
        """model overrides LLM_MODEL for one module (for example a larger context window for pre-tender)."""
        headers = self._require_chat()
        budget.consume()
        body: dict[str, Any] = {
            "model": model or self._settings.llm_model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        if self._settings.llm_json_mode:
            body["response_format"] = {"type": "json_object"}

        data = await self._post(self._chat, "/chat/completions", body, headers)
        try:
            raw = str(data["choices"][0]["message"]["content"] or "")
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMGatewayError(f"unexpected chat response shape for {purpose}") from exc

        usage = data.get("usage") or {}
        try:
            payload: Any | None = json.loads(CODE_FENCE_RE.sub("", raw.strip()))
        except json.JSONDecodeError:
            payload = None
        return LLMResult(
            payload=payload,
            raw=raw,
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
        )

    async def embed(
        self, texts: list[str], *, budget: CallBudget, task: EmbeddingTask = "document"
    ) -> list[list[float]]:
        headers = self._require_embedding()
        model = self._settings.embedding_model
        prepared = [apply_embedding_prefix(model, text, task) for text in texts]
        vectors: list[list[float]] = []
        for start in range(0, len(prepared), EMBEDDING_BATCH_SIZE):
            batch = prepared[start : start + EMBEDDING_BATCH_SIZE]
            budget.consume()
            data = await self._post(self._embed, "/embeddings", {"model": model, "input": batch}, headers)
            try:
                items = sorted(data["data"], key=lambda item: item["index"])
                vectors.extend(item["embedding"] for item in items)
            except (KeyError, TypeError) as exc:
                raise LLMGatewayError("unexpected embeddings response shape") from exc
        if len(vectors) != len(texts):
            raise LLMGatewayError("embedding count does not match input count")
        return vectors

    async def _post(
        self, client: httpx.AsyncClient, path: str, body: dict[str, Any], headers: dict[str, str]
    ) -> dict[str, Any]:
        last_status: int | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            async with self._semaphore:
                try:
                    response = await client.post(path, json=body, headers=headers)
                except httpx.HTTPError as exc:
                    raise LLMGatewayError(f"model request failed: {type(exc).__name__}") from exc
            last_status = response.status_code
            if response.status_code < 400:
                try:
                    parsed = response.json()
                except ValueError as exc:
                    raise LLMGatewayError("model provider returned a non-JSON body") from exc
                if not isinstance(parsed, dict):
                    raise LLMGatewayError("model provider returned an unexpected JSON type")
                return parsed
            if response.status_code not in RETRYABLE_STATUS or attempt == MAX_ATTEMPTS:
                break
            await asyncio.sleep(2**attempt)
        detail = _provider_message(response) if last_status else ""
        raise LLMGatewayError(f"model provider returned HTTP {last_status}{detail}")


def _provider_message(response: httpx.Response) -> str:
    """Short, key-free provider error text (for example a subscription or check-in requirement)."""
    try:
        message = response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        return ""
    return f": {str(message)[:200]}"
