import { Search } from "lucide-react";
import { useState } from "react";
import { Link, Outlet, useParams } from "react-router";

import type { Document, DocumentLayer } from "@/api/types";
import { TopBar } from "@/components/layout/TopBar";
import { Skeleton } from "@/components/ui/skeleton";
import { LoadError } from "@/features/system/LoadError";
import { formatDate, formatLongDate } from "@/lib/format";
import { LAYER_LABELS } from "@/lib/labels";
import { cn } from "@/lib/utils";

import { useDocuments } from "./units";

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
      <span className="block text-[17px] font-semibold">{doc.short_title}</span>
      <span className="block text-[15px] text-fg-muted italic">
        {doc.number}
        {doc.effective_from && ` · hiệu lực ${formatDate(doc.effective_from)}`}
      </span>
      {!doc.has_full_text && (
        <span className="mt-0.5 block text-sm font-semibold text-danger not-italic">Hết hiệu lực</span>
      )}
    </>
  );
  if (!doc.has_full_text) return <div className="border border-transparent px-2.5 py-2">{body}</div>;
  return (
    <Link
      to={`/documents/${doc.doc_id}`}
      aria-current={active ? "page" : undefined}
      className={cn(
        "block border px-2.5 py-2",
        active ? "border-gold bg-surface text-accent" : "border-transparent hover:bg-surface",
      )}
    >
      {body}
    </Link>
  );
}

function DocumentList({ activeId }: { activeId?: string }) {
  const [q, setQ] = useState("");
  const documents = useDocuments();
  const needle = fold(q.trim());
  const shown = (documents.data ?? []).filter(
    (d) => !needle || [d.short_title, d.number, d.title].some((f) => fold(f).includes(needle)),
  );

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex flex-col gap-4 px-4 pt-[26px] pb-2">
        <h2 className="px-2 font-display text-[32px] font-semibold">Tra cứu văn bản</h2>
        <label className="flex min-h-12 items-center gap-2.5 border border-input-border bg-surface px-3.5 text-fg-muted">
          <Search aria-hidden="true" className="size-4 text-fg-muted" />
          <span className="sr-only">Tìm văn bản</span>
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Tìm theo số hiệu hoặc tên"
            className="min-w-0 flex-1 bg-transparent text-[17px] text-fg outline-none placeholder:text-placeholder"
          />
        </label>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-4 pb-6">
        {documents.isPending && (
          <div className="mt-3 flex flex-col gap-2" role="status" aria-label="Đang tải danh sách văn bản">
            {[0, 1, 2, 3, 4].map((i) => (
              <Skeleton key={i} className="h-14 w-full" />
            ))}
          </div>
        )}
        {documents.isError && <LoadError onRetry={() => void documents.refetch()} />}
        {LAYERS.map((layer) => {
          const items = shown.filter((d) => d.layer === layer);
          if (items.length === 0) return null;
          return (
            <section key={layer} aria-label={LAYER_LABELS[layer]} className="mt-3">
              <h3 className="group-label px-2.5 pb-1 text-gold-strong">{LAYER_LABELS[layer]}</h3>
              <ul className="flex flex-col gap-0.5">
                {items.map((d) => (
                  <li key={d.doc_id}>
                    <DocItem doc={d} active={d.doc_id === activeId} />
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
        {documents.isSuccess && shown.length === 0 && (
          <p className="px-3 py-6 text-base text-fg-muted italic">Không có văn bản phù hợp.</p>
        )}
      </div>
    </div>
  );
}

/** PRD_FRONTEND 9.9: list column (320 px) + content; below 1024 px the list is its own screen. Lazy-loaded. */
export default function DocumentsLayout() {
  const { docId } = useParams();
  return (
    <>
      <TopBar subtitle={formatLongDate(new Date())} />
      <div className="flex min-h-0 flex-1">
        <div
          className={cn(
            "min-h-0 flex-col border-r bg-surface-2 lg:flex lg:w-80 lg:shrink-0",
            docId ? "hidden" : "flex flex-1",
          )}
        >
          <DocumentList activeId={docId} />
        </div>
        <div className={cn("min-h-0 flex-1 overflow-y-auto bg-bg-2", !docId && "hidden lg:block")}>
          <Outlet />
        </div>
      </div>
    </>
  );
}

export function DocumentsIndex() {
  return <p className="p-9 text-lg text-fg-muted italic">Chọn một văn bản ở danh sách bên trái để xem mục lục.</p>;
}
