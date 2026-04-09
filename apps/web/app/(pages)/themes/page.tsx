import { api } from "@/lib/api";
import { Badge } from "@/components/shared/badge";
import { Card, CardHeader } from "@/components/shared/card";
import { PageErrorState } from "@/components/shared/page-error-state";
import { formatScore } from "@/lib/format";

export default async function ThemesPage() {
  try {
    const data = await api.themes();

    return (
      <div className="space-y-6">
        <Card>
          <CardHeader
            eyebrow="Theme Board"
            title="한국장 테마 보드"
            description="다음 영업일 기준 확신, 주도주와 2등주, 무효화 조건, 장중 후속 메모까지 함께 기록합니다."
          />
          <div className="space-y-4">
            {data.themes.map((theme) => (
              <div
                key={theme.id}
                className="rounded-[22px] border border-[color:var(--border)] bg-[color:var(--bg-muted)] p-5"
              >
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="space-y-2">
                    <div className="flex flex-wrap gap-2">
                      <Badge>{theme.name}</Badge>
                      <Badge variant={theme.confidence >= 0.7 ? "ok" : "warn"}>
                        확신 {formatScore(theme.confidence)}
                      </Badge>
                    </div>
                    <p className="keep-korean max-w-4xl text-[13px] leading-6 text-[color:var(--text-muted)] md:text-sm">
                      {theme.rationale}
                    </p>
                  </div>
                  <div className="grid gap-1 rounded-[18px] bg-[rgba(255,255,255,0.04)] px-4 py-3 text-[13px] text-[color:var(--text-muted)] md:text-sm">
                    <p>테마 적합도 {formatScore(theme.themeFitScore)}</p>
                    <p>거래 용이성 {formatScore(theme.tradabilityScore)}</p>
                    <p>갭 페이드 위험 {formatScore(theme.gapFadeRisk)}</p>
                    <p>선반영 위험 {formatScore(theme.pricedInRisk)}</p>
                  </div>
                </div>
                <div className="mt-5 grid gap-4 lg:grid-cols-3">
                  <Card className="rounded-[18px] bg-[color:var(--surface-white)] p-4">
                    <p className="text-[14px] font-semibold">주도주 후보</p>
                    <ul className="mt-3 space-y-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                      {theme.leaders.map((stock) => (
                        <li key={stock.ticker}>
                          <span className="font-semibold text-[color:var(--text)]">
                            {stock.ticker} {stock.name}
                          </span>
                          {" : "}
                          {stock.rationale}
                        </li>
                      ))}
                    </ul>
                  </Card>
                  <Card className="rounded-[18px] bg-[color:var(--surface-white)] p-4">
                    <p className="text-[14px] font-semibold">2등주 후보</p>
                    <ul className="mt-3 space-y-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                      {theme.secondTier.map((stock) => (
                        <li key={stock.ticker}>
                          <span className="font-semibold text-[color:var(--text)]">
                            {stock.ticker} {stock.name}
                          </span>
                          {" : "}
                          {stock.rationale}
                        </li>
                      ))}
                    </ul>
                  </Card>
                  <Card className="rounded-[18px] bg-[color:var(--surface-white)] p-4">
                    <p className="text-[14px] font-semibold">무효화 / 추적 메모</p>
                    <ul className="mt-3 space-y-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                      <li>무효화 조건: {theme.invalidationCondition}</li>
                      <li>시가 메모: {theme.openNote}</li>
                      <li>15분 메모: {theme.fifteenMinuteNote}</li>
                      <li>종가 메모: {theme.closeNote}</li>
                    </ul>
                  </Card>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    );
  } catch (error) {
    const message = error instanceof Error ? error.message : "알 수 없는 오류";

    return (
      <PageErrorState
        eyebrow="Theme Board"
        title="한국 테마 보드를 불러오지 못했습니다"
        description="API 서버 기동 직후이거나 테마 데이터 응답이 지연되고 있습니다."
        message={message}
      />
    );
  }
}
