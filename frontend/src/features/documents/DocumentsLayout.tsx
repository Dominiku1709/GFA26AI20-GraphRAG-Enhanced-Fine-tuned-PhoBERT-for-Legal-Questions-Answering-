import { Search } from "lucide-react";
import { useState } from "react";
import { Link, Outlet, useParams } from "react-router";

import type { Document, DocumentLayer } from "@/api/types";
import { TopBar } from "@/components/layout/TopBar";
import { documents } from "@/dummy/data";
import { formatDate } from "@/lib/format";
import { LAYER_LABELS } from "@/lib/labels";
import { cn } from "@/lib/utils";

const LAYERS: DocumentLayer[] = ["core", "supplementary", "historical"];

/** Lowercase, no diacritics (đ → d), for the client-side filter. */
const fold = (s: string) =>
  s
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase();

function DocItem({ doc, active }: { doc: Document; active: boolean }) {
  const body = (
    <>
      <span className="block text-sm font-semibold">{doc.short_title}</span>
      <span className="block text-xs text-fg-muted">
        {doc.number}
        {doc.effective_from && ` · hiệu lực ${formatDate(doc.effective_from)}`}
      </span>
      {!doc.has_full_text && <span className="mt-0.5 block text-xs font-semibold text-danger">Hết hiệu lực</span>}
    </>
  );
  if (!doc.has_full_text) return <div className="rounded-control px-3 py-2.5">{body}</div>;
  return (
    <Link
      to={`/documents/${doc.doc_id}`}
      aria-current={active ? "page" : undefined}
      className={cn("block rounded-control px-3 py-2.5", active ? "bg-accent-soft" : "hover:bg-surface-2")}
    >
      {body}
    </Link>
  );
}

function DocumentList({ activeId }: { activeId?: string }) {
  const [q, setQ] = useState("");
  const needle = fold(q.trim());
  const shown = documents.filter(
    (d) => !needle || [d.short_title, d.number, d.title].some((f) => fold(f).includes(needle)),
  );

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="p-4 pb-2">
        <h2 className="text-2xl font-bold">Văn bản pháp luật</h2>
        <label className="mt-3 flex h-11 items-center gap-2 rounded-control border border-input-border bg-surface px-3">
          <Search aria-hidden="true" className="size-4 text-fg-muted" />
          <span className="sr-only">Tìm văn bản</span>
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Tìm theo tên hoặc số hiệu…"
            className="min-w-0 flex-1 bg-transparent text-sm outline-none placeholder:text-placeholder"
          />
        </label>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-2 pb-4">
        {LAYERS.map((layer) => {
          const items = shown.filter((d) => d.layer === layer);
          if (items.length === 0) return null;
          return (
            <section key={layer} aria-label={LAYER_LABELS[layer]} className="mt-3">
              <h3 className="px-3 pb-1 text-xs font-semibold tracking-[.06em] text-fg-muted">{LAYER_LABELS[layer]}</h3>
              <ul>
                {items.map((d) => (
                  <li key={d.doc_id}>
                    <DocItem doc={d} active={d.doc_id === activeId} />
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
        {shown.length === 0 && <p className="px-3 py-6 text-sm text-fg-muted">Không có văn bản phù hợp.</p>}
      </div>
    </div>
  );
}

/** PRD_FRONTEND 9.9: list column (320 px) + content; below 1024 px the list is its own screen. Lazy-loaded. */
export default function DocumentsLayout() {
  const { docId } = useParams();
  return (
    <>
      <TopBar title="Tra cứu văn bản" />
      <div className="flex min-h-0 flex-1">
        <div
          className={cn(
            "min-h-0 flex-col border-r bg-surface lg:flex lg:w-80 lg:shrink-0",
            docId ? "hidden" : "flex flex-1",
          )}
        >
          <DocumentList activeId={docId} />
        </div>
        <div className={cn("min-h-0 flex-1 overflow-y-auto", !docId && "hidden lg:block")}>
          <Outlet />
        </div>
      </div>
    </>
  );
}

export function DocumentsIndex() {
  return <p className="p-8 text-sm text-fg-muted">Chọn một văn bản ở danh sách bên trái để xem mục lục.</p>;
}
