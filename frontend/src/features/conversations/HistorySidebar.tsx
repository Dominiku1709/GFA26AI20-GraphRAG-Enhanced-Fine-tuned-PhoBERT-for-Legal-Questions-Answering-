import { Pencil, Plus, Trash2 } from "lucide-react";
import { Link, useLocation } from "react-router";

import type { Conversation } from "@/api/types";
import { Button } from "@/components/ui/button";
import { conversations } from "@/dummy/data";
import { vnDay } from "@/lib/format";
import { cn } from "@/lib/utils";

const GROUPS = ["HÔM NAY", "HÔM QUA", "7 NGÀY TRƯỚC", "CŨ HƠN"] as const;

/** Bucket by `updated_at` in Vietnam time (PRD_FRONTEND 9.7). */
function groupOf(updatedAt: string, today: string): (typeof GROUPS)[number] {
  const days = Math.round((Date.parse(today) - Date.parse(vnDay(updatedAt))) / 86_400_000);
  if (days <= 0) return "HÔM NAY";
  if (days === 1) return "HÔM QUA";
  if (days <= 7) return "7 NGÀY TRƯỚC";
  return "CŨ HƠN";
}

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
    <li className={cn("group flex items-center rounded-control", active ? "bg-surface-2" : "hover:bg-surface-2")}>
      <Link
        to={`/c/${conversation.id}`}
        onClick={onNavigate}
        aria-current={active ? "page" : undefined}
        className={cn("min-h-11 min-w-0 flex-1 truncate px-3 py-2.5 text-sm", active ? "font-semibold" : "text-fg-2")}
        title={title}
      >
        {title}
      </Link>
      {/* Dummy: rename/delete dialogs come in FS3 (9.7). */}
      <span
        className={cn("flex shrink-0", !active && "opacity-0 group-focus-within:opacity-100 group-hover:opacity-100")}
      >
        <Button variant="icon" className="size-9 min-h-11" aria-label={`Đổi tên: ${title}`}>
          <Pencil aria-hidden="true" className="size-4" />
        </Button>
        <Button variant="icon" className="size-9 min-h-11 hover:text-danger" aria-label={`Xoá: ${title}`}>
          <Trash2 aria-hidden="true" className="size-4" />
        </Button>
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
    <div className="flex h-full min-h-0 w-full flex-col">
      <div className="p-4 pb-2">
        <Button asChild variant="secondary" className="w-full justify-start">
          <Link to="/" onClick={onNavigate}>
            <Plus aria-hidden="true" />
            Cuộc trò chuyện mới
          </Link>
        </Button>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-2 pb-4">
        {grouped.length === 0 && <p className="px-3 py-6 text-sm text-fg-muted">Chưa có cuộc trò chuyện nào.</p>}
        {grouped.map((g) => (
          <section key={g.label} aria-label={g.label} className="mt-3">
            <h2 className="px-3 pb-1 text-xs font-semibold tracking-[.06em] text-fg-muted">{g.label}</h2>
            <ul>
              {g.items.map((c) => (
                <Item key={c.id} conversation={c} active={pathname === `/c/${c.id}`} onNavigate={onNavigate} />
              ))}
            </ul>
          </section>
        ))}
      </div>
    </div>
  );
}
