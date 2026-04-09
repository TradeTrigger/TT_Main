from app.services.replay.weekly_replay import (
    classify_theme_outcome,
    compute_stock_move,
    sort_day_items_latest_first,
)


def test_compute_stock_move_uses_previous_close_as_base() -> None:
    move = compute_stock_move(prev_close=100.0, day_open=103.0, day_close=108.0)

    assert move["openGapPct"] == 3.0
    assert move["closeReturnPct"] == 8.0
    assert round(move["intradayMovePct"], 2) == round(((108.0 - 103.0) / 103.0) * 100, 2)


def test_classify_theme_outcome_has_clear_bands() -> None:
    assert classify_theme_outcome(3.2) == "강한 적중"
    assert classify_theme_outcome(1.4) == "양호"
    assert classify_theme_outcome(0.2) == "보통"
    assert classify_theme_outcome(-1.8) == "부진"


def test_sort_day_items_latest_first_orders_descending_by_market_date() -> None:
    ordered = sort_day_items_latest_first(
        [
            {"marketDateLabel": "2026-04-07", "summary": "older"},
            {"marketDateLabel": "2026-04-09", "summary": "newest"},
            {"marketDateLabel": "2026-04-08", "summary": "middle"},
        ]
    )

    assert [item["marketDateLabel"] for item in ordered] == [
        "2026-04-09",
        "2026-04-08",
        "2026-04-07",
    ]
