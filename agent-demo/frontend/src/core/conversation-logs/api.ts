import { fetch } from "@/core/api/fetcher";
import { getBackendBaseURL } from "@/core/config";

import type { ConversationLogResponse } from "./type";

export async function loadConversationLog(
  threadId: string,
): Promise<ConversationLogResponse> {
  const response = await fetch(
    `${getBackendBaseURL()}/api/conversation-logs/threads/${threadId}`,
  );
  return response.json();
}

export async function annotateRun(input: {
  threadId: string;
  runId: string;
  label: string;
  note: string;
  tags: string[];
}) {
  const response = await fetch(
    `${getBackendBaseURL()}/api/conversation-logs/threads/${input.threadId}/runs/${input.runId}/annotations`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        label: input.label,
        note: input.note,
        tags: input.tags,
      }),
    },
  );
  return response.json();
}
