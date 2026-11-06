import { ArrowUp } from "lucide-react";
import { useId, useLayoutEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";

import type { Generator } from "@/api/types";
import { Checkbox } from "@/components/ui/checkbox";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { meta } from "@/dummy/data";
import { cn } from "@/lib/utils";
import { usePrefsStore } from "@/stores/prefs";

const LINE_PX = 24;

/** PRD_FRONTEND 9.6. `busy` = a question of this conversation is still being processed. */
export function Composer({
  placeholder,
  busy = false,
  onSubmit,
}: {
  placeholder: string;
  busy?: boolean;
  onSubmit?: (content: string) => void;
}) {
  const [value, setValue] = useState("");
  const ref = useRef<HTMLTextAreaElement>(null);
  const debugId = useId();
  const counterId = useId();
  const { generator, debugMode, setGenerator, setDebugMode } = usePrefsStore();
  const max = meta.limits.max_question_chars;
  const length = value.trim().length;
  const tooLong = length > max;
  const disabled = busy || length === 0 || tooLong;

  // Auto-grow between 2 and 8 lines.
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(Math.max(el.scrollHeight, 2 * LINE_PX + 16), 8 * LINE_PX + 16)}px`;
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
    <div className="shrink-0 px-4 pt-2 pb-3 lg:px-8">
      <form
        onSubmit={submit}
        className={cn(
          "mx-auto max-w-[860px] rounded-composer border border-border-strong bg-surface p-3 shadow-[var(--shadow-composer)]",
          busy && "opacity-70",
        )}
      >
        <textarea
          ref={ref}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={onKeyDown}
          aria-label="Câu hỏi"
          aria-describedby={counterId}
          placeholder={busy ? "Đang xử lý câu hỏi trước, vui lòng chờ…" : placeholder}
          disabled={busy}
          rows={2}
          className="block w-full resize-none bg-transparent px-1 text-[15px] leading-6 outline-none placeholder:text-placeholder"
        />
        <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-2">
          <ToggleGroup
            type="single"
            value={generator}
            onValueChange={(v) => v && setGenerator(v as Generator)}
            aria-label="Bộ sinh câu trả lời"
            className="rounded-control bg-surface-2 p-1"
          >
            <ToggleGroupItem
              value="llm"
              className="h-9 rounded-[8px] px-3 text-[13px] data-[state=on]:bg-surface data-[state=on]:shadow-sm"
            >
              Mô hình ngôn ngữ
            </ToggleGroupItem>
            <ToggleGroupItem
              value="extractive"
              className="h-9 rounded-[8px] px-3 text-[13px] data-[state=on]:bg-surface data-[state=on]:shadow-sm"
            >
              Trích nguyên văn
            </ToggleGroupItem>
          </ToggleGroup>
          <label htmlFor={debugId} className="flex min-h-11 cursor-pointer items-center gap-2 text-[13px] text-fg-2">
            <Checkbox id={debugId} checked={debugMode} onCheckedChange={(c) => setDebugMode(c === true)} />
            Chế độ kỹ thuật
          </label>
          <span className="flex-1" />
          <span
            id={counterId}
            className={cn("text-xs tabular-nums", tooLong ? "font-semibold text-danger" : "text-fg-muted")}
          >
            {length} / {max} ký tự
          </span>
          <button
            type="submit"
            aria-label="Gửi câu hỏi"
            disabled={disabled}
            className="flex size-11 items-center justify-center rounded-full bg-accent-solid text-accent-solid-fg disabled:bg-disabled disabled:text-disabled-fg"
          >
            <ArrowUp aria-hidden="true" className="size-5" />
          </button>
        </div>
      </form>
      <p className="mx-auto mt-2 max-w-[860px] text-center text-xs text-fg-muted">{meta.texts.disclaimer}</p>
    </div>
  );
}
