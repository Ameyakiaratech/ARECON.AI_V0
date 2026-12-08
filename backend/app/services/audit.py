"""Append-only audit trail. Every prompt, excerpt reference, check result and reviewer action is recorded."""

from datetime import UTC, datetime
from typing import Any

from app.db.repositories import AuditRepository


class AuditService:
    def __init__(self, repo: AuditRepository) -> None:
        self._repo = repo

    async def record(
        self,
        event: str,
        *,
        actor: str,
        tender_id: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        await self._repo.append(
            {
                "ts": datetime.now(UTC).isoformat(),
                "event": event,
                "actor": actor,
                "tender_id": tender_id,
                "payload": payload or {},
            }
        )

    async def events_for_tender(self, tender_id: str) -> list[dict[str, Any]]:
        return await self._repo.list_for_tender(tender_id)
