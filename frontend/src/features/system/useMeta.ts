import { useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";

/** GET /meta (public): corpus size, cutoff date, limits, texts. Fixed while the server runs ⇒ never stale. */
export function useMeta() {
  return useQuery({
    queryKey: queryKeys.meta,
    queryFn: async () => (await api.GET("/meta")).data!,
    staleTime: Infinity,
  }).data;
}
