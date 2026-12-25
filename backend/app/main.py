from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.ai.client import close_sarvam_client, init_sarvam_client
from app.config import get_settings
from app.database import init_db
from app.routers import auth, dashboard, demo, elder, memories, notes, relationships, relatives, reminders, voice

logger = logging.getLogger("aangan.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    await init_sarvam_client()
    try:
        yield
    finally:
        await close_sarvam_client()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Aangan API",
        version="0.1.0",
        description=(
            "Aangan — The little things that keep us close. "
            "Private, AI-assisted family relationship companion API."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        if request.url.path.startswith("/api/v1/elder-links"):
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["Cache-Control"] = "no-store, private"
        else:
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            if request.url.path.startswith("/api/"):
                response.headers["Cache-Control"] = "no-store, private"
        return response

    @app.exception_handler(Exception)
    async def safe_exception_handler(request: Request, exc: Exception):  # type: ignore[no-untyped-def]
        # Log only exception type/route server-side; never log raw messages that may contain DSNs or secrets.
        logger.error("Unhandled %s on %s %s", type(exc).__name__, request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "Something went wrong on our side. Please try again."},
        )

    @app.get("/health", tags=["System"])
    def health() -> dict[str, object]:
        return {
            "status": "ok",
            "service": "aangan-api",
            "version": "0.1.0",
            "auth_mode": settings.auth_mode,
            "sarvam_configured": settings.sarvam_configured,
        }

    api_prefix = "/api/v1"
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(dashboard.router, prefix=api_prefix)
    app.include_router(relatives.router, prefix=api_prefix)
    app.include_router(relationships.router, prefix=api_prefix)
    app.include_router(reminders.router, prefix=api_prefix)
    app.include_router(notes.router, prefix=api_prefix)
    app.include_router(memories.router, prefix=api_prefix)
    app.include_router(voice.router, prefix=api_prefix)
    app.include_router(elder.router, prefix=api_prefix)
    app.include_router(demo.router, prefix=api_prefix)

    return app


app = create_app()
