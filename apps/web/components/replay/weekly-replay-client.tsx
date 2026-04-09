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
  if (label === "강한 반응" || label === "양호") {
    return "ok";
  }
  if (label === "보통") {
    return "warn";
  }
  return "danger";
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
          리플레이 데이터를 불러오는 중입니다. 최근 7거래일 미국 이벤트와 한국장 결과를 정리하고 있습니다.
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
      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="rounded-[20px] bg-[color:var(--bg-muted)] p-4">
          <p className="section-eyebrow">Window</p>
          <p className="keep-korean mt-2 text-[20px] font-semibold">{data.windowLabel}</p>
          <p className="mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
            현재 운영 중인 추론 규칙과 동일한 방식으로 과거 구간을 재구성한 결과입니다.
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
      </div>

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

            <div className="mt-5 grid gap-6 xl:grid-cols-[minmax(0,1.2fr)_minmax(340px,0.8fr)]">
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
                            주도주: {theme.leaders.map((item) => `${item.ticker} ${item.name}`).join(", ") || "-"}
                          </p>
                          <p className="keep-korean mt-1 text-[13px] leading-6 text-[color:var(--text-muted)]">
                            2등주: {theme.secondTier.map((item) => `${item.ticker} ${item.name}`).join(", ") || "-"}
                          </p>
                          <p className="keep-korean mt-3 text-[13px] leading-6 text-[color:var(--text-muted)]">
                            무효화 조건: {theme.invalidationCondition}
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
                    해당 날짜에는 현재 규칙 기준으로 의미 있는 한국 테마 후보가 생성되지 않았습니다.
                  </div>
                )}
              </div>

              <div className="space-y-4">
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
