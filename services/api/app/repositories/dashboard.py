from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import (
    AgentRun,
    EvaluationMetric,
    EventCluster,
    IngestedDocument,
    JobRun,
    MarketReaction,
    ModelRoute,
    PredictionRun,
    PromptVersion,
    SourceConfig,
    StockCandidate,
    ThemePrediction,
)
from app.schemas.api import (
    AdminSettingsResponse,
    DashboardMetrics,
    DashboardResponse,
    EventClusterResponse,
    EventExplorerResponse,
    EventSummary,
    EvaluationSummaryResponse,
    JobRunItem,
    JobRunListResponse,
    ReplayResponse,
    StockSummary,
    ThemeBoardItem,
    ThemeBoardResponse,
    ThemeSummary,
    WeeklyReplayResponse,
)
from app.services.replay.weekly_replay import WeeklyReplayService

ROLE_LABELS = {
    "macro_analyst": "매크로 분석가",
    "sector_analyst": "섹터 분석가",
    "microstructure_analyst": "수급 분석가",
    "skeptic_analyst": "리스크 분석가",
    "korea_translator": "한국장 번역 분석가",
    "final_judge": "최종 판단자",
    "replay_calibrator": "리플레이 보정 분석가",
}

ROLE_ORDER = {
    "macro_analyst": 0,
    "sector_analyst": 1,
    "microstructure_analyst": 2,
    "skeptic_analyst": 3,
    "korea_translator": 4,
    "final_judge": 5,
    "replay_calibrator": 6,
}


def _label_datetime(value: datetime | None) -> str:
    if value is None:
        return "-"
    return value.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


async def fetch_dashboard(session: AsyncSession) -> DashboardResponse:
    docs_count = await session.scalar(select(func.count()).select_from(IngestedDocument)) or 0
    cluster_count = await session.scalar(select(func.count()).select_from(EventCluster)) or 0
    theme_hit_metric = await session.scalar(
        select(EvaluationMetric.metric_value)
        .where(EvaluationMetric.metric_name == "theme_hit_rate")
        .order_by(EvaluationMetric.id.desc())
        .limit(1)
    )

    latest_prediction_run_id = await _latest_prediction_run_id(session)

    clusters = (
        await session.execute(select(EventCluster).order_by(EventCluster.last_seen_at.desc()).limit(5))
    ).scalars().all()
    key_events: list[EventSummary] = []
    for cluster in clusters:
        source_name = (
            await session.scalar(
                select(IngestedDocument.source_name)
                .where(IngestedDocument.event_cluster_id == cluster.id)
                .limit(1)
            )
        ) or "Unknown"
        published_at = await session.scalar(
            select(IngestedDocument.published_at)
            .where(IngestedDocument.event_cluster_id == cluster.id)
            .order_by(IngestedDocument.published_at.desc())
            .limit(1)
        )
        key_events.append(
            EventSummary(
                id=str(cluster.id),
                title=cluster.title,
                categoryLabel=cluster.category,
                sourceName=source_name,
                publishedAtLabel=_label_datetime(published_at),
                directnessScore=cluster.directness_score,
                marketConfirmationScore=cluster.market_confirmation_score,
            )
        )

    reactions = (
        await session.execute(select(MarketReaction).order_by(MarketReaction.measured_at.desc()).limit(5))
    ).scalars().all()
    theme_predictions = await _latest_theme_predictions(session, latest_prediction_run_id, limit=5)

    theme_board = [
        ThemeSummary(
            id=str(theme.id),
            name=theme.name,
            rationale=theme.rationale,
            confidence=theme.confidence,
            tradabilityScore=theme.tradability_score,
            gapFadeRisk=theme.gap_fade_risk,
            marketView="다음 영업일 시가와 거래대금 확인이 필요합니다.",
        )
        for theme in theme_predictions
    ]

    stock_rows = await _latest_stock_candidates(session, theme_predictions, limit=8)
    leader_board = [
        StockSummary(
            ticker=stock.ticker,
            name=stock.name,
            tierLabel="주도주" if stock.tier == "leader" else "2등주",
            score=stock.score,
            pricedInRisk=stock.priced_in_risk,
            rationale=stock.rationale,
        )
        for stock in stock_rows
    ]

    reaction_summary = (
        {
            "totalMovePct": round(sum(item.move_pct for item in reactions), 4),
            "items": [
                {
                    "label": item.symbol,
                    "movePct": item.move_pct,
                    "commentary": f"{item.window_label} 구간에서 {item.asset_class} 반응을 확인했습니다.",
                }
                for item in reactions
            ],
        }
        if reactions
        else {"totalMovePct": 0.0, "items": []}
    )

    return DashboardResponse(
        metrics=DashboardMetrics(
            documentsIngested=docs_count,
            clusteredEvents=cluster_count,
            activeThemes=len(theme_board),
            recentThemeHitRate=theme_hit_metric or 0.0,
        ),
        keyEvents=key_events,
        usReactionSummary=reaction_summary,
        themeBoard=theme_board,
        leaderBoard=leader_board,
        riskFlags=[
            "시가 과열 추격은 피하고 거래대금 확인을 우선하세요.",
            "미국 반응이 약한 이벤트는 우선순위를 낮게 보세요.",
            "정책성 이벤트는 후속 기사와 선물 움직임을 함께 확인하세요.",
        ],
        topTheme=theme_board[0] if theme_board else None,
        topLeader=leader_board[0] if leader_board else None,
    )


