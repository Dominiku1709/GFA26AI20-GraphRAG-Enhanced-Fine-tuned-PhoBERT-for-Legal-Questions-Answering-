import { useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { Health } from "@/api/types";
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
  success: "text-success",
  warn: "rounded-[2px] border border-warn-border bg-warn-soft px-2 text-warn-fg",
  danger: "rounded-[2px] border border-danger-border bg-danger-soft px-2 text-danger",
};

export function HealthPill() {
  // Every 30 s while the tab is visible (react-query pauses the interval in background tabs).
  const { data, isError, isPending } = useQuery({
    queryKey: queryKeys.health,
    queryFn: async () => (await api.GET("/health")).data!,
    refetchInterval: 30_000,
    retry: false,
  });
  if (isPending) return null;
  const view = healthView(isError ? undefined : data);
  return (
    <span
      title={view.detail}
      className={cn("hidden shrink-0 items-center gap-[7px] text-[15px] md:inline-flex", TONES[view.tone])}
    >
      <span aria-hidden="true" className="size-2 rounded-full bg-current" />
      {view.label}
    </span>
  );
}
