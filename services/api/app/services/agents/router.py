from __future__ import annotations

from app.core.config import Settings


class ModelRouter:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.role_map = {
            "macro_analyst": settings.model_macro_analyst,
            "sector_analyst": settings.model_sector_analyst,
            "microstructure_analyst": settings.model_microstructure_analyst,
            "skeptic_analyst": settings.model_skeptic_analyst,
            "korea_translator": settings.model_korea_translator,
            "final_judge": settings.model_final_judge,
            "replay_calibrator": settings.model_replay_calibrator,
        }

    def model_for(self, role: str) -> str:
        return self.role_map[role]


ROLE_PROMPTS: dict[str, str] = {
    "macro_analyst": "미국 정책, 금리, 달러, 원자재, 경기 지표가 다음 한국장에 미치는 1차 경로를 분석한다.",
    "sector_analyst": "미국 섹터 반응, 관련 기업, 수혜 산업 체인을 바탕으로 테마 확산 가능성을 분석한다.",
    "microstructure_analyst": "갭상승 후 밀림, 거래대금 집중도, 전일 선행 상승 여부 등 단기 수급 리스크를 분석한다.",
    "skeptic_analyst": "과적합, 선반영, 데이터 누락, 반례 가능성을 제기하고 확신을 낮출 요소를 정리한다.",
    "korea_translator": "미국 검증 이벤트를 한국 상장사와 테마로 명시적으로 번역하고 1등주/2등주를 구분한다.",
    "final_judge": "모든 에이전트의 합의와 이견을 비교하고 근거 부족 영역을 불확실성으로 남긴다.",
    "replay_calibrator": (
        "리플레이 결과에서 예측과 실제 한국장 반응이 왜 달라졌는지 분석한다. "
        "반드시 JSON 객체만 반환하고 summary, keyDrivers, recommendedAdjustments, watchouts, confidence를 포함한다. "
        "recommendedAdjustments는 target, adjustment, rationale 필드를 가진 객체 배열이어야 한다."
    ),
}