async def fetch_event_explorer(session: AsyncSession) -> EventExplorerResponse:
    latest_prediction_run_id = await _latest_prediction_run_id(session)
    agent_runs = await _latest_agent_runs(session, latest_prediction_run_id)
    analyzed_cluster_keys = sorted(
        {
            run.output_json.get("cluster_key")
            for run in agent_runs
            if isinstance(run.output_json, dict) and run.output_json.get("cluster_key")
        }
    )

    cluster_statement = select(EventCluster).order_by(EventCluster.last_seen_at.desc())
    if analyzed_cluster_keys:
        cluster_statement = cluster_statement.where(EventCluster.cluster_key.in_(analyzed_cluster_keys))

    clusters = (await session.execute(cluster_statement.limit(20))).scalars().all()
    payload: list[EventClusterResponse] = []

    for cluster in clusters:
        sources = (
            await session.execute(select(IngestedDocument).where(IngestedDocument.event_cluster_id == cluster.id))
        ).scalars().all()
        reactions = (
            await session.execute(select(MarketReaction).where(MarketReaction.cluster_id == cluster.id))
        ).scalars().all()

        payload.append(
            EventClusterResponse(
                id=str(cluster.id),
                title=cluster.title,
                categoryLabel=cluster.category,
                summary=cluster.summary,
                noveltyScore=cluster.novelty_score,
                directnessScore=cluster.directness_score,
                surpriseScore=cluster.surprise_score,
                persistenceScore=cluster.persistence_score,
                marketConfirmed=cluster.market_confirmed,
                sources=[
                    {
                        "name": source.source_name,
                        "url": source.url,
                        "fetchedAtLabel": _label_datetime(source.fetched_at),
                    }
                    for source in sources
                ],
                reactions=[
                    {
                        "label": reaction.symbol,
                        "movePct": reaction.move_pct,
                        "window": reaction.window_label,
                    }
                    for reaction in reactions
                ],
                agentNotes=_agent_notes_for_cluster(agent_runs, cluster.cluster_key),
            )
        )

    return EventExplorerResponse(clusters=payload)


async def fetch_theme_board(session: AsyncSession) -> ThemeBoardResponse:
    latest_prediction_run_id = await _latest_prediction_run_id(session)
    themes = await _latest_theme_predictions(session, latest_prediction_run_id, limit=20)
    payload: list[ThemeBoardItem] = []
    for theme in themes:
        stocks = (
            await session.execute(select(StockCandidate).where(StockCandidate.theme_prediction_id == theme.id))
        ).scalars().all()
        leaders = [
            {"ticker": stock.ticker, "name": stock.name, "rationale": stock.rationale}
            for stock in stocks
            if stock.tier == "leader"
        ]
        second_tier = [
            {"ticker": stock.ticker, "name": stock.name, "rationale": stock.rationale}
            for stock in stocks
            if stock.tier != "leader"
        ]
        payload.append(
            ThemeBoardItem(
                id=str(theme.id),
                name=theme.name,
                rationale=theme.rationale,
                confidence=theme.confidence,
                themeFitScore=theme.theme_fit_score,
                tradabilityScore=theme.tradability_score,
                gapFadeRisk=theme.gap_fade_risk,
                pricedInRisk=theme.priced_in_risk,
                invalidationCondition=theme.invalidation_condition,
                openNote=theme.open_note,
                fifteenMinuteNote=theme.fifteen_minute_note,
                closeNote=theme.close_note,
                leaders=leaders,
                secondTier=second_tier,
            )
        )
    return ThemeBoardResponse(themes=payload)


