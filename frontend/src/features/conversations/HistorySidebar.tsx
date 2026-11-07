import { Pencil, Plus, Trash2 } from "lucide-react";
import { Link, useLocation } from "react-router";

import type { Conversation } from "@/api/types";
import { conversations } from "@/dummy/data";
import { vnDay } from "@/lib/format";
import { cn } from "@/lib/utils";

const GROUPS = ["Hôm nay", "Hôm qua", "7 ngày trước", "Cũ hơn"] as const;

/** Bucket by `updated_at` in Vietnam time (PRD_FRONTEND 9.7). */
function groupOf(updatedAt: string, today: string): (typeof GROUPS)[number] {
  const days = Math.round((Date.parse(today) - Date.parse(vnDay(updatedAt))) / 86_400_000);
  if (days <= 0) return "Hôm nay";
  if (days === 1) return "Hôm qua";
  if (days <= 7) return "7 ngày trước";
  return "Cũ hơn";
}

const ICON_BTN = "flex size-9 shrink-0 items-center justify-center hover:bg-surface-2";

function Item({
  conversation,
  active,
  onNavigate,
}: {
  conversation: Conversation;
  active: boolean;
  onNavigate?: () => void;
}) {
  const title = conversation.title ?? "Cuộc trò chuyện mới";
  return (
    <li
      className={cn(
        "group flex items-center gap-0.5 border",
        active ? "border-border bg-surface py-1 pr-1 pl-3" : "border-transparent px-3 hover:bg-surface/60",
      )}
    >
      <Link
        to={`/chat/${conversation.id}`}
        onClick={onNavigate}
        aria-current={active ? "page" : undefined}
        title={title}
        className={cn(
          "flex min-h-11 min-w-0 flex-1 items-center truncate text-base",
          active ? "font-semibold text-fg" : "text-fg-2",
        )}
      >
        <span className="truncate">{title}</span>
      </Link>
      {/* Dummy: rename/delete dialogs come in FS3 (9.7). */}
      <span className={cn("flex", !active && "opacity-0 group-focus-within:opacity-100 group-hover:opacity-100")}>
        <button type="button" className={cn(ICON_BTN, "text-fg-muted")} aria-label={`Đổi tên: ${title}`}>
          <Pencil aria-hidden="true" className="size-4" strokeWidth={1.6} />
        </button>
        <button type="button" className={cn(ICON_BTN, "text-danger")} aria-label={`Xoá: ${title}`}>
          <Trash2 aria-hidden="true" className="size-4" strokeWidth={1.6} />
        </button>
      </span>
    </li>
  );
}

export function HistorySidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { pathname } = useLocation();
  const today = vnDay(new Date());
  const grouped = GROUPS.map((g) => ({
    label: g,
    items: conversations.filter((c) => groupOf(c.updated_at, today) === g),
  })).filter((g) => g.items.length > 0);

  return (
    <div className="flex h-full min-h-0 w-full flex-col gap-6 px-[18px] pt-[22px] pb-4">
      <Link
        to="/chat"
        onClick={onNavigate}
        className="frame-outer flex min-h-13 items-center justify-center gap-3 bg-accent-solid text-lg text-accent-solid-fg hover:brightness-110"
      >
        <Plus aria-hidden="true" className="size-5" strokeWidth={1.6} />
        Cuộc trò chuyện mới
      </Link>
      <div className="flex min-h-0 flex-1 flex-col">
        <h2 className="mb-1.5 font-display text-[28px] font-semibold">Gần đây</h2>
        <div className="-mx-1 min-h-0 flex-1 overflow-y-auto px-1">
          {grouped.length === 0 && (
            <p className="mt-2 text-center text-[17px] text-fg-muted italic">Chưa có cuộc trò chuyện nào.</p>
          )}
          {grouped.map((g, i) => (
            <section key={g.label} aria-label={g.label}>
              <h3 className={cn("px-3 pb-1 text-[15px] font-normal text-fg-muted italic", i > 0 && "pt-3")}>
                {g.label}
              </h3>
              <ul className="flex flex-col gap-1">
                {g.items.map((c) => (
                  <Item key={c.id} conversation={c} active={pathname === `/chat/${c.id}`} onNavigate={onNavigate} />
                ))}
              </ul>
            </section>
          ))}
        </div>
      </div>
    </div>
  );
}
