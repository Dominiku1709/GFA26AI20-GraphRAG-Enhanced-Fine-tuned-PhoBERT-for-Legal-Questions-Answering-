import type { AnswerMode } from "@/api/types";
import { useMeta } from "@/features/system/useMeta";
import { CASE_TEXTS } from "@/lib/caseLabels";
import { effectiveMode, enabledModes } from "@/lib/modes";
import { cn } from "@/lib/utils";
import { usePrefsStore } from "@/stores/prefs";

/** "Thử nghiệm" tag of every case-analysis display (FD23, PRD_FRONTEND 9.5.5). */
export function ExperimentalTag({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex shrink-0 items-center border border-warn-border bg-warn-soft px-1.5 py-px text-xs font-semibold text-warn-fg not-italic",
        className,
      )}
    >
      {CASE_TEXTS.experimental}
    </span>
  );
}

/** FD24: case analysis is offered only while /meta says it is on (hidden while /meta loads). */
export function useCaseEnabled(): boolean {
  return useMeta()?.case_analysis?.enabled === true;
}

export function useEffectiveMode(): AnswerMode {
  return effectiveMode(
    usePrefsStore((s) => s.mode),
    useMeta(),
  );
}

/** PRD_FRONTEND 9.6 `ModeToggle`: "Tra cứu" | "Phân tích tình huống" | "Kiểm tra văn bản" + "Thử nghiệm". */
export function ModeToggle({ disabled }: { disabled: boolean }) {
  const mode = useEffectiveMode();
  const setMode = usePrefsStore((s) => s.setMode);
  const modes = enabledModes(useMeta());
  if (modes.length < 2) return null;
  return (
    <div role="group" aria-label="Chế độ trả lời" className="flex flex-wrap items-center gap-2 not-italic">
      <div className="flex flex-wrap gap-y-1 pl-px">
        {modes.map((m) => (
          <button
            key={m}
            type="button"
            aria-pressed={mode === m}
            disabled={disabled}
            onClick={() => setMode(m)}
            className={cn(
              // -ml-px joins the borders; with three modes a narrow screen wraps them
              "-ml-px min-h-9 border px-2.5 text-sm whitespace-nowrap disabled:opacity-60 sm:px-3 sm:text-[15px]",
              mode === m
                ? "border-accent-solid bg-accent-solid text-accent-solid-fg"
                : "border-input-border bg-surface text-fg hover:bg-surface-2",
            )}
          >
            {CASE_TEXTS.mode[m]}
          </button>
        ))}
      </div>
      <ExperimentalTag />
    </div>
  );
}
