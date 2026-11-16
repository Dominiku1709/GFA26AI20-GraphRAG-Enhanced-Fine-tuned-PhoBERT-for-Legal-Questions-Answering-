// Legal units by id (GET /units/{id}); the corpus does not change while the app runs, so they never go stale.
import { useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";
import { queryClient } from "@/api/queryClient";
import { queryKeys } from "@/api/queryKeys";
import type { Unit } from "@/api/types";

const unitQuery = (id: string) => ({
  queryKey: queryKeys.unit(id),
  queryFn: async (): Promise<Unit> => (await api.GET("/units/{unit_id}", { params: { path: { unit_id: id } } })).data!,
  staleTime: Infinity,
});

export function useUnit(id: string | null | undefined) {
  return useQuery({ ...unitQuery(id ?? ""), enabled: !!id });
}

/** The article containing a unit (PRD_FRONTEND 10.7): walk `parent_id` up; each step is cached as ['unit', id]. */
export async function articleOf(unitId: string): Promise<Unit | null> {
  let unit = await queryClient.fetchQuery(unitQuery(unitId));
  while (unit.level !== "article" && unit.parent_id) unit = await queryClient.fetchQuery(unitQuery(unit.parent_id));
  return unit.level === "article" ? unit : null;
}

export function useArticleOf(unitId: string) {
  return useQuery({ queryKey: queryKeys.articleOf(unitId), queryFn: () => articleOf(unitId), staleTime: Infinity });
}
