from datetime import UTC, datetime

import pandas as pd

from app.services.market.reaction_engine import YahooMarketReactionEngine, _numeric_series


def test_numeric_series_handles_yfinance_multiindex_columns() -> None:
    index = pd.date_range("2026-04-07", periods=2, freq="D")
    frame = pd.DataFrame(
        {
            ("Close", "^GSPC"): [6616.85, 6782.81],
            ("Volume", "^GSPC"): [4555680000, 5904880000],
        },
        index=index,
    )

    closes = _numeric_series(frame, "Close")
    volumes = _numeric_series(frame, "Volume")

    assert list(closes) == [6616.85, 6782.81]
    assert list(volumes) == [4555680000, 5904880000]


async def _fake_download(*args, **kwargs) -> pd.DataFrame:
    raise AssertionError("not used")


def test_measure_works_with_multiindex_download(monkeypatch) -> None:
    index = pd.date_range("2026-04-07", periods=2, freq="D")
    frame = pd.DataFrame(
        {
            ("Close", "^GSPC"): [6616.85, 6782.81],
            ("Volume", "^GSPC"): [4555680000, 5904880000],
        },
        index=index,
    )

    def fake_download(**kwargs) -> pd.DataFrame:
        return frame

    monkeypatch.setattr("app.services.market.reaction_engine.yf.download", fake_download)

    engine = YahooMarketReactionEngine()
    metrics = __import__("asyncio").run(engine.measure("macro", datetime(2026, 4, 9, tzinfo=UTC)))

    assert metrics
    assert isinstance(metrics[0].move_pct, float)
    assert metrics[0].symbol == "^GSPC"
