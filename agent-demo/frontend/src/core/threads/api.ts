import { fetch as fetchWithAuth } from "@/core/api/fetcher";
import { getBackendBaseURL } from "@/core/config";

import type { RunTokenUsageListResponse, ThreadTokenUsageResponse } from "./types";

export async function fetchThreadTokenUsage(
  threadId: string,
): Promise<ThreadTokenUsageResponse | null> {
  const response = await fetchWithAuth(
    `${getBackendBaseURL()}/api/threads/${encodeURIComponent(threadId)}/token-usage`,
    {
      method: "GET",
    },
  );

  if (!response.ok) {
    if (response.status === 403 || response.status === 404) {
      return null;
    }
    throw new Error("Failed to load thread token usage.");
  }

  return (await response.json()) as ThreadTokenUsageResponse;
}

export async function fetchRunTokenUsage(params: {
  startDate?: string;
  endDate?: string;
  offset?: number;
  limit?: number;
}): Promise<RunTokenUsageListResponse> {
  const url = new URL(`${getBackendBaseURL()}/api/token-usage/runs`);
  if (params.startDate) url.searchParams.set("start_date", params.startDate);
  if (params.endDate) url.searchParams.set("end_date", params.endDate);
  if (params.offset !== undefined) url.searchParams.set("offset", String(params.offset));
  if (params.limit !== undefined) url.searchParams.set("limit", String(params.limit));

  const response = await fetchWithAuth(url.toString(), {
    method: "GET",
  });

  if (!response.ok) {
    throw new Error("Failed to load run token usage.");
  }

  return (await response.json()) as RunTokenUsageListResponse;
}
