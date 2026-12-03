import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.core.errors import ConflictError
from app.services.jobs import DONE, FAILED, MAX_ATTEMPTS, QUEUED, RUNNING, MongoJobQueue
from app.workers.worker import _run_one


class FakeJobs:
    """In-memory stand-in for the subset of AsyncCollection used by MongoJobQueue."""

    def __init__(self) -> None:
        self.docs: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _matches(doc: dict[str, Any], query: dict[str, Any]) -> bool:
        for key, cond in query.items():
            if key == "$or":
                if not any(FakeJobs._matches(doc, sub) for sub in cond):
                    return False
            elif isinstance(cond, dict) and "$lt" in cond:
                value = doc.get(key)
                if value is None or not value < cond["$lt"]:
                    return False
            elif doc.get(key) != cond:
                return False
        return True

    async def insert_one(self, doc: dict[str, Any]) -> None:
        if doc["_id"] in self.docs:
            raise DuplicateKeyError("duplicate")
        self.docs[doc["_id"]] = dict(doc)

    async def find_one_and_update(self, query, update, *, sort, return_document):
        candidates = [d for d in self.docs.values() if self._matches(d, query)]
        if not candidates:
            return None
        doc = min(candidates, key=lambda d: d["enqueued_at"])
        doc.update(update.get("$set", {}))
        for key, amount in update.get("$inc", {}).items():
            doc[key] = doc.get(key, 0) + amount
        assert return_document == ReturnDocument.AFTER
        return dict(doc)

    async def update_one(self, query, update):
        for doc in self.docs.values():
            if self._matches(doc, query):
                doc.update(update.get("$set", {}))


@pytest.fixture
def queue() -> MongoJobQueue:
    return MongoJobQueue(FakeJobs(), lease=timedelta(minutes=5))


def test_enqueue_creates_a_queued_job_and_rejects_duplicates(queue: MongoJobQueue):
    asyncio.run(queue.enqueue("T1"))
    assert queue._jobs.docs["T1"]["status"] == QUEUED
    with pytest.raises(ConflictError):
        asyncio.run(queue.enqueue("T1"))


def test_claim_takes_the_oldest_job_once(queue: MongoJobQueue):
    asyncio.run(queue.enqueue("T1"))
    asyncio.run(queue.enqueue("T2"))
    assert asyncio.run(queue.claim("worker-a")) == "T1"
    assert asyncio.run(queue.claim("worker-b")) == "T2"
    assert asyncio.run(queue.claim("worker-c")) is None
    job = queue._jobs.docs["T1"]
    assert job["status"] == RUNNING and job["worker"] == "worker-a" and job["attempts"] == 1


def test_expired_lease_is_claimed_again_by_another_worker(queue: MongoJobQueue):
    asyncio.run(queue.enqueue("T1"))
    asyncio.run(queue.claim("crashed-worker"))
    # Simulate a crashed worker: its lease ran out a minute ago.
    queue._jobs.docs["T1"]["lease_until"] = datetime.now(UTC) - timedelta(minutes=1)
    assert asyncio.run(queue.claim("healthy-worker")) == "T1"
    assert queue._jobs.docs["T1"]["worker"] == "healthy-worker"
    assert queue._jobs.docs["T1"]["attempts"] == 2


def test_a_live_lease_is_not_stolen(queue: MongoJobQueue):
    asyncio.run(queue.enqueue("T1"))
    asyncio.run(queue.claim("worker-a"))
    assert asyncio.run(queue.claim("worker-b")) is None


def test_jobs_that_keep_crashing_stop_being_retried(queue: MongoJobQueue):
    asyncio.run(queue.enqueue("T1"))
    queue._jobs.docs["T1"]["attempts"] = MAX_ATTEMPTS
    queue._jobs.docs["T1"]["status"] = RUNNING
    queue._jobs.docs["T1"]["lease_until"] = datetime.now(UTC) - timedelta(minutes=1)
    assert asyncio.run(queue.claim("worker-a")) is None


def test_renew_extends_the_lease_only_for_the_owning_worker(queue: MongoJobQueue):
    asyncio.run(queue.enqueue("T1"))
    asyncio.run(queue.claim("worker-a"))
    before = queue._jobs.docs["T1"]["lease_until"]
    asyncio.run(queue.renew("T1", "worker-b"))
    assert queue._jobs.docs["T1"]["lease_until"] == before
    asyncio.run(queue.renew("T1", "worker-a"))
    assert queue._jobs.docs["T1"]["lease_until"] >= before


def test_finish_records_success_or_failure(queue: MongoJobQueue):
    asyncio.run(queue.enqueue("T1"))
    asyncio.run(queue.claim("worker-a"))
    asyncio.run(queue.finish("T1", "worker-a"))
    assert queue._jobs.docs["T1"]["status"] == DONE

    asyncio.run(queue.enqueue("T2"))
    asyncio.run(queue.claim("worker-a"))
    asyncio.run(queue.finish("T2", "worker-a", error="boom"))
    assert queue._jobs.docs["T2"]["status"] == FAILED
    assert queue._jobs.docs["T2"]["error"] == "boom"


class _RecordingPipeline:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.ran: list[str] = []

    async def run(self, tender_id: str) -> None:
        if self.fail:
            raise RuntimeError("pipeline exploded")
        self.ran.append(tender_id)


def test_worker_runs_the_pipeline_and_records_success(queue: MongoJobQueue):
    asyncio.run(queue.enqueue("T1"))
    tender_id = asyncio.run(queue.claim("worker-a"))
    pipeline = _RecordingPipeline()
    container = SimpleNamespace(jobs=queue, pipeline=pipeline)
    asyncio.run(_run_one(container, tender_id, "worker-a"))
    assert pipeline.ran == ["T1"]
    assert queue._jobs.docs["T1"]["status"] == DONE


def test_worker_records_an_unexpected_crash_as_a_failed_job(queue: MongoJobQueue):
    asyncio.run(queue.enqueue("T1"))
    tender_id = asyncio.run(queue.claim("worker-a"))
    container = SimpleNamespace(jobs=queue, pipeline=_RecordingPipeline(fail=True))
    asyncio.run(_run_one(container, tender_id, "worker-a"))
    assert queue._jobs.docs["T1"]["status"] == FAILED
    assert "pipeline exploded" in queue._jobs.docs["T1"]["error"]
