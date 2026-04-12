from __future__ import annotations

import pandas as pd

from app.services.replay.calibration import build_day_calibration_review
from app.services.replay.trade_timing import analyze_trade_optimization, summarize_trade_optimizations


def test_build_day_calibration_review_flags_market_headwind_and_gap_fade() -> None:
    review = build_day_calibration_review(
        {
            "marketContext": {
                "kospiCloseReturnPct": -2.8,
                "kosdaqCloseReturnPct": -3.6,
                "summary": "KOSPI -2.80% / KOSDAQ -3.60%",
            },
            "evidenceItems": [{"marketConfirmationScore": 0.21}],
            "predictedThemes": [
                {
                    "name": "HBM/반도체 장비",
                    "confidence": 0.82,
                    "actualOutcome": {
                        "avgLeaderCloseReturnPct": -2.4,
                        "stockResults": [
                            {
                                "ticker": "042700",
                                "name": "한미반도체",
                                "tier": "leader",
                                "openGapPct": 3.4,
                                "closeReturnPct": -2.4,
                                "intradayMovePct": -4.6,
                            }
                        ],
                    },
                }
            ],
        }
    )

    assert review["mismatchLabel"] == "시장 역풍"
    assert any(driver["code"] == "broad_market_headwind" for driver in review["drivers"])
    assert any(action["target"] == "시장 테이프 필터" for action in review["suggestedActions"])


def test_analyze_trade_optimization_finds_best_exit_before_close() -> None:
    bars = pd.DataFrame(
        {
            "Open": [100.0, 104.0, 105.0, 103.0],
            "High": [104.0, 108.0, 106.0, 103.0],
            "Low": [99.5, 103.5, 102.0, 101.0],
            "Close": [104.0, 105.0, 103.0, 102.0],
            "Volume": [1000, 1400, 1300, 1200],
        },
        index=pd.date_range("2026-04-08 09:05", periods=4, freq="5min", tz="Asia/Seoul"),
    )

    optimization = analyze_trade_optimization(
        market_date_label="2026-04-08",
        ticker="042700",
        name="한미반도체",
        intraday=bars,
    )

    assert optimization["availabilityLabel"] == "available"
    assert optimization["bestExitTimeLabel"] == "09:10 KST"
    assert optimization["bestExitReturnPct"] > optimization["closeReturnPct"]
    assert optimization["extraReturnPct"] > 0


def test_summarize_trade_optimizations_aggregates_signal_labels() -> None:
    summary = summarize_trade_optimizations(
        [
            {
                "tradeOptimization": {
                    "availabilityLabel": "available",
                    "chartSignal": "고점 후 VWAP 이탈",
                    "extraReturnPct": 2.4,
                }
            },
            {
                "tradeOptimization": {
                    "availabilityLabel": "available",
                    "chartSignal": "고점 후 VWAP 이탈",
                    "extraReturnPct": 1.1,
                }
            },
            {
                "tradeOptimization": {
                    "availabilityLabel": "available",
                    "chartSignal": "시초 급등 고점",
                    "extraReturnPct": 0.7,
                }
            },
        ]
    )

    assert summary["topSignalLabels"][0] == "고점 후 VWAP 이탈"
    assert summary["averageExtraReturnPct"] == 1.4
