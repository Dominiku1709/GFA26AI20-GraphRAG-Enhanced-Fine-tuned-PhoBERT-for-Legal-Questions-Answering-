import { Waypoints } from "lucide-react";
import { useId, useState } from "react";
import { Link, useLocation } from "react-router";

import type { Citation } from "@/api/types";
import { useArticleOf, useUnit } from "@/features/documents/units";
import { formatDate } from "@/lib/format";
import { SOURCE_LABELS } from "@/lib/labels";
import { reasonSentence } from "@/lib/reason";
import { cn } from "@/lib/utils";

import { cardDomId } from "./citation-utils";

/**
 * PRD_FRONTEND 9.5.2 + 8.2 card style: 3 px top border (burgundy, or teal for graph cards).
 * Graph cards: teal border + text label + icon + reason (colour is never the only cue).
 */
export function CitationCard({
  messageId,
  citation,
  index,
  enterDelay,
}: {
  messageId: string;
  citation: Citation;
  index: number;
  /** FD43: ms before this card fades in; undefined ⇒ shown at once. */
  enterDelay?: number;
}) {
  const [expanded, setExpanded] = useState(false);
  const textId = useId();
  const location = useLocation();
  const graph = citation.source === "graph";
  const { data: article } = useArticleOf(citation.id);
  const reason = graph ? citation.reason : null;
  // Units named in the reason sentence; the raw id shows until they load (PRD_FRONTEND 9.5.2).
  const { data: seed } = useUnit(reason?.seed);
  const { data: via } = useUnit(reason && reason.direction !== "concept" ? reason.via : null);
  const known = new Map([[citation.id, citation.location]]);
  for (const unit of [seed, via]) if (unit) known.set(unit.id, unit.location);

  return (
    <li
      id={cardDomId(messageId, index)}
      tabIndex={-1}
      style={enterDelay === undefined ? undefined : { animationDelay: `${enterDelay}ms` }}
      className={cn(
        "flex flex-col gap-2 border border-t-[3px] bg-surface px-5 pt-4 pb-3.5 outline-2 outline-offset-2 outline-transparent",
        graph ? "border-graph-border border-t-graph" : "border-border border-t-accent",
        enterDelay !== undefined && "card-enter",
      )}
    >
      <div className="flex flex-wrap items-center gap-x-2.5 gap-y-2">
        <span
          aria-hidden="true"
          className={cn(
            "flex size-[26px] items-center justify-center border text-[15px] font-bold",
            graph ? "border-graph bg-graph-soft text-graph" : "border-accent bg-accent-soft text-accent",
          )}
        >
          {index}
        </span>
        <span className="font-display text-[21px] font-bold">{citation.location}</span>
        {graph ? (
          <span className="inline-flex items-center gap-1.5 border border-graph-border bg-graph-soft px-2.5 py-px text-sm font-semibold text-graph">
            <Waypoints aria-hidden="true" className="size-3.5" />
            {SOURCE_LABELS.card.graph}
          </span>
        ) : (
          <span className="border px-2.5 py-px text-sm text-fg-muted italic">
            {SOURCE_LABELS.card[citation.source]}
          </span>
        )}
        {citation.status === "in_force" ? (
          <span className="text-sm text-success">
            Còn hiệu lực{citation.effective_from ? ` · từ ${formatDate(citation.effective_from)}` : ""}
          </span>
        ) : (
          <span className="text-sm text-danger">Hết hiệu lực</span>
        )}
      </div>

      {reason && <p className="text-[15px] text-graph italic">{reasonSentence(reason, (id) => known.get(id))}</p>}

      <p
        id={textId}
        className={cn("text-[17px] leading-[1.6] whitespace-pre-line text-fg-2 italic", !expanded && "line-clamp-3")}
      >
        {citation.text}
      </p>
      <div className="flex flex-wrap items-center gap-x-5">
        <button
          type="button"
          aria-expanded={expanded}
          aria-controls={textId}
          onClick={() => setExpanded((v) => !v)}
          className="min-h-11 text-base text-fg-muted italic hover:text-fg"
        >
          {expanded ? "Thu gọn" : "Xem thêm"}
        </button>
        {article && (
          <Link
            to={`/documents/${citation.document_id}/${article.id}?hl=${encodeURIComponent(citation.id)}`}
            state={{ from: `${location.pathname}${location.search}`, source: citation.source }}
            className="inline-flex min-h-11 items-center text-base font-semibold text-accent underline underline-offset-2 hover:text-accent-hover"
          >
            Xem toàn văn Điều {article.number} →
          </Link>
        )}
      </div>
    </li>
  );
}
