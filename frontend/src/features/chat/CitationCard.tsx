import { ArrowRight, Waypoints } from "lucide-react";
import { useId, useState } from "react";
import { Link, useLocation } from "react-router";

import type { Citation } from "@/api/types";
import { articleOf, locate } from "@/dummy/data";
import { formatDate } from "@/lib/format";
import { SOURCE_LABELS } from "@/lib/labels";
import { reasonSentence } from "@/lib/reason";
import { cn } from "@/lib/utils";

import { cardDomId } from "./citation-utils";

/** PRD_FRONTEND 9.5.2. Graph cards: orange border + text label + icon + reason (colour is never the only cue). */
export function CitationCard({ messageId, citation, index }: { messageId: string; citation: Citation; index: number }) {
  const [expanded, setExpanded] = useState(false);
  const textId = useId();
  const location = useLocation();
  const graph = citation.source === "graph";
  const article = articleOf(citation.id);

  return (
    <li
      id={cardDomId(messageId, index)}
      className={cn(
        "rounded-card border bg-surface p-3.5 outline-2 outline-offset-2 outline-transparent",
        graph ? "border-graph-border" : "border-border",
      )}
    >
      <div className="flex flex-wrap items-center gap-2">
        <span
          aria-hidden="true"
          className={cn(
            "flex size-6 items-center justify-center rounded-[7px] font-mono text-xs font-medium",
            graph ? "bg-graph-soft text-graph" : "bg-accent-soft text-accent",
          )}
        >
          {index}
        </span>
        <span className="text-sm font-semibold">{citation.location}</span>
        {graph ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-graph-soft px-2 py-0.5 text-xs font-semibold text-graph">
            <Waypoints aria-hidden="true" className="size-3.5" />
            {SOURCE_LABELS.card.graph}
          </span>
        ) : (
          <span className="rounded-full bg-neutral-chip px-2 py-0.5 text-xs font-semibold text-fg-2">
            {SOURCE_LABELS.card.first_stage}
          </span>
        )}
        {citation.status === "in_force" ? (
          <span className="text-xs font-medium text-success">
            Còn hiệu lực{citation.effective_from ? ` · từ ${formatDate(citation.effective_from)}` : ""}
          </span>
        ) : (
          <span className="text-xs font-medium text-danger">Hết hiệu lực</span>
        )}
      </div>

      {graph && citation.reason && (
        <p className="mt-2 text-[13px] font-medium text-graph">{reasonSentence(citation.reason, locate)}</p>
      )}

      <p
        id={textId}
        className={cn("mt-2 text-sm leading-relaxed whitespace-pre-line text-fg-2", !expanded && "line-clamp-3")}
      >
        {citation.text}
      </p>
      <div className="mt-1 flex flex-wrap items-center justify-between gap-2">
        <button
          type="button"
          aria-expanded={expanded}
          aria-controls={textId}
          onClick={() => setExpanded((v) => !v)}
          className="min-h-11 text-[13px] font-medium text-fg-muted hover:text-fg"
        >
          {expanded ? "Thu gọn" : "Xem thêm"}
        </button>
        {article && (
          <Link
            to={`/documents/${citation.document_id}/${article.id}?hl=${encodeURIComponent(citation.id)}`}
            state={{ from: `${location.pathname}${location.search}`, source: citation.source }}
            className="inline-flex min-h-11 items-center gap-1 text-[13px] font-semibold text-accent hover:underline"
          >
            Xem toàn văn Điều {article.number}
            <ArrowRight aria-hidden="true" className="size-3.5" />
          </Link>
        )}
      </div>
    </li>
  );
}
