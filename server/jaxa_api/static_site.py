"""SERVE_STATIC=1: the API app also serves the site (web/obsidian-ice-design) at /. Used locally, by the browser
tests and on Livops (stage 9). Same caching as vercel.json: /assets and /vendor are immutable for a year."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

SITE_DIR = Path(__file__).resolve().parents[2] / "web" / "obsidian-ice-design"
LONG_CACHE = "public, max-age=31536000, immutable"


class SiteFiles(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        # starlette hands over an OS path (backslashes on Windows)
        if path.replace("\\", "/").startswith(("assets/", "vendor/")) and response.status_code == 200:
            response.headers["Cache-Control"] = LONG_CACHE
        return response


def mount_site(app: FastAPI, site_dir: Path = SITE_DIR) -> None:
    app.mount("/", SiteFiles(directory=str(site_dir), html=True), name="site")
