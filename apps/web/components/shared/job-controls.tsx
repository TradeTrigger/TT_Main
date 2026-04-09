"use client";

import { useEffect, useState, useTransition } from "react";
import { useRouter } from "next/navigation";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

type JobKind = "refresh" | "ingest" | "analyze";

type JobRunItem = {
  id: string;
  jobId: string;
  jobName: string;
  triggerKind: string;
  status: "queued" | "running" | "completed" | "failed" | string;
  requestedAtLabel: string;
  startedAtLabel?: string | null;
  finishedAtLabel?: string | null;
  resultSummary?: string | null;
  errorMessage?: string | null;
};

const jobConfig: Record<
  JobKind,
  {
    path: string;
    label: string;
    description: string;
    tone: string;
  }
> = {
  refresh: {
    path: "/jobs/refresh",
    label: "수집 후 분석 실행",
    description: "원문 수집부터 이벤트/미국 반응/한국장 번역까지 한 번에 실행합니다.",
    tone: "bg-[#1ed760] text-[#121212] hover:bg-[#3be477]",
  },
  ingest: {
    path: "/jobs/ingest",
    label: "수집만 실행",
    description: "공식 소스와 피드를 다시 읽어 원문 문서를 적재합니다.",
    tone: "bg-[color:var(--bg-deep)] text-[color:var(--text)] hover:bg-[#2a2a2a]",
  },
  analyze: {
    path: "/jobs/analyze",
    label: "분석만 실행",
    description: "이미 수집된 문서를 이벤트/시장 반응/한국 테마로 변환합니다.",
    tone: "bg-[color:var(--surface-white)] text-[color:var(--text)] hover:bg-[#313131]",
  },
};

