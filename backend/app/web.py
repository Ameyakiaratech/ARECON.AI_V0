"""Serves the marketing website and the workspace from the same origin as the API.

The site is static (HTML, CSS, JS) and lives in ``frontend/web/`` at the repository root.
It is mounted *after* every API route, so ``/api/v1``, ``/health`` and ``/docs`` always take
priority. If the folder is missing, the API still starts and the site is skipped with a warning.
"""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

logger = logging.getLogger(__name__)

WEB_ROOT = Path(__file__).resolve().parents[2] / "frontend" / "web"


def mount_website(app: FastAPI, web_root: Path = WEB_ROOT) -> bool:
    if not (web_root / "index.html").is_file():
        logger.warning("website folder not found; API only", extra={"web_root": str(web_root)})
        return False

    landing = web_root / "landing.html"

    # The cinematic landing page is the root. The home page stays at /index.html. This route is registered
    # before the static mount, so it takes precedence over the mount's default document for "/".
    @app.get("/", include_in_schema=False)
    def landing_page() -> FileResponse:
        return FileResponse(landing, media_type="text/html")

    app.mount("/", StaticFiles(directory=web_root, html=True), name="website")
    return True
