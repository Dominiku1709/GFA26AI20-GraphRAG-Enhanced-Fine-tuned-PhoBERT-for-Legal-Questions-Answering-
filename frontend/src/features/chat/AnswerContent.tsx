import { Fragment } from "react";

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

/** Answer text with citation chips; the disclaimer is shown on its own line (PRD_FRONTEND 9.5.2). FD6: no HTML. */
export function AnswerContent({
  messageId,
  content,
  citations,
  disclaimer,
}: {
  messageId: string;
  content: string;
  citations: Citation[];
  disclaimer: string;
}) {
  const trimmed = content.trimEnd();
  const hasDisclaimer = disclaimer !== "" && trimmed.endsWith(disclaimer);
  const body = hasDisclaimer ? trimmed.slice(0, -disclaimer.length).trimEnd() : trimmed;
  const byId = new Map(citations.map((c) => [c.id, c]));
  const ids = citations.map((c) => c.id);

  return (
    <div className="text-[20px] leading-[1.75]">
      {body.split(/\n{2,}/).map((para, p) => (
        <p key={p} className="mb-4 last:mb-0">
          {parseCitations(para, ids).map((seg, i) => {
            if (seg.type === "cite") {
              const c = byId.get(seg.id);
              return c && <CitationChip key={i} messageId={messageId} citation={c} index={seg.index} />;
            }
            return seg.value.split("\n").map((line, j) => (
              <Fragment key={`${i}-${j}`}>
                {j > 0 && <br />}
                {line}
              </Fragment>
            ));
          })}
        </p>
      ))}
      {/* PRD 9.5.2 says 13 px, but 8.2 forbids body text < 14 px in EB Garamond; the mockup uses 15 px. */}
      {hasDisclaimer && <p className="mt-4 text-[15px] leading-normal text-fg-muted italic">{disclaimer}</p>}
    </div>
  );
}
