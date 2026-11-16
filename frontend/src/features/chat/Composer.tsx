import { SendHorizontal, SlidersHorizontal } from "lucide-react";
import { useId, useLayoutEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";

import type { Generator } from "@/api/types";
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
import { cn } from "@/lib/utils";
import { usePrefsStore } from "@/stores/prefs";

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

/** PRD_FRONTEND 9.6. `busy` = a question of this conversation is still being processed. */
export function Composer({
  placeholder,
  busy = false,
  initialValue = "",
  onSubmit,
}: {
  placeholder: string;
  busy?: boolean;
  initialValue?: string;
  onSubmit?: (content: string) => void;
}) {
  const [value, setValue] = useState(initialValue);
  const ref = useRef<HTMLTextAreaElement>(null);
  const inputId = useId();
  const counterId = useId();
  const generator = usePrefsStore((s) => s.generator);
  const meta = useMeta();
  const max = meta?.limits.max_question_chars ?? 1000; // contract SendMessageRequest maxLength
  const length = value.trim().length;
  const tooLong = length > max;
  const disabled = busy || length === 0 || tooLong;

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
        <OptionsMenu disabled={busy} />
        <div className="flex min-w-0 flex-1 flex-col gap-0.5 pt-2">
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
            placeholder={busy ? "Đang xử lý câu hỏi trước, vui lòng chờ…" : placeholder}
            disabled={busy}
            rows={2}
            className="block w-full resize-none bg-transparent text-[19px] leading-[1.5] outline-none placeholder:text-placeholder"
          />
          <span className="flex flex-wrap items-center justify-end gap-x-3 pr-1 text-sm text-fg-muted italic">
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
      {meta && <p className="text-center text-[15px] text-fg-muted italic">{meta.texts.disclaimer}</p>}
    </div>
  );
}
