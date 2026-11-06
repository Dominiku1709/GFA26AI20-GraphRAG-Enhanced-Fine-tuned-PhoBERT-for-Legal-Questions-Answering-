import { Copy, Code2, ThumbsDown, ThumbsUp } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router";

import type { AssistantMessage } from "@/api/types";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

/** Answer text with citation codes replaced by their location, for the clipboard. */
function plainText(msg: AssistantMessage): string {
  const loc = new Map(msg.citations.map((c) => [c.id, c.location]));
  return (msg.content ?? "").replace(/\[([^[\]]+)\]/g, (whole, inner: string) => {
    const parts = inner.split(/[;,]/).map((t) => t.trim());
    return parts.every((t) => loc.has(t)) ? `(${parts.map((t) => loc.get(t)).join("; ")})` : whole;
  });
}

/** PRD_FRONTEND 9.5.4. Dummy: the thumbs only change local state (PUT/DELETE in FS5). */
export function FeedbackBar({ message }: { message: AssistantMessage }) {
  const [score, setScore] = useState<1 | -1 | null>(message.feedback?.score ?? null);
  const [copied, setCopied] = useState(false);
  const [, setParams] = useSearchParams();
  const toggle = (s: 1 | -1) => setScore((cur) => (cur === s ? null : s));

  return (
    <div className="mt-3 flex flex-wrap items-center gap-1">
      <Button
        variant="icon"
        aria-label="Câu trả lời hữu ích"
        aria-pressed={score === 1}
        onClick={() => toggle(1)}
        className={cn(score === 1 && "bg-accent-soft text-accent")}
      >
        <ThumbsUp aria-hidden="true" className="size-[18px]" />
      </Button>
      <Button
        variant="icon"
        aria-label="Câu trả lời chưa tốt"
        aria-pressed={score === -1}
        onClick={() => toggle(-1)}
        className={cn(score === -1 && "bg-danger-soft text-danger")}
      >
        <ThumbsDown aria-hidden="true" className="size-[18px]" />
      </Button>
      <Button
        variant="ghost"
        size="sm"
        className="min-h-11"
        onClick={() => {
          void navigator.clipboard?.writeText(plainText(message)).then(() => {
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
          });
        }}
      >
        <Copy aria-hidden="true" />
        {copied ? "Đã sao chép" : "Sao chép"}
      </Button>
      <span className="flex-1" />
      <Button
        variant="secondary"
        size="sm"
        className="min-h-11"
        onClick={() =>
          setParams((p) => {
            p.set("debug", message.id);
            return p;
          })
        }
      >
        <Code2 aria-hidden="true" />
        Chi tiết kỹ thuật
      </Button>
    </div>
  );
}
