from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, select

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.session import SessionLocal
from app.models.entities import (
    AgentRun,
    EventCluster,
    IngestedDocument,
    JobRun,
    MarketReaction,
    PredictionRun,
    PromptVersion,
    StockCandidate,
    ThemePrediction,
    ThemeMap,
)
from app.services.agents.openai_client import AgentOrchestrator, AgentResult
from app.services.events.scoring import (
    classify_event,
    cluster_key,
    directness_score,
    novelty_score,
    persistence_score,
    surprise_score,
)
from app.services.ingestion.connectors import default_connectors
from app.services.korea.translation_engine import KoreaTranslationEngine, RankedTheme, merge_ranked_themes
from app.services.market.reaction_engine import YahooMarketReactionEngine

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)


async def run_ingestion_job(ctx: dict, run_id: str) -> dict[str, int]:
    await _mark_job_running(run_id)
    try:
        result = await _run_ingestion_core()
        await _mark_job_completed(run_id, result)
        logger.info("ingestion_completed", inserted=result["inserted"])
        return result
    except Exception as exc:
        await _mark_job_failed(run_id, str(exc))
        raise


async def run_analysis_job(ctx: dict, run_id: str, as_of_iso: str | None = None) -> dict[str, int]:
    await _mark_job_running(run_id)
    try:
        result = await _run_analysis_core(as_of_iso=as_of_iso)
        await _mark_job_completed(run_id, result)
        logger.info(
            "analysis_completed",
            created_clusters=result["created_clusters"],
            created_themes=result["created_themes"],
        )
        return result
    except Exception as exc:
        await _mark_job_failed(run_id, str(exc))
        raise


async def run_full_pipeline_job(
    ctx: dict,
    run_id: str,
    as_of_iso: str | None = None,
) -> dict[str, dict[str, int]]:
    await _mark_job_running(run_id)
    try:
        ingestion_result = await _run_ingestion_core()
        analysis_result = await _run_analysis_core(as_of_iso=as_of_iso)
        result = {
            "ingestion": ingestion_result,
            "analysis": analysis_result,
        }
        await _mark_job_completed(run_id, result)
        logger.info(
            "full_pipeline_completed",
            inserted=ingestion_result["inserted"],
            created_clusters=analysis_result["created_clusters"],
            created_themes=analysis_result["created_themes"],
        )
        return result
    except Exception as exc:
        await _mark_job_failed(run_id, str(exc))
        raise


async def _run_ingestion_core() -> dict[str, int]:
    connectors = default_connectors()
    inserted = 0
    source_failures: list[dict[str, str]] = []
    async with SessionLocal() as session:
        for connector in connectors:
            try:
                for document in await connector.fetch():
                    existing = await session.execute(
                        select(IngestedDocument).where(IngestedDocument.dedupe_key == document.dedupe_key)
                    )
                    if existing.scalar_one_or_none():
                        continue
                    session.add(
                        IngestedDocument(
                            source_name=document.source_name,
                            external_id=None,
                            url=document.url,
                            title=document.title,
                            dedupe_key=document.dedupe_key,
                            fetched_at=document.fetched_at,
                            published_at=document.published_at,
                            raw_content=document.raw_content,
                            parsed_content=document.parsed_content,
                            reliability_score=document.reliability_score,
                        )
                    )
                    inserted += 1
            except Exception as exc:
                logger.warning(
                    "connector_fetch_failed",
                    source_name=getattr(connector, "source_name", "unknown"),
                    error=str(exc),
                )
                source_failures.append(
                    {
                        "source_name": getattr(connector, "source_name", "unknown"),
                        "error": str(exc),
                    }
                )
        await session.commit()
    result = {"inserted": inserted}
    if source_failures:
        result["source_failures"] = len(source_failures)
    return result


