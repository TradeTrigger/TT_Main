import {
  AdminSettingsSchema,
  DashboardPayloadSchema,
  EvaluationSummarySchema,
  EventExplorerPayloadSchema,
  ReplayPayloadSchema,
  ThemeBoardPayloadSchema,
  WeeklyReplayPayloadSchema
} from "@finance-helper/contracts";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

const REQUEST_TIMEOUT_MS = 8000;
const MAX_ATTEMPTS = 3;

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function toFriendlyError(path: string, error: unknown) {
  if (error instanceof Error) {
    if (error.name === "AbortError") {
      return new Error(`API 응답이 지연되고 있습니다: ${path}`);
    }

    if (
      error.message.includes("fetch failed") ||
      error.message.includes("ECONNREFUSED") ||
      error.message.includes("ENOTFOUND")
    ) {
      return new Error(`API 서버에 연결하지 못했습니다: ${path}`);
    }
  }

  return error instanceof Error ? error : new Error(`API 요청에 실패했습니다: ${path}`);
}

async function fetchJson<T>(path: string, schema: { parse: (value: unknown) => T }): Promise<T> {
  let lastError: Error | null = null;

  for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt += 1) {
    try {
      const response = await fetch(`${API_BASE_URL}${path}`, {
        cache: "no-store",
        headers: {
          "Content-Type": "application/json"
        },
        signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS)
      });

      if (!response.ok) {
        throw new Error(`API request failed: ${response.status} ${response.statusText}`);
      }

      return schema.parse(await response.json());
    } catch (error) {
      lastError = toFriendlyError(path, error) as Error;

      if (attempt < MAX_ATTEMPTS) {
        await sleep(250 * attempt);
        continue;
      }
    }
  }

  throw lastError ?? new Error(`API 요청에 실패했습니다: ${path}`);
}

export const api = {
  dashboard: () => fetchJson("/dashboard", DashboardPayloadSchema),
  events: () => fetchJson("/events", EventExplorerPayloadSchema),
  themes: () => fetchJson("/themes", ThemeBoardPayloadSchema),
  replay: (date = "latest") => fetchJson(`/replay/${date}`, ReplayPayloadSchema),
  weeklyReplay: () => fetchJson("/replay/weekly", WeeklyReplayPayloadSchema),
  evaluation: () => fetchJson("/evaluations/summary", EvaluationSummarySchema),
  admin: () => fetchJson("/admin/settings", AdminSettingsSchema)
};
