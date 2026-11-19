import { Pencil, Plus, Trash2 } from "lucide-react";
import { useId, useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router";

import type { Conversation } from "@/api/types";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { LoadError } from "@/features/system/LoadError";
import { vnDay } from "@/lib/format";
import { cn } from "@/lib/utils";

import { useConversations, useDeleteConversation, useRenameConversation } from "./api";
import { GROUPS, groupOf } from "./groups";

const titleOf = (c: Conversation) => c.title ?? "Cuộc trò chuyện mới";
const ICON_BTN = "flex size-9 shrink-0 items-center justify-center hover:bg-surface-2";

function RenameDialog({ conversation, onClose }: { conversation: Conversation; onClose: () => void }) {
  const inputId = useId();
  const [title, setTitle] = useState(conversation.title ?? "");
  const rename = useRenameConversation();
  const trimmed = title.trim();
  const submit = (e: FormEvent) => {
    e.preventDefault();
    rename.mutate({ id: conversation.id, title: trimmed }, { onSuccess: onClose });
  };
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <form onSubmit={submit} className="flex flex-col gap-4">
          <DialogTitle>Đổi tên cuộc trò chuyện</DialogTitle>
          <DialogDescription className="sr-only">Tên mới dài 1–120 ký tự.</DialogDescription>
          <label htmlFor={inputId} className="sr-only">
            Tên cuộc trò chuyện
          </label>
          <Input id={inputId} value={title} maxLength={120} onChange={(e) => setTitle(e.target.value)} />
          <div className="flex justify-end gap-3">
            <Button type="button" variant="ghost" onClick={onClose}>
              Huỷ
            </Button>
            <Button type="submit" disabled={!trimmed || rename.isPending}>
              Lưu
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function DeleteDialog({ conversation, onClose }: { conversation: Conversation; onClose: () => void }) {
  const remove = useDeleteConversation();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const confirm = () =>
    remove.mutate(conversation.id, {
      onSuccess: () => {
        onClose();
        if (pathname === `/chat/${conversation.id}`) navigate("/chat");
      },
    });
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <DialogTitle>Xoá cuộc trò chuyện</DialogTitle>
        <DialogDescription>Xoá cuộc trò chuyện này? Không thể hoàn tác.</DialogDescription>
        <div className="flex justify-end gap-3">
          <Button variant="ghost" onClick={onClose}>
            Huỷ
          </Button>
          <Button onClick={confirm} disabled={remove.isPending}>
            Xoá
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}

function Item({
  conversation,
  active,
  onNavigate,
  onRename,
  onDelete,
}: {
  conversation: Conversation;
  active: boolean;
  onNavigate?: () => void;
  onRename: () => void;
  onDelete: () => void;
}) {
  const title = titleOf(conversation);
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
      <span className={cn("flex", !active && "opacity-0 group-focus-within:opacity-100 group-hover:opacity-100")}>
        <button
          type="button"
          onClick={onRename}
          className={cn(ICON_BTN, "text-fg-muted")}
          aria-label={`Đổi tên: ${title}`}
        >
          <Pencil aria-hidden="true" className="size-4" strokeWidth={1.6} />
        </button>
        <button type="button" onClick={onDelete} className={cn(ICON_BTN, "text-danger")} aria-label={`Xoá: ${title}`}>
          <Trash2 aria-hidden="true" className="size-4" strokeWidth={1.6} />
        </button>
      </span>
    </li>
  );
}

/** PRD_FRONTEND 9.7. */
export function HistorySidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { pathname } = useLocation();
  const { data, isPending, isError, refetch, hasNextPage, fetchNextPage, isFetchingNextPage } = useConversations();
  const [editing, setEditing] = useState<{ conversation: Conversation; action: "rename" | "delete" } | null>(null);

  const today = vnDay(new Date());
  const all = data?.pages.flatMap((p) => p.items) ?? [];
  const grouped = GROUPS.map((g) => ({
    label: g,
    items: all.filter((c) => groupOf(c.updated_at, today) === g),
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
          {isPending && (
            <div className="flex flex-col gap-2 px-3 pt-2" role="status" aria-busy="true" aria-label="Đang tải lịch sử">
              {Array.from({ length: 5 }, (_, i) => (
                <Skeleton key={i} className="h-7 w-full" />
              ))}
            </div>
          )}
          {isError && <LoadError onRetry={() => void refetch()} />}
          {data && all.length === 0 && (
            <p className="mt-2 text-center text-[17px] text-fg-muted italic">Chưa có cuộc trò chuyện nào.</p>
          )}
          {grouped.map((g, i) => (
            <section key={g.label} aria-label={g.label}>
              <h3 className={cn("px-3 pb-1 text-[15px] font-normal text-fg-muted italic", i > 0 && "pt-3")}>
                {g.label}
              </h3>
              <ul className="flex flex-col gap-1">
                {g.items.map((c) => (
                  <Item
                    key={c.id}
                    conversation={c}
                    active={pathname === `/chat/${c.id}`}
                    onNavigate={onNavigate}
                    onRename={() => setEditing({ conversation: c, action: "rename" })}
                    onDelete={() => setEditing({ conversation: c, action: "delete" })}
                  />
                ))}
              </ul>
            </section>
          ))}
          {hasNextPage && (
            <Button
              variant="ghost"
              size="sm"
              className="mt-2 w-full"
              disabled={isFetchingNextPage}
              onClick={() => void fetchNextPage()}
            >
              {isFetchingNextPage ? "Đang tải…" : "Tải thêm"}
            </Button>
          )}
        </div>
      </div>
      {editing?.action === "rename" && (
        <RenameDialog conversation={editing.conversation} onClose={() => setEditing(null)} />
      )}
      {editing?.action === "delete" && (
        <DeleteDialog conversation={editing.conversation} onClose={() => setEditing(null)} />
      )}
    </div>
  );
}
