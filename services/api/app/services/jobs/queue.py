from __future__ import annotations

from uuid import uuid4

from arq import create_pool
from arq.connections import RedisSettings

from app.core.config import Settings


async def enqueue_job(settings: Settings, job_name: str, *args) -> str:
    pool = await create_pool(RedisSettings.from_dsn(settings.redis_url))
    job = await pool.enqueue_job(job_name, *args)
    return job.job_id if job else str(uuid4())

