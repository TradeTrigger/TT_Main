from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db_session
from app.models.entities import JobRun
from app.repositories.dashboard import fetch_recent_jobs
from app.schemas.api import JobRequest, JobResponse
from app.services.jobs.queue import enqueue_job

router = APIRouter()


@router.post("/jobs/ingest", response_model=JobResponse)
async def trigger_ingestion(
    payload: JobRequest,
    session: AsyncSession = Depends(get_db_session),
) -> JobResponse:
    settings = get_settings()
    run_id = str(uuid.uuid4())
    job_id = await enqueue_job(settings, "run_ingestion_job", run_id)
    session.add(
        JobRun(
            id=uuid.UUID(run_id),
            job_id=job_id,
            job_name="run_ingestion_job",
            trigger_kind="ingest",
            status="queued",
        )
    )
    await session.commit()
    return JobResponse(status="queued", jobName="run_ingestion_job", jobId=job_id)


@router.post("/jobs/analyze", response_model=JobResponse)
async def trigger_analysis(
    payload: JobRequest,
    session: AsyncSession = Depends(get_db_session),
) -> JobResponse:
    settings = get_settings()
    run_id = str(uuid.uuid4())
    job_id = await enqueue_job(
        settings,
        "run_analysis_job",
        run_id,
        payload.as_of.isoformat() if payload.as_of else None,
    )
    session.add(
        JobRun(
            id=uuid.UUID(run_id),
            job_id=job_id,
            job_name="run_analysis_job",
            trigger_kind="analyze",
            status="queued",
        )
    )
    await session.commit()
    return JobResponse(status="queued", jobName="run_analysis_job", jobId=job_id)


@router.post("/jobs/refresh", response_model=JobResponse)
async def trigger_refresh(
    payload: JobRequest,
    session: AsyncSession = Depends(get_db_session),
) -> JobResponse:
    settings = get_settings()
    run_id = str(uuid.uuid4())
    job_id = await enqueue_job(
        settings,
        "run_full_pipeline_job",
        run_id,
        payload.as_of.isoformat() if payload.as_of else None,
    )
    session.add(
        JobRun(
            id=uuid.UUID(run_id),
            job_id=job_id,
            job_name="run_full_pipeline_job",
            trigger_kind="refresh",
            status="queued",
        )
    )
    await session.commit()
    return JobResponse(status="queued", jobName="run_full_pipeline_job", jobId=job_id)


@router.get("/jobs/recent")
async def recent_jobs(session: AsyncSession = Depends(get_db_session)):
    return await fetch_recent_jobs(session)
