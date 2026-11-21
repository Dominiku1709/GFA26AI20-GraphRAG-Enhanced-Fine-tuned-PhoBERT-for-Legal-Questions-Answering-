// Building blocks of the technical panel (PRD_FRONTEND 9.8), shared by DebugPanel and CaseCheckSection.
import type { ReactNode } from "react";

import { CHECK_LABELS } from "@/lib/labels";
import { cn } from "@/lib/utils";

export function Section({ title, badge, children }: { title: string; badge?: ReactNode; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-2.5">
      <div className="flex items-center gap-2.5">
        <h3 className="flex-1 font-display text-[22px] font-bold">{title}</h3>
        {badge}
      </div>
      {children}
    </section>
  );
}

export function Tile({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col gap-0.5 border bg-surface px-3 py-2.5">
      <span className="text-sm text-fg-muted italic">{label}</span>
      <span className="font-display text-2xl font-bold tabular-nums">{value}</span>
    </div>
  );
}

export function PassBadge({ passed }: { passed: boolean }) {
  return (
    <span
      className={cn(
        "border px-2.5 py-px text-sm font-semibold",
        passed
          ? "border-success-border bg-success-soft text-success"
          : "border-danger-border bg-danger-soft text-danger",
      )}
    >
      {passed ? CHECK_LABELS.passed : CHECK_LABELS.failed}
    </span>
  );
}

export const DL = "grid grid-cols-[140px_minmax(0,1fr)] gap-x-3 gap-y-2 text-base";
export const DT = "text-fg-muted italic";