async function triggerJob(kind: JobKind) {
  const response = await fetch(`${API_BASE_URL}${jobConfig[kind].path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({}),
  });

  if (!response.ok) {
    throw new Error(`작업 실행 실패: ${response.status}`);
  }

  return response.json() as Promise<{ jobId?: string; jobName: string; status: string }>;
}

async function fetchRecentJobs() {
  const response = await fetch(`${API_BASE_URL}/jobs/recent`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`작업 상태 조회 실패: ${response.status}`);
  }

  return response.json() as Promise<{ items: JobRunItem[] }>;
}

function statusLabel(status: JobRunItem["status"]) {
  switch (status) {
    case "queued":
      return "대기 중";
    case "running":
      return "작업 중";
    case "completed":
      return "완료";
    case "failed":
      return "실패";
    default:
      return status;
  }
}

function statusTone(status: JobRunItem["status"]) {
  switch (status) {
    case "running":
      return "bg-[rgba(255,161,16,0.18)] text-[color:var(--warn)]";
    case "completed":
      return "bg-[rgba(23,93,64,0.12)] text-[color:var(--ok)]";
    case "failed":
      return "bg-[rgba(250,82,15,0.18)] text-[color:var(--danger)]";
    default:
      return "bg-[rgba(31,31,31,0.08)] text-[color:var(--text-muted)]";
  }
}

export function JobControls({ compact = false }: { compact?: boolean }) {
  const router = useRouter();
  const [isPending, startTransition] = useTransition();
  const [message, setMessage] = useState(
    "워커가 실행 중이면 버튼으로 바로 수집/분석 파이프라인을 시작할 수 있습니다.",
  );
  const [jobs, setJobs] = useState<JobRunItem[]>([]);
  const [isPolling, setIsPolling] = useState(true);

  const loadJobs = async (refreshPage = false) => {
    try {
      const data = await fetchRecentJobs();
      setJobs(data.items);
      const hasRunning = data.items.some((job) => job.status === "queued" || job.status === "running");
      setIsPolling(hasRunning);
      if (refreshPage && !hasRunning) {
        router.refresh();
      }
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "작업 상태를 불러오지 못했습니다.",
      );
    }
  };

  useEffect(() => {
    void loadJobs();
  }, []);

  useEffect(() => {
    const timer = window.setInterval(() => {
      void loadJobs(true);
    }, isPolling ? 5000 : 15000);

    return () => {
      window.clearInterval(timer);
    };
  }, [isPolling]);

  const run = (kind: JobKind) => {
    startTransition(async () => {
      try {
        const result = await triggerJob(kind);
        setMessage(
          `${jobConfig[kind].label} 요청을 큐에 넣었습니다. jobId: ${result.jobId ?? "-"} / 진행 상태는 아래 패널에서 자동 갱신됩니다.`,
        );
        setIsPolling(true);
        await loadJobs();
        window.setTimeout(() => {
          void loadJobs(true);
        }, 1000);
      } catch (error) {
        setMessage(
          error instanceof Error
            ? `${error.message}. API, Redis, 워커가 실행 중인지 확인해 주세요.`
            : "작업 실행에 실패했습니다.",
        );
      }
    });
  };

  return (
    <div className="space-y-4">
      <div
        className={
          compact
            ? "grid gap-2"
            : "grid gap-3 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,0.8fr)_minmax(0,0.8fr)]"
        }
      >
        {(["refresh", "ingest", "analyze"] as JobKind[]).map((kind) => (
          <button
            key={kind}
            type="button"
            onClick={() => run(kind)}
            disabled={isPending}
            className={`ui-pill px-4 py-4 text-left transition ${jobConfig[kind].tone} disabled:cursor-not-allowed disabled:opacity-65`}
          >
            <p className="text-[11px] uppercase tracking-[0.16em] opacity-70">Action</p>
            <p className="keep-korean mt-2 text-[17px] font-semibold leading-[1.35] tracking-[-0.02em]">
              {jobConfig[kind].label}
            </p>
            <p className="keep-korean mt-2 text-[13px] leading-6 opacity-75">{jobConfig[kind].description}</p>
          </button>
        ))}
      </div>

      <div className="rounded-[18px] border border-[color:var(--border)] bg-[color:var(--bg-muted)] px-4 py-3 text-sm leading-6 text-[color:var(--text-muted)]">
        {isPending ? "작업 요청을 보내는 중입니다..." : message}
      </div>

      <div className="rounded-[18px] border border-[color:var(--border)] bg-[color:var(--bg-muted)] p-4">
        <div className="flex items-center justify-between gap-4">
          <div>
            <p className="section-eyebrow">Recent Runs</p>
            <p className="keep-korean mt-2 text-[18px] font-semibold leading-[1.35] tracking-[-0.02em]">
              작업 중 표시와 최근 실행 결과
            </p>
          </div>
          <div className="ui-pill bg-[rgba(255,255,255,0.06)] px-3 py-1 text-[11px] uppercase tracking-[0.14em] text-[color:var(--text-muted)]">
            {isPolling ? "자동 새로고침 On" : "자동 새로고침 Slow"}
          </div>
        </div>

        <div className="mt-4 space-y-3">
          {jobs.length ? (
            jobs.slice(0, 2).map((job) => (
              <div
                key={job.id}
                className="rounded-[18px] border border-[color:var(--border)] bg-[color:var(--surface-white)] px-4 py-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1">
                    <p className="keep-korean text-[15px] font-semibold md:text-[16px]">
                      {job.triggerKind === "refresh"
                        ? "전체 파이프라인"
                        : job.triggerKind === "ingest"
                          ? "수집 작업"
                          : "분석 작업"}
                    </p>
                    <p className="keep-korean text-[13px] leading-6 text-[color:var(--text-muted)]">
                      요청 {job.requestedAtLabel}
                      {job.startedAtLabel ? ` / 시작 ${job.startedAtLabel}` : ""}
                      {job.finishedAtLabel ? ` / 종료 ${job.finishedAtLabel}` : ""}
                    </p>
                  </div>
                  <div
                    className={`ui-pill px-3 py-1 text-[11px] font-semibold tracking-[0.06em] ${statusTone(job.status)}`}
                  >
                    {statusLabel(job.status)}
                  </div>
                </div>

                <div className="mt-3 space-y-2 text-[13px] leading-6 text-[color:var(--text-muted)]">
                  <p>jobId: {job.jobId}</p>
                  {job.resultSummary ? <p>결과: {job.resultSummary}</p> : null}
                  {job.errorMessage ? <p>오류: {job.errorMessage}</p> : null}
                </div>
              </div>
            ))
          ) : (
            <div className="rounded-[18px] border border-dashed border-[color:var(--border)] px-4 py-6 text-sm text-[color:var(--text-muted)]">
              아직 실행 기록이 없습니다. 위 버튼으로 첫 작업을 시작해 주세요.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
