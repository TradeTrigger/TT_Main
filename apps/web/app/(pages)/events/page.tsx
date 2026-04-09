import { api } from "@/lib/api";
import { Badge } from "@/components/shared/badge";
import { Card, CardHeader } from "@/components/shared/card";
import { formatPct, formatScore } from "@/lib/format";

export default async function EventsPage() {
  const data = await api.events();

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader
          eyebrow="Event Explorer"
          title="원문에서 클러스터까지"
          description="원문 수집 시각, 게시 시각, 중복 제거 키, 신뢰도, 시장 반응, 에이전트 코멘터리를 한 흐름으로 추적합니다."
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
                </Card>
                <Card className="rounded-[18px] bg-[color:var(--surface-white)] p-4">
                  <p className="text-[14px] font-semibold">미국 반응</p>
                  <ul className="mt-3 space-y-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                    {cluster.reactions.map((reaction) => (
                      <li key={reaction.label}>
                        {reaction.label}: {formatPct(reaction.movePct)} / {reaction.window}
                      </li>
                    ))}
                  </ul>
                </Card>
                <Card className="rounded-[18px] bg-[color:var(--surface-white)] p-4">
                  <p className="text-[14px] font-semibold">에이전트 코멘터리</p>
                  <ul className="mt-3 space-y-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                    {cluster.agentNotes.map((note) => (
                      <li key={`${cluster.id}-${note.role}`}>
                        <span className="font-semibold text-[color:var(--text)]">{note.role}</span>
                        {" · "}
                        {note.note}
                      </li>
                    ))}
                  </ul>
                </Card>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
