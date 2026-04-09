from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

import pandas as pd
import yfinance as yf

from app.services.events.scoring import market_confirmation_score


@dataclass(slots=True)
class ReactionMetric:
    symbol: str
    label: str
    asset_class: str
    move_pct: float
    volume_ratio: float
    window_label: str
    after_hours: bool


SYMBOL_MAP: dict[str, list[tuple[str, str, str]]] = {
    "macro": [("^GSPC", "S&P 500", "index"), ("DX-Y.NYB", "DXY", "macro_asset")],
    "monetary_policy": [("^TNX", "미국 10년물", "yield"), ("TLT", "장기채 ETF", "etf")],
    "ai_semiconductor": [("SOXX", "SOXX", "sector_etf"), ("NVDA", "NVIDIA", "equity")],
    "power_infrastructure": [("XLU", "유틸리티 ETF", "sector_etf"), ("VST", "Vistra", "equity")],
    "defense": [("ITA", "방산 ETF", "sector_etf"), ("LMT", "Lockheed Martin", "equity")],
    "energy_raw_materials": [("XLE", "에너지 ETF", "sector_etf"), ("CL=F", "WTI", "macro_asset")],
}


class YahooMarketReactionEngine:
    async def measure(self, category: str, as_of: datetime) -> list[ReactionMetric]:
        symbols = SYMBOL_MAP.get(category, SYMBOL_MAP["macro"])
        results: list[ReactionMetric] = []
        for symbol, label, asset_class in symbols:
            data = yf.download(
                tickers=symbol,
                start=(as_of - timedelta(days=5)).date().isoformat(),
                end=(as_of + timedelta(days=1)).date().isoformat(),
                progress=False,
                auto_adjust=False,
                interval="1d",
            )
            if data.empty:
                continue
            closes = _numeric_series(data, "Close")
            if closes.empty:
                continue
            recent_closes = closes.tail(2)
            previous_close = float(recent_closes.iloc[0])
            current_close = float(recent_closes.iloc[-1])

            volumes = _numeric_series(data, "Volume")
            current_volume = float(volumes.iloc[-1]) if not volumes.empty else 0.0
            volume_avg = float(volumes.tail(5).mean()) if not volumes.empty else 1.0
            move_pct = ((current_close - previous_close) / previous_close) * 100 if previous_close else 0.0
            volume_ratio = current_volume / volume_avg if volume_avg else 1.0
            results.append(
                ReactionMetric(
                    symbol=symbol,
                    label=label,
                    asset_class=asset_class,
                    move_pct=round(move_pct, 4),
                    volume_ratio=round(volume_ratio, 4),
                    window_label="1d_close_to_close",
                    after_hours=False,
                )
            )
        return results

    async def confirmation_score(self, category: str, as_of: datetime) -> float:
        metrics = await self.measure(category, as_of)
        return market_confirmation_score(metric.move_pct for metric in metrics)


def _numeric_series(data: pd.DataFrame, field: str) -> pd.Series:
    if field not in data:
        return pd.Series(dtype="float64")

    column = data[field]
    if isinstance(column, pd.DataFrame):
        if column.empty:
            return pd.Series(dtype="float64")
        # yfinance often returns a single-ticker DataFrame with MultiIndex columns.
        column = column.iloc[:, 0]

    numeric = pd.to_numeric(column, errors="coerce").dropna()
    if isinstance(numeric, pd.Series):
        return numeric
    return pd.Series(numeric).dropna()


def summarize_reactions(metrics: list[ReactionMetric]) -> dict[str, object]:
    total_move = round(sum(metric.move_pct for metric in metrics), 4)
    return {
        "totalMovePct": total_move,
        "items": [
            {
                "label": metric.label,
                "movePct": metric.move_pct,
                "commentary": f"{metric.window_label} 구간에서 {metric.asset_class} 반응 확인",
            }
            for metric in metrics
        ],
    }