async def _run_analysis_core(as_of_iso: str | None = None) -> dict[str, int]:
    as_of = datetime.fromisoformat(as_of_iso) if as_of_iso else datetime.now(UTC)
    reaction_engine = YahooMarketReactionEngine()
    translation_engine = KoreaTranslationEngine()
    agent_orchestrator = AgentOrchestrator(settings)
    created_clusters = 0

    async with SessionLocal() as session:
        unclustered_docs = (
            await session.execute(
                select(IngestedDocument)
                .where(IngestedDocument.event_cluster_id.is_(None))
                .order_by(IngestedDocument.published_at.desc())
                .limit(100)
            )
        ).scalars().all()

        for doc in unclustered_docs:
            category = classify_event(doc.title, doc.raw_content)
            key = cluster_key(category, doc.title)
            cluster = (
                await session.execute(select(EventCluster).where(EventCluster.cluster_key == key))
            ).scalar_one_or_none()

            if cluster is None:
                cluster = EventCluster(
                    category=category,
                    title=doc.title,
                    summary=doc.raw_content[:600],
                    novelty_score=novelty_score(1, 48.0),
                    directness_score=directness_score(doc.title, doc.raw_content),
                    surprise_score=surprise_score(doc.title, doc.raw_content),
                    persistence_score=persistence_score(category, doc.raw_content),
                    market_confirmation_score=0.0,
                    market_confirmed=False,
                    keywords=doc.parsed_content.get("tags", []),
                    cluster_key=key,
                    first_seen_at=doc.published_at,
                    last_seen_at=doc.published_at,
                    source_count=1,
                )
                session.add(cluster)
                await session.flush()
                created_clusters += 1
            else:
                cluster.first_seen_at = min(cluster.first_seen_at, doc.published_at)
                cluster.last_seen_at = max(cluster.last_seen_at, doc.published_at)
                cluster.source_count += 1
                cluster.keywords = sorted(set(cluster.keywords).union(doc.parsed_content.get("tags", [])))

            doc.event_cluster_id = cluster.id

        await session.flush()

        mapped_categories = (
            await session.execute(select(ThemeMap.us_category).distinct())
        ).scalars().all()
        clusters = (
            await session.execute(
                select(EventCluster)
                .where(EventCluster.category.in_(mapped_categories))
                .order_by(EventCluster.last_seen_at.desc())
                .limit(12)
            )
        ).scalars().all()

        translated_themes: list[RankedTheme] = []
        for cluster in clusters:
            reactions = await reaction_engine.measure(cluster.category, as_of)
            cluster.market_confirmation_score = await reaction_engine.confirmation_score(cluster.category, as_of)
            cluster.market_confirmed = cluster.market_confirmation_score >= 0.35

            await session.execute(delete(MarketReaction).where(MarketReaction.cluster_id == cluster.id))
            for metric in reactions:
                session.add(
                    MarketReaction(
                        cluster_id=cluster.id,
                        asset_class=metric.asset_class,
                        symbol=metric.symbol,
                        window_label=metric.window_label,
                        move_pct=metric.move_pct,
                        volume_ratio=metric.volume_ratio,
                        after_hours=metric.after_hours,
                        raw_metrics={},
                    )
                )

            translated_themes.extend(
                await translation_engine.translate(
                    session,
                    category=cluster.category,
                    confirmation_score=cluster.market_confirmation_score,
                    persistence_score=cluster.persistence_score,
                )
            )

        await session.flush()

        merged_themes = merge_ranked_themes(translated_themes)
        prompt_version = await session.scalar(
            select(PromptVersion.version).order_by(PromptVersion.created_at.desc()).limit(1)
        ) or settings.prompt_version

        prediction_run = PredictionRun(
            run_type="daily_analysis",
            market_date=as_of,
            evidence_pack_hash=_build_evidence_pack_hash(clusters),
            prompt_version=prompt_version,
            final_output={},
            final_confidence=merged_themes[0].confidence if merged_themes else 0.0,
            unresolved_uncertainty=[],
            status="completed",
        )
        session.add(prediction_run)
        await session.flush()

        cluster_agent_results = await _run_cluster_agent_rounds(
            orchestrator=agent_orchestrator,
            clusters=clusters,
            session=session,
            prediction_run_id=prediction_run.id,
        )

        for theme in merged_themes:
            theme_row = ThemePrediction(
                prediction_run_id=prediction_run.id,
                name=theme.name,
                rationale=theme.rationale,
                confidence=theme.confidence,
                theme_fit_score=theme.theme_fit_score,
                tradability_score=theme.tradability_score,
                gap_fade_risk=theme.gap_fade_risk,
                priced_in_risk=theme.priced_in_risk,
                invalidation_condition=theme.invalidation_condition,
                open_note="시가 거래대금 상위 유지 여부 확인",
                fifteen_minute_note="체결 강도 유지 여부 확인",
                close_note="후속 미국 이벤트 연결 여부 확인",
                metadata_json={},
            )
            session.add(theme_row)
            await session.flush()

            for leader in theme.leaders:
                session.add(
                    StockCandidate(
                        theme_prediction_id=theme_row.id,
                        ticker=leader.ticker,
                        name=leader.name,
                        tier="leader",
                        score=leader.score,
                        priced_in_risk=theme.priced_in_risk,
                        rationale=leader.rationale,
                    )
                )

            for follower in theme.second_tier:
                session.add(
                    StockCandidate(
                        theme_prediction_id=theme_row.id,
                        ticker=follower.ticker,
                        name=follower.name,
                        tier="second_tier",
                        score=follower.score,
                        priced_in_risk=theme.priced_in_risk,
                        rationale=follower.rationale,
                    )
                )

        prediction_run.final_output = {
            "themes": [
                {
                    "name": theme.name,
                    "confidence": theme.confidence,
                    "leaders": [leader.ticker for leader in theme.leaders],
                    "second_tier": [stock.ticker for stock in theme.second_tier],
                }
                for theme in merged_themes
            ],
            "agentCommentaryCount": len(cluster_agent_results),
        }

        await session.commit()

    return {"created_clusters": created_clusters, "created_themes": len(merged_themes)}


