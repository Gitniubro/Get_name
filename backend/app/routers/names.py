"""API routes for name generation."""

from __future__ import annotations

from fastapi import APIRouter

from app.models import (
    DatabaseCode,
    DatabaseInfo,
    DatabaseListResponse,
    GenerateRequest,
    GenerateResponse,
)
from app.namer import ALL_DATABASES, generate_names

router = APIRouter(prefix="/names", tags=["names"])


@router.post("/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest) -> dict:
    """Generate Chinese names from classical poetry."""
    db_codes = [db.value for db in request.databases]
    result = generate_names(
        surname=request.surname,
        gender=request.gender.value,
        given_length=request.given_length.value,
        count=request.count,
        seed=request.seed,
        databases=db_codes,
        excluded=request.excluded,
        stroke_min=request.stroke_min,
        stroke_max=request.stroke_max,
        banned_pinyin=request.banned_pinyin,
        bad_initials=request.bad_initials,
        enable_eval=request.enable_eval,
        enable_rank=request.enable_rank,
        top_n=request.top_n,
    )
    return result


@router.get("/databases", response_model=DatabaseListResponse)
async def list_databases() -> dict:
    """List all available classical text databases."""
    databases = []
    for code, meta in ALL_DATABASES.items():
        databases.append(
            DatabaseInfo(
                code=code,
                display=meta["display"],
                repo=meta["repo"],
            )
        )
    return {"databases": databases}
