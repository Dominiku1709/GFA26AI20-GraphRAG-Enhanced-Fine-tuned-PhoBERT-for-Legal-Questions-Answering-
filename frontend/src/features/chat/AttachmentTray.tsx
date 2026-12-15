// 📎 button, file chips above the question and their states (PRD backend E.9; contract 5.6).
import { FileText, LoaderCircle, Paperclip, X } from "lucide-react";
import { useRef } from "react";

import { useMeta } from "@/features/system/useMeta";
import { STATUS_LABELS } from "@/lib/attachmentLabels";
import { cn } from "@/lib/utils";
import { isBusy, type TrayItem, useAttachmentsStore, useTray } from "@/stores/attachments";

import { removeFromTray, useAttachmentCount } from "./attachments";

/** 📎 + the hidden file input. Outside document check it asks for the switch instead (`onHint`, E28). */
export function AttachButton({
  disabled,
  pickable,
  onFiles,
  onHint,
}: {
  disabled: boolean;
  pickable: boolean;
  onFiles: (files: File[]) => void;
  onHint: () => void;
}) {
  const input = useRef<HTMLInputElement>(null);
  const types = useMeta()?.attachments?.media_types ?? [];
  return (
    <>
      <button
        type="button"
        aria-label="Đính kèm tệp"
        disabled={disabled}
        onClick={() => (pickable ? input.current?.click() : onHint())}
        className="flex size-11 shrink-0 items-center justify-center rounded-[2px] border bg-bg text-accent disabled:text-disabled-fg"
      >
        <Paperclip aria-hidden="true" className="size-[18px]" strokeWidth={1.6} />
      </button>
      <input
        ref={input}
        type="file"
        multiple
        accept={types.join(",")}
        tabIndex={-1}
        aria-hidden="true"
        className="hidden"
        onChange={(e) => {
          onFiles([...(e.target.files ?? [])]);
          e.target.value = ""; // the same file can be picked again
        }}
      />
    </>
  );
}

function statusOf(item: TrayItem): { text: string; tone: "muted" | "danger" } {
  const a = item.attachment;
  if (item.problem) return { text: item.problem, tone: "danger" };
  if (item.expired) return { text: "Đã hết hạn, hãy tải tệp lên lại", tone: "muted" };
  if (item.timedOut) return { text: "Đọc tệp quá lâu, hãy gỡ tệp rồi thử lại", tone: "danger" };
  if (!a) return { text: "Đang tải lên…", tone: "muted" };
  if (a.status === "processing") return { text: `${STATUS_LABELS.processing}…`, tone: "muted" };
  if (a.status === "failed") return { text: a.error?.message ?? STATUS_LABELS.failed, tone: "danger" };
  return { text: a.pages ? `${STATUS_LABELS.ready} · ${a.pages} trang` : STATUS_LABELS.ready, tone: "muted" };
}

function AttachmentChip({ conversationId, item }: { conversationId: string; item: TrayItem }) {
  const a = item.attachment;
  const name = a ? `Tệp ${a.index} · ${a.filename}` : item.name;
  const status = statusOf(item);
  return (
    <li
      className={cn(
        "flex max-w-full min-w-0 items-center gap-2.5 border bg-surface-2 py-1.5 pr-1 pl-2 sm:max-w-[360px]",
        item.expired && "border-dashed bg-disabled text-disabled-fg",
        status.tone === "danger" && "border-danger-border bg-danger-soft",
      )}
    >
      {item.previewUrl && !item.expired ? (
        <img src={item.previewUrl} alt="" className="size-9 shrink-0 border object-cover" />
      ) : (
        <FileText aria-hidden="true" className="size-9 shrink-0 p-1.5 text-fg-muted" strokeWidth={1.4} />
      )}
      <div className="min-w-0 flex-1 leading-tight">
        <p className="truncate text-[15px]" title={name}>
          {name}
        </p>
        <p
          className={cn(
            "flex items-center gap-1 text-sm",
            status.tone === "danger" ? "text-danger-fg" : "text-fg-muted",
          )}
        >
          {isBusy(item) && <LoaderCircle aria-hidden="true" className="size-3.5 motion-safe:animate-spin" />}
          {status.text}
        </p>
      </div>
      <button
        type="button"
        aria-label={`Gỡ ${name}`}
        onClick={() => void removeFromTray(conversationId, item)}
        className="flex size-9 shrink-0 items-center justify-center text-fg-muted hover:bg-surface hover:text-fg"
      >
        <X aria-hidden="true" className="size-4" />
      </button>
    </li>
  );
}

/** The chips of this conversation, "n/20 tệp" and the last refused pick. Nothing when the tray is empty. */
export function AttachmentTray({ conversationId }: { conversationId: string | undefined }) {
  const items = useTray(conversationId);
  const notice = useAttachmentsStore((s) => (conversationId ? s.notices[conversationId] : undefined));
  const limits = useMeta()?.attachments;
  const count = useAttachmentCount(conversationId, !!limits?.enabled);
  if (!conversationId || (items.length === 0 && !notice)) return null;
  return (
    <div className="flex flex-col gap-1.5 pb-1">
      {items.length > 0 && (
        <ul aria-label="Tệp đính kèm" aria-live="polite" className="flex flex-wrap gap-2">
          {items.map((item) => (
            <AttachmentChip key={item.key} conversationId={conversationId} item={item} />
          ))}
        </ul>
      )}
      <p className="flex flex-wrap gap-x-3 text-sm text-fg-muted italic">
        {limits && (
          <span className="tabular-nums">
            {count}/{limits.max_per_conversation} tệp trong hội thoại
          </span>
        )}
        {notice && (
          <span role="alert" className="font-semibold text-danger not-italic">
            {notice}
          </span>
        )}
      </p>
    </div>
  );
}
