import type { Health } from "@/api/types";
import { health as dummyHealth } from "@/dummy/data";
import { cn } from "@/lib/utils";

type Tone = "success" | "warn" | "danger";

/** PRD_FRONTEND 9.2 status table. */
export function healthView(h: Health | undefined): { label: string; tone: Tone; detail?: string } {
  if (!h || h.status === "down") return { label: "Hệ thống gián đoạn", tone: "danger" };
  if (h.components.engine.state === "loading") return { label: "Hệ thống đang khởi động", tone: "warn" };
  if (h.status === "degraded") {
    const down = Object.entries(h.components)
      .filter(([, c]) => c.state === "down")
      .map(([name]) => name);
    return { label: "Hoạt động hạn chế", tone: "warn", detail: `Không hoạt động: ${down.join(", ")}` };
  }
  return { label: "Hệ thống sẵn sàng", tone: "success" };
}

const TONES: Record<Tone, string> = {
  success: "bg-success-soft text-success",
  warn: "bg-warn-soft text-warn-fg",
  danger: "bg-danger-soft text-danger",
};

export function HealthPill() {
  const view = healthView(dummyHealth);
  return (
    <span
      title={view.detail}
      className={cn(
        "hidden shrink-0 items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold sm:inline-flex",
        TONES[view.tone],
      )}
    >
      <span aria-hidden="true" className="size-1.5 rounded-full bg-current" />
      {view.label}
    </span>
  );
}
