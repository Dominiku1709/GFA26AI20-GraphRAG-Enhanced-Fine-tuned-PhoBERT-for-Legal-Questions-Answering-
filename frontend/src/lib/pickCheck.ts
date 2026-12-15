// Checks a file pick against /meta.attachments before uploading (contract 5.6 step 1); the server checks again.
import type { Meta } from "@/api/types";

type Limits = NonNullable<Meta["attachments"]>;

const TYPE_NAMES: Record<string, string> = { "image/jpeg": "JPEG", "image/png": "PNG", "application/pdf": "PDF" };
const MB = 1024 * 1024;

/**
 * `forMessage`: files in the tray that the next question would take; `inConversation`: files of the conversation on
 * the server, uploads in flight included. Returns the files to upload and, when some were left out, why.
 */
export function checkPick(
  files: File[],
  limits: Limits,
  forMessage: number,
  inConversation: number,
): { accepted: File[]; notice?: string } {
  const reasons: string[] = [];
  const typeNames = limits.media_types.map((t) => TYPE_NAMES[t] ?? t).join(", ");
  const fitting = files.filter((f) => {
    if (!limits.media_types.includes(f.type as Limits["media_types"][number])) {
      reasons.push(`“${f.name}” không phải ${typeNames}.`);
      return false;
    }
    if (f.size > limits.max_mb * MB) {
      reasons.push(`“${f.name}” lớn hơn ${limits.max_mb} MB.`);
      return false;
    }
    return true;
  });
  const room = Math.min(limits.max_per_message - forMessage, limits.max_per_conversation - inConversation);
  const accepted = fitting.slice(0, Math.max(0, room));
  if (accepted.length < fitting.length)
    reasons.push(
      limits.max_per_message - forMessage <= limits.max_per_conversation - inConversation
        ? `Mỗi lần gửi tối đa ${limits.max_per_message} tệp.`
        : `Mỗi hội thoại tối đa ${limits.max_per_conversation} tệp.`,
    );
  return { accepted, notice: reasons.length ? reasons.join(" ") : undefined };
}
