import type { GraphReason } from "@/api/types";
import { REASON_TEMPLATES } from "@/lib/labels";

/**
 * GraphRAG reason sentence (contract 5.3). `locate` turns a unit id into its readable location;
 * when it returns undefined (not loaded yet) the raw id is shown.
 */
export function reasonSentence(reason: GraphReason, locate: (id: string) => string | undefined): string {
  const name = (id: string | null) => (id ? (locate(id) ?? id) : "");
  return REASON_TEMPLATES[reason.direction]
    .replace("{seed}", name(reason.seed))
    .replace("{via}", reason.direction === "concept" ? (reason.via ?? "") : name(reason.via));
}