def _build_evidence_pack_hash(clusters: list[EventCluster]) -> str:
    payload = [
        {
            "id": str(cluster.id),
            "category": cluster.category,
            "cluster_key": cluster.cluster_key,
            "last_seen_at": cluster.last_seen_at.isoformat(),
        }
        for cluster in clusters
    ]
    encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


async def _run_cluster_agent_rounds(
    orchestrator: AgentOrchestrator,
    clusters: list[EventCluster],
    session,
    prediction_run_id,
) -> list[AgentRun]:
    saved_runs: list[AgentRun] = []
    selected_clusters = clusters

    for cluster in selected_clusters:
        measured_reactions = (
            await session.execute(select(MarketReaction).where(MarketReaction.cluster_id == cluster.id))
        ).scalars().all()
        evidence_pack = {
            "cluster_id": str(cluster.id),
            "cluster_key": cluster.cluster_key,
            "title": cluster.title,
            "category": cluster.category,
            "summary": cluster.summary,
            "scores": {
                "novelty": cluster.novelty_score,
                "directness": cluster.directness_score,
                "surprise": cluster.surprise_score,
                "persistence": cluster.persistence_score,
                "market_confirmation": cluster.market_confirmation_score,
            },
            "reactions": [
                {
                    "symbol": reaction.symbol,
                    "asset_class": reaction.asset_class,
                    "window": reaction.window_label,
                    "move_pct": reaction.move_pct,
                }
                for reaction in measured_reactions
            ],
        }

        role_results: list[AgentResult] = []
        for role in (
            "macro_analyst",
            "sector_analyst",
            "microstructure_analyst",
            "skeptic_analyst",
            "korea_translator",
        ):
            result = await orchestrator.run_role(role=role, evidence_pack=evidence_pack, background=False)
            role_results.append(result)
            saved_runs.append(
                AgentRun(
                    prediction_run_id=prediction_run_id,
                    role=role,
                    model=result.model,
                    input_hash=result.content.get("input_hash") or _agent_input_hash(role, evidence_pack),
                    output_json={
                        **result.content,
                        "cluster_id": str(cluster.id),
                        "cluster_key": cluster.cluster_key,
                        "category": cluster.category,
                        "title": cluster.title,
                    },
                    cost_usd=result.cost_usd,
                    latency_ms=result.latency_ms,
                    cached_input_tokens=result.cached_input_tokens,
                )
            )

        judge_evidence = {
            **evidence_pack,
            "agent_views": [
                {
                    "role": result.role,
                    "thesis": result.content.get("thesis", ""),
                    "confidence": result.content.get("confidence", 0.4),
                }
                for result in role_results
            ],
        }
        judge_result = await orchestrator.run_role(
            role="final_judge",
            evidence_pack=judge_evidence,
            background=False,
        )
        saved_runs.append(
            AgentRun(
                prediction_run_id=prediction_run_id,
                role="final_judge",
                model=judge_result.model,
                input_hash=judge_result.content.get("input_hash") or _agent_input_hash("final_judge", judge_evidence),
                output_json={
                    **judge_result.content,
                    "cluster_id": str(cluster.id),
                    "cluster_key": cluster.cluster_key,
                    "category": cluster.category,
                    "title": cluster.title,
                },
                cost_usd=judge_result.cost_usd,
                latency_ms=judge_result.latency_ms,
                cached_input_tokens=judge_result.cached_input_tokens,
            )
        )

    session.add_all(saved_runs)
    await session.flush()
    return saved_runs


def _agent_input_hash(role: str, evidence_pack: dict) -> str:
    encoded = json.dumps({"role": role, "evidence_pack": evidence_pack}, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


async def _mark_job_running(run_id: str) -> None:
    async with SessionLocal() as session:
        run = await session.get(JobRun, uuid.UUID(run_id))
        if run is None:
            return
        run.status = "running"
        run.started_at = datetime.now(UTC)
        run.error_message = None
        await session.commit()


async def _mark_job_completed(run_id: str, result: dict) -> None:
    async with SessionLocal() as session:
        run = await session.get(JobRun, uuid.UUID(run_id))
        if run is None:
            return
        run.status = "completed"
        run.finished_at = datetime.now(UTC)
        run.result_json = result
        run.error_message = None
        await session.commit()


async def _mark_job_failed(run_id: str, error_message: str) -> None:
    async with SessionLocal() as session:
        run = await session.get(JobRun, uuid.UUID(run_id))
        if run is None:
            return
        run.status = "failed"
        run.finished_at = datetime.now(UTC)
        run.error_message = error_message
        await session.commit()


class WorkerSettings:
    functions = [run_ingestion_job, run_analysis_job, run_full_pipeline_job]
