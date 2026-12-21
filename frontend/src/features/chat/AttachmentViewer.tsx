// Side panel with the text read from a file, by page and chunk; a chunk read wrongly can be corrected
// (PRD backend E.9 `AttachmentViewer`; contract 5.6, #27–#28).
import { Pencil, TriangleAlert } from "lucide-react";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";

import { ApiError } from "@/api/errors";
import type { Attachment, AttachmentChunk } from "@/api/types";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetTitle } from "@/components/ui/sheet";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { LoadError } from "@/features/system/LoadError";
import { VIEWER_TEXTS, WARNING_LABELS } from "@/lib/attachmentLabels";
import { cn } from "@/lib/utils";

import { saveChunk, useAttachmentText, type ViewerTarget } from "./attachments";

const MAX_CHUNK = 2000; // contract AttachmentTextUpdate.text maxLength (not given by /meta)

function ChunkRow({
  conversationId,
  target,
  chunk,
}: {
  conversationId: string;
  target: ViewerTarget;
  chunk: AttachmentChunk;
}) {
  const [draft, setDraft] = useState<string | null>(null); // null: not editing
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const n = chunk.chunk_id.split(".C")[1];
  const errorId = `chunk-error-${chunk.chunk_id}`;
  const box = useRef<HTMLTextAreaElement>(null);
  const edit = useRef<HTMLButtonElement>(null);
  // the button and the box replace each other: move the focus with them
  const open = () => {
    flushSync(() => setDraft(chunk.text));
    box.current?.focus();
  };
  const close = () => {
    flushSync(() => {
      setDraft(null);
      setError(null);
    });
    edit.current?.focus();
  };
  const save = async () => {
    setSaving(true);
    setError(null);
    try {
      await saveChunk(conversationId, target, chunk.chunk_id, draft!);
      close();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : VIEWER_TEXTS.saveFailed);
    } finally {
      setSaving(false);
    }
  };
  return (
    <li
      id={`chunk-${chunk.chunk_id}`}
      className={cn(
        "flex scroll-mt-4 flex-col gap-2 border bg-bg px-4 py-3",
        chunk.chunk_id === target.chunkId && "border-accent outline outline-1 outline-accent",
      )}
    >
      <div className="flex min-h-9 items-center gap-2">
        <span className="text-sm text-fg-muted">Đoạn {n}</span>
        {chunk.edited && <span className="border px-1.5 text-sm text-fg-2">{VIEWER_TEXTS.edited}</span>}
        {draft === null && (
          <Button ref={edit} variant="ghost" size="sm" className="ml-auto" onClick={open}>
            <Pencil aria-hidden="true" className="size-4" />
            Sửa<span className="sr-only"> đoạn {n}</span>
          </Button>
        )}
      </div>
      {draft === null ? (
        <p className="text-[17px] leading-relaxed whitespace-pre-wrap">{chunk.text}</p>
      ) : (
        <>
          <Textarea
            ref={box}
            aria-label={`Nội dung đoạn ${n}`}
            aria-invalid={!!error}
            aria-describedby={error ? errorId : undefined}
            value={draft}
            maxLength={MAX_CHUNK}
            onChange={(e) => setDraft(e.target.value)}
            className="text-[17px] leading-relaxed"
          />
          <div className="flex items-center justify-end gap-2">
            <span className="mr-auto text-sm text-fg-muted tabular-nums">
              {draft.length}/{MAX_CHUNK}
            </span>
            <Button variant="ghost" size="sm" onClick={close}>
              Huỷ
            </Button>
            <Button size="sm" disabled={saving || !draft.trim() || draft === chunk.text} onClick={() => void save()}>
              Lưu
            </Button>
          </div>
        </>
      )}
      {error && (
        <p id={errorId} role="alert" className="text-sm text-danger-fg">
          {error}
        </p>
      )}
    </li>
  );
}

