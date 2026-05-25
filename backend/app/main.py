"""FastAPI application entry point."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers import names

app = FastAPI(
    title="get_name API",
    description="中文古诗文起名 API — 整合多源古典语料",
    version="0.1.0",
)

# CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(names.router)


def _get_static_dir() -> Path | None:
    """Find the frontend static files directory (works both in dev and PyInstaller)."""
    # When running from PyInstaller, sys._MEIPASS points to the temp extraction dir
    if getattr(sys, 'frozen', False):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).parent.parent.parent

    candidates = [
        base / "frontend" / "dist",
        base / "dist",
    ]
    for c in candidates:
        if c.exists() and (c / "index.html").exists():
            return c
    return None


static_dir = _get_static_dir()
if static_dir:
    # Serve static files from frontend/dist
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")
else:
    @app.get("/")
    async def root() -> dict:
        return {"message": "get_name API", "docs": "/docs"}
