from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from typing import Any

from openai import AsyncOpenAI

from app.core.config import Settings
from app.core.logging import get_logger
from app.services.agents.router import ModelRouter, ROLE_PROMPTS

logger = get_logger(__name__)


@dataclass(slots=True)
class AgentResult:
    role: str
    model: str
    content: dict[str, Any]
    latency_ms: int
    cached_input_tokens: int
    cost_usd: float


class AgentOrchestrator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.router = ModelRouter(settings)
        self.client = (
            AsyncOpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)
            if settings.openai_api_key
            else None
        )

    async def run_role(
        self,
        role: str,
        evidence_pack: dict[str, Any],
        background: bool = False,
    ) -> AgentResult:
        model = self.router.model_for(role)
        prompt = ROLE_PROMPTS[role]
        evidence_json = json.dumps(evidence_pack, ensure_ascii=False, sort_keys=True)
        input_hash = hashlib.sha256(f"{role}:{evidence_json}".encode("utf-8")).hexdigest()

        if not self.client:
            return AgentResult(
                role=role,
                model=model,
                content={
                    "thesis": (
                        f"{role} 로컬 대체 분석: API 키가 없어 "
                        "결정론적 규칙 기반 결과를 반환합니다."
                    ),
                    "confidence": 0.45,
                    "evidence": evidence_pack,
                    "input_hash": input_hash,
                },
                latency_ms=0,
                cached_input_tokens=0,
                cost_usd=0.0,
            )

        start = time.perf_counter()
        response = await self.client.responses.create(
            model=model,
            background=background,
            input=[
                {
                    "role": "system",
                    "content": [
                        {
                            "type": "input_text",
                            "text": (
                                "당신은 개인용 크로스마켓 리서치 시스템의 전문 분석가입니다. "
                                "증거가 부족하면 확신을 낮추고 불확실성을 명시하세요. "
                                "반드시 JSON 객체만 반환하세요."
                            ),
                        }
                    ],
                },
                {
                    "role": "developer",
                    "content": [{"type": "input_text", "text": prompt}],
                },
                {
                    "role": "user",
                    "content": [{"type": "input_text", "text": evidence_json}],
                },
            ],
            metadata={"role": role, "prompt_version": self.settings.prompt_version},
        )
        latency_ms = int((time.perf_counter() - start) * 1000)
        output_text = getattr(response, "output_text", "") or "{}"
        try:
            content = json.loads(output_text)
        except json.JSONDecodeError:
            content = {"thesis": output_text, "confidence": 0.4, "input_hash": input_hash}
        usage = getattr(response, "usage", None)
        cached_tokens = 0
        if usage and getattr(usage, "input_tokens_details", None):
            cached_tokens = int(getattr(usage.input_tokens_details, "cached_tokens", 0))
        logger.info(
            "agent_run_complete",
            role=role,
            model=model,
            latency_ms=latency_ms,
            cached_tokens=cached_tokens,
        )
        return AgentResult(
            role=role,
            model=model,
            content=content,
            latency_ms=latency_ms,
            cached_input_tokens=cached_tokens,
            cost_usd=0.0,
        )
