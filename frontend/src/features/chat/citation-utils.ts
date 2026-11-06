import type { Citation } from "@/api/types";

/** "khoản 5 Điều 9 NĐ 332/2026" → "khoản 5 Điều 9" (chip label, PRD_FRONTEND 9.5.2). */
export function shortLocation(c: Pick<Citation, "location" | "document_short_title">): string {
  const suffix = ` ${c.document_short_title}`;
  return c.location.endsWith(suffix) ? c.location.slice(0, -suffix.length) : c.location;
}

/** DOM id of a citation card, target of the chips. */
export const cardDomId = (messageId: string, index: number) => `cite-${messageId}-${index}`;
