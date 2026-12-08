"""MongoDB-backed job queue. Analysis never runs inside an HTTP request.

The API enqueues a job document in the ``jobs`` collection. A worker process claims one job at a
time with an atomic update, renews a lease while it runs, and records the outcome. If a worker dies,
its lease expires and another worker claims the job again. No extra service is needed (Atlas only).
"""

from datetime import UTC, datetime, timedelta
from typing import Any

from pymongo import ASCENDING, ReturnDocument
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import DuplicateKeyError

from app.core.errors import ConflictError

QUEUED = "queued"
RUNNING = "running"
DONE = "done"
FAILED = "failed"
DEFAULT_LEASE = timedelta(minutes=5)
MAX_ATTEMPTS = 3  # a job that keeps crashing workers is failed instead of retried forever


def _now() -> datetime:
    return datetime.now(UTC)


class MongoJobQueue:
    def __init__(self, collection: AsyncCollection[Any], lease: timedelta = DEFAULT_LEASE) -> None:
        self._jobs = collection
        self._lease = lease

    @property
    def lease(self) -> timedelta:
        return self._lease

    async def enqueue(self, tender_id: str) -> None:
        now = _now()
        job = {
            "_id": tender_id,
            "tender_id": tender_id,
            "status": QUEUED,
            "attempts": 0,
            "enqueued_at": now,
            "updated_at": now,
            "lease_until": None,
            "worker": None,
            "error": None,
        }
        try:
            await self._jobs.insert_one(job)
        except DuplicateKeyError as exc:
            raise ConflictError("an analysis is already queued for this tender") from exc

    async def claim(self, worker_id: str) -> str | None:
        """Atomically take the oldest queued job, or a running job whose lease has expired."""
        now = _now()
        claimed = await self._jobs.find_one_and_update(
            {
                "$or": [
                    {"status": QUEUED},
                    {"status": RUNNING, "lease_until": {"$lt": now}},
                ],
                "attempts": {"$lt": MAX_ATTEMPTS},
            },
            {
                "$set": {
                    "status": RUNNING,
                    "worker": worker_id,
                    "lease_until": now + self._lease,
                    "updated_at": now,
                },
                "$inc": {"attempts": 1},
            },
            sort=[("enqueued_at", ASCENDING)],
            return_document=ReturnDocument.AFTER,
        )
        return str(claimed["tender_id"]) if claimed else None

    async def renew(self, tender_id: str, worker_id: str) -> None:
        now = _now()
        await self._jobs.update_one(
            {"_id": tender_id, "worker": worker_id, "status": RUNNING},
            {"$set": {"lease_until": now + self._lease, "updated_at": now}},
        )

    async def discard(self, job_ids: list[str]) -> None:
        """Removes finished or failed job records (never a running one; the service checks first)."""
        await self._jobs.delete_many({"_id": {"$in": job_ids}, "status": {"$in": [DONE, FAILED, QUEUED]}})

    async def finish(self, tender_id: str, worker_id: str, *, error: str | None = None) -> None:
        now = _now()
        await self._jobs.update_one(
            {"_id": tender_id, "worker": worker_id},
            {
                "$set": {
                    "status": FAILED if error else DONE,
                    "error": error,
                    "lease_until": None,
                    "updated_at": now,
                }
            },
        )


class NullJobQueue:
    """Used by scripts that call services directly and never enqueue analyses."""

    async def enqueue(self, tender_id: str) -> None:
        return None

    async def discard(self, job_ids: list[str]) -> None:
        return None
