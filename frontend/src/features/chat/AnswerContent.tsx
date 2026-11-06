import { Fragment } from "react";

import type { Citation } from "@/api/types";
import { parseCitations } from "@/lib/citations";
import { cn } from "@/lib/utils";

import { cardDomId, shortLocation } from "./citation-utils";

function flash(el: HTMLElement) {
  el.scrollIntoView({
    behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
    block: "center",
  });
  el.animate([{ outlineColor: "var(--accent)" }, { outlineColor: "transparent" }], { duration: 1200 });
}

function CitationChip({ messageId, citation, index }: { messageId: string; citation: Citation; index: number }) {
  const graph = citation.source === "graph";
  return (
    <button
      type="button"
      onClick={() => {
        const el = document.getElementById(cardDomId(messageId, index));
        if (el) flash(el);
      }}
      aria-label={`Căn cứ ${index}: ${citation.location}`}
      className={cn(
        "mx-0.5 inline-flex items-center rounded-full px-2 py-px align-baseline font-mono text-[12.5px] font-medium",
        graph ? "bg-graph-soft text-graph" : "bg-accent-soft text-accent",
      )}
    >
      {index} · {shortLocation(citation)}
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
    <div className="text-[15px] leading-[1.75]">
      {body.split(/\n{2,}/).map((para, p) => (
        <p key={p} className="mb-3 last:mb-0">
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
      {hasDisclaimer && <p className="mt-3 text-[13px] text-fg-muted">{disclaimer}</p>}
    </div>
  );
}
