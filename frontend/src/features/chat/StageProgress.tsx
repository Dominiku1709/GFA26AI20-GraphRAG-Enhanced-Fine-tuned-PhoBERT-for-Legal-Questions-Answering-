import { Check, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import type { Stage } from "@/api/types";
import { PROGRESS_STEPS, STAGE_LABELS } from "@/lib/labels";
import { cn } from "@/lib/utils";

export interface StageState {
  stage: Stage;
  queuePosition: number | null;
  etaSeconds: number | null;
  /** epoch ms when the question was sent */
  startedAt: number;
  /** a regenerate happened earlier in this run */
  regenerated?: boolean;
}

function useSecondsSince(start: number) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  return Math.max(0, Math.floor((now - start) / 1000));
}

/** Steps order index; regenerating goes back to "generating", fallback sits after verifying. */
function stepIndex(stage: Stage): number {
  if (stage === "regenerating") return 3;
  if (stage === "fallback") return 5;
  return PROGRESS_STEPS.findIndex((s) => s.stage === stage);
}

/** PRD_FRONTEND 9.5.1. */
export function StageProgress({ state }: { state: StageState }) {
  const elapsed = useSecondsSince(state.startedAt);
  const current = stepIndex(state.stage);
  const queued = state.stage === "queued";
  const eta = queued && state.etaSeconds !== null ? Math.max(0, state.etaSeconds - elapsed) : null;

  return (
    <div className="max-w-[520px] rounded-card border bg-surface p-4">
      <div className="flex items-center gap-2">
        <Loader2 aria-hidden="true" className="size-4 animate-spin text-accent" />
        <span className="font-semibold" aria-live="polite">
          {STAGE_LABELS[state.stage]}
        </span>
        <span className="ml-auto text-xs text-fg-muted tabular-nums">{elapsed} giây</span>
      </div>

      {queued ? (
        <p className="mt-3 text-sm text-fg-2">
          Đang xếp hàng — vị trí {state.queuePosition}
          <br />
          <span className="text-fg-muted">{eta ? `còn khoảng ${eta} giây` : "sắp tới lượt…"}</span>
        </p>
      ) : (
        <ol className="mt-3 space-y-2 text-sm">
          {PROGRESS_STEPS.map((step, i) => {
            const done = i < current;
            const now = i === current;
            return (
              <li
                key={step.stage}
                className={cn("flex items-center gap-2.5", now ? "font-medium text-fg" : "text-fg-muted")}
              >
                <span aria-hidden="true" className="flex size-4 items-center justify-center">
                  {done ? (
                    <Check className="size-4 text-success" />
                  ) : now ? (
                    <span className="size-2.5 rounded-full bg-accent" />
                  ) : (
                    <span className="size-2.5 rounded-full border border-fg-muted" />
                  )}
                </span>
                {step.label}
                <span className="sr-only">{done ? "(xong)" : now ? "(đang làm)" : ""}</span>
              </li>
            );
          })}
        </ol>
      )}

      {(state.stage === "regenerating" || state.regenerated) && (
        <p className="mt-3 rounded-control bg-warn-soft px-3 py-2 text-[13px] text-warn-fg">
          Trích dẫn chưa đạt, đang soạn lại…
        </p>
      )}
      {state.stage === "fallback" && (
        <p className="mt-3 rounded-control bg-surface-2 px-3 py-2 text-[13px] text-fg-2">
          Chuyển sang trích nguyên văn điều luật…
        </p>
      )}
      <p className="mt-3 border-t pt-3 text-xs text-fg-muted">
        Câu trả lời chỉ hiển thị sau khi đã kiểm tra trích dẫn. Thường mất 10–30 giây.
      </p>
    </div>
  );
}
