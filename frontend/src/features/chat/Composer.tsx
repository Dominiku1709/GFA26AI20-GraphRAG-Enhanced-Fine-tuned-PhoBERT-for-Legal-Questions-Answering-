import { SendHorizontal, SlidersHorizontal } from "lucide-react";
import { useEffect, useId, useLayoutEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";

import { toast } from "sonner";

import { mapErrorToUi } from "@/api/errors";
import type { AnswerMode, Generator } from "@/api/types";
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useMeta } from "@/features/system/useMeta";
import { ATTACHMENT_TEXTS } from "@/lib/attachmentLabels";
import { CASE_TEXTS } from "@/lib/caseLabels";
import { enabledModes } from "@/lib/modes";
import { checkPick } from "@/lib/pickCheck";
import { useStreamsStore } from "@/stores/streams";
import { cn } from "@/lib/utils";
import { isBusy, isReady, useTray } from "@/stores/attachments";
import { usePrefsStore } from "@/stores/prefs";

import { attachFiles, useAttachmentCount } from "./attachments";
import { AttachButton, AttachmentTray } from "./AttachmentTray";
import { ModeToggle, useEffectiveMode } from "./ModeToggle";

const LINE_PX = 28.5; // 19 px × 1.5

/** Answer options behind the "Tuỳ chọn" button: generator (GeneratorToggle) and technical mode. */
function OptionsMenu({ disabled }: { disabled: boolean }) {
  const { generator, debugMode, setGenerator, setDebugMode } = usePrefsStore();
  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        disabled={disabled}
        aria-label="Tuỳ chọn câu trả lời"
        className="flex size-11 shrink-0 items-center justify-center rounded-[2px] border bg-bg text-accent disabled:text-disabled-fg"
      >
        <SlidersHorizontal aria-hidden="true" className="size-[18px]" strokeWidth={1.6} />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" side="top" className="min-w-64">
        <DropdownMenuLabel className="text-[15px] text-fg-muted italic">Bộ sinh câu trả lời</DropdownMenuLabel>
        <DropdownMenuRadioGroup value={generator} onValueChange={(v) => setGenerator(v as Generator)}>
          <DropdownMenuRadioItem value="llm" className="min-h-10">
            Mô hình ngôn ngữ
          </DropdownMenuRadioItem>
          <DropdownMenuRadioItem value="extractive" className="min-h-10">
            Trích nguyên văn
          </DropdownMenuRadioItem>
        </DropdownMenuRadioGroup>
        <DropdownMenuSeparator />
        <DropdownMenuCheckboxItem
          checked={debugMode}
          onCheckedChange={(c) => setDebugMode(c === true)}
          onSelect={(e) => e.preventDefault()}
          className="min-h-10"
        >
          Chế độ kỹ thuật
        </DropdownMenuCheckboxItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

/** Seconds left of the send lock set by a 429 / 503 (Retry-After). */
function useLockSeconds(): number {
  const lockedUntil = useStreamsStore((s) => s.lockedUntil);
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (lockedUntil <= Date.now()) return;
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [lockedUntil]);
  return Math.max(0, Math.ceil((lockedUntil - now) / 1000));
}

