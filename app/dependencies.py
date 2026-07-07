"""FastAPI dependency injection."""


import sqlite3
from typing import AsyncIterator

from fastapi import Depends, HTTPException, Request

from app.config import settings
from levels.base import BaseLevel, PipelineConfig
from levels.loader import load_levels
from state.db import get_db
from state.queries import get_or_create_player
from storage.backend import S3Backend


async def lifespan_state() -> dict:
    """Initialize shared resources at app startup."""
    db = get_db(settings.dirtyrag_db)
    storage = S3Backend(
        endpoint_url=settings.s3_endpoint_url or None,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        bucket=settings.s3_bucket,
        region=settings.s3_region,
    )
    levels = load_levels()
    return {"db": db, "storage": storage, "levels": levels}


def get_database(request: Request) -> sqlite3.Connection:
    return request.app.state.db


def get_storage(request: Request) -> S3Backend:
    return request.app.state.storage


def get_levels(request: Request) -> dict[int, BaseLevel]:
    return request.app.state.levels


def get_level(request: Request, n: int) -> BaseLevel:
    levels = get_levels(request)
    if n not in levels:
        raise HTTPException(status_code=404, detail=f"Level {n} not found")
    return levels[n]


def get_pipeline_config(request: Request, n: int) -> PipelineConfig:
    level = get_level(request, n)
    storage = get_storage(request)
    return level.get_pipeline_config(
        qdrant_url=settings.qdrant_url,
        qdrant_api_key=settings.qdrant_api_key,
        storage=storage,
    )


def get_player_id(
    request: Request,
    db: sqlite3.Connection = Depends(get_database),
) -> str:
    """Get or create player from session cookie."""
    player_name = request.cookies.get("dirtyrag_player", "anonymous")
    player = get_or_create_player(db, player_name)
    return player.id
