import { ExternalLink } from "lucide-react";

import type { Document } from "@/api/types";
import { formatDate } from "@/lib/format";
import { cn } from "@/lib/utils";

export function InForceBadge({ inForce }: { inForce: boolean }) {
  return (
    <span
      className={cn(
        "rounded-full px-2.5 py-0.5 text-xs font-semibold",
        inForce ? "bg-success-soft text-success" : "bg-danger-soft text-danger",
      )}
    >
      {inForce ? "Còn hiệu lực" : "Hết hiệu lực"}
    </span>
  );
}

/** Document information card (PRD_FRONTEND 9.9); `compact` is the short version above an article. */
export function DocumentInfo({ doc, compact = false }: { doc: Document; compact?: boolean }) {
  return (
    <div className="rounded-card border bg-surface p-4 sm:p-5">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm font-semibold">{doc.short_title}</span>
        <InForceBadge inForce={doc.status === "in_force"} />
      </div>
      {!compact && <h2 className="mt-2 text-xl leading-snug font-bold sm:text-[24px]">{doc.title}</h2>}
      <dl className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-[13px] text-fg-2">
        <div>
          <dt className="inline text-fg-muted">Số hiệu: </dt>
          <dd className="inline">{doc.number}</dd>
        </div>
        {!compact && (
          <div>
            <dt className="inline text-fg-muted">Cơ quan ban hành: </dt>
            <dd className="inline">{doc.issuer}</dd>
          </div>
        )}
        {doc.issued_date && (
          <div>
            <dt className="inline text-fg-muted">Ban hành </dt>
            <dd className="inline">{formatDate(doc.issued_date)}</dd>
          </div>
        )}
        {doc.effective_from && (
          <div>
            <dt className="inline text-fg-muted">Hiệu lực từ </dt>
            <dd className="inline">{formatDate(doc.effective_from)}</dd>
          </div>
        )}
      </dl>
      {!compact && doc.source_url && (
        <a
          href={doc.source_url}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-3 inline-flex min-h-11 items-center gap-1 text-[13px] font-semibold text-accent hover:underline"
        >
          Bản gốc <ExternalLink aria-hidden="true" className="size-3.5" />
          <span className="sr-only">(mở tab mới)</span>
        </a>
      )}
    </div>
  );
}
