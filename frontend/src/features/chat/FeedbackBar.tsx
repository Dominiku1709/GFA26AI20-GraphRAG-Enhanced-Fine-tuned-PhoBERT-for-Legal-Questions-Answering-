import { Copy, ThumbsDown, ThumbsUp } from "lucide-react";
import { useCallback, useId, useState } from "react";
import { useSearchParams } from "react-router";
import { toast } from "sonner";

import type { AssistantMessage } from "@/api/types";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { citationsToText } from "@/lib/citations";
import { cn } from "@/lib/utils";

import { rateAnswer } from "./api";

const ICON = "flex size-11 items-center justify-center text-fg-muted hover:bg-surface-2 hover:text-fg";
const NOTE_MAX = 500;

/** PRD_FRONTEND 9.5.4. The score comes from the cached message, which `rateAnswer` updates optimistically. */
export function FeedbackBar({ message }: { message: AssistantMessage }) {
  const score = message.feedback?.score ?? null;
  const [noteOpen, setNoteOpen] = useState(false);
  const [note, setNote] = useState("");
  const noteId = useId();
  const [, setParams] = useSearchParams();
  // The panel opens under the last answer, often behind the composer: bring it into view once.
  const reveal = useCallback((el: HTMLFormElement | null) => el?.scrollIntoView({ block: "nearest" }), []);

  const thumbsDown = () => {
    void rateAnswer(message, score === -1 ? null : -1);
    setNoteOpen(score !== -1);
  };
  const sendNote = () => {
    void rateAnswer(message, -1, note.trim() || null);
    setNoteOpen(false);
  };
  const copy = () =>
    navigator.clipboard
      .writeText(citationsToText(message.content ?? "", message.citations))
      .then(() => toast("Đã sao chép"))
      .catch(() => toast("Không sao chép được. Hãy chọn và sao chép thủ công."));

  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-0.5">
        <button
          type="button"
          aria-label="Câu trả lời hữu ích"
          aria-pressed={score === 1}
          onClick={() => {
            void rateAnswer(message, score === 1 ? null : 1);
            setNoteOpen(false);
          }}
          className={cn(ICON, score === 1 && "bg-accent-soft text-accent")}
        >
          <ThumbsUp aria-hidden="true" className="size-[18px]" strokeWidth={1.6} />
        </button>
        <button
          type="button"
          aria-label="Câu trả lời chưa tốt"
          aria-pressed={score === -1}
          aria-expanded={noteOpen}
          aria-controls={noteId}
          onClick={thumbsDown}
          className={cn(ICON, score === -1 && "bg-danger-soft text-danger")}
        >
          <ThumbsDown aria-hidden="true" className="size-[18px]" strokeWidth={1.6} />
        </button>
        <button type="button" aria-label="Sao chép câu trả lời" title="Sao chép" onClick={copy} className={ICON}>
          <Copy aria-hidden="true" className="size-[18px]" strokeWidth={1.6} />
        </button>
        {message.status !== "chitchat" && ( // small talk has no debug (contract 5.1)
          <button
            type="button"
            onClick={() =>
              setParams((p) => {
                p.set("debug", message.id);
                return p;
              })
            }
            className="ml-2 inline-flex min-h-11 items-center border border-gold px-4 text-base font-semibold text-fg hover:bg-surface-2"
          >
            Chi tiết kỹ thuật
          </button>
        )}
      </div>

      {/* PRD says a popover; an inline panel does the same job without a floating layer on phones. */}
      {noteOpen && (
        <form
          ref={reveal}
          id={noteId}
          onSubmit={(e) => {
            e.preventDefault();
            sendNote();
          }}
          className="flex max-w-[540px] flex-col gap-2 border bg-surface px-4 py-3"
        >
          <label htmlFor={`${noteId}-text`} className="text-base font-semibold">
            Góp ý thêm (không bắt buộc)
          </label>
          <Textarea
            id={`${noteId}-text`}
            value={note}
            maxLength={NOTE_MAX}
            onChange={(e) => setNote(e.target.value)}
            className="min-h-20 rounded-none"
          />
          <div className="flex items-center gap-2">
            <span className="mr-auto text-sm text-fg-muted">
              {note.length}/{NOTE_MAX}
            </span>
            <Button type="button" variant="ghost" size="sm" onClick={() => setNoteOpen(false)}>
              Bỏ qua
            </Button>
            <Button type="submit" size="sm">
              Gửi
            </Button>
          </div>
        </form>
      )}
    </div>
  );
}
