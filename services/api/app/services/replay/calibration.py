from __future__ import annotations

from collections import Counter
from statistics import mean
from typing import Any

from pydantic import BaseModel, Field, ValidationError


class CalibrationActionPayload(BaseModel):
    target: str
    adjustment: str
    rationale: str


class CalibrationAgentPayload(BaseModel):
    summary: str
    keyDrivers: list[str] = Field(default_factory=list)
    recommendedAdjustments: list[CalibrationActionPayload] = Field(default_factory=list)
    watchouts: list[str] = Field(default_factory=list)
    confidence: float = 0.55


def build_day_calibration_review(day_item: dict[str, Any]) -> dict[str, Any]:
    predicted_themes = day_item.get("predictedThemes", [])
    market_context = day_item.get("marketContext", {})
    evidence_items = day_item.get("evidenceItems", [])

    if not predicted_themes:
        return {
            "mismatchLabel": "신호 부족",
            "deviationScore": 0.18,
            "calibrationConfidence": 0.52,
            "summary": "당일에는 유의미한 예측 테마가 없어 보정에 활용할 만한 신호가 제한적이었습니다.",
            "drivers": [
                {
                    "code": "no_theme_generated",
                    "label": "테마 신호 부족",
                    "impactLabel": "중간",
                    "reason": "장전 시점 근거 패킷에서 한국장으로 번역할 만한 강한 테마가 충분히 형성되지 않았습니다.",
                    "evidence": market_context.get("summary", "시장 요약 없음"),
                }
            ],
            "suggestedActions": [
                {
                    "target": "테마 생성 임계치",
                    "adjustment": "모니터링 유지",
                    "rationale": "신호가 적은 날에는 억지 예측보다 공백을 허용하는 쪽이 안전합니다.",
                }
            ],
        }

    top_theme = predicted_themes[0]
    actual_outcome = top_theme.get("actualOutcome", {})
    leader_results = [item for item in actual_outcome.get("stockResults", []) if item.get("tier") == "leader"]
    second_tier_results = [
        item for item in actual_outcome.get("stockResults", []) if item.get("tier") == "second_tier"
    ]
    avg_leader_return = float(actual_outcome.get("avgLeaderCloseReturnPct", 0.0))
    confidence = float(top_theme.get("confidence", 0.0))
    avg_confirmation = (
        mean(float(item.get("marketConfirmationScore", 0.0)) for item in evidence_items)
        if evidence_items
        else 0.0
    )
    kospi_return = float(market_context.get("kospiCloseReturnPct", 0.0))
    kosdaq_return = float(market_context.get("kosdaqCloseReturnPct", 0.0))
    avg_open_gap = mean(float(item.get("openGapPct", 0.0)) for item in leader_results) if leader_results else 0.0
    avg_intraday = mean(float(item.get("intradayMovePct", 0.0)) for item in leader_results) if leader_results else 0.0
    avg_second_tier_return = (
        mean(float(item.get("closeReturnPct", 0.0)) for item in second_tier_results)
        if second_tier_results
        else None
    )

    drivers: list[dict[str, str]] = []
    actions: list[dict[str, str]] = []
    severity = 0.22

    def add_driver(
        code: str,
        label: str,
        impact_label: str,
        reason: str,
        evidence: str,
        action_target: str,
        action_adjustment: str,
        action_rationale: str,
        floor: float,
    ) -> None:
        nonlocal severity
        if any(existing["code"] == code for existing in drivers):
            return
        drivers.append(
            {
                "code": code,
                "label": label,
                "impactLabel": impact_label,
                "reason": reason,
                "evidence": evidence,
            }
        )
        actions.append(
            {
                "target": action_target,
                "adjustment": action_adjustment,
                "rationale": action_rationale,
            }
        )
        severity = max(severity, floor)

    if min(kospi_return, kosdaq_return) <= -2.0 and avg_leader_return <= 0.5:
        add_driver(
            code="broad_market_headwind",
            label="시장 전반 역풍",
            impact_label="높음",
            reason="테마 자체보다 한국장 전체 리스크 오프 흐름이 더 강하게 작용했습니다.",
            evidence=f"KOSPI {kospi_return:+.2f}% / KOSDAQ {kosdaq_return:+.2f}%",
            action_target="시장 테이프 필터",
            action_adjustment="하향 보정 강화",
            action_rationale="장전 예측 전에 KOSPI·KOSDAQ 선행 리스크 오프 신호가 강하면 테마 점수를 감산해야 합니다.",
            floor=0.82,
        )

    if confidence >= 0.72 and avg_leader_return < 1.0:
        add_driver(
            code="confidence_overshoot",
            label="확신 과대",
            impact_label="높음",
            reason="예측 확신에 비해 실제 주도주 성과가 충분히 따라오지 못했습니다.",
            evidence=f"예측 확신 {confidence:.2f} / 실제 평균 수익률 {avg_leader_return:+.2f}%",
            action_target="최종 확신 점수",
            action_adjustment="상단 캡 축소",
            action_rationale="확인 점수가 약한 날에는 높은 확신을 제한해야 합니다.",
            floor=0.76,
        )

    if avg_confirmation < 0.35 and confidence >= 0.65:
        add_driver(
            code="weak_confirmation",
            label="미국 반응 확인 부족",
            impact_label="중간",
            reason="뉴스는 있었지만 미국 시장 반응이 충분히 동조하지 않았습니다.",
            evidence=f"평균 시장 확인 점수 {avg_confirmation:.2f}",
            action_target="시장 확인 점수",
            action_adjustment="하한 상향",
            action_rationale="교차 자산 확인이 약하면 한국 테마 번역 점수를 낮춰야 합니다.",
            floor=0.68,
        )

    if avg_open_gap >= 2.5 and avg_intraday <= -1.0:
        add_driver(
            code="gap_fade",
            label="갭상승 후 이탈",
            impact_label="높음",
            reason="시가에서 이미 선반영된 뒤 장중에 수급이 빠지며 수익이 축소됐습니다.",
            evidence=f"평균 시가 갭 {avg_open_gap:+.2f}% / 장중 변동 {avg_intraday:+.2f}%",
            action_target="갭 페이드 리스크",
            action_adjustment="상향",
            action_rationale="장전 강세 예측이라도 시가 과열 패턴은 별도 경고로 분리해야 합니다.",
            floor=0.8,
        )

    if avg_second_tier_return is not None and avg_second_tier_return - avg_leader_return >= 2.0:
        add_driver(
            code="leader_selection_miss",
            label="주도주 선별 미스",
            impact_label="중간",
            reason="같은 테마 안에서도 2등주가 주도주보다 더 강했습니다.",
            evidence=f"주도주 {avg_leader_return:+.2f}% / 2등주 {avg_second_tier_return:+.2f}%",
            action_target="리더 랭킹 가중치",
            action_adjustment="재조정",
            action_rationale="한국 수급 민감도와 단기 탄력 점수를 더 크게 반영할 필요가 있습니다.",
            floor=0.64,
        )

    if confidence < 0.58 and avg_leader_return >= 3.0:
        add_driver(
            code="underweighted_signal",
            label="신호 과소평가",
            impact_label="중간",
            reason="낮게 본 신호가 실제로는 강한 테마 수익으로 이어졌습니다.",
            evidence=f"예측 확신 {confidence:.2f} / 실제 평균 수익률 {avg_leader_return:+.2f}%",
            action_target="테마 번역 점수",
            action_adjustment="상향 검토",
            action_rationale="같은 유형의 사건에서 한국 민감도가 더 높았는지 재평가해야 합니다.",
            floor=0.61,
        )

    if not drivers:
        drivers.append(
            {
                "code": "aligned_result",
                "label": "예측과 결과 정합",
                "impactLabel": "낮음",
                "reason": "주요 예측과 실제 테마 성과가 대체로 같은 방향으로 움직였습니다.",
                "evidence": f"주도주 평균 수익률 {avg_leader_return:+.2f}%",
            }
        )
        actions.append(
            {
                "target": "현재 스코어링",
                "adjustment": "유지",
                "rationale": "현 규칙을 유지하되 같은 패턴이 반복되는지 추가 관찰하면 됩니다.",
            }
        )

    mismatch_label = _mismatch_label(drivers[0]["code"], avg_leader_return)
    calibration_confidence = min(
        0.92,
        round(0.52 + min(len(evidence_items), 4) * 0.05 + (0.08 if leader_results else 0.0), 2),
    )
    summary = (
        f"{top_theme.get('name', '상위 테마')} 예측은 {mismatch_label}으로 평가됩니다. "
        f"핵심 원인은 {drivers[0]['label']}이며, {drivers[0]['evidence']}가 가장 큰 차이 신호였습니다."
    )

    return {
        "mismatchLabel": mismatch_label,
        "deviationScore": round(severity, 2),
        "calibrationConfidence": calibration_confidence,
        "summary": summary,
        "drivers": drivers[:3],
        "suggestedActions": _dedupe_actions(actions)[:3],
    }


