from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import KoreanSecurity, ThemeMap


@dataclass(slots=True)
class RankedStock:
    ticker: str
    name: str
    score: float
    rationale: str


@dataclass(slots=True)
class RankedTheme:
    name: str
    confidence: float
    theme_fit_score: float
    tradability_score: float
    gap_fade_risk: float
    priced_in_risk: float
    rationale: str
    invalidation_condition: str
    leaders: list[RankedStock]
    second_tier: list[RankedStock]


class KoreaTranslationEngine:
    async def translate(
        self,
        session: AsyncSession,
        category: str,
        confirmation_score: float,
        persistence_score: float,
    ) -> list[RankedTheme]:
        result = await session.execute(
            select(ThemeMap).where(ThemeMap.us_category == category).order_by(ThemeMap.mapping_weight.desc())
        )
        theme_maps = result.scalars().all()
        themes: list[RankedTheme] = []
        for mapping in theme_maps:
            leaders = await self._stocks_for_tags(session, mapping.beneficiary_tags, limit=2)
            second_tier = await self._stocks_for_tags(session, mapping.beneficiary_tags, limit=4, offset=2)
            tradability_score = min(1.0, 0.45 + len(leaders) * 0.1 + confirmation_score * 0.25)
            gap_fade_risk = max(0.08, min(0.95, 0.65 - confirmation_score * 0.25))
            priced_in_risk = max(0.05, min(0.95, 0.2 + (1 - persistence_score) * 0.4))
            confidence = min(1.0, mapping.mapping_weight * 0.45 + confirmation_score * 0.35 + persistence_score * 0.2)
            themes.append(
                RankedTheme(
                    name=mapping.korea_theme,
                    confidence=round(confidence, 4),
                    theme_fit_score=round(mapping.mapping_weight, 4),
                    tradability_score=round(tradability_score, 4),
                    gap_fade_risk=round(gap_fade_risk, 4),
                    priced_in_risk=round(priced_in_risk, 4),
                    rationale=f"{category} 이벤트가 {mapping.korea_theme} 테마와 직접 연결되고 미국 시장 반응이 동반 확인되었습니다.",
                    invalidation_condition="관련 미국 지수 반전, 한국 동종업종 약세 확대, 시가 과열 후 거래대금 급감",
                    leaders=leaders,
                    second_tier=second_tier,
                )
            )
        return themes

    async def _stocks_for_tags(
        self,
        session: AsyncSession,
        tags: list[str],
        limit: int,
        offset: int = 0,
    ) -> list[RankedStock]:
        if not tags:
            return []
        statement: Select[tuple[KoreanSecurity]] = select(KoreanSecurity).limit(200)
        result = await session.execute(statement)
        stocks = result.scalars().all()
        ranked: list[RankedStock] = []
        for stock in stocks:
            overlap = len(set(stock.theme_tags).intersection(tags))
            score = min(1.0, 0.4 + overlap * 0.2)
            if overlap == 0:
                continue
            ranked.append(
                RankedStock(
                    ticker=stock.ticker,
                    name=stock.name,
                    score=round(score, 4),
                    rationale=f"보유 태그 {', '.join(stock.theme_tags[:3])}가 이벤트 수혜 축과 겹칩니다.",
                )
            )
        ranked.sort(key=lambda item: item.score, reverse=True)
        return ranked[offset : offset + limit]


def merge_ranked_themes(themes: Iterable[RankedTheme]) -> list[RankedTheme]:
    merged: dict[str, dict[str, object]] = {}

    for theme in themes:
        entry = merged.setdefault(
            theme.name,
            {
                "confidence": [],
                "theme_fit_score": [],
                "tradability_score": [],
                "gap_fade_risk": [],
                "priced_in_risk": [],
                "rationales": [],
                "invalidations": [],
                "leaders": {},
                "second_tier": {},
            },
        )

        entry["confidence"].append(theme.confidence)
        entry["theme_fit_score"].append(theme.theme_fit_score)
        entry["tradability_score"].append(theme.tradability_score)
        entry["gap_fade_risk"].append(theme.gap_fade_risk)
        entry["priced_in_risk"].append(theme.priced_in_risk)

        rationales: list[str] = entry["rationales"]  # type: ignore[assignment]
        if theme.rationale not in rationales:
            rationales.append(theme.rationale)

        invalidations: list[str] = entry["invalidations"]  # type: ignore[assignment]
        if theme.invalidation_condition not in invalidations:
            invalidations.append(theme.invalidation_condition)

        _merge_ranked_stocks(entry["leaders"], theme.leaders)
        _merge_ranked_stocks(entry["second_tier"], theme.second_tier)

    results: list[RankedTheme] = []
    for name, entry in merged.items():
        leaders_map: dict[str, RankedStock] = entry["leaders"]  # type: ignore[assignment]
        second_tier_map: dict[str, RankedStock] = entry["second_tier"]  # type: ignore[assignment]

        for ticker in leaders_map:
            second_tier_map.pop(ticker, None)

        confidences: list[float] = entry["confidence"]  # type: ignore[assignment]
        gap_fade_values: list[float] = entry["gap_fade_risk"]  # type: ignore[assignment]
        confidence = min(1.0, max(confidences) + 0.03 * max(0, len(confidences) - 1))
        leaders = sorted(leaders_map.values(), key=lambda item: item.score, reverse=True)[:2]
        second_tier = sorted(second_tier_map.values(), key=lambda item: item.score, reverse=True)[:4]

        results.append(
            RankedTheme(
                name=name,
                confidence=round(confidence, 4),
                theme_fit_score=round(max(entry["theme_fit_score"]), 4),  # type: ignore[arg-type]
                tradability_score=round(max(entry["tradability_score"]), 4),  # type: ignore[arg-type]
                gap_fade_risk=round(sum(gap_fade_values) / len(gap_fade_values), 4),
                priced_in_risk=round(max(entry["priced_in_risk"]), 4),  # type: ignore[arg-type]
                rationale=" / ".join((entry["rationales"])[:2]),  # type: ignore[index]
                invalidation_condition=" / ".join((entry["invalidations"])[:2]),  # type: ignore[index]
                leaders=leaders,
                second_tier=second_tier,
            )
        )

    results.sort(key=lambda item: (item.confidence, item.tradability_score, item.theme_fit_score), reverse=True)
    return results


def _merge_ranked_stocks(target: object, stocks: Iterable[RankedStock]) -> None:
    stock_map = target if isinstance(target, dict) else {}
    for stock in stocks:
        current = stock_map.get(stock.ticker)
        if current is None or stock.score > current.score:
            stock_map[stock.ticker] = stock
