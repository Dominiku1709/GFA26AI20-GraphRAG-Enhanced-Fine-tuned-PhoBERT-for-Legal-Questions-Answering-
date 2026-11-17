// Documents, outlines and legal units (PRD_FRONTEND 9.9, 10.7). The corpus does not change while the app runs,
// so none of them ever goes stale.
import { useQueries, useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";
import { queryClient } from "@/api/queryClient";
import { queryKeys } from "@/api/queryKeys";
import type { Unit } from "@/api/types";

const unitQuery = (id: string) => ({
  queryKey: queryKeys.unit(id),
  queryFn: async (): Promise<Unit> => (await api.GET("/units/{unit_id}", { params: { path: { unit_id: id } } })).data!,
  staleTime: Infinity,
});

export function useDocuments() {
  return useQuery({
    queryKey: queryKeys.documents,
    queryFn: async () => (await api.GET("/documents")).data!.items,
    staleTime: Infinity,
  });
}

export function useOutline(docId: string) {
  return useQuery({
    queryKey: queryKeys.outline(docId),
    queryFn: async () => (await api.GET("/documents/{doc_id}/outline", { params: { path: { doc_id: docId } } })).data!,
    staleTime: Infinity,
  });
}

/** Several units in parallel (the clauses of an article, the points of a clause). `done` once every request has
 * finished; a unit that failed to load is left out. */
export function useUnits(ids: string[]): { units: Unit[]; done: boolean } {
  return useQueries({
    queries: ids.map(unitQuery),
    combine: (results) => ({
      units: results.flatMap((q) => (q.data ? [q.data] : [])),
      done: results.every((q) => !q.isPending),
    }),
  });
}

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
