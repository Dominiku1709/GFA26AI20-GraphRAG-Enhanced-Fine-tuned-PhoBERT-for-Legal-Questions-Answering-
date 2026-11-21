import { Fragment, type ReactNode, useEffect, useState } from "react";

import type { Citation } from "@/api/types";
import { parseCitations } from "@/lib/citations";
import { cn } from "@/lib/utils";

import { cardDomId, shortLocation } from "./citation-utils";

/** Scroll to the card, move focus there (keyboard users follow), flash its outline once. */
function flash(el: HTMLElement, color: string) {
  el.scrollIntoView({
    behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
    block: "center",
  });
  el.focus({ preventScroll: true });
  el.animate([{ outlineColor: color }, { outlineColor: "transparent" }], { duration: 1200 });
}

function CitationChip({ messageId, citation, index }: { messageId: string; citation: Citation; index: number }) {
  const graph = citation.source === "graph";
  return (
    <button
      type="button"
      onClick={() => {
        const el = document.getElementById(cardDomId(messageId, index));
        if (el) flash(el, graph ? "var(--graph)" : "var(--accent)");
      }}
      aria-label={`Căn cứ ${index}: ${citation.location}`}
      className={cn(
        "mx-0.5 inline-block border px-2 py-px align-baseline text-[15px] leading-[1.35] whitespace-nowrap",
        graph ? "border-graph bg-graph-soft text-graph" : "border-accent bg-accent-soft text-accent",
      )}
    >
      <span className="font-semibold">{index}</span> · {shortLocation(citation)}
    </button>
  );
}

/** One line of text with its citation chips (IRAC rules, conditions, conclusion: PRD_FRONTEND 9.5.5). FD6: no HTML. */
export function CitedText({ messageId, text, citations }: { messageId: string; text: string; citations: Citation[] }) {
  const byId = new Map(citations.map((c) => [c.id, c]));
  return parseCitations(
    text,
    citations.map((c) => c.id),
  ).map((seg, i) => {
    if (seg.type === "text") return <Fragment key={i}>{seg.value}</Fragment>;
    const c = byId.get(seg.id);
    return c && <CitationChip key={i} messageId={messageId} citation={c} index={seg.index} />;
  });
}

// FD27: words appear one by one, ~14 a second, but a long answer never takes more than 12 s.
// Safe to tune by hand; the FD27 E2E test allows typing of up to ~25 s.
const MS_PER_WORD = 70;
const MAX_TYPING_MS = 12000;

/** How many of `total` words are shown: all of them unless typing, then a count growing with time. */
function useTypedCount(total: number, typing: boolean, onDone: () => void): number {
  const [shown, setShown] = useState(0);
  useEffect(() => {
    if (!typing) return;
    const ms = Math.max(1, Math.min(total * MS_PER_WORD, MAX_TYPING_MS));
    const start = performance.now();
    let frame = 0;
    const step = (now: number) => {
      const n = Math.ceil(total * Math.min(1, (now - start) / ms));
      setShown(n);
      if (n < total) frame = requestAnimationFrame(step);
      else onDone();
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [total, typing, onDone]);
  return typing ? shown : total;
}

/**
 * Answer text with citation chips; the disclaimer is shown on its own line (PRD_FRONTEND 9.5.2). FD6: no HTML.
 * `typing` (FD27): the already checked answer is revealed word by word; a click shows it all at once.
 */
export function AnswerContent({
  messageId,
  content,
  citations,
  disclaimer,
  typing = false,
  onTyped = () => {},
}: {
  messageId: string;
  content: string;
  citations: Citation[];
  disclaimer: string;
  typing?: boolean;
  onTyped?: () => void;
}) {
  const trimmed = content.trimEnd();
  const hasDisclaimer = disclaimer !== "" && trimmed.endsWith(disclaimer);
  const body = hasDisclaimer ? trimmed.slice(0, -disclaimer.length).trimEnd() : trimmed;
  const byId = new Map(citations.map((c) => [c.id, c]));
  const ids = citations.map((c) => c.id);

  // Each paragraph as a list of words, line breaks and chips: the units the typing reveals.
  const paragraphs: ReactNode[][] = body.split(/\n{2,}/).map((para) =>
    parseCitations(para, ids).flatMap((seg, i) => {
      if (seg.type === "cite") {
        const c = byId.get(seg.id);
        return c ? [<CitationChip key={i} messageId={messageId} citation={c} index={seg.index} />] : [];
      }
      return seg.value
        .split("\n")
        .flatMap((line, j) => [
          ...(j > 0 ? [<br key={`${i}-${j}`} />] : []),
          ...(line.match(/\S+\s*|\s+/g) ?? []).map((word, k) => <Fragment key={`${i}-${j}-${k}`}>{word}</Fragment>),
        ]);
    }),
  );
  const total = paragraphs.reduce((n, p) => n + p.length, 0);
  const visible = useTypedCount(total, typing, onTyped);
  const shown: ReactNode[][] = [];
  let start = 0;
  for (const units of paragraphs) {
    shown.push(units.slice(0, Math.max(0, visible - start)));
    start += units.length;
  }

  return (
    // The click only skips the animation; keyboard and screen reader users get the whole text via aria-busy.
    // eslint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/no-static-element-interactions
    <div className="text-[20px] leading-[1.75]" aria-busy={typing} onClick={typing ? onTyped : undefined}>
      {shown.map(
        (units, p) =>
          units.length > 0 && (
            <p key={p} className="mb-4 last:mb-0">
              {units}
            </p>
          ),
      )}
      {/* PRD 9.5.2 says 13 px, but 8.2 forbids body text < 14 px in EB Garamond; the mockup uses 15 px. */}
      {hasDisclaimer && !typing && <p className="mt-4 text-[15px] leading-normal text-fg-muted italic">{disclaimer}</p>}
    </div>
  );
}
