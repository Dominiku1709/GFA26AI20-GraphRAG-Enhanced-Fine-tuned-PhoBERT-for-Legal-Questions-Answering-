import { ChevronLeft } from "lucide-react";
import { Link, Navigate, useParams } from "react-router";

import type { OutlineNode } from "@/api/types";
import { Ornament } from "@/components/brand/Ornament";
import { Skeleton } from "@/components/ui/skeleton";
import { LoadError } from "@/features/system/LoadError";

import { DocumentInfo, PaperSkeleton } from "./DocumentInfo";
import { useDocuments, useOutline } from "./units";

const LEVEL_WORD = { chapter: "Chương", section: "Mục", article: "Điều", clause: "Khoản", point: "Điểm" } as const;

function Node({ node, docId }: { node: OutlineNode; docId: string }) {
  if (node.level === "article") {
    return (
      <li>
        <Link
          to={`/documents/${docId}/${node.id}`}
          className="flex min-h-11 items-baseline gap-2 px-3 py-2 text-[17px] hover:bg-surface-2"
        >
          <span className="shrink-0 font-semibold text-accent">Điều {node.number}.</span>
          <span>{node.heading}</span>
        </Link>
      </li>
    );
  }
  return (
    <li className="mt-3 first:mt-0">
      <p className="px-3 py-1.5 font-display text-xl font-bold">
        {LEVEL_WORD[node.level]} {node.number}. <span className="font-semibold">{node.heading}</span>
      </p>
      <ul className="ml-3 border-l border-gold pl-2">
        {node.children.map((c) => (
          <Node key={c.id} node={c} docId={docId} />
        ))}
      </ul>
    </li>
  );
}

/** /documents/:docId — information + table of contents (PRD_FRONTEND 9.9), on the "paper page". */
export default function DocumentOutlinePage() {
  const { docId = "" } = useParams();
  const documents = useDocuments();
  const outline = useOutline(docId);
  if (documents.isPending) return <PaperSkeleton label="Đang tải văn bản" />;
  if (documents.isError) return <LoadError onRetry={() => void documents.refetch()} />;
  const doc = documents.data.find((d) => d.doc_id === docId);
  if (!doc || !doc.has_full_text) return <Navigate to="/documents" replace />;

  return (
    <div className="px-3 py-6 sm:px-9 sm:py-8">
      <Link to="/documents" className="mb-3 inline-flex min-h-11 items-center gap-1 text-base text-fg-muted lg:hidden">
        <ChevronLeft aria-hidden="true" className="size-4" /> Danh sách văn bản
      </Link>
      <article className="frame-inner mx-auto flex max-w-[820px] flex-col gap-6 bg-surface px-6 py-8 shadow-[var(--shadow)] [outline-offset:-10px] sm:px-12 sm:py-10">
        <DocumentInfo doc={doc} />
        <div className="flex flex-col items-center gap-2.5">
          <h3 className="font-display text-[26px] font-bold">Mục lục</h3>
          <Ornament />
        </div>
        {outline.isPending && <Skeleton className="h-64 w-full" />}
        {outline.isError && <LoadError onRetry={() => void outline.refetch()} />}
        {outline.data && (
          <ul>
            {outline.data.items.map((n) => (
              <Node key={n.id} node={n} docId={docId} />
            ))}
          </ul>
        )}
      </article>
    </div>
  );
}
