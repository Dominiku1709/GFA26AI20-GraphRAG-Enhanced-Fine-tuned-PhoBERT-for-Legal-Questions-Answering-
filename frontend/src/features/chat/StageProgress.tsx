import { Check } from "lucide-react";
import { useEffect, useState } from "react";

import type { AnswerMode, Stage } from "@/api/types";
import { CASE_PROGRESS_STEPS, CASE_STAGE_LABELS, CASE_TEXTS } from "@/lib/caseLabels";
import { PROGRESS_STEPS, STAGE_LABELS } from "@/lib/labels";
import type { StageState } from "@/stores/streams";
import { cn } from "@/lib/utils";

import { ExperimentalTag } from "./ModeToggle";

function useNow() {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  return now;
}

/** Steps order index; regenerating goes back to "generating", fallback sits after verifying. */
function stepIndex(steps: typeof PROGRESS_STEPS, stage: Stage): number {
  if (stage === "regenerating") return steps.findIndex((s) => s.stage === "generating");
  if (stage === "fallback") return steps.length;
  return steps.findIndex((s) => s.stage === stage);
}

function Diamond({ filled }: { filled: boolean }) {
  return <span className={cn("size-[9px] rotate-45", filled ? "bg-accent" : "border-[1.5px] border-disabled-fg")} />;
}

/** PRD_FRONTEND 9.5.1; `mode` comes from the answer itself (known while pending), not from the switch. */
export function StageProgress({ state, mode = "lookup" }: { state: StageState; mode?: AnswerMode }) {
  const now = useNow();
  const elapsed = Math.max(0, Math.floor((now - state.startedAt) / 1000));
  const isCase = mode === "case_analysis";
  // contract rule 8.25: one stage, an answer in about 50 ms ⇒ the label alone, no steps
  const isDocCheck = mode === "doc_check";
  const steps = isCase ? CASE_PROGRESS_STEPS : PROGRESS_STEPS;
  // a document check has only checking_references; before it arrives the store says `analyzing`
  const label = isDocCheck
    ? STAGE_LABELS.checking_references
    : (isCase && CASE_STAGE_LABELS[state.stage]) || STAGE_LABELS[state.stage];
  const current = stepIndex(steps, state.stage);
  const queued = state.stage === "queued";
  // Counts down from when the ETA arrived; reaching 0 is not an error, just "sắp tới lượt…" (9.5.1).
  const eta =
    queued && state.etaSeconds !== null ? Math.max(0, state.etaSeconds - Math.floor((now - state.etaAt) / 1000)) : null;

  return (
    <div className="flex max-w-[540px] flex-col gap-4 border border-gold bg-surface px-6 pt-[22px] pb-5 outline outline-1 -outline-offset-[7px] outline-gold">
      <div className="flex items-center gap-3">
        <span
          aria-hidden="true"
          className="size-[18px] shrink-0 animate-spin rounded-full border-[2.5px] border-accent-soft border-t-accent motion-reduce:m-1 motion-reduce:size-2.5 motion-reduce:border-0 motion-reduce:bg-accent"
        />
        <span className="font-display text-2xl font-semibold" aria-live="polite">
          {label}
        </span>
        {(isCase || isDocCheck) && <ExperimentalTag />}
        <span className="ml-auto text-base text-fg-muted italic tabular-nums">{elapsed} giây</span>
      </div>

      {isDocCheck ? null : queued ? (
        <p className="text-[17px] text-fg-2">
          Đang xếp hàng — vị trí {state.queuePosition}
          <br />
          <span className="text-fg-muted italic">{eta ? `còn khoảng ${eta} giây` : "sắp tới lượt…"}</span>
        </p>
      ) : (
        <ol className="flex flex-col gap-2.5 text-[17px]">
          {steps.map((step, i) => {
            const done = i < current;
            const now = i === current;
            return (
              <li
                key={step.stage}
                className={cn(
                  "flex items-center gap-3",
                  done && "text-fg-2",
                  now && "font-semibold text-accent",
                  !done && !now && "text-fg-muted",
                )}
              >
                <span aria-hidden="true" className="inline-flex w-[17px] justify-center">
                  {done ? <Check className="size-[17px] text-success" /> : <Diamond filled={now} />}
                </span>
                {step.label}
                <span className="sr-only">{done ? "(xong)" : now ? "(đang làm)" : ""}</span>
              </li>
            );
          })}
        </ol>
      )}

      {(state.stage === "regenerating" || state.regenerated) && (
        <p className="border border-warn-border bg-warn-soft px-3 py-2 text-[15px] text-warn-fg">
          {isCase ? CASE_STAGE_LABELS.regenerating : STAGE_LABELS.regenerating}
        </p>
      )}
      {state.stage === "fallback" && (
        <p className="border bg-surface-3 px-3 py-2 text-[15px] text-fg-2">
          {isCase ? CASE_STAGE_LABELS.fallback : STAGE_LABELS.fallback}
        </p>
      )}
      {!isDocCheck && (
        <p className="border-t pt-3 text-base leading-normal text-fg-muted italic">
          {isCase
            ? CASE_TEXTS.progressFooter
            : "Câu trả lời chỉ hiển thị sau khi đã kiểm tra trích dẫn. Thường mất 10–30 giây."}
        </p>
      )}
    </div>
  );
}
