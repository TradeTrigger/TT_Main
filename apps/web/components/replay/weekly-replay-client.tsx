"use client";

import { startTransition, useEffect, useState } from "react";
import {
  type WeeklyReplayPayload,
  WeeklyReplayPayloadSchema
} from "@finance-helper/contracts";
import { formatPct, formatScore } from "@/lib/format";
import { Badge } from "@/components/shared/badge";
import { Card } from "@/components/shared/card";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";
const REPLAY_TIMEOUT_MS = 90000;

function outcomeVariant(label: string): "ok" | "warn" | "danger" {
  if (label === "강한 적중" || label === "양호") {
    return "ok";
  }
  if (label === "보통") {
    return "warn";
  }
  return "danger";
}

function deviationVariant(score: number): "ok" | "warn" | "danger" {
  if (score >= 0.75) {
    return "danger";
  }
  if (score >= 0.45) {
    return "warn";
  }
  return "ok";
}

function tierLabel(tier: string) {
  return tier === "leader" ? "주도주" : "2등주";
}

export function WeeklyReplayClient() {
  const [data, setData] = useState<WeeklyReplayPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), REPLAY_TIMEOUT_MS);

    async function load() {
      try {
        const response = await fetch(`${API_BASE_URL}/replay/weekly`, {
          cache: "no-store",
          headers: { "Content-Type": "application/json" },
          signal: controller.signal
        });

        if (!response.ok) {
          throw new Error(`API request failed: ${response.status} ${response.statusText}`);
        }

        const payload = await response.json();
        const parsed = WeeklyReplayPayloadSchema.parse(payload);
        startTransition(() => {
          setData(parsed);
          setError(null);
        });
      } catch (caughtError) {
        const message =
          caughtError instanceof Error
            ? caughtError.name === "AbortError"
              ? "주간 리플레이 응답이 지연되고 있습니다. 잠시 후 다시 시도해 주세요."
              : caughtError.message
            : "알 수 없는 오류";
        startTransition(() => {
          setError(message);
          setData(null);
        });
      } finally {
        window.clearTimeout(timeoutId);
        startTransition(() => setLoading(false));
      }
    }

    void load();

    return () => {
      window.clearTimeout(timeoutId);
      controller.abort();
    };
  }, []);

  if (loading) {
    return (
      <Card className="rounded-[20px] bg-[color:var(--bg-muted)] p-5">
        <p className="section-eyebrow">Loading</p>
        <p className="keep-korean mt-2 text-[14px] leading-6 text-[color:var(--text-muted)]">
          리플레이 데이터를 불러오는 중입니다. 최근 7거래일 미국 이벤트, 실제 한국장 반응,
          보정 분석을 함께 계산하고 있습니다.
        </p>
      </Card>
    );
  }

  if (error || !data) {
    return (
      <Card className="rounded-[20px] border border-dashed border-[color:var(--border)] bg-[color:var(--bg-muted)] px-5 py-5">
        <p className="font-semibold text-white">리플레이 데이터를 불러오지 못했습니다</p>
        <p className="keep-korean mt-2 text-[14px] leading-6 text-[color:var(--text-muted)]">
          {error ?? "알 수 없는 오류"}
        </p>
      </Card>
    );
  }

  const orderedDays = [...data.days].sort((left, right) =>
    right.marketDateLabel.localeCompare(left.marketDateLabel)
  );

  return (
    <>
      <div className="grid gap-4 xl:grid-cols-4">
        <Card className="rounded-[20px] bg-[color:var(--bg-muted)] p-4">
          <p className="section-eyebrow">Window</p>
          <p className="keep-korean mt-2 text-[20px] font-semibold">{data.windowLabel}</p>
          <p className="mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
            현재 추론 규칙과 동일한 방식으로 최근 구간을 다시 돌린 결과입니다.
          </p>
        </Card>
        <Card className="rounded-[20px] bg-[color:var(--bg-muted)] p-4">
          <p className="section-eyebrow">Hit Days</p>
          <p className="mt-2 text-[20px] font-semibold">
            {data.aggregate.positiveHitDays} / {data.aggregate.daysAnalyzed}
          </p>
          <p className="mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
            상위 테마 주도주의 평균 종가 수익률이 양호 이상이었던 날짜 비중입니다.
          </p>
        </Card>
        <Card className="rounded-[20px] bg-[color:var(--bg-muted)] p-4">
          <p className="section-eyebrow">Avg Leader Return</p>
          <p className="mt-2 text-[20px] font-semibold">
            {formatPct(data.aggregate.avgLeaderCloseReturnPct)}
          </p>
          <p className="mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
            전체 리플레이 기준 주도주의 평균 종가 수익률입니다.
          </p>
        </Card>
        <Card className="rounded-[20px] bg-[color:var(--bg-muted)] p-4">
          <p className="section-eyebrow">Weekly Drift</p>
          <p className="mt-2 text-[20px] font-semibold">
            {formatScore(data.calibrationSummary.averageDeviationScore)}
          </p>
          <p className="mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
            의미 있는 오차 {data.calibrationSummary.daysWithMeaningfulMismatch}일 / 분석 모드{" "}
            {data.calibrationSummary.analysisMode === "model_augmented" ? "모델 보강" : "규칙 기반"}
          </p>
        </Card>
      </div>

      <Card className="rounded-[24px] border border-[color:var(--border)] bg-[color:var(--bg-muted)] p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl">
            <p className="section-eyebrow">Calibration Summary</p>
            <h2 className="keep-korean mt-2 text-[22px] font-semibold leading-[1.3]">
              왜 빗나갔는지와 다음 분석에서 조정할 포인트
            </h2>
            <p className="keep-korean mt-3 text-[14px] leading-7 text-[color:var(--text-muted)]">
              {data.calibrationSummary.summary}
            </p>
          </div>
          <div className="grid gap-2 rounded-[18px] bg-[color:var(--surface-white)] px-4 py-3 text-[13px] text-[color:var(--text-muted)]">
            <p>역할 {data.calibrationSummary.role}</p>
            <p>모델 {data.calibrationSummary.model}</p>
            <p>신뢰도 {formatScore(data.calibrationSummary.confidence)}</p>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {data.calibrationSummary.topDriverLabels.map((label) => (
            <Badge key={label} variant="warn">
              {label}
            </Badge>
          ))}
        </div>

        <div className="mt-5 grid gap-4 xl:grid-cols-2">
          <div className="rounded-[20px] bg-[color:var(--surface-white)] p-4">
            <p className="text-[14px] font-semibold">권장 보정</p>
            <div className="mt-3 space-y-3">
              {data.calibrationSummary.suggestedAdjustments.map((action) => (
                <div
                  key={`${action.target}-${action.adjustment}`}
                  className="rounded-[16px] border border-[color:var(--border)] px-4 py-3"
                >
                  <p className="text-[13px] font-semibold">
                    {action.target} · {action.adjustment}
                  </p>
                  <p className="keep-korean mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                    {action.rationale}
                  </p>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-[20px] bg-[color:var(--surface-white)] p-4">
            <p className="text-[14px] font-semibold">다음 확인 포인트</p>
            <div className="mt-3 space-y-2">
              {data.calibrationSummary.watchouts.map((item) => (
                <p
                  key={item}
                  className="keep-korean rounded-[16px] border border-[color:var(--border)] px-4 py-3 text-[13px] leading-6 text-[color:var(--text-muted)]"
                >
                  {item}
                </p>
              ))}
            </div>
          </div>
        </div>
      </Card>

      <Card className="rounded-[24px] border border-[color:var(--border)] bg-[color:var(--bg-muted)] p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl">
            <p className="section-eyebrow">Exit Timing</p>
            <h2 className="keep-korean mt-2 text-[22px] font-semibold leading-[1.3]">
              시가 진입 가정 시 언제 파는 것이 가장 유리했는가
            </h2>
            <p className="keep-korean mt-3 text-[14px] leading-7 text-[color:var(--text-muted)]">
              {data.tradeTimingSummary.summary}
            </p>
          </div>
          <div className="grid gap-2 rounded-[18px] bg-[color:var(--surface-white)] px-4 py-3 text-[13px] text-[color:var(--text-muted)]">
            <p>평균 추가 수익 {formatPct(data.tradeTimingSummary.averageExtraReturnPct)}</p>
            <p>기준 5분봉 / 시가 진입 가정</p>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {data.tradeTimingSummary.topSignalLabels.map((label) => (
            <Badge key={label} variant="ok">
              {label}
            </Badge>
          ))}
        </div>
      </Card>

      <div className="space-y-5">
        {orderedDays.map((day) => (
          <Card key={day.marketDateLabel}>
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <p className="section-eyebrow">Replay Day</p>
                <h2 className="keep-korean mt-2 text-[22px] font-bold leading-[1.25]">
                  {day.marketDateLabel} 한국장
                </h2>
                <p className="keep-korean mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                  추론 기준 시각 {day.asOfLabel} / evidence hash {day.evidencePackHash.slice(0, 12)}
                </p>
              </div>
              <div className="grid gap-2 rounded-[18px] bg-[color:var(--bg-muted)] px-4 py-3 text-[13px] text-[color:var(--text-muted)]">
                <p>KOSPI {formatPct(day.marketContext.kospiCloseReturnPct)}</p>
                <p>KOSDAQ {formatPct(day.marketContext.kosdaqCloseReturnPct)}</p>
                <p className="keep-korean">{day.marketContext.summary}</p>
              </div>
            </div>

            <div className="mt-4 rounded-[18px] border border-[color:var(--border)] bg-[color:var(--bg-muted)] px-4 py-3">
              <p className="keep-korean text-[14px] leading-6 text-[color:var(--text-muted)]">{day.summary}</p>
            </div>

            <div className="mt-5 grid gap-6 xl:grid-cols-[minmax(0,1.1fr)_minmax(360px,0.9fr)]">
              <div className="space-y-4">
                {day.predictedThemes.length > 0 ? (
                  day.predictedThemes.map((theme) => (
                    <div
                      key={`${day.marketDateLabel}-${theme.name}`}
                      className="rounded-[20px] border border-[color:var(--border)] bg-[color:var(--surface-white)] p-4"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="space-y-2">
                          <div className="flex flex-wrap gap-2">
                            <Badge>{theme.name}</Badge>
                            <Badge variant={outcomeVariant(theme.actualOutcome.outcomeLabel)}>
                              {theme.actualOutcome.outcomeLabel}
                            </Badge>
                            <Badge variant={theme.confidence >= 0.7 ? "ok" : "warn"}>
                              확신 {formatScore(theme.confidence)}
                            </Badge>
                          </div>
                          <p className="keep-korean text-[13px] leading-6 text-[color:var(--text-muted)]">
                            {theme.rationale}
                          </p>
                        </div>
                        <div className="grid gap-1 rounded-[18px] bg-[color:var(--bg-muted)] px-4 py-3 text-[13px] text-[color:var(--text-muted)]">
                          <p>주도주 평균 {formatPct(theme.actualOutcome.avgLeaderCloseReturnPct)}</p>
                          <p>
                            최고 수익 {theme.actualOutcome.bestStockLabel ?? "-"}
                            {theme.actualOutcome.bestCloseReturnPct !== null
                              ? ` / ${formatPct(theme.actualOutcome.bestCloseReturnPct)}`
                              : ""}
                          </p>
                        </div>
                      </div>

                      <div className="mt-4 grid gap-4 md:grid-cols-2">
                        <div className="rounded-[18px] bg-[color:var(--bg-muted)] p-4">
                          <p className="text-[14px] font-semibold">예상 주도주 / 2등주</p>
                          <p className="keep-korean mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                            주도주 {theme.leaders.map((item) => `${item.ticker} ${item.name}`).join(", ") || "-"}
                          </p>
                          <p className="keep-korean mt-1 text-[13px] leading-6 text-[color:var(--text-muted)]">
                            2등주 {theme.secondTier.map((item) => `${item.ticker} ${item.name}`).join(", ") || "-"}
                          </p>
                          <p className="keep-korean mt-3 text-[13px] leading-6 text-[color:var(--text-muted)]">
                            무효화 조건 {theme.invalidationCondition}
                          </p>
                        </div>
                        <div className="rounded-[18px] bg-[color:var(--bg-muted)] p-4">
                          <p className="text-[14px] font-semibold">실제 종목 반응</p>
                          <div className="mt-3 space-y-2">
                            {theme.actualOutcome.stockResults.length > 0 ? (
                              theme.actualOutcome.stockResults.map((stock) => (
                                <div
                                  key={`${day.marketDateLabel}-${theme.name}-${stock.ticker}`}
                                  className="rounded-[16px] border border-[color:var(--border)] px-3 py-3"
                                >
                                  <div className="flex flex-wrap items-center justify-between gap-2">
                                    <p className="text-[13px] font-semibold">
                                      {stock.ticker} {stock.name}
                                    </p>
                                    <Badge variant={stock.closeReturnPct >= 0 ? "ok" : "danger"}>
                                      {tierLabel(stock.tier)}
                                    </Badge>
                                  </div>
                                  <p className="mt-2 text-[12px] leading-6 text-[color:var(--text-muted)]">
                                    시가 갭 {formatPct(stock.openGapPct)} / 종가 수익률 {formatPct(stock.closeReturnPct)} / 장중 변화{" "}
                                    {formatPct(stock.intradayMovePct)}
                                  </p>
                                </div>
                              ))
                            ) : (
                              <p className="text-[13px] leading-6 text-[color:var(--text-muted)]">
                                실제 종목 데이터를 불러오지 못했습니다.
                              </p>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="rounded-[20px] border border-dashed border-[color:var(--border)] px-4 py-6 text-[13px] text-[color:var(--text-muted)]">
                    해당 날짜에는 현재 규칙 기준으로 의미 있는 한국장 테마 후보가 생성되지 않았습니다.
                  </div>
                )}
              </div>

              <div className="space-y-4">
                <Card className="rounded-[20px] bg-[color:var(--bg-muted)] p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <p className="text-[14px] font-semibold">오차 원인 분석</p>
                      <p className="keep-korean mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                        {day.calibrationReview.summary}
                      </p>
                    </div>
                    <Badge variant={deviationVariant(day.calibrationReview.deviationScore)}>
                      오차 {formatScore(day.calibrationReview.deviationScore)}
                    </Badge>
                  </div>

                  <div className="mt-3 flex flex-wrap gap-2">
                    <Badge variant={deviationVariant(day.calibrationReview.deviationScore)}>
                      {day.calibrationReview.mismatchLabel}
                    </Badge>
                    <Badge variant="warn">
                      분석 신뢰도 {formatScore(day.calibrationReview.calibrationConfidence)}
                    </Badge>
                  </div>

                  <div className="mt-4 space-y-3">
                    {day.calibrationReview.drivers.map((driver) => (
                      <div
                        key={`${day.marketDateLabel}-${driver.code}`}
                        className="rounded-[18px] border border-[color:var(--border)] bg-[color:var(--surface-white)] px-4 py-4"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <p className="text-[13px] font-semibold">{driver.label}</p>
                          <Badge variant={driver.impactLabel === "높음" ? "danger" : "warn"}>
                            {driver.impactLabel}
                          </Badge>
                        </div>
                        <p className="keep-korean mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                          {driver.reason}
                        </p>
                        <p className="mt-2 text-[12px] leading-6 text-[color:var(--text-muted)]">
                          근거 {driver.evidence}
                        </p>
                      </div>
                    ))}
                  </div>

                  <div className="mt-4 rounded-[18px] bg-[color:var(--surface-white)] p-4">
                    <p className="text-[14px] font-semibold">다음 분석에서의 보정 제안</p>
                    <div className="mt-3 space-y-3">
                      {day.calibrationReview.suggestedActions.map((action) => (
                        <div
                          key={`${day.marketDateLabel}-${action.target}-${action.adjustment}`}
                          className="rounded-[16px] border border-[color:var(--border)] px-4 py-3"
                        >
                          <p className="text-[13px] font-semibold">
                            {action.target} · {action.adjustment}
                          </p>
                          <p className="keep-korean mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                            {action.rationale}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                </Card>

                <Card className="rounded-[20px] bg-[color:var(--bg-muted)] p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <p className="text-[14px] font-semibold">최적 매도 시점 분석</p>
                      <p className="keep-korean mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                        {day.tradeOptimization.executionNote}
                      </p>
                    </div>
                    <Badge
                      variant={
                        day.tradeOptimization.extraReturnPct !== null &&
                        day.tradeOptimization.extraReturnPct > 0.5
                          ? "ok"
                          : "warn"
                      }
                    >
                      {day.tradeOptimization.chartSignal}
                    </Badge>
                  </div>

                  <div className="mt-4 grid gap-3 rounded-[18px] bg-[color:var(--surface-white)] p-4 text-[13px] text-[color:var(--text-muted)]">
                    <p>
                      분석 종목 {day.tradeOptimization.ticker} {day.tradeOptimization.name}
                    </p>
                    <p>{day.tradeOptimization.entryAssumption}</p>
                    <p>
                      최적 매도 시점 {day.tradeOptimization.bestExitTimeLabel ?? "-"} / 최고 수익률{" "}
                      {day.tradeOptimization.bestExitReturnPct !== null
                        ? formatPct(day.tradeOptimization.bestExitReturnPct)
                        : "-"}
                    </p>
                    <p>
                      종가 보유 수익률{" "}
                      {day.tradeOptimization.closeReturnPct !== null
                        ? formatPct(day.tradeOptimization.closeReturnPct)
                        : "-"}{" "}
                      / 추가 확보 가능 수익{" "}
                      {day.tradeOptimization.extraReturnPct !== null
                        ? formatPct(day.tradeOptimization.extraReturnPct)
                        : "-"}
                    </p>
                  </div>
                </Card>

                <Card className="rounded-[20px] bg-[color:var(--bg-muted)] p-4">
                  <p className="text-[14px] font-semibold">근거 이벤트</p>
                  <div className="mt-3 space-y-3">
                    {day.evidenceItems.map((item) => (
                      <div
                        key={`${day.marketDateLabel}-${item.title}`}
                        className="rounded-[18px] border border-[color:var(--border)] bg-[color:var(--surface-white)] px-4 py-4"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-3">
                          <p className="text-[12px] uppercase tracking-[0.12em] text-[color:var(--text-muted)]">
                            {item.categoryLabel}
                          </p>
                          <Badge variant={item.marketConfirmationScore >= 0.35 ? "ok" : "warn"}>
                            시장 확인 {formatScore(item.marketConfirmationScore)}
                          </Badge>
                        </div>
                        <p className="keep-korean mt-2 text-[14px] font-semibold leading-6">{item.title}</p>
                        <p className="keep-korean mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                          {item.summary}
                        </p>
                        <p className="mt-2 text-[12px] text-[color:var(--text-muted)]">
                          {item.sourceName} / {item.publishedAtLabel}
                        </p>
                        <a
                          href={item.url}
                          target="_blank"
                          rel="noreferrer"
                          className="mt-2 inline-flex text-[12px] text-[color:var(--primary)] underline underline-offset-4"
                        >
                          원문 보기
                        </a>
                      </div>
                    ))}
                  </div>
                </Card>
              </div>
            </div>
          </Card>
        ))}
      </div>
    </>
  );
}
