"""FastAPI app. Run locally from the repo root:
    .venv\\Scripts\\python -m uvicorn jaxa_api.main:app --app-dir server --port 8040
"""
from __future__ import annotations

import asyncio
import contextlib
import logging
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import Settings, get_settings
from .routes import admin_catalog, admin_media, admin_orders, admin_product_media, admin_settings, admin_staff, admin_stats
from .routes import auth as auth_routes
from .routes import events, me, orders, public, reviews, site_config, tg_webhook
from .security import media_host, security_headers
from .services import notify, webhook_autoset
from .static_site import mount_site

log = logging.getLogger("jaxa_api")
MAX_BODY_BYTES = 64 * 1024
MAX_ORDER_BODY_BYTES = 12 * 1024 * 1024  # POST /api/orders carries a card-transfer receipt picture (stage 5b)
MAX_MEDIA_BODY_BYTES = 4 * 1024 * 1024  # POST /api/admin/media: one photo (stage 7)
MAX_SPIN_BODY_BYTES = 15 * 1024 * 1024  # POST /api/admin/products/{id}/spin: 36 base64 frames <= 300 KB each
_SPIN_PATH = re.compile(r"^/api/admin/products/\d{1,12}/spin$")

ERROR_CODES = {400: "bad_request", 401: "unauthorized", 403: "bad_origin", 404: "not_found", 405: "method_not_allowed",
               413: "body_too_large",
               415: "json_required", 422: "invalid_input", 429: "too_many_requests"}

ADMIN_ROUTERS = (admin_catalog.router, admin_orders.router, admin_staff.router, admin_settings.router,
                 admin_stats.router, admin_media.router, admin_product_media.router)
OWN_CODES = frozenset({"forbidden"})  # HTTPException(detail=...) codes that replace the status' default


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    settings = settings or get_settings()
    prod = settings.app_env == "production"

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        task = asyncio.create_task(notify.sender_loop(settings)) if notify.should_run_sender(settings) else None
        if webhook_autoset.should_set(settings):
            hook = asyncio.create_task(webhook_autoset.set_own_webhook(settings))  # never blocks startup
            hook.add_done_callback(lambda t: t.cancelled() or t.exception())  # an error is logged, not raised
        try:
            yield
        finally:
            if task is not None:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task

    app = FastAPI(
        lifespan=lifespan,
        title="Jaxa Barber API",
        docs_url=None if prod else "/api/docs",
        redoc_url=None,
        openapi_url=None if prod else "/api/openapi.json",
    )

    @app.middleware("http")
    async def limit_body(request: Request, call_next):  # type: ignore[no-untyped-def]
        length = request.headers.get("content-length")
        big = {"/api/orders": MAX_ORDER_BODY_BYTES, "/api/admin/media": MAX_MEDIA_BODY_BYTES}
        limit = big.get(request.url.path, MAX_BODY_BYTES) if request.method == "POST" else MAX_BODY_BYTES
        if request.method == "POST" and _SPIN_PATH.match(request.url.path):
            limit = MAX_SPIN_BODY_BYTES
        if length is not None and (not length.isdigit() or int(length) > limit):
            return JSONResponse({"error": "body_too_large"}, status_code=413)
        return await call_next(request)

    app.state.settings = settings
    headers = security_headers(media_host(settings.s3_public_base_url))

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        for key, value in headers.items():
            response.headers.setdefault(key, value)
        if request.url.path.startswith("/api/"):
            response.headers["X-Robots-Tag"] = "noindex"
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = exc.detail if exc.detail in OWN_CODES else ERROR_CODES.get(exc.status_code, "error")
        return JSONResponse({"error": code}, status_code=exc.status_code, headers=getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, __: RequestValidationError) -> JSONResponse:
        return JSONResponse({"error": "invalid_input"}, status_code=422)

    @app.exception_handler(Exception)
    async def crash(_: Request, exc: Exception) -> JSONResponse:
        log.error("unhandled error: %s", type(exc).__name__)  # no message: it may carry personal data
        return JSONResponse({"error": "internal"}, status_code=500)

    app.include_router(public.router)
    app.include_router(site_config.router)
    app.include_router(orders.router)
    app.include_router(tg_webhook.router)
    app.include_router(auth_routes.router)
    app.include_router(me.router)
    app.include_router(reviews.router)
    app.include_router(events.router)
    for admin in ADMIN_ROUTERS:
        app.include_router(admin)
    @app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    async def api_not_found(rest: str) -> JSONResponse:  # unknown /api/* is a JSON 404, never the site's 404 page
        return JSONResponse({"error": "not_found"}, status_code=404)

    if settings.serve_static:
        mount_site(app)  # after /api, so /api/* never falls through to a file
    return app


app = create_app()
