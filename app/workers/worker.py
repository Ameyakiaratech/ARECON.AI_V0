"""Analysis worker. Claims queued tenders from MongoDB and runs the pipeline for each.

Run one or more workers (each one processes one tender at a time):

    uv run python -m app.workers.worker
"""

import asyncio
import logging
import os
import socket

from app.container import Container, build_container
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.services.jobs import MongoJobQueue
from app.services.pretender.service import run_id_from_job

logger = logging.getLogger(__name__)
POLL_SECONDS = 3.0


async def _keep_lease_alive(queue: MongoJobQueue, tender_id: str, worker_id: str) -> None:
    interval = queue.lease.total_seconds() / 3
    while True:
        await asyncio.sleep(interval)
        await queue.renew(tender_id, worker_id)


async def _run_one(container: Container, tender_id: str, worker_id: str) -> None:
    queue = container.jobs
    keeper = asyncio.create_task(_keep_lease_alive(queue, tender_id, worker_id))
    logger.info("analysis started", extra={"tender_id": tender_id, "worker": worker_id})
    try:
        run_id = run_id_from_job(tender_id)
        if run_id is not None:
            await container.pretender.run_analysis(run_id)  # records its own failures on the run
        else:
            await container.pipeline.run(tender_id)  # records its own failures on the tender
        await queue.finish(tender_id, worker_id)
        logger.info("analysis finished", extra={"tender_id": tender_id})
    except Exception as exc:  # defensive: the pipeline normally handles its own errors
        logger.exception("analysis crashed", extra={"tender_id": tender_id})
        await queue.finish(tender_id, worker_id, error=str(exc)[:500] or "worker error")
    finally:
        keeper.cancel()


async def run_worker(settings: Settings, *, poll_seconds: float = POLL_SECONDS) -> None:
    container = build_container(settings)
    await container.mongo.ensure_indexes()
    await container.pretender.ensure_default_bank()
    worker_id = f"{socket.gethostname()}-{os.getpid()}"
    logger.info("worker ready", extra={"worker": worker_id})
    try:
        while True:
            tender_id = await container.jobs.claim(worker_id)
            if tender_id is None:
                await asyncio.sleep(poll_seconds)
                continue
            await _run_one(container, tender_id, worker_id)
    finally:
        await container.close()


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    try:
        asyncio.run(run_worker(settings))
    except KeyboardInterrupt:
        # A job left running keeps its lease; it is re-claimed once the lease expires.
        logger.info("worker stopped")


if __name__ == "__main__":
    main()
