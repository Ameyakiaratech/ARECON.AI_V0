"""MongoDB Atlas connections and index management.

Two clients are created on purpose:
* ``db``        - read/write application identity.
* ``broker_db`` - read-only identity used only by the security-layer broker.
"""

import logging

from pymongo import ASCENDING, AsyncMongoClient, IndexModel
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import Settings

logger = logging.getLogger(__name__)


class MongoConnection:
    def __init__(self, settings: Settings) -> None:
        timeout_ms = 10_000
        self._app_client: AsyncMongoClient = AsyncMongoClient(
            settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=timeout_ms
        )
        configured_broker_uri = (
            settings.mongodb_broker_uri.get_secret_value() if settings.mongodb_broker_uri else ""
        )
        broker_uri = configured_broker_uri or settings.mongodb_uri.get_secret_value()
        self._broker_client: AsyncMongoClient = AsyncMongoClient(
            broker_uri, serverSelectionTimeoutMS=timeout_ms
        )
        self.db: AsyncDatabase = self._app_client[settings.mongodb_db_name]
        self.broker_db: AsyncDatabase = self._broker_client[settings.mongodb_db_name]

    async def ping(self) -> None:
        await self._app_client.admin.command("ping")

    async def ensure_indexes(self) -> None:
        indexes: dict[str, list[IndexModel]] = {
            "tenders": [IndexModel([("created_by", ASCENDING)])],
            "chunks": [IndexModel([("tender_id", ASCENDING)])],
            "bank_questions": [IndexModel([("version", ASCENDING)])],
            "tender_questions": [IndexModel([("tender_id", ASCENDING)])],
            "answers": [IndexModel([("tender_id", ASCENDING), ("section", ASCENDING)])],
            "summaries": [IndexModel([("tender_id", ASCENDING)])],
            "reports": [IndexModel([("tender_id", ASCENDING), ("version", ASCENDING)], unique=True)],
            "users": [IndexModel([("username", ASCENDING)], unique=True)],
            "audit_log": [IndexModel([("tender_id", ASCENDING), ("ts", ASCENDING)])],
            "jobs": [IndexModel([("status", ASCENDING), ("enqueued_at", ASCENDING)])],
            "pretender_projects": [IndexModel([("created_by", ASCENDING), ("created_at", ASCENDING)])],
            "pretender_runs": [IndexModel([("project_id", ASCENDING), ("status", ASCENDING)])],
            "pretender_answers": [IndexModel([("run_id", ASCENDING)])],
            "pretender_reports": [IndexModel([("project_id", ASCENDING), ("created_at", ASCENDING)])],
            "pretender_question_banks": [IndexModel([("version", ASCENDING)], unique=True)],
        }
        for name, models in indexes.items():
            await self.db[name].create_indexes(models)
        logger.info("MongoDB indexes ensured")

    async def close(self) -> None:
        await self._app_client.close()
        await self._broker_client.close()
