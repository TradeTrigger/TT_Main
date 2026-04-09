from app.services.replay.weekly_replay import classify_theme_outcome, compute_stock_move


def test_compute_stock_move_uses_previous_close_as_base() -> None:
    move = compute_stock_move(prev_close=100.0, day_open=103.0, day_close=108.0)

    assert move["openGapPct"] == 3.0
    assert move["closeReturnPct"] == 8.0
    assert round(move["intradayMovePct"], 2) == round(((108.0 - 103.0) / 103.0) * 100, 2)


def test_classify_theme_outcome_has_clear_bands() -> None:
    assert classify_theme_outcome(3.2) == "강한 적중"
    assert classify_theme_outcome(1.4) == "양호"
    assert classify_theme_outcome(0.2) == "혼조"
    assert classify_theme_outcome(-1.8) == "부진"
