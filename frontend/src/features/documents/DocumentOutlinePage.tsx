import { ChevronLeft } from "lucide-react";
import { Link, Navigate, useParams } from "react-router";

import type { OutlineNode } from "@/api/types";
import { documents, outlines } from "@/dummy/data";

import { DocumentInfo } from "./DocumentInfo";

const LEVEL_WORD = { chapter: "Chương", section: "Mục", article: "Điều", clause: "Khoản", point: "Điểm" } as const;

function Node({ node, docId }: { node: OutlineNode; docId: string }) {
  const label = `${LEVEL_WORD[node.level]} ${node.number}. ${node.heading}`;
  if (node.level === "article") {
    return (
      <li>
        <Link
          to={`/documents/${docId}/${node.id}`}
          className="block rounded-control px-3 py-2 text-sm hover:bg-surface-2"
        >
          {label}
        </Link>
      </li>
    );
  }
  return (
    <li className="mt-2">
      <p className="px-3 py-1.5 text-sm font-semibold">{label}</p>
      <ul className="ml-3 border-l pl-2">
        {node.children.map((c) => (
          <Node key={c.id} node={c} docId={docId} />
        ))}
      </ul>
    </li>
  );
}

/** /documents/:docId — information card + table of contents (PRD_FRONTEND 9.9). */
export default function DocumentOutlinePage() {
  const { docId = "" } = useParams();
  const doc = documents.find((d) => d.doc_id === docId);
  if (!doc || !doc.has_full_text) return <Navigate to="/documents" replace />;
  const outline = outlines[docId];

  return (
    <div className="mx-auto max-w-[820px] p-4 sm:p-8">
      <Link to="/documents" className="mb-3 inline-flex min-h-11 items-center gap-1 text-sm text-fg-muted lg:hidden">
        <ChevronLeft aria-hidden="true" className="size-4" /> Danh sách văn bản
      </Link>
      <DocumentInfo doc={doc} />
      <h3 className="mt-6 mb-2 text-xs font-semibold tracking-[.06em] text-fg-muted">MỤC LỤC</h3>
      {outline ? (
        <ul className="rounded-card border bg-surface p-2">
          {outline.items.map((n) => (
            <Node key={n.id} node={n} docId={docId} />
          ))}
        </ul>
      ) : (
        <p className="rounded-card border bg-surface p-4 text-sm text-fg-muted">
          [Dummy] Mới có mục lục của NĐ 332/2026 (contract/examples/document_outline.json).
        </p>
      )}
    </div>
  );
}
