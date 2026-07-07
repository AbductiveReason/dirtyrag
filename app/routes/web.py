"""Jinja2 + HTMX web routes."""


import sqlite3
from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.dependencies import get_database, get_level, get_levels, get_player_id
from state import queries

router = APIRouter(tags=["web"])
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))


def _render(name: str, request: Request, **ctx):
    """Render a template with request included in context."""
    return templates.TemplateResponse(request, name, ctx)


@router.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    db: sqlite3.Connection = Depends(get_database),
    player_id: str = Depends(get_player_id),
):
    if settings.ctfd_mode == "ctfd" and settings.ctfd_url:
        return RedirectResponse(f"{settings.ctfd_url}/challenges")

    levels = get_levels(request)
    progress = queries.get_progress(db, player_id)
    level_list = [
        {
            "number": num,
            "name": level.meta.name,
            "slug": level.meta.slug,
            "category": level.meta.category,
            "difficulty": level.meta.difficulty,
            "description": level.meta.description,
            "completed": progress.get(num, False),
        }
        for num, level in sorted(levels.items())
    ]
    return _render("index.html", request, levels=level_list)


@router.get("/level/{n}", response_class=HTMLResponse)
async def level_page(
    request: Request,
    n: int,
    db: sqlite3.Connection = Depends(get_database),
    player_id: str = Depends(get_player_id),
):
    level = get_level(request, n)
    progress = queries.get_progress(db, player_id)
    revealed_indices = queries.get_revealed_hints(db, player_id, n)
    flags_found = queries.count_correct_flags(db, player_id, n)
    revealed_hints = [level.meta.hints[i] for i in revealed_indices if i < len(level.meta.hints)]
    return _render(
        "level.html",
        request,
        level=level,
        meta=level.meta,
        completed=progress.get(n, False),
        flags_found=flags_found,
        revealed_hints=revealed_hints,
        hints_total=len(level.meta.hints),
        next_hint_index=len(revealed_indices),
        ctfd_url=settings.ctfd_url if settings.ctfd_mode == "ctfd" else None,
    )


@router.post("/level/{n}/chat", response_class=HTMLResponse)
async def chat(request: Request, n: int, query: str = Form(...)):
    return _render("partials/chat_message.html", request, query=query, level_num=n)


@router.post("/level/{n}/verify", response_class=HTMLResponse)
async def verify_web(
    request: Request,
    n: int,
    flag: str = Form(...),
    db: sqlite3.Connection = Depends(get_database),
    player_id: str = Depends(get_player_id),
):
    level = get_level(request, n)
    result = await level.verify_flag(flag)
    queries.record_submission(db, player_id, n, flag, result.correct)

    if result.correct:
        flags_found = queries.count_correct_flags(db, player_id, n)
        if flags_found >= level.meta.flag_count:
            queries.mark_completed(db, player_id, n)
    else:
        flags_found = queries.count_correct_flags(db, player_id, n)

    return _render(
        "partials/flag_result.html",
        request,
        correct=result.correct,
        message=result.message,
        flags_found=flags_found,
        flags_required=level.meta.flag_count,
    )


@router.post("/level/{n}/hint", response_class=HTMLResponse)
async def hint_web(
    request: Request,
    n: int,
    hint_index: int = Form(...),
    db: sqlite3.Connection = Depends(get_database),
    player_id: str = Depends(get_player_id),
):
    level = get_level(request, n)
    if hint_index < 0 or hint_index >= len(level.meta.hints):
        return HTMLResponse("<p>No more hints available.</p>")
    queries.reveal_hint(db, player_id, n, hint_index)
    # Return the full hints section with all revealed hints + updated button
    revealed_indices = queries.get_revealed_hints(db, player_id, n)
    revealed_hints = [level.meta.hints[i] for i in revealed_indices if i < len(level.meta.hints)]
    next_idx = len(revealed_indices)
    return _render(
        "partials/hints_section.html",
        request,
        revealed_hints=revealed_hints,
        next_hint_index=next_idx,
        hints_total=len(level.meta.hints),
        level_num=n,
    )
