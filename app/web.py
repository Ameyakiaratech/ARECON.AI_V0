"""Serves the marketing website and the workspace from the same origin as the API.

The site is static (HTML, CSS, JS) and lives in ``web/``. It is mounted *after* every API route,
so ``/api/v1``, ``/health`` and ``/docs`` always take priority. If the folder is missing, the API
still starts and the site is skipped with a warning.
"""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

logger = logging.getLogger(__name__)

WEB_ROOT = Path(__file__).resolve().parents[1] / "web"


def mount_website(app: FastAPI, web_root: Path = WEB_ROOT) -> bool:
    if not (web_root / "index.html").is_file():
        logger.warning("website folder not found; API only", extra={"web_root": str(web_root)})
        return False
    app.mount("/", StaticFiles(directory=web_root, html=True), name="website")
    return True