def build_weekly_calibration_summary(
    day_items: list[dict[str, Any]],
    role: str,
    model: str,
    model_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    reviews = [item["calibrationReview"] for item in day_items if item.get("calibrationReview")]
    deviation_scores = [float(review["deviationScore"]) for review in reviews]
    meaningful_days = [review for review in reviews if float(review["deviationScore"]) >= 0.55]
    driver_counts = Counter(
        driver["label"]
        for review in reviews
        for driver in review.get("drivers", [])[:1]
    )
    top_driver_labels = [label for label, _count in driver_counts.most_common(3)]
    action_pool = _dedupe_actions(
        [
            action
            for review in meaningful_days
            for action in review.get("suggestedActions", [])
        ]
    )[:4]

    base_summary = (
        f"최근 {len(reviews)}거래일 중 {len(meaningful_days)}일에서 의미 있는 오차가 확인됐습니다. "
        f"반복 원인은 {', '.join(top_driver_labels) if top_driver_labels else '뚜렷한 반복 없음'}입니다."
    )
    watchouts = [
        "장전 강세 신호라도 KOSDAQ 급락 구간에서는 감산 필터를 우선 적용하세요.",
        "시가 갭이 과하면 추격보다 15분 후 체결 강도 확인이 필요합니다.",
    ]

    analysis_mode = "deterministic"
    summary = base_summary
    confidence = 0.58

    if model_payload:
        analysis_mode = "model_augmented"
        summary = model_payload.get("summary") or base_summary
        confidence = float(model_payload.get("confidence", 0.58))
        if not top_driver_labels:
            top_driver_labels = model_payload.get("keyDrivers", [])[:3]
        if model_payload.get("recommendedAdjustments"):
            action_pool = _dedupe_actions(
                [*action_pool, *model_payload["recommendedAdjustments"]]
            )[:4]
        if model_payload.get("watchouts"):
            watchouts = model_payload["watchouts"][:4]

    return {
        "analysisMode": analysis_mode,
        "role": role,
        "model": model,
        "summary": summary,
        "daysWithMeaningfulMismatch": len(meaningful_days),
        "averageDeviationScore": round(mean(deviation_scores), 2) if deviation_scores else 0.0,
        "topDriverLabels": top_driver_labels,
        "suggestedAdjustments": action_pool,
        "watchouts": watchouts,
        "confidence": round(confidence, 2),
    }


def normalize_calibration_agent_payload(raw: dict[str, Any]) -> dict[str, Any] | None:
    try:
        payload = CalibrationAgentPayload.model_validate(raw)
    except ValidationError:
        return None

    return {
        "summary": payload.summary,
        "keyDrivers": payload.keyDrivers[:4],
        "recommendedAdjustments": [
            {
                "target": action.target,
                "adjustment": action.adjustment,
                "rationale": action.rationale,
            }
            for action in payload.recommendedAdjustments[:4]
        ],
        "watchouts": payload.watchouts[:4],
        "confidence": round(float(payload.confidence), 2),
    }


def _dedupe_actions(actions: list[dict[str, str]]) -> list[dict[str, str]]:
    deduped: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for action in actions:
        key = (action["target"], action["adjustment"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(action)
    return deduped


def _mismatch_label(primary_code: str, avg_leader_return: float) -> str:
    if primary_code == "broad_market_headwind":
        return "시장 역풍"
    if primary_code == "gap_fade":
        return "갭상승 후 이탈"
    if primary_code == "leader_selection_miss":
        return "주도주 선별 미스"
    if primary_code == "underweighted_signal":
        return "신호 과소평가"
    if primary_code in {"confidence_overshoot", "weak_confirmation"}:
        return "과신 실패"
    if avg_leader_return >= 1.0:
        return "정합"
    return "보통 오차"
