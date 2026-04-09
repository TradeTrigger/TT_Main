import { api } from "@/lib/api";
import { formatPct, formatScore } from "@/lib/format";
import { Badge } from "@/components/shared/badge";
import { Card, CardHeader } from "@/components/shared/card";
import { JobControls } from "@/components/shared/job-controls";
import { SectionList } from "@/components/shared/section-list";
import { MetricCard } from "@/components/dashboard/metric-card";
import { PageErrorState } from "@/components/shared/page-error-state";

export default async function DashboardPage() {
  try {
    const data = await api.dashboard();

    return (
      <div className="space-y-6">
        <Card className="overflow-hidden rounded-[24px] p-0">
          <div className="grid gap-0 xl:grid-cols-[minmax(0,1.2fr)_360px]">
            <div className="relative overflow-hidden px-6 py-7 lg:px-8 lg:py-8">
              <div className="block-gradient absolute left-6 top-6 h-12 w-12 rounded-full opacity-85 blur-[1px]" />
              <div className="absolute inset-x-0 top-0 h-1 bg-[linear-gradient(90deg,#1ed760_0%,rgba(30,215,96,0)_100%)]" />
              <div className="absolute right-0 top-0 h-44 w-44 rounded-full bg-[rgba(30,215,96,0.12)] blur-3xl" />
              <div className="relative space-y-5">
                <p className="section-eyebrow">Premarket Briefing</p>
                <div className="space-y-5">
                  <h2 className="display-title keep-korean max-w-4xl text-[28px] md:text-[34px] lg:text-[40px]">
                    미국 반응을 검증해 내일 한국장의 테마와 주도주 후보를 빠르게 점검합니다
                  </h2>
                  <p className="keep-korean max-w-3xl text-[14px] leading-7 text-[color:var(--text-muted)] md:text-[15px]">
                    공식 원문, 미국 시장 반응, 과거 패턴, 에이전트 분석을 하나의 흐름으로 묶어 다음 영업일 한국장
                    아이디어를 압축해서 보여줍니다.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <span className="ui-pill bg-[rgba(30,215,96,0.14)] px-3 py-2 text-[11px] font-semibold tracking-[0.08em] text-[#1ed760]">
                    U.S. Macro
                  </span>
                  <span className="ui-pill bg-[color:var(--bg-muted)] px-3 py-2 text-[11px] font-semibold tracking-[0.08em]">
                    Market Reaction
                  </span>
                  <span className="ui-pill bg-[color:var(--bg-muted)] px-3 py-2 text-[11px] font-semibold tracking-[0.08em]">
                    Korea Themes
                  </span>
                </div>
                <div className="flex flex-wrap gap-2">
                  {data.riskFlags.map((flag) => (
                    <Badge key={flag} variant="warn">
                      {flag}
                    </Badge>
                  ))}
                </div>
              </div>
            </div>
            <div className="ink-panel flex flex-col justify-between px-5 py-5">
              <div className="space-y-5">
                <p className="section-eyebrow text-[rgba(255,255,255,0.64)]">오늘의 핵심 결론</p>
                <div>
                  <p className="text-[13px] text-[rgba(255,255,255,0.68)]">우선 테마</p>
                  <p className="keep-korean mt-1 text-[24px] font-bold leading-[1.2] tracking-[-0.03em]">
                    {data.topTheme?.name ?? "데이터 대기"}
                  </p>
                </div>
                <div>
                  <p className="text-[13px] text-[rgba(255,255,255,0.68)]">주도주 후보</p>
                  <p className="keep-korean mt-1 text-[18px] font-semibold leading-[1.4]">
                    {data.topLeader?.ticker ?? "-"} {data.topLeader?.name ?? ""}
                  </p>
                </div>
              </div>
              <div className="mt-8 grid grid-cols-2 gap-3">
                <div className="rounded-[18px] bg-[rgba(255,255,255,0.06)] p-4">
                  <p className="text-[11px] uppercase tracking-[0.14em] text-[rgba(255,255,255,0.62)]">종합 확신</p>
                  <p className="mt-3 text-[22px] font-bold tracking-[-0.04em]">
                    {data.topTheme ? formatScore(data.topTheme.confidence) : "-"}
                  </p>
                </div>
                <div className="rounded-[18px] bg-[rgba(255,255,255,0.06)] p-4">
                  <p className="text-[11px] uppercase tracking-[0.14em] text-[rgba(255,255,255,0.62)]">미국 반응</p>
                  <p className="mt-3 text-[22px] font-bold tracking-[-0.04em]">
                    {formatPct(data.usReactionSummary.totalMovePct)}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </Card>

        <div className="metric-grid">
          <MetricCard label="수집 문서" value={String(data.metrics.documentsIngested)} helper="오늘 수집된 공식·뉴스 문서 수" />
          <MetricCard label="정규화 클러스터" value={String(data.metrics.clusteredEvents)} helper="중복 제거 후 남은 이벤트 묶음" />
          <MetricCard label="활성 테마" value={String(data.metrics.activeThemes)} helper="한국장으로 번역된 실행 후보" />
          <MetricCard label="최근 적중률" value={formatPct(data.metrics.recentThemeHitRate * 100)} helper="최근 평가 기준 테마 적중률" />
        </div>

        <Card>
          <CardHeader
            eyebrow="Run Pipeline"
            title="버튼으로 즉시 수집 / 분석 실행"
            description="터미널 명령 없이 바로 작업을 요청할 수 있습니다. 전체 파이프라인 또는 개별 단계만 실행 가능합니다."
          />
          <JobControls />
        </Card>

        <div className="grid gap-6 xl:grid-cols-[minmax(0,1.2fr)_minmax(320px,0.8fr)]">
          <Card>
            <CardHeader
              eyebrow="U.S. Event Tape"
              title="오늘의 미국 핵심 이벤트"
              description="이벤트 중요도와 시장 확인 강도를 함께 보며 한국장 연결 가능성을 점검합니다."
            />
            <SectionList
              items={data.keyEvents.map((event) => ({
                title: `${event.categoryLabel} : ${event.title}`,
                subtitle: `${event.sourceName} | 직접성 ${formatScore(event.directnessScore)} | 시장 확인 ${formatScore(event.marketConfirmationScore)}`,
                meta: event.publishedAtLabel
              }))}
            />
          </Card>
          <Card>
            <CardHeader
              eyebrow="U.S. Reaction"
              title="미국 시장 반응 요약"
              description="지수, ETF, 관련 자산의 실제 반응을 빠르게 확인합니다."
            />
            <div className="space-y-3">
              {data.usReactionSummary.items.map((item) => (
                <div
                  key={item.label}
                  className="rounded-[18px] border border-[color:var(--border)] bg-[color:var(--surface-white)] px-4 py-4"
                >
                  <div className="flex items-center justify-between gap-4">
                    <p className="text-[18px] font-normal">{item.label}</p>
                    <Badge variant={item.movePct >= 0 ? "ok" : "danger"}>{formatPct(item.movePct)}</Badge>
                  </div>
                  <p className="mt-2 text-sm leading-6 text-[color:var(--text-muted)]">{item.commentary}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>

        <div className="grid gap-6 xl:grid-cols-2">
          <Card>
            <CardHeader
              eyebrow="Korea Translation"
              title="내일 한국장 예상 테마"
              description="테마 적합도, 거래 용이성, 갭 페이드 위험을 함께 보여줍니다."
            />
            <SectionList
              items={data.themeBoard.map((theme) => ({
                title: `${theme.name} : ${formatScore(theme.confidence)}`,
                subtitle: `${theme.rationale} | 거래 용이성 ${formatScore(theme.tradabilityScore)} | 갭 페이드 위험 ${formatScore(theme.gapFadeRisk)}`,
                meta: theme.marketView
              }))}
            />
          </Card>
          <Card>
            <CardHeader
              eyebrow="Leader Scan"
              title="주도주 / 2등주 후보"
              description="상위 후보의 역할과 논리, 선반영 위험을 함께 봅니다."
            />
            <SectionList
              items={data.leaderBoard.map((stock) => ({
                title: `${stock.ticker} ${stock.name}`,
                subtitle: `${stock.tierLabel} | ${stock.rationale} | 선반영 위험 ${formatScore(stock.pricedInRisk)}`,
                meta: formatScore(stock.score)
              }))}
            />
          </Card>
        </div>
      </div>
    );
  } catch (error) {
    const message = error instanceof Error ? error.message : "알 수 없는 오류";

    return (
      <PageErrorState
        eyebrow="Dashboard"
        title="대시보드를 불러오지 못했습니다"
        description="API 서버 기동 직후이거나 데이터 응답이 지연되고 있습니다. 잠시 후 다시 시도해 주세요."
        message={message}
      />
    );
  }
}
