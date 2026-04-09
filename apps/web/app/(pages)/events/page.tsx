import { api } from "@/lib/api";
import { Badge } from "@/components/shared/badge";
import { Card, CardHeader } from "@/components/shared/card";
import { PageErrorState } from "@/components/shared/page-error-state";
import { formatPct, formatScore } from "@/lib/format";

export default async function EventsPage() {
  try {
    const data = await api.events();

    return (
      <div className="space-y-6">
        <Card>
          <CardHeader
            eyebrow="Event Explorer"
            title="원문에서 클러스터와 반응까지"
            description="수집 시각, 이벤트 점수, 미국 시장 반응, 에이전트 코멘터리를 한 화면에서 추적합니다."
          />
          <div className="space-y-4">
            {data.clusters.map((cluster) => (
              <div
                key={cluster.id}
                className="rounded-[22px] border border-[color:var(--border)] bg-[color:var(--bg-muted)] p-5"
              >
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="space-y-2">
                    <div className="flex flex-wrap gap-2">
                      <Badge>{cluster.categoryLabel}</Badge>
                      <Badge variant={cluster.marketConfirmed ? "ok" : "warn"}>
                        {cluster.marketConfirmed ? "시장 확인" : "시장 미확인"}
                      </Badge>
                    </div>
                    <h2 className="keep-korean text-[17px] font-semibold leading-[1.45] tracking-[-0.02em] md:text-[18px]">
                      {cluster.title}
                    </h2>
                    <p className="keep-korean max-w-4xl text-[13px] leading-6 text-[color:var(--text-muted)] md:text-sm">
                      {cluster.summary}
                    </p>
                  </div>
                  <div className="grid min-w-[220px] gap-2 rounded-[18px] bg-[rgba(255,255,255,0.04)] px-4 py-3 text-[13px] text-[color:var(--text-muted)] md:text-sm">
                    <p>새로움 {formatScore(cluster.noveltyScore)}</p>
                    <p>직접성 {formatScore(cluster.directnessScore)}</p>
                    <p>서프라이즈 {formatScore(cluster.surpriseScore)}</p>
                    <p>지속성 {formatScore(cluster.persistenceScore)}</p>
                  </div>
                </div>
                <div className="mt-5 grid gap-4 lg:grid-cols-3">
                  <Card className="rounded-[18px] bg-[color:var(--surface-white)] p-4">
                    <p className="text-[14px] font-semibold">원문 출처</p>
                    {cluster.sources.length > 0 ? (
                      <ul className="mt-3 space-y-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                        {cluster.sources.map((source) => (
                          <li key={source.url}>
                            <a
                              href={source.url}
                              target="_blank"
                              rel="noreferrer"
                              className="mistral-link font-medium text-white"
                            >
                              {source.name}
                            </a>
                            <span className="ml-2">수집 {source.fetchedAtLabel}</span>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="mt-3 text-[13px] leading-6 text-[color:var(--text-muted)]">
                        아직 연결된 원문 출처가 없습니다.
                      </p>
                    )}
                  </Card>
                  <Card className="rounded-[18px] bg-[color:var(--surface-white)] p-4">
                    <p className="text-[14px] font-semibold">미국 시장 반응</p>
                    {cluster.reactions.length > 0 ? (
                      <ul className="mt-3 space-y-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                        {cluster.reactions.map((reaction) => (
                          <li key={`${cluster.id}-${reaction.label}-${reaction.window}`}>
                            {reaction.label}: {formatPct(reaction.movePct)} / {reaction.window}
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="mt-3 text-[13px] leading-6 text-[color:var(--text-muted)]">
                        아직 시장 반응 데이터가 기록되지 않았습니다.
                      </p>
                    )}
                  </Card>
                  <Card className="rounded-[18px] bg-[color:var(--surface-white)] p-4">
                    <p className="text-[14px] font-semibold">에이전트 코멘터리</p>
                    {cluster.agentNotes.length > 0 ? (
                      <ul className="mt-3 space-y-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                        {cluster.agentNotes.map((note) => (
                          <li key={`${cluster.id}-${note.role}`}>
                            <span className="font-semibold text-[color:var(--text)]">{note.role}</span>
                            {" : "}
                            {note.note}
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="mt-3 text-[13px] leading-6 text-[color:var(--text-muted)]">
                        아직 기록된 에이전트 코멘터리가 없습니다. 최신 분석을 한 번 더 실행해 주세요.
                      </p>
                    )}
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
        eyebrow="Event Explorer"
        title="이벤트 탐색기를 불러오지 못했습니다"
        description="API 서버 기동 직후이거나 이벤트 데이터 응답이 지연되고 있습니다."
        message={message}
      />
    );
  }
}
