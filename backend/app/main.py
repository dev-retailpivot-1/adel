"""Punto de entrada de la API FastAPI."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .api.routes import router
from .api.auth import router as auth_router
from .api.admin import router as admin_router
from .api.experiences import router as experiences_router

app = FastAPI(title=settings.app_name, version="0.1.0")

# CORS: permite que el frontend (Next.js) llame a la API desde el navegador.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://frontend:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(experiences_router)


@app.get("/health")
def health() -> dict:
    db_status = "memory"
    if settings.database_url:
        try:
            from .db import get_session
            from sqlalchemy import text

            with get_session() as session:
                session.execute(text("SELECT 1"))
            db_status = "postgres"
        except Exception as exc:  # pragma: no cover
            db_status = f"error: {exc}"
    return {
        "status": "ok",
        "app": settings.app_name,
        "env": settings.env,
        "database": db_status,
    }