/** PRD_FRONTEND 9.6. `busy` = a question of this conversation is still being processed. */
export function Composer({
  placeholder,
  busy = false,
  initialValue = "",
  error,
  onSubmit,
  conversationId,
  ensureConversation,
}: {
  placeholder: string;
  busy?: boolean;
  initialValue?: string;
  /** Reason the last question was refused (INPUT_EMPTY / INPUT_TOO_LONG). */
  error?: string;
  onSubmit?: (content: string) => void;
  /** Files go to this conversation; on the new-chat page it is created by the first file (`ensureConversation`). */
  conversationId?: string;
  ensureConversation?: (draft: string) => Promise<string>;
}) {
  const lockLeft = useLockSeconds();
  const [value, setValue] = useState(initialValue);
  const ref = useRef<HTMLTextAreaElement>(null);
  const inputId = useId();
  const counterId = useId();
  const generator = usePrefsStore((s) => s.generator);
  const setMode = usePrefsStore((s) => s.setMode);
  const mode = useEffectiveMode();
  const caseMode = mode === "case_analysis";
  const docCheck = mode === "doc_check";
  const meta = useMeta();
  const attachOn = enabledModes(meta).includes("doc_check"); // files are only for document check (D37)
  const tray = useTray(conversationId);
  const [hintFor, setHintFor] = useState<AnswerMode | null>(null); // E28: the 📎 was pressed in this mode
  const max = meta?.limits.max_question_chars ?? 1000; // contract SendMessageRequest maxLength
  const length = value.trim().length;
  const tooLong = length > max;
  const needsFile = docCheck && (tray.some(isBusy) || !tray.some(isReady)); // E.9: send waits for a ready file
  const disabled = busy || length === 0 || tooLong || lockLeft > 0 || needsFile;
  const showSwitch = attachOn && !docCheck && (hintFor === mode || tray.length > 0);

  const limits = meta?.attachments;
  const serverCount = useAttachmentCount(conversationId, !!limits?.enabled);
  const [pickNotice, setPickNotice] = useState<string>();

  const onFiles = async (files: File[]) => {
    if (!limits || files.length === 0) return;
    const uploading = tray.filter((i) => !i.attachment && !i.problem).length; // not counted by the server yet
    const forMessage = tray.filter((i) => isBusy(i) || isReady(i)).length;
    const { accepted, notice } = checkPick(files, limits, forMessage, serverCount + uploading);
    setPickNotice(notice);
    if (accepted.length === 0) return;
    try {
      attachFiles(conversationId ?? (await ensureConversation!(value)), accepted);
    } catch (e) {
      const ui = mapErrorToUi(e);
      if (ui.kind !== "none") toast(ui.message);
    }
  };

  // Auto-grow between 2 and 8 lines.
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(Math.max(el.scrollHeight, 2 * LINE_PX), 8 * LINE_PX)}px`;
  }, [value]);

  const submit = (e?: FormEvent) => {
    e?.preventDefault();
    if (disabled) return;
    onSubmit?.(value.trim());
    setValue("");
  };

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <div className="flex shrink-0 flex-col items-center gap-2.5 px-4 pt-2 pb-5 lg:px-8">
      <form
        onSubmit={submit}
        className={cn(
          "frame-outer-gold flex w-full max-w-[980px] items-start gap-3 bg-surface p-3 shadow-[var(--shadow)]",
          busy && "opacity-70",
        )}
      >
        <div className="flex shrink-0 flex-col gap-2">
          <OptionsMenu disabled={busy} />
          {attachOn && (
            <AttachButton
              disabled={busy}
              pickable={docCheck}
              onFiles={(f) => void onFiles(f)}
              onHint={() => setHintFor(mode)}
            />
          )}
        </div>
        <div className="flex min-w-0 flex-1 flex-col gap-0.5 pt-2">
          <AttachmentTray conversationId={conversationId} />
          <label htmlFor={inputId} className="sr-only">
            Câu hỏi
          </label>
          <textarea
            id={inputId}
            ref={ref}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={onKeyDown}
            aria-describedby={counterId}
            placeholder={
              busy
                ? "Đang xử lý câu hỏi trước, vui lòng chờ…"
                : caseMode
                  ? CASE_TEXTS.placeholder
                  : docCheck
                    ? ATTACHMENT_TEXTS.placeholder
                    : placeholder
            }
            disabled={busy}
            rows={2}
            className="block w-full resize-none bg-transparent text-[17px] leading-[1.5] outline-none placeholder:text-placeholder"
          />
          {caseMode && <p className="text-sm text-fg-muted italic">{CASE_TEXTS.composerHint}</p>}
          {/* E.9 PrivacyNotice: in this mode, the only one that takes files */}
          {docCheck && meta && <p className="text-sm text-fg-muted italic">{meta.texts.attachment_privacy_notice}</p>}
          {docCheck && needsFile && (
            <p className="text-sm text-fg-muted italic">
              {tray.some(isBusy) ? ATTACHMENT_TEXTS.waitFile : ATTACHMENT_TEXTS.needFile}
            </p>
          )}
          {showSwitch && (
            <p role="status" className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-fg-muted italic">
              {ATTACHMENT_TEXTS.onlyDocCheck}
              <button
                type="button"
                onClick={() => setMode("doc_check")}
                className="min-h-9 border border-gold bg-surface px-2.5 text-[15px] text-fg not-italic hover:bg-surface-2"
              >
                {ATTACHMENT_TEXTS.switchToDocCheck}
              </button>
            </p>
          )}
          <span className="flex flex-wrap items-center justify-end gap-x-3 gap-y-1.5 pr-1 text-sm text-fg-muted italic">
            <span className="mr-auto">
              <ModeToggle disabled={busy} />
            </span>
            {generator === "extractive" && <span>Chế độ: Trích nguyên văn</span>}
            <span id={counterId} className={cn("tabular-nums", tooLong && "font-semibold text-danger not-italic")}>
              {length} / {max} ký tự
            </span>
          </span>
        </div>
        <button
          type="submit"
          aria-label="Gửi câu hỏi"
          disabled={disabled}
          className="flex size-11 shrink-0 items-center justify-center rounded-[2px] bg-accent-solid text-accent-solid-fg disabled:bg-disabled disabled:text-disabled-fg"
        >
          <SendHorizontal aria-hidden="true" className="size-5" strokeWidth={1.6} />
        </button>
      </form>
      {(error || lockLeft > 0) && (
        <p role="alert" className="w-full max-w-[980px] text-[15px] font-semibold text-danger">
          {lockLeft > 0 ? `Vui lòng thử lại sau ${lockLeft} giây.` : error}
        </p>
      )}
      {pickNotice && (
        <p role="alert" className="w-full max-w-[980px] text-[15px] font-semibold text-danger">
          {pickNotice}
        </p>
      )}
      {meta && <p className="text-center text-[15px] text-fg-muted italic">{meta.texts.disclaimer}</p>}
    </div>
  );
}
