"""Bounded upload reading. Files are cut off at the size limit so memory use stays predictable."""

from fastapi import UploadFile

from app.core.config import Settings
from app.core.errors import FileRejectedError


async def read_upload(upload: UploadFile, settings: Settings) -> tuple[str, bytes]:
    limit = settings.max_upload_bytes
    data = await upload.read(limit + 1)
    if len(data) > limit:
        raise FileRejectedError(f"file exceeds the {settings.max_upload_mb} MB limit")
    return upload.filename or "document", data
