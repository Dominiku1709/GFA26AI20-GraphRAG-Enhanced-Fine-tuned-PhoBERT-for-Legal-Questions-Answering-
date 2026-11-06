import { ArrowLeft, ChevronLeft, ChevronRight } from "lucide-react";
import { useEffect } from "react";
import { Link, Navigate, useLocation, useParams, useSearchParams } from "react-router";

import type { OutlineNode, Unit } from "@/api/types";
import { Button } from "@/components/ui/button";
import { documents, getUnit, outlines } from "@/dummy/data";
import { cn } from "@/lib/utils";

import { DocumentInfo } from "./DocumentInfo";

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

function Clause({ unit, highlighted, graph }: { unit: Unit; highlighted: Set<string>; graph: boolean }) {
  const hl = highlighted.has(unit.id);
  return (
    <li
      id={`u-${unit.id}`}
      className={cn(
        "scroll-mt-24 rounded-card p-3 sm:p-4",
        hl && (graph ? "border border-graph-border bg-graph-soft" : "bg-accent-soft"),
      )}
    >
      {hl && (
        <p className={cn("mb-1.5 text-xs font-semibold", graph ? "text-graph" : "text-accent")}>
          {graph ? "Được trích dẫn · từ đồ thị tri thức" : "Được trích dẫn · tìm trực tiếp"}
        </p>
      )}
      <p className="leading-[1.75]">
        <strong className="font-semibold">{unit.number}.</strong> {ownText(unit)}
      </p>
      {unit.children_ids.length > 0 && (
        <ul className="mt-1.5 space-y-1.5 pl-6">
          {unit.children_ids.map((id) => {
            const p = getUnit(id);
            return (
              p && (
                <li
                  key={id}
                  className={cn("leading-[1.75]", highlighted.has(id) && "rounded-control bg-accent-soft px-2")}
                >
                  {p.number}) {p.text}
                </li>
              )
            );
          })}
        </ul>
      )}
    </li>
  );
}

/** /documents/:docId/:unitId — full text of one article (PRD_FRONTEND 9.9). */
export default function UnitReaderPage() {
  const { docId = "", unitId = "" } = useParams();
  const [params] = useSearchParams();
  const state = (useLocation().state ?? {}) as FromState;
  const doc = documents.find((d) => d.doc_id === docId);
  const article = getUnit(unitId);
  const highlighted = new Set((params.get("hl") ?? "").split(",").filter(Boolean));
  const firstHl = [...highlighted][0];

  useEffect(() => {
    if (firstHl) document.getElementById(`u-${firstHl}`)?.scrollIntoView({ block: "center" });
  }, [firstHl, unitId]);

  if (!doc) return <Navigate to="/documents" replace />;

  const siblings = articlesOf(outlines[docId]?.items ?? []);
  const pos = siblings.findIndex((a) => a.id === unitId);
  const prev = pos > 0 ? siblings[pos - 1] : undefined;
  const next = pos >= 0 ? siblings[pos + 1] : undefined;

  return (
    <div className="mx-auto max-w-[820px] p-4 sm:p-8">
      <nav aria-label="Đường dẫn" className="mb-3 text-[13px] text-fg-muted">
        <ol className="flex flex-wrap items-center gap-1">
          <li>
            <Link to={`/documents/${docId}`} className="hover:text-fg hover:underline">
              {doc.short_title}
            </Link>
          </li>
          {article?.path.slice(0, -1).map((p) => (
            <li key={p} className="before:mr-1 before:content-['›']">
              {p}
            </li>
          ))}
          {article && <li className="font-medium text-fg-2 before:mr-1 before:content-['›']">Điều {article.number}</li>}
        </ol>
      </nav>

      <DocumentInfo doc={doc} compact />

      {article ? (
        <>
          <h2 className="mt-6 text-xl leading-snug font-bold sm:text-[24px]">
            Điều {article.number}. {article.heading}
          </h2>
          <ol className="mt-4 space-y-2">
            {article.children_ids.map((id) => {
              const k = getUnit(id);
              return k && <Clause key={id} unit={k} highlighted={highlighted} graph={state.source === "graph"} />;
            })}
          </ol>
        </>
      ) : (
        <p className="mt-6 rounded-card border bg-surface p-4 text-sm text-fg-muted">
          [Dummy] Mới có nguyên văn Điều 9 NĐ 332/2026.
        </p>
      )}

      <div className="mt-8 flex flex-wrap items-center gap-2 border-t pt-4">
        {prev ? (
          <Button asChild variant="ghost">
            <Link to={`/documents/${docId}/${prev.id}`}>
              <ChevronLeft aria-hidden="true" /> Điều trước
            </Link>
          </Button>
        ) : (
          <span />
        )}
        <span className="flex-1" />
        {state.from && (
          <Button asChild variant="primary">
            <Link to={state.from}>
              <ArrowLeft aria-hidden="true" /> Quay lại câu trả lời
            </Link>
          </Button>
        )}
        {next && (
          <Button asChild variant="ghost">
            <Link to={`/documents/${docId}/${next.id}`}>
              Điều sau <ChevronRight aria-hidden="true" />
            </Link>
          </Button>
        )}
      </div>
    </div>
  );
}
