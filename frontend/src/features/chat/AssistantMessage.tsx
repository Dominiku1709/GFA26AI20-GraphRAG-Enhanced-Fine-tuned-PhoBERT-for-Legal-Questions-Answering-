import { AlertTriangle, Check, RotateCcw, Zap } from "lucide-react";
import { memo, type ReactNode, useCallback, useEffect, useState } from "react";

import type { AssistantMessage as AssistantMessageT } from "@/api/types";
import { BRAND_NAME } from "@/components/brand/brand";
import { Logo } from "@/components/brand/Logo";
import { useMeta } from "@/features/system/useMeta";
import { CASE_TEXTS } from "@/lib/caseLabels";
import { formatSeconds } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { StageState } from "@/stores/streams";

import { AnswerContent } from "./AnswerContent";
import { liveAnswers } from "./api";
import { CaseAnalysisCard, CaseLabelBadge } from "./CaseAnalysisCard";
import { CitationCard } from "./CitationCard";
import { DocCheckCard } from "./DocCheckCard";
import { FeedbackBar } from "./FeedbackBar";
import { ExperimentalTag } from "./ModeToggle";
import { StageProgress } from "./StageProgress";

type Tone = "success" | "neutral" | "warn";
const BADGE: Record<Tone, string> = {
  success: "border-success-border bg-success-soft text-success",
  neutral: "border-border bg-surface-3 text-fg-2",
  warn: "border-warn-border bg-warn-soft text-warn-fg",
};

/** Square status label with border + soft fill (PRD_FRONTEND 9.5). */
function Badge({ tone, children }: { tone: Tone; children: ReactNode }) {
  return (
    <span className={cn("inline-flex items-center gap-1.5 border px-2.5 py-0.5 text-sm font-semibold", BADGE[tone])}>
      {children}
    </span>
  );
}

/** "ollama:qwen3.5:4b" → "Qwen3.5-4B"; "extractive" (no LLM call) → "Trích nguyên văn". */
function modelLabel(model: string): string {
  if (model === "extractive") return "Trích nguyên văn";
  const [name = model, size] = model.replace(/^ollama:/, "").split(":");
  const pretty = name.charAt(0).toUpperCase() + name.slice(1);
  return size ? `${pretty}-${size.toUpperCase()}` : pretty;
}

const CARD_STAGGER_MS = 200; // FD34: gap between citation cards fading in after the typing effect
/** Case analysis answer (contract 5.5); small talk stays a plain message in both modes. */
const isCaseAnswer = (msg: AssistantMessageT) => msg.mode === "case_analysis" && msg.status !== "chitchat";

