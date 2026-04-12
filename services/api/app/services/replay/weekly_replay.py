from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from email.utils import parsedate_to_datetime
from statistics import mean
from urllib.parse import quote
from zoneinfo import ZoneInfo

import feedparser
import httpx
import pandas as pd
import yfinance as yf
from bs4 import BeautifulSoup
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import IngestedDocument, KoreanSecurity, PromptVersion, ThemeMap
from app.services.events.scoring import (
    CATEGORY_RULES,
    classify_event,
    cluster_key,
    directness_score,
    keyword_hit_count,
    novelty_score,
    normalize_text,
    persistence_score,
    surprise_score,
)
from app.services.korea.translation_engine import KoreaTranslationEngine, RankedTheme, merge_ranked_themes
from app.services.market.reaction_engine import YahooMarketReactionEngine, _numeric_series
from app.services.replay.calibration import (
    build_day_calibration_review,
    build_weekly_calibration_summary,
    normalize_calibration_agent_payload,
)
from app.services.replay.trade_timing import analyze_trade_optimization, summarize_trade_optimizations
from app.services.agents.openai_client import AgentOrchestrator
from app.core.config import get_settings

SEOUL = ZoneInfo("Asia/Seoul")
HTTP_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
GOOGLE_NEWS_QUERIES = {
    "ai_semiconductor": "semiconductor OR Nvidia OR AI chip OR HBM OR memory",
    "power_infrastructure": "\"power grid\" OR transformer OR utility OR datacenter power",
    "defense": "defense OR aerospace OR missile OR military contract",
    "energy_raw_materials": "oil OR natural gas OR uranium OR copper OR Iran energy",
    "logistics_supply_chain": "shipping OR freight OR logistics OR supply chain",
}
CACHE_TTL = timedelta(minutes=15)
_WEEKLY_REPLAY_CACHE: dict[str, tuple[datetime, dict[str, object]]] = {}


@dataclass(slots=True)
class ReplayDocument:
    source_name: str
    url: str
    title: str
    published_at: datetime
    raw_content: str
    parsed_content: dict[str, object]


@dataclass(slots=True)
class ReplayCluster:
    category: str
    title: str
    summary: str
    novelty_score: float
    directness_score: float
    surprise_score: float
    persistence_score: float
    first_seen_at: datetime
    last_seen_at: datetime
    source_count: int
    keywords: list[str]
    source_name: str
    url: str


def compute_stock_move(prev_close: float, day_open: float, day_close: float) -> dict[str, float]:
    if prev_close == 0:
        return {"openGapPct": 0.0, "closeReturnPct": 0.0, "intradayMovePct": 0.0}
    open_gap = ((day_open - prev_close) / prev_close) * 100
    close_return = ((day_close - prev_close) / prev_close) * 100
    intraday = ((day_close - day_open) / day_open) * 100 if day_open else 0.0
    return {
        "openGapPct": round(open_gap, 2),
        "closeReturnPct": round(close_return, 2),
        "intradayMovePct": round(intraday, 2),
    }


def classify_theme_outcome(avg_leader_close_return_pct: float) -> str:
    if avg_leader_close_return_pct >= 3.0:
        return "강한 적중"
    if avg_leader_close_return_pct >= 1.0:
        return "양호"
    if avg_leader_close_return_pct > -1.0:
        return "보통"
    return "부진"


def sort_day_items_latest_first(day_items: list[dict[str, object]]) -> list[dict[str, object]]:
    return sorted(
        day_items,
        key=lambda item: str(item["marketDateLabel"]),
        reverse=True,
    )


