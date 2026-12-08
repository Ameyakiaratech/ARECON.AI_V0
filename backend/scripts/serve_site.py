"""Serve only the website (no database or Redis needed). API calls will fail until the full app runs.

uv run python -m scripts.serve_site
"""

import uvicorn
from fastapi import FastAPI

from app.web import mount_website


def build() -> FastAPI:
    app = FastAPI(title="Arecon website preview", docs_url=None, redoc_url=None)
    mount_website(app)
    return app


if __name__ == "__main__":
    uvicorn.run(build(), host="127.0.0.1", port=8000)
