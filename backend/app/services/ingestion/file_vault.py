"""Encrypted file vault backed by MongoDB GridFS.

Every uploaded tender document and every generated report is encrypted (Fernet) and stored in the
database, so the history survives restarts and can be restored from Atlas backups.
"""

import io
from typing import Any

from bson import ObjectId
from cryptography.fernet import Fernet

from app.core.errors import AppError


class VaultError(AppError):
    code = "storage_error"


class FileVault:
    def __init__(self, bucket: Any, key: str) -> None:
        try:
            self._fernet = Fernet(key.encode("utf-8"))
        except (ValueError, TypeError) as exc:
            raise VaultError("FILE_ENCRYPTION_KEY must be a valid Fernet key") from exc
        self._bucket = bucket  # gridfs.AsyncGridFSBucket in production

    async def put(self, filename: str, data: bytes, *, kind: str, tender_id: str) -> str:
        token = self._fernet.encrypt(data)
        file_id = await self._bucket.upload_from_stream(
            filename,
            io.BytesIO(token),
            metadata={"kind": kind, "tender_id": tender_id, "encrypted": True},
        )
        return str(file_id)

    async def delete(self, file_id: str) -> None:
        """Removes a stored file. A missing file is not an error (the delete is idempotent)."""
        try:
            await self._bucket.delete(ObjectId(file_id))
        except Exception:  # already gone, or the id is malformed
            return

    async def get(self, file_id: str) -> bytes:
        try:
            oid = ObjectId(file_id)
        except Exception as exc:  # bson raises InvalidId for malformed ids
            raise VaultError("stored file reference is invalid") from exc
        buffer = io.BytesIO()
        try:
            await self._bucket.download_to_stream(oid, buffer)
            return self._fernet.decrypt(buffer.getvalue())
        except Exception as exc:  # missing file, wrong key or tampered token
            raise VaultError("stored file could not be read") from exc