function TextPages({ conversationId, target }: { conversationId: string; target: ViewerTarget }) {
  const text = useAttachmentText(conversationId, target);
  const loaded = !!text.data;
  useEffect(() => {
    // a reference opens its chunk (contract 5.7)
    if (loaded && target.chunkId)
      document.getElementById(`chunk-${target.chunkId}`)?.scrollIntoView({ block: "center" });
  }, [loaded, target.chunkId]);
  const low = new Set(target.attachment.warnings.filter((w) => w.code === "LOW_CONFIDENCE").map((w) => w.page));
  if (text.isPending) return <Skeleton aria-label={VIEWER_TEXTS.loading} className="h-40 w-full" />;
  if (text.isError)
    return text.error instanceof ApiError && text.error.code === "ATTACHMENT_EXPIRED" ? (
      <p role="alert" className="text-base text-danger-fg">
        {text.error.message}
      </p>
    ) : (
      <LoadError onRetry={() => void text.refetch()} />
    );
  if (text.data.pages.length === 0) return <p className="text-base text-fg-muted italic">{VIEWER_TEXTS.empty}</p>;
  return text.data.pages.map((page) => (
    <section key={page.page} aria-labelledby={`page-${page.page}`} className="flex flex-col gap-2.5">
      <h3 id={`page-${page.page}`} className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[17px] font-semibold">
        Trang {page.page}
        {low.has(page.page) && (
          <span className="flex items-center gap-1 border border-warn-border bg-warn-soft px-2 text-sm font-normal text-warn-fg">
            <TriangleAlert aria-hidden="true" className="size-3.5" />
            {WARNING_LABELS.LOW_CONFIDENCE}
          </span>
        )}
      </h3>
      <ol className="flex flex-col gap-2">
        {page.chunks.map((chunk) => (
          <ChunkRow key={chunk.chunk_id} conversationId={conversationId} target={target} chunk={chunk} />
        ))}
      </ol>
    </section>
  ));
}

/**
 * Opened from a ready chip ("Xem chữ"), a document-check reference or a file of the history. The picture is the
 * user's own object URL (tray only), never fetched from the server.
 */
export function AttachmentViewer({
  conversationId,
  target,
  onClose,
}: {
  conversationId: string;
  target: ViewerTarget;
  onClose: () => void;
}) {
  const a = target.attachment;
  const name = `Tệp ${a.index} · ${a.filename}`;
  // no DialogTrigger here, so Radix would send the focus nowhere on close: back to the link that opened it
  const opener = useRef(document.activeElement as HTMLElement | null);
  return (
    <Sheet open onOpenChange={(open) => !open && onClose()}>
      <SheetContent
        side="right"
        className="w-full gap-0 overflow-y-auto sm:max-w-2xl"
        onCloseAutoFocus={(e) => {
          e.preventDefault();
          opener.current?.focus();
        }}
      >
        <div className="border-b px-6 pt-5 pr-16 pb-4">
          <SheetTitle className="text-[19px] break-words text-fg">{name}</SheetTitle>
          <SheetDescription className="mt-1 text-base text-fg-muted">{VIEWER_TEXTS.description}</SheetDescription>
        </div>
        <div className="flex flex-col gap-6 px-6 py-5">
          {target.previewUrl ? (
            <img
              src={target.previewUrl}
              alt={`Ảnh của ${name}`}
              className="max-h-[40vh] w-full border bg-bg object-contain"
            />
          ) : (
            <p className="text-base text-fg-muted italic">{VIEWER_TEXTS.noOriginal}</p>
          )}
          <TextPages conversationId={conversationId} target={target} />
        </div>
      </SheetContent>
    </Sheet>
  );
}

/** A text button that opens a file of the server list in the viewer (text only: the picture is not kept). */
export function OpenInViewer({
  conversationId,
  attachment,
  chunkId,
  className,
  children,
}: {
  conversationId: string;
  attachment: Attachment;
  chunkId?: string;
  className?: string;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} className={className}>
        {children}
      </button>
      {open && (
        <AttachmentViewer
          conversationId={conversationId}
          target={{ attachment, previewUrl: null, trayKey: null, chunkId }}
          onClose={() => setOpen(false)}
        />
      )}
    </>
  );
}
