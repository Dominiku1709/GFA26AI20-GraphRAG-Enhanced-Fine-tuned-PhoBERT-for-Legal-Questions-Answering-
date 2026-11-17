import { ExternalLink } from "lucide-react";

import type { Document } from "@/api/types";
import { Skeleton } from "@/components/ui/skeleton";
import { formatDate } from "@/lib/format";
import { cn } from "@/lib/utils";

export function InForceBadge({ inForce }: { inForce: boolean }) {
  return (
    <span
      className={cn(
        "border px-2.5 py-px text-[15px] font-semibold",
        inForce
          ? "border-success-border bg-success-soft text-success"
          : "border-danger-border bg-danger-soft text-danger",
      )}
    >
      {inForce ? "Còn hiệu lực" : "Hết hiệu lực"}
    </span>
  );
}

/** Information line of a document: number, issuer, dates, status (PRD_FRONTEND 9.9). */
export function DocumentFacts({ doc }: { doc: Document }) {
  return (
    <div className="flex flex-wrap items-center gap-x-[18px] gap-y-2 border-y py-3 text-base text-fg-2">
      <strong className="text-fg">{doc.number}</strong>
      <span>{doc.issuer}</span>
      {doc.issued_date && <span>Ban hành {formatDate(doc.issued_date)}</span>}
      {doc.effective_from && <span>Hiệu lực từ {formatDate(doc.effective_from)}</span>}
      <InForceBadge inForce={doc.status === "in_force"} />
    </div>
  );
}

/** Full information card on the table-of-contents page. */
export function DocumentInfo({ doc }: { doc: Document }) {
  return (
    <div className="flex flex-col gap-3">
      <span className="group-label text-gold-strong">{doc.short_title}</span>
      <h2 className="font-display text-[28px] leading-tight font-bold sm:text-[34px]">{doc.title}</h2>
      <DocumentFacts doc={doc} />
      {doc.source_url && (
        <a
          href={doc.source_url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex min-h-11 items-center gap-1.5 self-start text-base font-semibold text-accent underline underline-offset-2 hover:text-accent-hover"
        >
          Bản gốc <ExternalLink aria-hidden="true" className="size-4" />
          <span className="sr-only">(mở tab mới)</span>
        </a>
      )}
    </div>
  );
}

/** Loading state of the "paper page" (PRD_FRONTEND 9.10: skeleton shaped like the page). */
export function PaperSkeleton({ label }: { label: string }) {
  return (
    <div
      className="mx-auto flex max-w-[820px] flex-col gap-4 px-3 py-6 sm:px-9 sm:py-8"
      role="status"
      aria-label={label}
    >
      <Skeleton className="h-10 w-2/3" />
      <Skeleton className="h-6 w-full" />
      <Skeleton className="h-64 w-full" />
    </div>
  );
}
