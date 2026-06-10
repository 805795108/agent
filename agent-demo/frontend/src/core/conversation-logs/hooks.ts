import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { annotateRun, loadConversationLog } from "./api";

export function useConversationLog(threadId: string) {
  return useQuery({
    queryKey: ["conversation-log", threadId],
    queryFn: () => loadConversationLog(threadId),
    enabled: Boolean(threadId),
  });
}

export function useAnnotateRun() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: annotateRun,
    onSuccess: (_data, variables) => {
      void queryClient.invalidateQueries({
        queryKey: ["conversation-log", variables.threadId],
      });
    },
  });
}
