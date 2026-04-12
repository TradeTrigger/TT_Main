from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Finance Helper API"
    env: Literal["local", "staging", "production", "test"] = "local"
    api_prefix: str = "/api/v1"
    log_level: str = "INFO"

    database_url: str = Field(
        default="postgresql+asyncpg://finance:finance@localhost:5432/finance_helper"
    )
    redis_url: str = "redis://localhost:6379/0"
    openai_api_key: str | None = None
    openai_base_url: str | None = None

    prompt_version: str = "baseline-v1"
    evidence_cache_ttl_seconds: int = 60 * 60 * 12
    daily_cost_budget_usd: float = 25.0
    per_job_cost_budget_usd: float = 5.0

    premarket_cron: str = "0 8 * * 1-5"
    postmarket_cron: str = "45 15 * * 1-5"

    model_macro_analyst: str = "gpt-5.4-mini"
    model_sector_analyst: str = "gpt-5.4-mini"
    model_microstructure_analyst: str = "gpt-5.4-mini"
    model_skeptic_analyst: str = "gpt-5.4-mini"
    model_korea_translator: str = "gpt-5.4"
    model_final_judge: str = "gpt-5.4"
    model_replay_calibrator: str = "gpt-5.4-mini"

    alpha_vantage_api_key: str | None = None
    polygon_api_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