async def fetch_replay(session: AsyncSession, date_label: str) -> ReplayResponse:
    prompt_version = await session.scalar(
        select(PromptVersion.version).order_by(PromptVersion.created_at.desc()).limit(1)
    )
    latest_prediction_run_id = await _latest_prediction_run_id(session)
    clusters = (
        await session.execute(select(EventCluster).order_by(EventCluster.last_seen_at.desc()).limit(5))
    ).scalars().all()
    notes = await _latest_agent_runs(session, latest_prediction_run_id, limit=6)
    return ReplayResponse(
        asOfLabel=date_label if date_label != "latest" else _label_datetime(datetime.now(UTC)),
        promptVersion=prompt_version or "baseline-v1",
        evidencePackHash="latest-evidence-pack",
        predictionSummary="미국 검증 이벤트를 기반으로 다음 한국장 테마와 주도주를 재구성했습니다.",
        actualSummary="실제 결과는 같은 페이지의 리플레이/평가 데이터와 함께 비교합니다.",
        outcomeSummary="불확실성은 에이전트별 주장과 확신도 차이로 확인할 수 있습니다.",
        evidenceItems=[{"title": cluster.title, "summary": cluster.summary[:200]} for cluster in clusters],
        agentDebate=[
            {
                "role": ROLE_LABELS.get(note.role, note.role),
                "thesis": _extract_agent_note(note.output_json),
                "confidence": float(note.output_json.get("confidence", 0.4)),
            }
            for note in notes
        ],
    )


async def fetch_weekly_replay(session: AsyncSession) -> WeeklyReplayResponse:
    service = WeeklyReplayService()
    payload = await service.build(session)
    return WeeklyReplayResponse.model_validate(payload)


async def fetch_evaluation_summary(session: AsyncSession) -> EvaluationSummaryResponse:
    theme_hit_rate = await session.scalar(
        select(EvaluationMetric.metric_value)
        .where(EvaluationMetric.metric_name == "theme_hit_rate")
        .order_by(EvaluationMetric.id.desc())
        .limit(1)
    ) or 0.0
    leader_hit_rate = await session.scalar(
        select(EvaluationMetric.metric_value)
        .where(EvaluationMetric.metric_name == "leader_hit_rate")
        .order_by(EvaluationMetric.id.desc())
        .limit(1)
    ) or 0.0
    false_positive_rate = await session.scalar(
        select(EvaluationMetric.metric_value)
        .where(EvaluationMetric.metric_name == "false_positive_rate")
        .order_by(EvaluationMetric.id.desc())
        .limit(1)
    ) or 0.0
    gap_fade_rate = await session.scalar(
        select(EvaluationMetric.metric_value)
        .where(EvaluationMetric.metric_name == "gap_fade_rate")
        .order_by(EvaluationMetric.id.desc())
        .limit(1)
    ) or 0.0
    routes = (await session.execute(select(ModelRoute))).scalars().all()
    return EvaluationSummaryResponse(
        rollingMetrics={
            "themeHitRate": theme_hit_rate,
            "leaderHitRate": leader_hit_rate,
            "falsePositiveRate": false_positive_rate,
            "gapFadeMissRate": gap_fade_rate,
        },
        promptLeaderboard=[
            {
                "version": "baseline-v1",
                "description": "규칙 기반 번역과 멀티 에이전트 판단을 결합한 기본 설정입니다.",
                "score": 0.62,
                "themeHitRate": theme_hit_rate,
                "leaderHitRate": leader_hit_rate,
                "promotable": False,
            }
        ],
        modelRoleLeaderboard=[
            {
                "role": route.role,
                "model": route.model,
                "score": 0.6,
                "avgLatencyMs": 1250,
                "avgCostUsd": 0.012,
            }
            for route in routes
        ],
    )


async def fetch_admin_settings(session: AsyncSession, settings) -> AdminSettingsResponse:
    sources = (await session.execute(select(SourceConfig).order_by(SourceConfig.name.asc()))).scalars().all()
    routes = (await session.execute(select(ModelRoute).order_by(ModelRoute.role.asc()))).scalars().all()
    return AdminSettingsResponse(
        sources=[
            {"name": source.name, "kind": source.kind, "reliabilityScore": source.reliability_score}
            for source in sources
        ],
        modelRouting=[{"role": route.role, "model": route.model} for route in routes],
        costGuardrails={
            "dailyBudgetUsd": settings.daily_cost_budget_usd,
            "perJobBudgetUsd": settings.per_job_cost_budget_usd,
        },
        scheduler={
            "premarketCron": settings.premarket_cron,
            "postmarketCron": settings.postmarket_cron,
        },
        promotion={"manualApprovalRequired": True},
    )