class WeeklyReplayService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.reaction_engine = YahooMarketReactionEngine()
        self.translation_engine = KoreaTranslationEngine()
        self.agent_orchestrator = AgentOrchestrator(self.settings)
        self._price_cache: dict[str, pd.DataFrame] = {}
        self._price_cache_bounds: dict[str, tuple[date, date]] = {}
        self._intraday_cache: dict[tuple[str, date], pd.DataFrame] = {}

    async def build(self, session: AsyncSession, days: int = 7) -> dict[str, object]:
        cache_key = await self._cache_key(session, days)
        now = datetime.now(UTC)
        cached = _WEEKLY_REPLAY_CACHE.get(cache_key)
        if cached and now - cached[0] <= CACHE_TTL:
            return cached[1]

        prompt_version = await session.scalar(
            select(PromptVersion.version).order_by(PromptVersion.created_at.desc()).limit(1)
        ) or "baseline-v1"
        security_map = await self._security_market_map(session)
        trading_days = self._recent_korea_trading_days(days)
        if not trading_days:
            result = {
                "windowLabel": "최근 0거래일",
                "promptVersion": prompt_version,
                "aggregate": {"daysAnalyzed": 0, "positiveHitDays": 0, "avgLeaderCloseReturnPct": 0.0},
                "calibrationSummary": {
                    "analysisMode": "deterministic",
                    "role": "replay_calibrator",
                    "model": self.agent_orchestrator.router.model_for("replay_calibrator"),
                    "summary": "분석할 거래일이 없어 보정 요약을 만들지 않았습니다.",
                    "daysWithMeaningfulMismatch": 0,
                    "averageDeviationScore": 0.0,
                    "topDriverLabels": [],
                    "suggestedAdjustments": [],
                    "watchouts": [],
                    "confidence": 0.0,
                },
                "tradeTimingSummary": {
                    "summary": "분석할 거래일이 없어 매도 타이밍 요약을 만들지 않았습니다.",
                    "averageExtraReturnPct": 0.0,
                    "topSignalLabels": [],
                },
                "days": [],
            }
            _WEEKLY_REPLAY_CACHE[cache_key] = (now, result)
            return result

        earliest_as_of = datetime.combine(trading_days[0], time(8, 30), tzinfo=SEOUL).astimezone(UTC)
        latest_as_of = datetime.combine(trading_days[-1], time(8, 30), tzinfo=SEOUL).astimezone(UTC)
        mapped_categories = (
            await session.execute(select(ThemeMap.us_category).distinct())
        ).scalars().all()

        documents = await self._load_documents_window(
            session=session,
            start_at=earliest_as_of - timedelta(days=10),
            end_at=latest_as_of,
        )
        if len(documents) < 20:
            documents.extend(
                await self._fetch_fallback_news_window(
                    start_at=earliest_as_of,
                    end_at=latest_as_of,
                    mapped_categories=mapped_categories,
                )
            )

        predicted_day_items: list[dict[str, object]] = []
        for market_date in trading_days:
            as_of = datetime.combine(market_date, time(8, 30), tzinfo=SEOUL).astimezone(UTC)
            prediction = await self._predict_for_as_of(
                session=session,
                as_of=as_of,
                mapped_categories=mapped_categories,
                documents=documents,
            )
            predicted_day_items.append(
                {
                    "market_date": market_date,
                    "as_of": as_of,
                    "prediction": prediction,
                }
            )

        symbols_to_prefetch = {"^KS11", "^KQ11"}
        for item in predicted_day_items:
            for theme in item["prediction"]["themes"]:
                for stock in [*theme.leaders, *theme.second_tier]:
                    market = security_map.get(stock.ticker, "KOSPI")
                    symbols_to_prefetch.add(f"{stock.ticker}.KS" if market == "KOSPI" else f"{stock.ticker}.KQ")

        await self._prefetch_histories(
            symbols=symbols_to_prefetch,
            start=trading_days[0] - timedelta(days=10),
            end=trading_days[-1] + timedelta(days=1),
        )

        day_items: list[dict[str, object]] = []
        for item in predicted_day_items:
            market_date = item["market_date"]
            as_of = item["as_of"]
            prediction = item["prediction"]
            actual_market = self._build_actual_market(market_date)
            predicted_themes = self._attach_actual_results(
                market_date=market_date,
                themes=prediction["themes"],
                security_map=security_map,
            )
            day_items.append(
                {
                    "marketDateLabel": market_date.strftime("%Y-%m-%d"),
                    "asOfLabel": as_of.astimezone(SEOUL).strftime("%Y-%m-%d %H:%M KST"),
                    "promptVersion": prompt_version,
                    "evidencePackHash": self._evidence_pack_hash(prediction["evidenceItems"]),
                    "marketContext": actual_market,
                    "predictedThemes": predicted_themes,
                    "evidenceItems": prediction["evidenceItems"],
                    "summary": self._day_summary(predicted_themes, actual_market),
                }
            )

        ordered_day_items = sort_day_items_latest_first(day_items)
        for day_item in ordered_day_items:
            day_item["calibrationReview"] = build_day_calibration_review(day_item)
        await self._attach_trade_optimizations(ordered_day_items, security_map)

        calibration_summary = await self._build_calibration_summary(
            prompt_version=prompt_version,
            day_items=ordered_day_items,
        )
        trade_timing_summary = summarize_trade_optimizations(ordered_day_items)
        result = {
            "windowLabel": f"최근 {len(day_items)}거래일",
            "promptVersion": prompt_version,
            "aggregate": self._aggregate(ordered_day_items),
            "calibrationSummary": calibration_summary,
            "tradeTimingSummary": trade_timing_summary,
            "days": ordered_day_items,
        }
        _WEEKLY_REPLAY_CACHE[cache_key] = (now, result)
        return result

    async def _build_calibration_summary(
        self,
        prompt_version: str,
        day_items: list[dict[str, object]],
    ) -> dict[str, object]:
        role = "replay_calibrator"
        model = self.agent_orchestrator.router.model_for(role)
        evidence_pack = {
            "prompt_version": prompt_version,
            "days": [
                {
                    "market_date": item["marketDateLabel"],
                    "summary": item["summary"],
                    "market_context": item["marketContext"],
                    "top_theme": item["predictedThemes"][0]["name"] if item["predictedThemes"] else None,
                    "calibration_review": item["calibrationReview"],
                }
                for item in day_items
            ],
            "aggregate": self._aggregate(day_items),
        }

        model_payload: dict[str, object] | None = None
        if self.settings.openai_api_key:
            result = await self.agent_orchestrator.run_role(
                role=role,
                evidence_pack=evidence_pack,
                background=False,
            )
            model_payload = normalize_calibration_agent_payload(result.content)

        return build_weekly_calibration_summary(
            day_items=day_items,
            role=role,
            model=model,
            model_payload=model_payload,
        )

    async def _attach_trade_optimizations(
        self,
        day_items: list[dict[str, object]],
        security_map: dict[str, str],
    ) -> None:
        targets: list[tuple[dict[str, object], str, str, str, date]] = []
        for day_item in day_items:
            market_date = datetime.strptime(str(day_item["marketDateLabel"]), "%Y-%m-%d").date()
            top_theme = day_item["predictedThemes"][0] if day_item["predictedThemes"] else None
            if not top_theme:
                day_item["tradeOptimization"] = {
                    "availabilityLabel": "unavailable",
                    "ticker": "-",
                    "name": "데이터 없음",
                    "barInterval": "5m",
                    "entryAssumption": "시가 진입 가정",
                    "bestExitTimeLabel": None,
                    "bestExitReturnPct": None,
                    "closeReturnPct": None,
                    "extraReturnPct": None,
                    "chartSignal": "테마 부재",
                    "executionNote": "상위 예측 테마가 없어 매도 최적화 분석을 생략했습니다.",
                }
                continue

            leader_results = [
                stock for stock in top_theme["actualOutcome"]["stockResults"] if stock["tier"] == "leader"
            ]
            selected = max(
                leader_results or top_theme["actualOutcome"]["stockResults"],
                key=lambda stock: stock["closeReturnPct"],
                default=None,
            )
            if selected is None:
                day_item["tradeOptimization"] = {
                    "availabilityLabel": "unavailable",
                    "ticker": "-",
                    "name": "데이터 없음",
                    "barInterval": "5m",
                    "entryAssumption": "시가 진입 가정",
                    "bestExitTimeLabel": None,
                    "bestExitReturnPct": None,
                    "closeReturnPct": None,
                    "extraReturnPct": None,
                    "chartSignal": "데이터 부족",
                    "executionNote": "장중 가격 데이터가 없어 최적 매도 시점을 계산하지 못했습니다.",
                }
                continue

            market = security_map.get(selected["ticker"], "KOSPI")
            symbol = f"{selected['ticker']}.KS" if market == "KOSPI" else f"{selected['ticker']}.KQ"
            targets.append((day_item, symbol, selected["ticker"], selected["name"], market_date))

        await asyncio.gather(
            *[
                asyncio.to_thread(self._intraday_for_symbol_day, symbol, market_date)
                for _day_item, symbol, _ticker, _name, market_date in targets
            ]
        )

        for day_item, symbol, ticker, name, market_date in targets:
            intraday = self._intraday_for_symbol_day(symbol, market_date)
            day_item["tradeOptimization"] = analyze_trade_optimization(
                market_date_label=str(day_item["marketDateLabel"]),
                ticker=ticker,
                name=name,
                intraday=intraday,
            )

    async def _prefetch_histories(self, symbols: set[str], start: date, end: date) -> None:
        await asyncio.gather(
            *[
                asyncio.to_thread(self._history_for_symbol, symbol, start, end)
                for symbol in sorted(symbols)
            ]
        )

    async def _cache_key(self, session: AsyncSession, days: int) -> str:
        latest_doc_created_at = await session.scalar(select(func.max(IngestedDocument.created_at)))
        latest_prompt_created_at = await session.scalar(select(func.max(PromptVersion.created_at)))
        payload = {
            "days": days,
            "latest_doc_created_at": latest_doc_created_at.isoformat() if latest_doc_created_at else None,
            "latest_prompt_created_at": latest_prompt_created_at.isoformat() if latest_prompt_created_at else None,
        }
        encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    async def _predict_for_as_of(
        self,
        session: AsyncSession,
        as_of: datetime,
        mapped_categories: list[str],
        documents: list[ReplayDocument],
    ) -> dict[str, object]:
        filtered_documents = self._documents_for_as_of(documents, as_of)
        clusters = self._build_clusters(filtered_documents, mapped_categories)
        themes: list[RankedTheme] = []
        evidence_items: list[dict[str, object]] = []

        for cluster in clusters[:12]:
            confirmation_score = await self.reaction_engine.confirmation_score(cluster.category, as_of)
            evidence_items.append(
                {
                    "title": cluster.title,
                    "categoryLabel": cluster.category,
                    "summary": cluster.summary[:220],
                    "publishedAtLabel": cluster.last_seen_at.astimezone(SEOUL).strftime("%Y-%m-%d %H:%M KST"),
                    "marketConfirmationScore": round(confirmation_score, 4),
                    "sourceName": cluster.source_name,
                    "url": cluster.url,
                }
            )
            themes.extend(
                await self.translation_engine.translate(
                    session,
                    category=cluster.category,
                    confirmation_score=confirmation_score,
                    persistence_score=cluster.persistence_score,
                )
            )

        merged_themes = merge_ranked_themes(themes)[:3]
        return {"themes": merged_themes, "evidenceItems": evidence_items[:5]}

    async def _load_documents_window(
        self,
        session: AsyncSession,
        start_at: datetime,
        end_at: datetime,
    ) -> list[ReplayDocument]:
        docs = (
            await session.execute(
                select(IngestedDocument)
                .where(IngestedDocument.published_at >= start_at)
                .where(IngestedDocument.published_at <= end_at)
                .order_by(IngestedDocument.published_at.desc())
                .limit(500)
            )
        ).scalars().all()

        return [
            ReplayDocument(
                source_name=doc.source_name,
                url=doc.url,
                title=doc.title,
                published_at=doc.published_at,
                raw_content=doc.raw_content,
                parsed_content=doc.parsed_content,
            )
            for doc in docs
        ]

    async def _fetch_fallback_news_window(
        self,
        start_at: datetime,
        end_at: datetime,
        mapped_categories: list[str],
    ) -> list[ReplayDocument]:
        start_date = start_at.astimezone(SEOUL).date() - timedelta(days=2)
        end_date = end_at.astimezone(SEOUL).date() + timedelta(days=1)
        requests_to_run = [
            (category, query)
            for category, query in GOOGLE_NEWS_QUERIES.items()
            if category in mapped_categories
        ]
        if not requests_to_run:
            return []

        async with httpx.AsyncClient(timeout=20.0, headers=HTTP_HEADERS, follow_redirects=True) as client:
            tasks = [
                self._fetch_google_news_category(
                    client=client,
                    category=category,
                    query=query,
                    start_at=start_at,
                    end_at=end_at,
                    start_date=start_date,
                    end_date=end_date,
                    mapped_categories=mapped_categories,
                )
                for category, query in requests_to_run
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        documents: list[ReplayDocument] = []
        seen_titles: set[str] = set()
        for result in results:
            if isinstance(result, Exception):
                continue
            for document in result:
                title_key = document.title.strip().lower()
                if title_key in seen_titles:
                    continue
                seen_titles.add(title_key)
                documents.append(document)

        return documents

    async def _fetch_google_news_category(
        self,
        client: httpx.AsyncClient,
        category: str,
        query: str,
        start_at: datetime,
        end_at: datetime,
        start_date: date,
        end_date: date,
        mapped_categories: list[str],
    ) -> list[ReplayDocument]:
        search_query = quote(
            f"{query} after:{start_date.isoformat()} before:{end_date.isoformat()} "
            "site:reuters.com OR site:cnbc.com OR site:marketwatch.com"
        )
        url = f"https://news.google.com/rss/search?q={search_query}&hl=en-US&gl=US&ceid=US:en"
        response = await client.get(url)
        response.raise_for_status()
        parsed = feedparser.parse(response.text)
        documents: list[ReplayDocument] = []

        for entry in parsed.entries[:15]:
            published_raw = entry.get("published") or entry.get("updated")
            if not published_raw:
                continue

            published_at = parsedate_to_datetime(published_raw).astimezone(UTC)
            if not (start_at - timedelta(days=1) <= published_at <= end_at):
                continue

            title = entry.get("title", "Untitled")
            summary_html = entry.get("summary", "")
            summary_text = BeautifulSoup(summary_html, "html.parser").get_text(" ", strip=True)
            detected_category = classify_event(title, summary_text)
            if detected_category in mapped_categories:
                final_category = detected_category
            else:
                haystack = normalize_text(f"{title} {summary_text}")
                if keyword_hit_count(haystack, CATEGORY_RULES[category]) == 0:
                    continue
                final_category = category

            source = entry.get("source", {})
            source_name = source.get("title") or "Google News"
            documents.append(
                ReplayDocument(
                    source_name=source_name,
                    url=entry.get("link") or source.get("href") or url,
                    title=title,
                    published_at=published_at,
                    raw_content=summary_text,
                    parsed_content={"tags": [final_category]},
                )
            )

        return documents

    def _documents_for_as_of(self, documents: list[ReplayDocument], as_of: datetime) -> list[ReplayDocument]:
        window_start = as_of - timedelta(days=10)
        return [document for document in documents if window_start <= document.published_at <= as_of]

    def _build_clusters(
        self,
        documents: list[ReplayDocument],
        mapped_categories: list[str],
    ) -> list[ReplayCluster]:
        clusters_by_key: dict[str, ReplayCluster] = {}

        for doc in documents:
            category = classify_event(doc.title, doc.raw_content)
            if category not in mapped_categories:
                hinted_tags = doc.parsed_content.get("tags", [])
                category = next((tag for tag in hinted_tags if tag in mapped_categories), category)
            if category not in mapped_categories:
                continue

            key = cluster_key(category, doc.title)
            cluster = clusters_by_key.get(key)
            if cluster is None:
                clusters_by_key[key] = ReplayCluster(
                    category=category,
                    title=doc.title,
                    summary=doc.raw_content[:600],
                    novelty_score=novelty_score(1, 48.0),
                    directness_score=directness_score(doc.title, doc.raw_content),
                    surprise_score=surprise_score(doc.title, doc.raw_content),
                    persistence_score=persistence_score(category, doc.raw_content),
                    first_seen_at=doc.published_at,
                    last_seen_at=doc.published_at,
                    source_count=1,
                    keywords=list(doc.parsed_content.get("tags", [])),
                    source_name=doc.source_name,
                    url=doc.url,
                )
                continue

            cluster.first_seen_at = min(cluster.first_seen_at, doc.published_at)
            cluster.last_seen_at = max(cluster.last_seen_at, doc.published_at)
            cluster.source_count += 1
            cluster.keywords = sorted(set(cluster.keywords).union(doc.parsed_content.get("tags", [])))

        return sorted(
            clusters_by_key.values(),
            key=lambda item: (item.last_seen_at, item.directness_score, item.source_count),
            reverse=True,
        )

    async def _security_market_map(self, session: AsyncSession) -> dict[str, str]:
        securities = (await session.execute(select(KoreanSecurity))).scalars().all()
        return {security.ticker: security.market for security in securities}

    def _recent_korea_trading_days(self, days: int) -> list[date]:
        end = date.today()
        start = end - timedelta(days=30)
        data = self._history_for_symbol("^KS11", start, end + timedelta(days=1))
        trading_days = list(data.index)
        return trading_days[-days:]

    def _build_actual_market(self, market_date: date) -> dict[str, object]:
        kospi = self._index_move("^KS11", market_date, "KOSPI")
        kosdaq = self._index_move("^KQ11", market_date, "KOSDAQ")
        return {
            "marketDateLabel": market_date.strftime("%Y-%m-%d"),
            "kospiCloseReturnPct": kospi["closeReturnPct"],
            "kosdaqCloseReturnPct": kosdaq["closeReturnPct"],
            "summary": f"KOSPI {kospi['closeReturnPct']:+.2f}% / KOSDAQ {kosdaq['closeReturnPct']:+.2f}%",
        }

    def _attach_actual_results(
        self,
        market_date: date,
        themes: list[RankedTheme],
        security_map: dict[str, str],
    ) -> list[dict[str, object]]:
        theme_items: list[dict[str, object]] = []
        for theme in themes:
            stock_results: list[dict[str, object]] = []
            for tier, stocks in (("leader", theme.leaders), ("second_tier", theme.second_tier)):
                for stock in stocks:
                    market = security_map.get(stock.ticker, "KOSPI")
                    symbol = f"{stock.ticker}.KS" if market == "KOSPI" else f"{stock.ticker}.KQ"
                    move = self._stock_move(symbol, market_date)
                    if move is None:
                        continue
                    stock_results.append(
                        {
                            "ticker": stock.ticker,
                            "name": stock.name,
                            "tier": tier,
                            "openGapPct": move["openGapPct"],
                            "closeReturnPct": move["closeReturnPct"],
                            "intradayMovePct": move["intradayMovePct"],
                        }
                    )

            leader_returns = [item["closeReturnPct"] for item in stock_results if item["tier"] == "leader"]
            avg_leader_return = round(mean(leader_returns), 2) if leader_returns else 0.0
            best_stock = max(stock_results, key=lambda item: item["closeReturnPct"], default=None)
            theme_items.append(
                {
                    "name": theme.name,
                    "confidence": theme.confidence,
                    "rationale": theme.rationale,
                    "invalidationCondition": theme.invalidation_condition,
                    "leaders": [{"ticker": stock.ticker, "name": stock.name} for stock in theme.leaders],
                    "secondTier": [{"ticker": stock.ticker, "name": stock.name} for stock in theme.second_tier],
                    "actualOutcome": {
                        "avgLeaderCloseReturnPct": avg_leader_return,
                        "outcomeLabel": classify_theme_outcome(avg_leader_return),
                        "bestStockLabel": None if best_stock is None else f"{best_stock['ticker']} {best_stock['name']}",
                        "bestCloseReturnPct": None if best_stock is None else best_stock["closeReturnPct"],
                        "stockResults": stock_results,
                    },
                }
            )
        return theme_items

    def _day_summary(self, predicted_themes: list[dict[str, object]], market_context: dict[str, object]) -> str:
        if not predicted_themes:
            return f"예상 테마가 없었습니다. 실제 시장은 {market_context['summary']}로 마감했습니다."
        top_theme = predicted_themes[0]
        actual = top_theme["actualOutcome"]
        return (
            f"{top_theme['name']} 예상의 주도주 평균 수익률은 "
            f"{actual['avgLeaderCloseReturnPct']:+.2f}%였고 결과 평가는 {actual['outcomeLabel']}입니다."
        )

    def _aggregate(self, day_items: list[dict[str, object]]) -> dict[str, object]:
        leader_returns: list[float] = []
        hit_days = 0
        for item in day_items:
            themes = item["predictedThemes"]
            if not themes:
                continue
            top_actual = themes[0]["actualOutcome"]
            leader_returns.append(top_actual["avgLeaderCloseReturnPct"])
            if top_actual["outcomeLabel"] in {"강한 적중", "양호"}:
                hit_days += 1
        avg_return = round(mean(leader_returns), 2) if leader_returns else 0.0
        return {
            "daysAnalyzed": len(day_items),
            "positiveHitDays": hit_days,
            "avgLeaderCloseReturnPct": avg_return,
        }

    def _index_move(self, symbol: str, market_date: date, label: str) -> dict[str, float | str]:
        move = self._stock_move(symbol, market_date)
        if move is None:
            return {"label": label, "closeReturnPct": 0.0}
        return {"label": label, "closeReturnPct": move["closeReturnPct"]}

    def _stock_move(self, symbol: str, market_date: date) -> dict[str, float] | None:
        history = self._history_for_symbol(symbol, market_date - timedelta(days=10), market_date + timedelta(days=1))
        if history.empty or market_date not in history.index:
            return None
        dates = list(history.index)
        current_index = dates.index(market_date)
        if current_index == 0:
            return None
        prev_date = dates[current_index - 1]
        prev_close = float(history.loc[prev_date, "Close"])
        day_open = float(history.loc[market_date, "Open"])
        day_close = float(history.loc[market_date, "Close"])
        return compute_stock_move(prev_close, day_open, day_close)

    def _history_for_symbol(self, symbol: str, start: date, end: date) -> pd.DataFrame:
        cached = self._price_cache.get(symbol)
        bounds = self._price_cache_bounds.get(symbol)
        if cached is not None and bounds is not None and bounds[0] <= start and bounds[1] >= end:
            return cached[(cached.index >= start) & (cached.index < end)]

        fetch_start = start if bounds is None else min(start, bounds[0])
        fetch_end = end if bounds is None else max(end, bounds[1])
        data = yf.download(
            tickers=symbol,
            start=fetch_start.isoformat(),
            end=fetch_end.isoformat(),
            progress=False,
            auto_adjust=False,
            interval="1d",
        )

        if data.empty:
            frame = pd.DataFrame(columns=["Open", "Close"])
            self._price_cache[symbol] = frame
            self._price_cache_bounds[symbol] = (fetch_start, fetch_end)
            return frame

        frame = pd.DataFrame(
            {
                "Open": _numeric_series(data, "Open"),
                "Close": _numeric_series(data, "Close"),
            }
        ).dropna()
        frame.index = [pd.Timestamp(value).date() for value in frame.index]
        self._price_cache[symbol] = frame
        self._price_cache_bounds[symbol] = (fetch_start, fetch_end)
        return frame[(frame.index >= start) & (frame.index < end)]

    def _intraday_for_symbol_day(self, symbol: str, market_date: date) -> pd.DataFrame:
        cache_key = (symbol, market_date)
        cached = self._intraday_cache.get(cache_key)
        if cached is not None:
            return cached

        ticker = yf.Ticker(symbol)
        frame = ticker.history(
            interval="5m",
            start=market_date.isoformat(),
            end=(market_date + timedelta(days=1)).isoformat(),
            auto_adjust=False,
            actions=False,
            prepost=False,
        )
        if frame.empty:
            self._intraday_cache[cache_key] = frame
            return frame

        frame = frame.copy()
        frame.columns = [str(column) for column in frame.columns]
        if getattr(frame.index, "tz", None) is None:
            frame.index = pd.to_datetime(frame.index).tz_localize("Asia/Seoul")
        else:
            frame.index = pd.to_datetime(frame.index).tz_convert("Asia/Seoul")
        frame = frame[frame.index.date == market_date]
        self._intraday_cache[cache_key] = frame
        return frame

    def _evidence_pack_hash(self, evidence_items: list[dict[str, object]]) -> str:
        encoded = json.dumps(evidence_items, ensure_ascii=False, sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()