function StatusBadges({ msg }: { msg: AssistantMessageT }) {
  if (msg.state !== "completed") return null;
  const isCase = isCaseAnswer(msg);
  return (
    <>
      {msg.status === "answered" && msg.mode !== "doc_check" && (
        <Badge tone="success">
          <Check aria-hidden="true" className="size-3.5" />
          Đã kiểm tra trích dẫn
        </Badge>
      )}
      {msg.status === "fallback" && (
        <Badge tone="neutral">{isCase ? CASE_TEXTS.fallbackStatus : "Trích nguyên văn"}</Badge>
      )}
      {msg.status === "refused" && <Badge tone="neutral">Không tìm thấy căn cứ</Badge>}
      {msg.partial_refusal && <Badge tone="warn">Trả lời một phần</Badge>}
      {isCase && msg.case_analysis && <CaseLabelBadge label={msg.case_analysis.label} />}
      {(isCase || msg.mode === "doc_check") && <ExperimentalTag />}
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
  const meta = useMeta();
  const isCase = isCaseAnswer(msg);
  const caseCard = isCase && msg.state === "completed" ? msg.case_analysis : null;
  const missingCard = isCase && msg.state === "completed" && !msg.case_analysis;
  // contract 5.7: a refused check (no reference found) or a missing block shows `content` instead
  const docCard =
    msg.mode === "doc_check" && msg.state === "completed" && msg.status === "answered" ? msg.doc_check : null;
  useEffect(() => {
    // 9.5.5: not expected from a server that follows the contract; `content` is shown instead.
    if (missingCard) console.warn("case_analysis is null for a case answer", msg.id);
  }, [missingCard, msg.id]);
  // FD27: type out only a new answer (pending when first shown, or just received); history and reduced motion
  // show it whole.
  const [arrived] = useState(() => msg.state === "pending" || liveAnswers.has(msg.id));
  const [typed, setTyped] = useState(false);
  const finishTyping = useCallback(() => {
    liveAnswers.delete(msg.id);
    setTyped(true);
  }, [msg.id]);
  const typing =
    arrived &&
    !typed &&
    msg.state === "completed" &&
    !caseCard && // the IRAC card is shown whole
    !docCard && // and so is the document-check card
    !matchMedia("(prefers-reduced-motion: reduce)").matches;
  // Small talk (contract 5.1): a plain message, no status line.
  const sub =
    msg.state === "completed" && msg.status !== "chitchat"
      ? [
          msg.mode === "doc_check" ? null : msg.usage ? modelLabel(msg.usage.model) : "Trích nguyên văn", // no model at all
          msg.timings_ms && formatSeconds(msg.timings_ms.total),
        ]
          .filter(Boolean)
          .join(" · ")
      : null;

  return (
    <article aria-label={`Câu trả lời của ${BRAND_NAME}`} className="flex items-start gap-3 sm:gap-3.5">
      <Logo size={38} className="hidden sm:block" />
      <div className="flex min-w-0 flex-1 flex-col gap-4">
        <header className="flex flex-wrap items-center gap-x-3 gap-y-2 pt-1">
          <Logo size={30} className="sm:hidden" />
          <span className="font-display text-2xl font-bold">{BRAND_NAME}</span>
          <StatusBadges msg={msg} />
          {sub && (
            <span className="inline-flex items-center gap-1 text-[15px] text-fg-muted italic">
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

        {msg.state === "pending" && stage && <StageProgress state={stage} mode={msg.mode} />}

        {msg.state === "failed" && (
          <div
            role="alert"
            className="max-w-[540px] border border-danger-border bg-danger-soft px-5 py-4 text-[17px] text-danger-fg"
          >
            <p>{msg.error?.message ?? "Đã có lỗi xảy ra. Vui lòng thử lại."}</p>
            <button
              type="button"
              onClick={onRetry}
              className="mt-3 inline-flex min-h-11 items-center gap-2 border border-danger-border bg-surface px-4 text-base font-semibold text-fg hover:bg-surface-2"
            >
              <RotateCcw aria-hidden="true" className="size-4" />
              Thử lại
            </button>
          </div>
        )}

        {msg.state === "completed" && (
          <>
            {msg.system_warnings.length > 0 && (
              <div
                role="status"
                className="flex gap-2.5 border border-warn-border bg-warn-soft px-4 py-3 text-base text-warn-fg"
              >
                <AlertTriangle aria-hidden="true" className="mt-1 size-4 shrink-0" />
                <div>
                  {msg.system_warnings.map((w) => (
                    <p key={w.code}>{w.message}</p>
                  ))}
                </div>
              </div>
            )}
            {msg.status === "fallback" && !isCase && msg.system_warnings.length === 0 && (
              <p className="border bg-surface-3 px-4 py-3 text-base text-fg-2 italic">
                {msg.generator === "extractive"
                  ? "Bạn đã chọn chế độ trích nguyên văn."
                  : "Bản soạn bằng mô hình chưa vượt qua kiểm tra trích dẫn sau 2 lần, nên hệ thống trả về nguyên văn các điều khoản liên quan."}
              </p>
            )}
            {msg.effective_note && (
              <p className="border border-warn-border bg-warn-soft px-4 py-3 text-base text-warn-fg">
                {msg.effective_note}
              </p>
            )}

            {caseCard ? (
              <CaseAnalysisCard msg={msg} analysis={caseCard} />
            ) : docCard ? (
              <DocCheckCard msg={msg} result={docCard} />
            ) : (
              <AnswerContent
                messageId={msg.id}
                content={msg.content ?? ""}
                citations={msg.citations}
                disclaimer={meta?.texts.disclaimer ?? ""}
                typing={typing}
                onTyped={finishTyping}
              />
            )}

            {!typing && msg.status !== "refused" && msg.citations.length > 0 && (
              <section aria-label="Căn cứ pháp lý" className="mt-1.5 flex flex-col gap-3">
                <h3 className="flex items-center gap-3.5 font-display text-2xl font-semibold">
                  Căn cứ pháp lý ({msg.citations.length})
                  <span aria-hidden="true" className="h-px flex-1 bg-gold" />
                </h3>
                <ol className="flex flex-col gap-3">
                  {msg.citations.map((c, i) => (
                    <CitationCard
                      key={c.id}
                      messageId={msg.id}
                      citation={c}
                      index={i + 1}
                      enterDelay={typed ? i * CARD_STAGGER_MS : undefined}
                    />
                  ))}
                </ol>
              </section>
            )}

            {!typing && <FeedbackBar message={msg} />}
          </>
        )}
      </div>
    </article>
  );
});

export function UserBubble({ content }: { content: string }) {
  return (
    <div className="flex justify-end">
      <p className="max-w-[min(600px,90%)] border bg-surface-3 px-5 py-3.5 text-[17px] leading-[1.55] whitespace-pre-wrap">
        {content}
      </p>
    </div>
  );
}
