from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    environment: str
    version: str


class DashboardMetrics(BaseModel):
    documentsIngested: int
    clusteredEvents: int
    activeThemes: int
    recentThemeHitRate: float


class EventSummary(BaseModel):
    id: str
    title: str
    categoryLabel: str
    sourceName: str
    publishedAtLabel: str
    directnessScore: float
    marketConfirmationScore: float


class ReactionItem(BaseModel):
    label: str
    movePct: float
    commentary: str


class ThemeSummary(BaseModel):
    id: str
    name: str
    rationale: str
    confidence: float
    tradabilityScore: float
    gapFadeRisk: float
    marketView: str


class StockSummary(BaseModel):
    ticker: str
    name: str
    tierLabel: str
    score: float
    pricedInRisk: float
    rationale: str


class DashboardResponse(BaseModel):
    metrics: DashboardMetrics
    keyEvents: list[EventSummary]
    usReactionSummary: dict[str, Any]
    themeBoard: list[ThemeSummary]
    leaderBoard: list[StockSummary]
    riskFlags: list[str]
    topTheme: ThemeSummary | None
    topLeader: StockSummary | None


class EventSourceLink(BaseModel):
    name: str
    url: str
    fetchedAtLabel: str


class ClusterReaction(BaseModel):
    label: str
    movePct: float
    window: str


class AgentNote(BaseModel):
    role: str
    note: str


class EventClusterResponse(BaseModel):
    id: str
    title: str
    categoryLabel: str
    summary: str
    noveltyScore: float
    directnessScore: float
    surpriseScore: float
    persistenceScore: float
    marketConfirmed: bool
    sources: list[EventSourceLink]
    reactions: list[ClusterReaction]
    agentNotes: list[AgentNote]


class EventExplorerResponse(BaseModel):
    clusters: list[EventClusterResponse]


class ThemeStock(BaseModel):
    ticker: str
    name: str
    rationale: str


class ThemeBoardItem(BaseModel):
    id: str
    name: str
    rationale: str
    confidence: float
    themeFitScore: float
    tradabilityScore: float
    gapFadeRisk: float
    pricedInRisk: float
    invalidationCondition: str
    openNote: str
    fifteenMinuteNote: str
    closeNote: str
    leaders: list[ThemeStock]
    secondTier: list[ThemeStock]


class ThemeBoardResponse(BaseModel):
    themes: list[ThemeBoardItem]


class ReplayEvidenceItem(BaseModel):
    title: str
    summary: str


class ReplayAgentItem(BaseModel):
    role: str
    thesis: str
    confidence: float


class ReplayResponse(BaseModel):
    asOfLabel: str
    promptVersion: str
    evidencePackHash: str
    predictionSummary: str
    actualSummary: str
    outcomeSummary: str
    evidenceItems: list[ReplayEvidenceItem]
    agentDebate: list[ReplayAgentItem]


class WeeklyReplayStockLite(BaseModel):
    ticker: str
    name: str


class WeeklyReplayStockResult(BaseModel):
    ticker: str
    name: str
    tier: str
    openGapPct: float
    closeReturnPct: float
    intradayMovePct: float


class WeeklyReplayThemeOutcome(BaseModel):
    avgLeaderCloseReturnPct: float
    outcomeLabel: str
    bestStockLabel: str | None
    bestCloseReturnPct: float | None
    stockResults: list[WeeklyReplayStockResult]


class WeeklyReplayCalibrationDriver(BaseModel):
    code: str
    label: str
    impactLabel: str
    reason: str
    evidence: str


class WeeklyReplayCalibrationAction(BaseModel):
    target: str
    adjustment: str
    rationale: str


class WeeklyReplayCalibrationReview(BaseModel):
    mismatchLabel: str
    deviationScore: float
    calibrationConfidence: float
    summary: str
    drivers: list[WeeklyReplayCalibrationDriver]
    suggestedActions: list[WeeklyReplayCalibrationAction]


class WeeklyReplayThemeItem(BaseModel):
    name: str
    confidence: float
    rationale: str
    invalidationCondition: str
    leaders: list[WeeklyReplayStockLite]
    secondTier: list[WeeklyReplayStockLite]
    actualOutcome: WeeklyReplayThemeOutcome


class WeeklyReplayEvidenceItem(BaseModel):
    title: str
    categoryLabel: str
    summary: str
    publishedAtLabel: str
    marketConfirmationScore: float
    sourceName: str
    url: str


class WeeklyReplayMarketContext(BaseModel):
    marketDateLabel: str
    kospiCloseReturnPct: float
    kosdaqCloseReturnPct: float
    summary: str


class WeeklyReplayDay(BaseModel):
    marketDateLabel: str
    asOfLabel: str
    promptVersion: str
    evidencePackHash: str
    marketContext: WeeklyReplayMarketContext
    predictedThemes: list[WeeklyReplayThemeItem]
    evidenceItems: list[WeeklyReplayEvidenceItem]
    summary: str
    calibrationReview: WeeklyReplayCalibrationReview
    tradeOptimization: WeeklyReplayTradeOptimization


class WeeklyReplayAggregate(BaseModel):
    daysAnalyzed: int
    positiveHitDays: int
    avgLeaderCloseReturnPct: float


class WeeklyReplayCalibrationSummary(BaseModel):
    analysisMode: str
    role: str
    model: str
    summary: str
    daysWithMeaningfulMismatch: int
    averageDeviationScore: float
    topDriverLabels: list[str]
    suggestedAdjustments: list[WeeklyReplayCalibrationAction]
    watchouts: list[str]
    confidence: float


class WeeklyReplayTradeOptimization(BaseModel):
    availabilityLabel: str
    ticker: str
    name: str
    barInterval: str
    entryAssumption: str
    bestExitTimeLabel: str | None
    bestExitReturnPct: float | None
    closeReturnPct: float | None
    extraReturnPct: float | None
    chartSignal: str
    executionNote: str


class WeeklyReplayTradeTimingSummary(BaseModel):
    summary: str
    averageExtraReturnPct: float
    topSignalLabels: list[str]


class WeeklyReplayResponse(BaseModel):
    windowLabel: str
    promptVersion: str
    aggregate: WeeklyReplayAggregate
    calibrationSummary: WeeklyReplayCalibrationSummary
    tradeTimingSummary: WeeklyReplayTradeTimingSummary
    days: list[WeeklyReplayDay]


class EvaluationSummaryResponse(BaseModel):
    rollingMetrics: dict[str, float]
    promptLeaderboard: list[dict[str, Any]]
    modelRoleLeaderboard: list[dict[str, Any]]


class AdminSettingsResponse(BaseModel):
    sources: list[dict[str, Any]]
    modelRouting: list[dict[str, Any]]
    costGuardrails: dict[str, float]
    scheduler: dict[str, str]
    promotion: dict[str, bool]


class JobRequest(BaseModel):
    as_of: datetime | None = None


class JobResponse(BaseModel):
    status: str
    jobName: str
    jobId: str | None = None


class JobRunItem(BaseModel):
    id: str
    jobId: str
    jobName: str
    triggerKind: str
    status: str
    requestedAtLabel: str
    startedAtLabel: str | None = None
    finishedAtLabel: str | None = None
    resultSummary: str | None = None
    errorMessage: str | None = None


class JobRunListResponse(BaseModel):
    items: list[JobRunItem]
