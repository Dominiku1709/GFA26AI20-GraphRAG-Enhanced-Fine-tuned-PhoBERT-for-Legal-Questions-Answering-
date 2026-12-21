import { ChevronLeft, Waypoints } from "lucide-react";
import { useCallback } from "react";
import { Link, Navigate, useLocation, useParams, useSearchParams } from "react-router";

import type { OutlineNode, Unit } from "@/api/types";
import { Ornament } from "@/components/brand/Ornament";
import { LoadError } from "@/features/system/LoadError";
import { cn } from "@/lib/utils";

import { DocumentFacts, PaperSkeleton } from "./DocumentInfo";
import { useDocuments, useOutline, useUnit, useUnits } from "./units";

interface FromState {
  from?: string;
  source?: "first_stage" | "graph";
}

function articlesOf(nodes: OutlineNode[]): OutlineNode[] {
  return nodes.flatMap((n) => (n.level === "article" ? [n] : articlesOf(n.children)));
}

/**
 * Own text of a clause/point. `Unit.text` also contains the sub-units (contract 8.7), and the contract has no
 * separate lead-in field, so for a unit with children only its first line is shown here (see FS1 log).
 */
function ownText(u: Unit): string {
  return u.children_ids.length > 0 ? (u.text.split("\n")[0] ?? "") : u.text;
}

interface ClauseProps {
  unit: Unit;
  units: Map<string, Unit>;
  highlighted: Set<string>;
  graph: boolean;
  /** Ref for the first highlighted unit: scrolls it into view once it is on screen. */
  reveal: (el: HTMLElement | null) => void;
}

function Clause({ unit, units, highlighted, graph, reveal }: ClauseProps) {
  const points = unit.children_ids.flatMap((id) => units.get(id) ?? []);
  const first = [...highlighted][0];
  const hl = highlighted.has(unit.id);
  const body = (
    <>
      <p>
        <strong>{unit.number}.</strong> {ownText(unit)}
      </p>
      {points.map((p) => (
        <p
          key={p.id}
          ref={p.id === first ? reveal : undefined}
          className={cn("scroll-mt-24 pl-7", highlighted.has(p.id) && (graph ? "bg-graph-soft" : "bg-accent-soft"))}
        >
          {p.number}) {p.text}
        </p>
      ))}
    </>
  );
  if (!hl) {
    return <div className="flex flex-col gap-1">{body}</div>;
  }
  return (
    <div
      ref={unit.id === first ? reveal : undefined}
      className={cn(
        "flex scroll-mt-24 flex-col gap-1.5 border px-5 py-4",
        graph ? "border-graph-border bg-graph-soft" : "border-accent-border bg-accent-soft",
      )}
    >
      <span
        className={cn(
          "inline-flex items-center gap-1.5 text-left text-[15px] font-semibold",
          graph ? "text-graph" : "text-accent",
        )}
      >
        {graph && <Waypoints aria-hidden="true" className="size-4" />}
        {graph ? "Được trích dẫn · từ đồ thị tri thức" : "Được trích dẫn · tìm trực tiếp"}
      </span>
      {body}
    </div>
  );
}

const NAV_BTN =
  "inline-flex min-h-11 items-center border border-fg px-[18px] text-[17px] font-semibold text-fg hover:bg-surface-2";

