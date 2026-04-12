from __future__ import annotations

from statistics import mean
from typing import Any

import pandas as pd


def analyze_trade_optimization(
    market_date_label: str,
    ticker: str,
    name: str,
    intraday: pd.DataFrame,
) -> dict[str, Any]:
    if intraday.empty:
        return _unavailable_trade_optimization(ticker=ticker, name=name)

    bars = intraday.sort_index().copy()
    if "Open" not in bars or "High" not in bars or "Close" not in bars:
        return _unavailable_trade_optimization(ticker=ticker, name=name)

    entry_price = float(bars.iloc[0]["Open"])
    if entry_price <= 0:
        return _unavailable_trade_optimization(ticker=ticker, name=name)

    high_at = bars["High"].astype(float).idxmax()
    high_row = bars.loc[high_at]
    best_exit_price = float(high_row["High"])
    close_price = float(bars.iloc[-1]["Close"])
    best_exit_return = round(((best_exit_price - entry_price) / entry_price) * 100, 2)
    close_return = round(((close_price - entry_price) / entry_price) * 100, 2)
    extra_return = round(best_exit_return - close_return, 2)

    vwap = _vwap_series(bars)
    post_peak = bars.loc[high_at:]
    vwap_break = None
    if not post_peak.empty:
        for timestamp, row in post_peak.iloc[1:].iterrows():
            if float(row["Close"]) < float(vwap.loc[timestamp]):
                vwap_break = timestamp
                break

    signal_label = _signal_label(high_at, bars.index[-1], extra_return, vwap_break is not None)
    execution_note = _execution_note(
        market_date_label=market_date_label,
        high_at=high_at,
        best_exit_return=best_exit_return,
        close_return=close_return,
        extra_return=extra_return,
        vwap_break=vwap_break,
    )

    return {
        "availabilityLabel": "available",
        "ticker": ticker,
        "name": name,
        "barInterval": "5m",
        "entryAssumption": "시가 진입 가정",
        "bestExitTimeLabel": high_at.tz_convert("Asia/Seoul").strftime("%H:%M KST")
        if getattr(high_at, "tzinfo", None)
        else high_at.strftime("%H:%M KST"),
        "bestExitReturnPct": best_exit_return,
        "closeReturnPct": close_return,
        "extraReturnPct": extra_return,
        "chartSignal": signal_label,
        "executionNote": execution_note,
    }


def summarize_trade_optimizations(day_items: list[dict[str, Any]]) -> dict[str, Any]:
    available = [
        item["tradeOptimization"]
        for item in day_items
        if item.get("tradeOptimization", {}).get("availabilityLabel") == "available"
    ]
    if not available:
        return {
            "summary": "장중 5분봉 데이터가 부족해 최적 매도 타이밍을 요약하지 못했습니다.",
            "averageExtraReturnPct": 0.0,
            "topSignalLabels": [],
        }

    signal_counts: dict[str, int] = {}
    for item in available:
        signal_counts[item["chartSignal"]] = signal_counts.get(item["chartSignal"], 0) + 1
    ordered_signals = [label for label, _count in sorted(signal_counts.items(), key=lambda pair: (-pair[1], pair[0]))]
    avg_extra_return = round(mean(float(item["extraReturnPct"]) for item in available), 2)

    return {
        "summary": (
            f"시가 진입 가정 기준으로 종가까지 보유하는 것보다 평균 {avg_extra_return:+.2f}%p 더 유리했던 "
            f"매도 힌트는 {', '.join(ordered_signals[:2]) if ordered_signals else '없음'}이었습니다."
        ),
        "averageExtraReturnPct": avg_extra_return,
        "topSignalLabels": ordered_signals[:3],
    }


def _signal_label(high_at, last_at, extra_return: float, has_vwap_break: bool) -> str:
    if extra_return <= 0.3:
        return "종가 보유 우위"
    hour = int(high_at.strftime("%H"))
    minute = int(high_at.strftime("%M"))
    total_minutes = hour * 60 + minute

    if total_minutes <= 10 * 60:
        return "시초 급등 고점"
    if has_vwap_break:
        return "고점 후 VWAP 이탈"
    if total_minutes <= 11 * 60 + 30:
        return "오전 추세 둔화"
    if high_at == last_at:
        return "종가 직전 재가속"
    return "오후 재돌파"


def _execution_note(
    market_date_label: str,
    high_at,
    best_exit_return: float,
    close_return: float,
    extra_return: float,
    vwap_break,
) -> str:
    base = (
        f"{market_date_label}에는 5분봉 기준 {high_at.strftime('%H:%M')} 부근이 최대 수익 구간이었고 "
        f"시가 대비 최고 {best_exit_return:+.2f}%까지 도달했습니다."
    )
    if extra_return <= 0.3:
        return f"{base} 종가 수익률도 {close_return:+.2f}%로 비슷해 종가 보유가 크게 불리하지 않았습니다."
    if vwap_break is not None:
        return (
            f"{base} 이후 {vwap_break.strftime('%H:%M')} 무렵 VWAP 하향 이탈이 나타나 "
            f"종가 보유 대비 {extra_return:+.2f}%p 더 유리했습니다."
        )
    return f"{base} 종가까지 보유했을 때보다 {extra_return:+.2f}%p 더 높은 수익을 확보할 수 있었습니다."


def _unavailable_trade_optimization(ticker: str, name: str) -> dict[str, Any]:
    return {
        "availabilityLabel": "unavailable",
        "ticker": ticker,
        "name": name,
        "barInterval": "5m",
        "entryAssumption": "시가 진입 가정",
        "bestExitTimeLabel": None,
        "bestExitReturnPct": None,
        "closeReturnPct": None,
        "extraReturnPct": None,
        "chartSignal": "데이터 부족",
        "executionNote": "해당 일자의 장중 데이터를 확보하지 못해 최적 매도 시점을 계산하지 못했습니다.",
    }


def _vwap_series(bars: pd.DataFrame) -> pd.Series:
    volume = bars["Volume"].fillna(0).astype(float)
    typical_price = (
        bars["High"].astype(float) + bars["Low"].astype(float) + bars["Close"].astype(float)
    ) / 3
    cumulative_volume = volume.cumsum().replace(0, pd.NA).ffill()
    vwap = (typical_price * volume).cumsum() / cumulative_volume
    return vwap.ffill().fillna(bars["Close"].astype(float))
