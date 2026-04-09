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

async function fetchJson<T>(path: string, schema: { parse: (value: unknown) => T }): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    cache: "no-store",
    headers: {
      "Content-Type": "application/json"
    }
  });

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status} ${response.statusText}`);
  }

  return schema.parse(await response.json());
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