/** /documents/:docId/:unitId — full text of one article on the "paper page" (PRD_FRONTEND 9.9). */
export default function UnitReaderPage() {
  const { docId = "", unitId = "" } = useParams();
  const [params] = useSearchParams();
  const state = (useLocation().state ?? {}) as FromState;
  const documents = useDocuments();
  const unit = useUnit(unitId);
  const outline = useOutline(docId);
  const article = unit.data;
  // The whole article (clauses + points) is loaded before it is shown: no jumping, and the scroll to the
  // highlighted unit happens on the final layout.
  const clauses = useUnits(article?.children_ids ?? []);
  const points = useUnits(clauses.units.flatMap((k) => k.children_ids));
  const ready = !!article && clauses.done && points.done;
  const units = new Map([...clauses.units, ...points.units].map((u) => [u.id, u]));
  const highlighted = new Set((params.get("hl") ?? "").split(",").filter(Boolean));
  // "start", not "center": a long cited clause would push its label above the view (scroll-mt-24 keeps a margin).
  const reveal = useCallback((el: HTMLElement | null) => el?.scrollIntoView({ block: "start" }), []);

  if (documents.isPending) return <PaperSkeleton label="Đang tải điều luật" />;
  if (documents.isError) return <LoadError onRetry={() => void documents.refetch()} />;
  const doc = documents.data.find((d) => d.doc_id === docId);
  if (!doc) return <Navigate to="/documents" replace />;

  const siblings = articlesOf(outline.data?.items ?? []);
  const pos = siblings.findIndex((a) => a.id === unitId);
  const prev = pos > 0 ? siblings[pos - 1] : undefined;
  const next = pos >= 0 ? siblings[pos + 1] : undefined;

  return (
    <div className="px-3 py-6 sm:px-9 sm:py-8">
      <Link
        to={`/documents/${docId}`}
        className="mb-3 inline-flex min-h-11 items-center gap-1 text-base text-fg-muted lg:hidden"
      >
        <ChevronLeft aria-hidden="true" className="size-4" /> Mục lục {doc.short_title}
      </Link>
      <article className="frame-inner mx-auto flex max-w-[820px] flex-col gap-[22px] bg-surface px-5 py-8 shadow-[var(--shadow)] [outline-offset:-10px] sm:px-12 sm:pt-10 sm:pb-9">
        <nav aria-label="Vị trí" className="text-[15px] text-fg-muted italic">
          <ol className="flex flex-wrap gap-1.5">
            <li>
              <Link to={`/documents/${docId}`} className="text-accent hover:text-accent-hover">
                {doc.short_title}
              </Link>
            </li>
            {article?.path.map((p) => (
              <li key={p} className="before:mr-1.5 before:content-['›']">
                {p}
              </li>
            ))}
            {article && <li className="text-fg before:mr-1.5 before:content-['›']">Điều {article.number}</li>}
          </ol>
        </nav>

        <DocumentFacts doc={doc} />

        {(unit.isPending || (article && !ready)) && <PaperSkeleton label="Đang tải điều luật" />}
        {unit.isError && <LoadError onRetry={() => void unit.refetch()} />}
        {article && ready && (
          <>
            <div className="flex flex-col items-center gap-2.5 text-center">
              <h2 className="font-display text-[28px] leading-[1.2] font-bold sm:text-[34px]">
                Điều {article.number}. {article.heading}
              </h2>
              <Ornament />
            </div>
            <div className="flex flex-col gap-3.5 text-lg leading-[1.8] hyphens-auto sm:text-justify">
              {clauses.units.map((k) => (
                <Clause
                  key={k.id}
                  unit={k}
                  units={units}
                  highlighted={highlighted}
                  graph={state.source === "graph"}
                  reveal={reveal}
                />
              ))}
            </div>
          </>
        )}

        <div className="flex flex-wrap justify-between gap-3 border-t pt-5">
          {prev ? (
            <Link to={`/documents/${docId}/${prev.id}`} className={NAV_BTN}>
              ‹ Điều trước
            </Link>
          ) : (
            <span />
          )}
          {state.from && (
            <Link
              to={state.from}
              className="frame-outer inline-flex min-h-11 items-center bg-accent-solid px-5 text-[17px] font-semibold text-accent-solid-fg hover:brightness-110"
            >
              Quay lại câu trả lời
            </Link>
          )}
          {next ? (
            <Link to={`/documents/${docId}/${next.id}`} className={NAV_BTN}>
              Điều sau ›
            </Link>
          ) : (
            <span />
          )}
        </div>
      </article>
    </div>
  );
}
