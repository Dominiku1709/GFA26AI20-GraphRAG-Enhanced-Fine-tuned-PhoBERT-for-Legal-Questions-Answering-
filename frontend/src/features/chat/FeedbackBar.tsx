import { Check, Copy, ThumbsDown, ThumbsUp } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router";

import type { AssistantMessage } from "@/api/types";
import { cn } from "@/lib/utils";

/** Answer text with citation codes replaced by their location, for the clipboard. */
function plainText(msg: AssistantMessage): string {
  const loc = new Map(msg.citations.map((c) => [c.id, c.location]));
  return (msg.content ?? "").replace(/\[([^[\]]+)\]/g, (whole, inner: string) => {
    const parts = inner.split(/[;,]/).map((t) => t.trim());
    return parts.every((t) => loc.has(t)) ? `(${parts.map((t) => loc.get(t)).join("; ")})` : whole;
  });
}

const ICON = "flex size-11 items-center justify-center text-fg-muted hover:bg-surface-2 hover:text-fg";

/** PRD_FRONTEND 9.5.4. Dummy: the thumbs only change local state (PUT/DELETE in FS5). */
export function FeedbackBar({ message }: { message: AssistantMessage }) {
  const [score, setScore] = useState<1 | -1 | null>(message.feedback?.score ?? null);
  const [copied, setCopied] = useState(false);
  const [, setParams] = useSearchParams();
  const toggle = (s: 1 | -1) => setScore((cur) => (cur === s ? null : s));

  return (
    <div className="flex flex-wrap items-center gap-0.5">
      <button
        type="button"
        aria-label="Câu trả lời hữu ích"
        aria-pressed={score === 1}
        onClick={() => toggle(1)}
        className={cn(ICON, score === 1 && "bg-accent-soft text-accent")}
      >
        <ThumbsUp aria-hidden="true" className="size-[18px]" strokeWidth={1.6} />
      </button>
      <button
        type="button"
        aria-label="Câu trả lời chưa tốt"
        aria-pressed={score === -1}
        onClick={() => toggle(-1)}
        className={cn(ICON, score === -1 && "bg-danger-soft text-danger")}
      >
        <ThumbsDown aria-hidden="true" className="size-[18px]" strokeWidth={1.6} />
      </button>
      <button
        type="button"
        aria-label={copied ? "Đã sao chép" : "Sao chép câu trả lời"}
        title="Sao chép"
        onClick={() => {
          void navigator.clipboard?.writeText(plainText(message)).then(() => {
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
          });
        }}
        className={ICON}
      >
        {copied ? (
          <Check aria-hidden="true" className="size-[18px] text-success" />
        ) : (
          <Copy aria-hidden="true" className="size-[18px]" strokeWidth={1.6} />
        )}
      </button>
      <button
        type="button"
        onClick={() =>
          setParams((p) => {
            p.set("debug", message.id);
            return p;
          })
        }
        className="ml-2 inline-flex min-h-11 items-center border border-gold px-4 text-base font-semibold text-fg hover:bg-surface-2"
      >
        Chi tiết kỹ thuật
      </button>
    </div>
  );
}
