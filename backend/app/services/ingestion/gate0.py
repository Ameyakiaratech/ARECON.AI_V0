"""Gate 0 - file checks before anything is stored or parsed.

Checks: extension allow-list, non-empty, size limit, magic bytes match the extension,
OOXML container sanity for DOCX/XLSX, and a malware scan (fails closed).
"""

import asyncio
import io
import re
import struct
import zipfile
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from app.core.config import Settings
from app.core.errors import FileRejectedError

PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"
SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._()\-]")


class ScanVerdict(StrEnum):
    CLEAN = "clean"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class ValidatedUpload:
    name: str
    extension: str
    data: bytes
    scan: ScanVerdict


def sanitise_filename(filename: str) -> str:
    base = Path(filename).name or "document"
    return SAFE_NAME_RE.sub("_", base)[:200]


def _check_container(extension: str, data: bytes) -> None:
    if extension == "pdf":
        if not data.startswith(PDF_MAGIC):
            raise FileRejectedError("content does not match a PDF file")
        return
    if not data.startswith(ZIP_MAGIC):
        raise FileRejectedError(f"content does not match a {extension.upper()} file")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = set(archive.namelist())
    except zipfile.BadZipFile as exc:
        raise FileRejectedError(f"corrupt {extension.upper()} container") from exc
    if "[Content_Types].xml" not in names:
        raise FileRejectedError(f"not a valid {extension.upper()} package")


async def scan_for_malware(data: bytes, settings: Settings) -> ScanVerdict:
    """Scan with ClamAV (INSTREAM over TCP). Fails closed when a scanner is required but unavailable."""
    if not settings.clamav_host:
        if settings.malware_scan_required:
            raise FileRejectedError("malware scanner is required but not configured")
        return ScanVerdict.SKIPPED
    try:
        reply = await _clamd_instream(data, settings.clamav_host, settings.clamav_port)
    except (TimeoutError, OSError) as exc:
        raise FileRejectedError("malware scan unavailable; upload rejected") from exc
    if reply.endswith("OK"):
        return ScanVerdict.CLEAN
    raise FileRejectedError("upload rejected by malware scan")


async def _clamd_instream(data: bytes, host: str, port: int, timeout: float = 15.0) -> str:
    reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout)
    try:
        writer.write(b"zINSTREAM\0")
        for start in range(0, len(data), 2048):
            chunk = data[start : start + 2048]
            writer.write(struct.pack("!L", len(chunk)) + chunk)
        writer.write(struct.pack("!L", 0))
        await writer.drain()
        raw = await asyncio.wait_for(reader.read(4096), timeout)
    finally:
        writer.close()
        await writer.wait_closed()
    return raw.decode("utf-8", errors="replace").strip("\x00\n ")


async def validate_upload(filename: str, data: bytes, settings: Settings) -> ValidatedUpload:
    name = sanitise_filename(filename)
    extension = Path(name).suffix.lower().lstrip(".")
    if extension not in settings.allowed_extensions:
        raise FileRejectedError(
            f"file type '.{extension}' is not allowed",
            details={"allowed": settings.allowed_extensions},
        )
    if not data:
        raise FileRejectedError("file is empty")
    if len(data) > settings.max_upload_bytes:
        raise FileRejectedError(f"file exceeds the {settings.max_upload_mb} MB limit")
    _check_container(extension, data)
    verdict = await scan_for_malware(data, settings)
    return ValidatedUpload(name=name, extension=extension, data=data, scan=verdict)
