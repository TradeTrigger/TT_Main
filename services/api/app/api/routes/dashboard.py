from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.repositories.dashboard import (
    fetch_admin_settings,
    fetch_dashboard,
    fetch_evaluation_summary,
    fetch_event_explorer,
    fetch_replay,
    fetch_theme_board,
    fetch_weekly_replay,
)
from app.core.config import get_settings

router = APIRouter()


@router.get("/dashboard")
async def dashboard(session: AsyncSession = Depends(get_db_session)):
    return await fetch_dashboard(session)


@router.get("/events")
async def event_explorer(session: AsyncSession = Depends(get_db_session)):
    return await fetch_event_explorer(session)


@router.get("/themes")
async def theme_board(session: AsyncSession = Depends(get_db_session)):
    return await fetch_theme_board(session)


@router.get("/replay/weekly")
async def weekly_replay(session: AsyncSession = Depends(get_db_session)):
    return await fetch_weekly_replay(session)


@router.get("/replay/{date_label}")
async def replay(date_label: str, session: AsyncSession = Depends(get_db_session)):
    return await fetch_replay(session, date_label)


@router.get("/evaluations/summary")
async def evaluation_summary(session: AsyncSession = Depends(get_db_session)):
    return await fetch_evaluation_summary(session)


@router.get("/admin/settings")
async def admin_settings(session: AsyncSession = Depends(get_db_session)):
    return await fetch_admin_settings(session, get_settings())
