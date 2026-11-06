import { AlertTriangle, RotateCcw, Zap } from "lucide-react";
import { memo, type ReactNode } from "react";

import type { AssistantMessage as AssistantMessageT } from "@/api/types";
import { BRAND_NAME } from "@/components/brand/brand";
import { Logo } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";
import { meta } from "@/dummy/data";
import { formatSeconds } from "@/lib/format";
import { cn } from "@/lib/utils";

import { AnswerContent } from "./AnswerContent";
import { CitationCard } from "./CitationCard";
import { FeedbackBar } from "./FeedbackBar";
import { StageProgress, type StageState } from "./StageProgress";

type Tone = "success" | "neutral" | "warn";
const BADGE: Record<Tone, string> = {
  success: "bg-success-soft text-success",
  neutral: "bg-neutral-chip text-fg-2",
  warn: "bg-warn-soft text-warn-fg",
};

function Badge({ tone, children }: { tone: Tone; children: ReactNode }) {
  return <span className={cn("rounded-full px-2.5 py-0.5 text-xs font-semibold", BADGE[tone])}>{children}</span>;
}

/** "ollama:qwen3.5:4b" → "Qwen3.5-4B". */
function modelLabel(model: string): string {
  const [name = model, size] = model.replace(/^ollama:/, "").split(":");
  const pretty = name.charAt(0).toUpperCase() + name.slice(1);
  return size ? `${pretty}-${size.toUpperCase()}` : pretty;
}

function StatusBadges({ msg }: { msg: AssistantMessageT }) {
  if (msg.state !== "completed") return null;
  return (
    <>
      {msg.status === "answered" && <Badge tone="success">Đã kiểm tra trích dẫn</Badge>}
      {msg.status === "fallback" && <Badge tone="neutral">Trích nguyên văn</Badge>}
      {msg.status === "refused" && <Badge tone="neutral">Không tìm thấy căn cứ</Badge>}
      {msg.partial_refusal && <Badge tone="warn">Trả lời một phần</Badge>}
    </>
  );
}

/** PRD_FRONTEND 9.5. `stage` is the live progress of a pending answer. */
export const AssistantMessage = memo(function AssistantMessage({
  msg,
  stage,
  onRetry,
}: {
  msg: AssistantMessageT;
  stage?: StageState;
  onRetry?: () => void;
}) {
  const sub =
    msg.state === "completed"
      ? [
          msg.usage ? modelLabel(msg.usage.model) : "Trích nguyên văn",
          msg.timings_ms && formatSeconds(msg.timings_ms.total),
        ]
          .filter(Boolean)
          .join(" · ")
      : null;

  return (
    <article aria-label={`Câu trả lời của ${BRAND_NAME}`} className="max-w-full">
      <header className="mb-2 flex flex-wrap items-center gap-2">
        <Logo />
        <span className="font-semibold">{BRAND_NAME}</span>
        <StatusBadges msg={msg} />
        {sub && (
          <span className="inline-flex items-center gap-1 text-xs text-fg-muted">
            {sub}
            {msg.cache_hit && (
              <span title="Trả lời từ bộ nhớ đệm" className="inline-flex">
                <Zap aria-hidden="true" className="size-3.5" />
                <span className="sr-only">Trả lời từ bộ nhớ đệm</span>
              </span>
            )}
          </span>
        )}
      </header>

      {msg.state === "pending" && stage && <StageProgress state={stage} />}

      {msg.state === "failed" && (
        <div role="alert" className="max-w-[520px] rounded-card bg-danger-soft p-4 text-sm text-danger-fg">
          <p>{msg.error?.message ?? "Đã có lỗi xảy ra. Vui lòng thử lại."}</p>
          <Button variant="secondary" size="sm" className="mt-3 min-h-11" onClick={onRetry}>
            <RotateCcw aria-hidden="true" />
            Thử lại
          </Button>
        </div>
      )}

      {msg.state === "completed" && (
        <div className="rounded-[4px_18px_18px_18px] border bg-surface p-4 sm:p-5">
          {msg.system_warnings.length > 0 && (
            <div
              role="status"
              className="mb-3 flex gap-2 rounded-control bg-warn-soft px-3 py-2 text-[13px] text-warn-fg"
            >
              <AlertTriangle aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
              <div>
                {msg.system_warnings.map((w) => (
                  <p key={w.code}>{w.message}</p>
                ))}
              </div>
            </div>
          )}
          {msg.status === "fallback" && msg.system_warnings.length === 0 && (
            <p className="mb-3 rounded-control bg-surface-2 px-3 py-2 text-[13px] text-fg-2">
              {msg.generator === "extractive"
                ? "Bạn đã chọn chế độ trích nguyên văn."
                : "Bản soạn bằng mô hình chưa vượt qua kiểm tra trích dẫn sau 2 lần, nên hệ thống trả về nguyên văn các điều khoản liên quan."}
            </p>
          )}
          {msg.effective_note && (
            <p className="mb-3 rounded-control bg-warn-soft px-3 py-2 text-[13px] text-warn-fg">{msg.effective_note}</p>
          )}

          <AnswerContent
            messageId={msg.id}
            content={msg.content ?? ""}
            citations={msg.citations}
            disclaimer={meta.texts.disclaimer}
          />

          {msg.status !== "refused" && msg.citations.length > 0 && (
            <section aria-label="Căn cứ pháp lý" className="mt-5">
              <h3 className="mb-2 text-xs font-semibold tracking-[.06em] text-fg-muted">
                CĂN CỨ PHÁP LÝ ({msg.citations.length})
              </h3>
              <ol className="space-y-2.5">
                {msg.citations.map((c, i) => (
                  <CitationCard key={c.id} messageId={msg.id} citation={c} index={i + 1} />
                ))}
              </ol>
            </section>
          )}

          <FeedbackBar message={msg} />
        </div>
      )}
    </article>
  );
});

export function UserBubble({ content }: { content: string }) {
  return (
    <div className="flex justify-end">
      <p className="max-w-[min(560px,85%)] rounded-[18px_18px_4px_18px] bg-accent-solid px-4 py-2.5 leading-[1.55] whitespace-pre-wrap text-accent-solid-fg">
        {content}
      </p>
    </div>
  );
}