async def fetch_recent_jobs(session: AsyncSession) -> JobRunListResponse:
    runs = (await session.execute(select(JobRun).order_by(JobRun.requested_at.desc()).limit(2))).scalars().all()
    return JobRunListResponse(
        items=[
            JobRunItem(
                id=str(run.id),
                jobId=run.job_id,
                jobName=run.job_name,
                triggerKind=run.trigger_kind,
                status=run.status,
                requestedAtLabel=_label_datetime(run.requested_at),
                startedAtLabel=None if run.started_at is None else _label_datetime(run.started_at),
                finishedAtLabel=None if run.finished_at is None else _label_datetime(run.finished_at),
                resultSummary=_summarize_job_result(run),
                errorMessage=run.error_message,
            )
            for run in runs
        ]
    )


def _summarize_job_result(run: JobRun) -> str | None:
    if run.status == "completed" and run.result_json:
        ingestion = run.result_json.get("ingestion")
        analysis = run.result_json.get("analysis")
        if ingestion and analysis:
            return (
                f"문서 {ingestion.get('inserted', 0)}건 수집, "
                f"클러스터 {analysis.get('created_clusters', 0)}건 "
                f"테마 {analysis.get('created_themes', 0)}건 생성"
            )
        if "inserted" in run.result_json:
            return f"문서 {run.result_json.get('inserted', 0)}건 수집"
        if "created_clusters" in run.result_json:
            return (
                f"클러스터 {run.result_json.get('created_clusters', 0)}건 "
                f"테마 {run.result_json.get('created_themes', 0)}건 생성"
            )
    return None


def _extract_agent_note(output_json: dict) -> str:
    for key in ("thesis", "summary", "decision", "rationale"):
        value = output_json.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return "의견이 아직 기록되지 않았습니다."


def _agent_notes_for_cluster(agent_runs: list[AgentRun], cluster_key: str) -> list[dict[str, str]]:
    cluster_runs = [
        run
        for run in agent_runs
        if isinstance(run.output_json, dict) and run.output_json.get("cluster_key") == cluster_key
    ]
    cluster_runs.sort(key=lambda run: (ROLE_ORDER.get(run.role, 99), run.created_at))

    notes_by_role: dict[str, dict[str, str]] = {}
    for run in cluster_runs:
        if run.role in notes_by_role:
            continue
        notes_by_role[run.role] = {
            "role": ROLE_LABELS.get(run.role, run.role),
            "note": _extract_agent_note(run.output_json),
        }

    return list(notes_by_role.values())


async def _latest_prediction_run_id(session: AsyncSession) -> UUID | None:
    return await session.scalar(
        select(PredictionRun.id)
        .join(ThemePrediction, ThemePrediction.prediction_run_id == PredictionRun.id)
        .where(PredictionRun.status == "completed")
        .group_by(PredictionRun.id, PredictionRun.created_at)
        .order_by(PredictionRun.created_at.desc())
        .limit(1)
    )


async def _latest_theme_predictions(
    session: AsyncSession,
    prediction_run_id: UUID | None,
    limit: int,
) -> list[ThemePrediction]:
    statement = select(ThemePrediction).order_by(ThemePrediction.confidence.desc())
    if prediction_run_id is not None:
        statement = statement.where(ThemePrediction.prediction_run_id == prediction_run_id)
    return (await session.execute(statement.limit(limit))).scalars().all()


async def _latest_stock_candidates(
    session: AsyncSession,
    themes: list[ThemePrediction],
    limit: int,
) -> list[StockCandidate]:
    if not themes:
        return []

    theme_ids = [theme.id for theme in themes]
    rows = (
        await session.execute(
            select(StockCandidate)
            .where(StockCandidate.theme_prediction_id.in_(theme_ids))
            .order_by(StockCandidate.score.desc())
        )
    ).scalars().all()

    deduped: dict[str, StockCandidate] = {}
    for stock in rows:
        current = deduped.get(stock.ticker)
        if current is None:
            deduped[stock.ticker] = stock
            continue
        if current.tier != "leader" and stock.tier == "leader":
            deduped[stock.ticker] = stock
            continue
        if stock.score > current.score:
            deduped[stock.ticker] = stock

    return sorted(deduped.values(), key=lambda item: (item.tier != "leader", -item.score))[:limit]


async def _latest_agent_runs(
    session: AsyncSession,
    prediction_run_id: UUID | None,
    limit: int = 40,
) -> list[AgentRun]:
    if prediction_run_id is None:
        return []

    return (
        await session.execute(
            select(AgentRun)
            .where(AgentRun.prediction_run_id == prediction_run_id)
            .order_by(AgentRun.created_at.desc())
            .limit(limit)
        )
    ).scalars().all()
