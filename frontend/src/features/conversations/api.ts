// Conversation list, rename, delete (PRD_FRONTEND 9.7).
import { useInfiniteQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { api } from "@/api/client";
import { mapErrorToUi } from "@/api/errors";
import { queryKeys } from "@/api/queryKeys";

export function useConversations() {
  return useInfiniteQuery({
    queryKey: queryKeys.conversations,
    queryFn: async ({ pageParam }) =>
      (await api.GET("/conversations", { params: { query: { limit: 20, cursor: pageParam } } })).data!,
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (page) => page.next_cursor ?? undefined,
  });
}

function toastError(error: unknown) {
  const ui = mapErrorToUi(error);
  if (ui.kind !== "none") toast(ui.message);
}

export function useRenameConversation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, title }: { id: string; title: string }) =>
      (
        await api.PATCH("/conversations/{conversation_id}", {
          params: { path: { conversation_id: id } },
          body: { title },
        })
      ).data!,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.conversations }),
    onError: toastError,
  });
}

export function useDeleteConversation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await api.DELETE("/conversations/{conversation_id}", { params: { path: { conversation_id: id } } });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.conversations }),
    onError: toastError,
  });
}
