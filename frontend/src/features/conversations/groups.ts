import { vnDay } from "@/lib/format";

export const GROUPS = ["Hôm nay", "Hôm qua", "7 ngày trước", "Cũ hơn"] as const;

/** Bucket by `updated_at` in Vietnam time (PRD_FRONTEND 9.7). */
export function groupOf(updatedAt: string, today: string): (typeof GROUPS)[number] {
  const days = Math.round((Date.parse(today) - Date.parse(vnDay(updatedAt))) / 86_400_000);
  if (days <= 0) return "Hôm nay";
  if (days === 1) return "Hôm qua";
  if (days <= 7) return "7 ngày trước";
  return "Cũ hơn";
}
