import { api } from "@/lib/api";
import { Card, CardHeader } from "@/components/shared/card";
import { Badge } from "@/components/shared/badge";
import { PageErrorState } from "@/components/shared/page-error-state";
import { formatPct, formatScore } from "@/lib/format";

export default async function EvaluationPage() {
  try {
    const data = await api.evaluation();

    return (
      <div className="space-y-6">
        <Card>
          <CardHeader
            eyebrow="Evaluation Center"
            title="로직 OOS 성과와 프롬프트 리더보드"
            description="테마 적중률, 주도주 적중률, 오탐 비율, 갭 페이드 실패율을 추적하고 현재 설정을 비교합니다."
          />
          <div className="metric-grid">
            <Card className="rounded-[18px] bg-[color:var(--bg-deep)] p-4">
              <p className="text-[14px] font-semibold">테마 적중률</p>
              <p className="mt-3 text-[24px] font-bold">{formatPct(data.rollingMetrics.themeHitRate * 100)}</p>
            </Card>
            <Card className="rounded-[18px] bg-[color:var(--bg-deep)] p-4">
              <p className="text-[14px] font-semibold">주도주 적중률</p>
              <p className="mt-3 text-[24px] font-bold">{formatPct(data.rollingMetrics.leaderHitRate * 100)}</p>
            </Card>
            <Card className="rounded-[18px] bg-[color:var(--bg-deep)] p-4">
              <p className="text-[14px] font-semibold">오탐 비율</p>
              <p className="mt-3 text-[24px] font-bold">{formatPct(data.rollingMetrics.falsePositiveRate * 100)}</p>
            </Card>
            <Card className="rounded-[18px] bg-[color:var(--bg-deep)] p-4">
              <p className="text-[14px] font-semibold">갭 페이드 실패율</p>
              <p className="mt-3 text-[24px] font-bold">{formatPct(data.rollingMetrics.gapFadeMissRate * 100)}</p>
            </Card>
          </div>
        </Card>

        <div className="grid gap-6 xl:grid-cols-2">
          <Card>
            <CardHeader eyebrow="Prompt Leaderboard" title="프롬프트 / 워크플로 버전" />
            <div className="space-y-3">
              {data.promptLeaderboard.map((item) => (
                <div
                  key={item.version}
                  className="rounded-[18px] border border-[color:var(--border)] bg-[color:var(--surface-white)] px-4 py-4"
                >
                  <div className="flex items-center justify-between gap-4">
                    <div>
                      <p className="text-[15px] font-semibold">{item.version}</p>
                      <p className="keep-korean text-[13px] leading-6 text-[color:var(--text-muted)]">
                        {item.description}
                      </p>
                    </div>
                    <Badge variant={item.promotable ? "ok" : "warn"}>
                      {item.promotable ? "승격 가능" : "보류"}
                    </Badge>
                  </div>
                  <div className="mt-3 grid gap-2 text-[13px] text-[color:var(--text-muted)]">
                    <p>종합 점수 {formatScore(item.score)}</p>
                    <p>테마 적중률 {formatPct(item.themeHitRate * 100)}</p>
                    <p>주도주 적중률 {formatPct(item.leaderHitRate * 100)}</p>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <CardHeader eyebrow="Model Roles" title="역할별 모델 라우팅 성능" />
            <div className="space-y-3">
              {data.modelRoleLeaderboard.map((item) => (
                <div
                  key={`${item.role}-${item.model}`}
                  className="rounded-[18px] border border-[color:var(--border)] bg-[color:var(--surface-white)] px-4 py-4"
                >
                  <div className="flex items-center justify-between gap-4">
                    <div>
                      <p className="text-[15px] font-semibold">{item.role}</p>
                      <p className="text-[13px] text-[color:var(--text-muted)]">{item.model}</p>
                    </div>
                    <Badge>{formatScore(item.score)}</Badge>
                  </div>
                  <p className="keep-korean mt-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                    평균 지연 {item.avgLatencyMs}ms | 평균 비용 ${item.avgCostUsd.toFixed(4)}
                  </p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    );
  } catch (error) {
    const message = error instanceof Error ? error.message : "알 수 없는 오류";

    return (
      <PageErrorState
        eyebrow="Evaluation Center"
        title="평가 센터를 불러오지 못했습니다"
        description="평가 요약 데이터 응답이 지연되고 있습니다. 잠시 후 다시 시도해 주세요."
        message={message}
      />
    );
  }
}
