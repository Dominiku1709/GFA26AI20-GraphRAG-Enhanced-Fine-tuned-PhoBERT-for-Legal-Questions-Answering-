// 📎 button, file chips above the question and their states (PRD backend E.9; contract 5.6).
import { FileText, LoaderCircle, Paperclip, TriangleAlert, X } from "lucide-react";
import { useRef, useState } from "react";

import type { AttachmentWarningCode } from "@/api/types";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { useMeta } from "@/features/system/useMeta";
import { DOC_CHECK_TEXTS, STATUS_LABELS, VIEWER_TEXTS, WARNING_LABELS } from "@/lib/attachmentLabels";
import { labelOf } from "@/lib/caseLabels";
import { cn } from "@/lib/utils";
import { isBusy, isReady, type TrayItem, useAttachmentsStore, useTray } from "@/stores/attachments";

import { removeFromTray, useAttachmentCount, useAttachmentsById } from "./attachments";
import { AttachmentViewer, OpenInViewer } from "./AttachmentViewer";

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

/** Inline text button of a chip that opens the viewer. */
function ViewButton({ label, onView }: { label: string; onView: () => void }) {
  return (
    <button
      type="button"
      onClick={onView}
      className="whitespace-nowrap text-accent underline underline-offset-2 hover:no-underline"
    >
      {label}
    </button>
  );
}

function AttachmentChip({
  conversationId,
  item,
  onView,
}: {
  conversationId: string;
  item: TrayItem;
  onView: () => void;
}) {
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
          <span>
            {status.text}
            {isReady(item) && (
              <>
                {" · "}
                <ViewButton label={VIEWER_TEXTS.open} onView={onView} />
              </>
            )}
          </span>
        </p>
        {isReady(item) &&
          a!.warnings.map((w) => (
            <p key={`${w.code}-${w.page}`} className="flex items-start gap-1 text-sm text-warn-fg">
              <TriangleAlert aria-hidden="true" className="mt-0.5 size-3.5 shrink-0" />
              <span>
                {/* LAW_TEXT and TRUNCATED_PAGES say what to do; the others are named, the dialog had the sentence */}
                {w.code === "LAW_TEXT" || w.code === "TRUNCATED_PAGES"
                  ? w.message
                  : `${labelOf(WARNING_LABELS, w.code)}${w.code === "LOW_CONFIDENCE" && w.page ? ` (trang ${w.page})` : ""}`}
                {w.code === "LOW_CONFIDENCE" && (
                  <>
                    {" · "}
                    <ViewButton label={VIEWER_TEXTS.check} onView={onView} />
                  </>
                )}
              </span>
            </p>
          ))}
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

const ASK: AttachmentWarningCode[] = ["ID_DOCUMENT", "PERSONAL_DATA_LIST"];
/** E.3.5: the file looks like an ID card or a list of people's data, and the user has not answered yet. */
const asking = (i: TrayItem) => !i.kept && isReady(i) && i.attachment!.warnings.some((w) => ASK.includes(w.code));

/** E.3.5 [Gỡ tệp] [Vẫn dùng]; closing it (Esc) keeps the file, the warning stays on the chip. */
function WarningDialog({ conversationId, item }: { conversationId: string; item: TrayItem }) {
  const a = item.attachment!;
  const keep = () => useAttachmentsStore.getState().update(conversationId, item.key, { kept: true });
  return (
    <Dialog open onOpenChange={(open) => !open && keep()}>
      <DialogContent>
        <DialogTitle>
          Tệp {a.index} · {a.filename}
        </DialogTitle>
        <DialogDescription>{a.warnings.find((w) => ASK.includes(w.code))!.message}</DialogDescription>
        <div className="flex justify-end gap-3">
          <Button variant="ghost" onClick={keep}>
            Vẫn dùng
          </Button>
          <Button onClick={() => void removeFromTray(conversationId, item)}>Gỡ tệp</Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}

/** The chips of this conversation and "n/20 tệp". Nothing when the tray is empty. */
export function AttachmentTray({ conversationId }: { conversationId: string | undefined }) {
  const items = useTray(conversationId);
  const limits = useMeta()?.attachments;
  const count = useAttachmentCount(conversationId, !!limits?.enabled);
  const [viewing, setViewing] = useState<string | null>(null); // key of the chip whose text is open
  if (!conversationId || items.length === 0) return null;
  const ask = items.find(asking); // one dialog at a time, oldest file first
  const viewed = items.find((i) => i.key === viewing && i.attachment); // gone once the chip is removed or sent
  return (
    <div className="flex flex-col gap-1.5 pb-1">
      {ask && <WarningDialog key={ask.key} conversationId={conversationId} item={ask} />}
      {viewed && (
        <AttachmentViewer
          conversationId={conversationId}
          target={{
            attachment: viewed.attachment!,
            previewUrl: viewed.expired ? null : viewed.previewUrl,
            trayKey: viewed.key,
          }}
          onClose={() => setViewing(null)}
        />
      )}
      <ul aria-label="Tệp đính kèm" aria-live="polite" className="flex flex-wrap gap-2">
        {items.map((item) => (
          <AttachmentChip
            key={item.key}
            conversationId={conversationId}
            item={item}
            onView={() => setViewing(item.key)}
          />
        ))}
      </ul>
      {limits && (
        <p className="text-sm text-fg-muted italic tabular-nums">
          {count}/{limits.max_per_conversation} tệp trong hội thoại
        </p>
      )}
    </div>
  );
}

/** Files sent with a question, under its bubble (PRD backend E.9): open the text, or grey once expired. */
export function MessageFiles({ conversationId, ids }: { conversationId: string; ids: string[] }) {
  const byId = useAttachmentsById(conversationId);
  if (ids.length === 0 || !byId) return null;
  return (
    <ul aria-label="Tệp gửi kèm" className="mt-2 flex flex-wrap justify-end gap-2">
      {ids.map((id) => {
        const a = byId.get(id);
        return (
          <li
            key={id}
            className={cn(
              "flex items-center gap-2 border px-2.5 py-1.5 text-[15px]",
              a ? "bg-surface-2" : "border-dashed bg-disabled text-disabled-fg",
            )}
          >
            <FileText aria-hidden="true" className="size-4 shrink-0" strokeWidth={1.6} />
            {a ? (
              <OpenInViewer
                conversationId={conversationId}
                attachment={a}
                className="max-w-[280px] truncate text-left underline-offset-2 hover:underline"
              >
                Tệp {a.index} · {a.filename}
              </OpenInViewer>
            ) : (
              DOC_CHECK_TEXTS.expired
            )}
          </li>
        );
      })}
    </ul>
  );
}
