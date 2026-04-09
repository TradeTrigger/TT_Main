from app.services.korea.translation_engine import RankedStock, RankedTheme, merge_ranked_themes


def test_merge_ranked_themes_dedupes_theme_and_stock_candidates() -> None:
    merged = merge_ranked_themes(
        [
            RankedTheme(
                name="HBM/반도체 장비",
                confidence=0.72,
                theme_fit_score=0.91,
                tradability_score=0.76,
                gap_fade_risk=0.31,
                priced_in_risk=0.24,
                rationale="미국 AI 반도체 반응이 강함",
                invalidation_condition="미국 반도체 지수 급락",
                leaders=[
                    RankedStock(ticker="000660", name="SK하이닉스", score=0.9, rationale="HBM 핵심"),
                    RankedStock(ticker="042700", name="한미반도체", score=0.82, rationale="패키징 수혜"),
                ],
                second_tier=[
                    RankedStock(ticker="089890", name="코세스", score=0.7, rationale="후공정 연계"),
                ],
            ),
            RankedTheme(
                name="HBM/반도체 장비",
                confidence=0.74,
                theme_fit_score=0.92,
                tradability_score=0.78,
                gap_fade_risk=0.35,
                priced_in_risk=0.28,
                rationale="메모리 체인 동반 강세",
                invalidation_condition="엔비디아 시간외 약세 전환",
                leaders=[
                    RankedStock(ticker="000660", name="SK하이닉스", score=0.93, rationale="가장 직접적"),
                ],
                second_tier=[
                    RankedStock(ticker="042700", name="한미반도체", score=0.79, rationale="중복 후보"),
                    RankedStock(ticker="089890", name="코세스", score=0.72, rationale="중복 후보"),
                ],
            ),
        ]
    )

    assert len(merged) == 1
    assert [stock.ticker for stock in merged[0].leaders] == ["000660", "042700"]
    assert [stock.ticker for stock in merged[0].second_tier] == ["089890"]
    assert "미국 AI 반도체 반응이 강함" in merged[0].rationale
    assert "메모리 체인 동반 강세" in merged[0].rationale
