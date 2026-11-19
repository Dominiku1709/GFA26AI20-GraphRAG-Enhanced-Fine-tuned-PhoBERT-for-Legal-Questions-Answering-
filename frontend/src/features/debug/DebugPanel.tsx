import { X } from "lucide-react";
import { useState, type ReactNode } from "react";

import type { CheckIssue, CitationCheck, ContextItem } from "@/api/types";
import { Skeleton } from "@/components/ui/skeleton";
import { useDebugMessage } from "@/features/chat/api";
import { LoadError } from "@/features/system/LoadError";
import { useMeta } from "@/features/system/useMeta";
import { formatDate, formatInt, formatMs, formatScore, formatSecondsShort } from "@/lib/format";
import { CHECK_LABELS, QUESTION_TYPE_LABELS, SOURCE_LABELS } from "@/lib/labels";
import { reasonSentence } from "@/lib/reason";
import { cn } from "@/lib/utils";

function Section({ title, badge, children }: { title: string; badge?: ReactNode; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-2.5">
      <div className="flex items-center gap-2.5">
        <h3 className="flex-1 font-display text-[22px] font-bold">{title}</h3>
        {badge}
      </div>
      {children}
    </section>
  );
}

function Tile({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col gap-0.5 border bg-surface px-3 py-2.5">
      <span className="text-sm text-fg-muted italic">{label}</span>
      <span className="font-display text-2xl font-bold tabular-nums">{value}</span>
    </div>
  );
}

function PassBadge({ passed }: { passed: boolean }) {
  return (
    <span
      className={cn(
        "border px-2.5 py-px text-sm font-semibold",
        passed
          ? "border-success-border bg-success-soft text-success"
          : "border-danger-border bg-danger-soft text-danger",
      )}
    >
      {passed ? CHECK_LABELS.passed : CHECK_LABELS.failed}
    </span>
  );
}

function Issues({ check }: { check: CitationCheck }) {
  const row = (issue: CheckIssue, error: boolean, key: number) => (
    <li
      key={key}
      className={cn(
        "flex gap-2.5 border px-3 py-2.5 text-base leading-normal",
        error ? "border-danger-border bg-danger-soft text-danger-fg" : "border-warn-border bg-warn-soft text-warn-fg",
      )}
    >
      <span className="shrink-0 pt-[3px] font-mono text-[13px]">{issue.code}</span>
      <span>
        {issue.sentence_index === 0 ? "Toàn câu trả lời" : `Câu ${issue.sentence_index}`}: {issue.message}
        {issue.score !== null && <span className="ml-1">({formatScore(issue.score)})</span>}
      </span>
    </li>
  );
  if (check.errors.length + check.warnings.length === 0) return null;
  return (
    <ul className="flex flex-col gap-1.5">
      {check.errors.map((e, i) => row(e, true, i))}
      {check.warnings.map((w, i) => row(w, false, 100 + i))}
    </ul>
  );
}

function ContextRow({ item, n, locate }: { item: ContextItem; n: number; locate: (id: string) => string | undefined }) {
  const [open, setOpen] = useState(false);
  const graph = item.source === "graph";
  return (
    <li className={cn("border", graph ? "border-graph-border bg-graph-soft" : "bg-surface")}>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className="flex min-h-11 w-full items-start gap-2.5 px-3 py-2 text-left text-base"
      >
        <span className={cn("pt-[3px] font-mono text-[13px]", graph ? "text-graph" : "text-fg-muted")}>{n}</span>
        <span className="min-w-0 flex-1">
          {item.location}
          {graph && item.reason && (
            <span className="block text-[15px] text-graph italic">{reasonSentence(item.reason, locate)}</span>
          )}
        </span>
        <span className={cn("shrink-0 text-sm", graph ? "font-semibold text-graph" : "text-fg-muted italic")}>
          {SOURCE_LABELS.panel[item.source]}
        </span>
      </button>
      {open && <p className="px-3 pb-3 text-[15px] leading-relaxed whitespace-pre-line text-fg-2">{item.text}</p>}
    </li>
  );
}

const DL = "grid grid-cols-[140px_minmax(0,1fr)] gap-x-3 gap-y-2 text-base";
const DT = "text-fg-muted italic";

/** PRD_FRONTEND 9.8. Lazy-loaded chunk. */
export default function DebugPanel({
  conversationId,
  messageId,
  onClose,
}: {
  conversationId: string;
  messageId: string;
  onClose: () => void;
}) {
  const query = useDebugMessage(conversationId, messageId);
  const meta = useMeta();
  const msg = query.data?.role === "assistant" ? query.data : undefined;
  const debug = msg?.debug;
  const timings = msg?.timings_ms;
  // Seeds of graph items are usually in the context too; otherwise the reason shows the raw id.
  const where = new Map(debug?.context.map((c) => [c.id, c.location]));

  return (
    <div className="flex h-full min-h-0 flex-col bg-surface-2">
      <div className="mx-[22px] mt-[22px] flex items-center gap-2.5 border-b-4 border-double border-gold pb-3">
        <h2 className="flex-1 font-display text-[30px] font-semibold">Chi tiết kỹ thuật</h2>
        <button
          type="button"
          aria-label="Đóng chi tiết kỹ thuật"
          onClick={onClose}
          className="flex size-11 items-center justify-center border text-fg hover:bg-surface"
        >
          <X aria-hidden="true" className="size-5" strokeWidth={1.6} />
        </button>
      </div>

      {query.isPending ? (
        <div
          className="flex flex-col gap-3 p-[22px]"
          role="status"
          aria-busy="true"
          aria-label="Đang tải chi tiết kỹ thuật"
        >
          <Skeleton className="h-36 w-full" />
          <Skeleton className="h-40 w-full" />
        </div>
      ) : query.isError ? (
        <LoadError onRetry={() => void query.refetch()} />
      ) : !msg || !debug ? (
        <p className="p-[22px] text-[17px] text-fg-muted italic">Chưa có dữ liệu kỹ thuật cho câu trả lời này.</p>
      ) : (
        <div className="flex min-h-0 flex-1 flex-col gap-6 overflow-y-auto px-[22px] pt-6 pb-8">
          <div className="grid grid-cols-3 gap-2">
            <Tile label="Số lần sinh" value={String(debug.tries)} />
            <Tile label="Tổng thời gian" value={timings ? formatSecondsShort(timings.total) : "—"} />
            <Tile label="Truy hồi" value={timings ? formatMs(timings.retrieval) : "—"} />
            <Tile label="Token vào" value={msg.usage ? formatInt(msg.usage.prompt_tokens) : "—"} />
            <Tile label="Token ra" value={msg.usage ? formatInt(msg.usage.completion_tokens) : "—"} />
            <Tile label="Dự phòng" value={debug.fallback ? "Có" : "Không"} />
            {timings && timings.queue_wait > 0 && (
              <Tile label="Chờ hàng đợi" value={formatSecondsShort(timings.queue_wait)} />
            )}
          </div>

          <Section title="Phân tích câu hỏi">
            <dl className={DL}>
              <dt className={DT}>Loại câu hỏi</dt>
              <dd className="font-semibold">{QUESTION_TYPE_LABELS[debug.analysis.question_type]}</dd>
              <dt className={DT}>Ngày áp dụng</dt>
              <dd>{formatDate(debug.analysis.as_of)}</dd>
              <dt className={DT}>Gõ không dấu</dt>
              <dd>{debug.analysis.no_diacritics ? "Có" : "Không"}</dd>
              <dt className={DT}>Câu đã chuẩn hoá</dt>
              <dd>{debug.analysis.normalized_question}</dd>
              <dt className={DT}>Thực thể</dt>
              <dd>
                {debug.analysis.entities.length === 0
                  ? "—"
                  : debug.analysis.entities.map((e, i) => (
                      <span key={i} className="block">
                        {e.label}: {e.text}
                        {e.canonical && ` → ${e.canonical}`}
                      </span>
                    ))}
              </dd>
            </dl>
          </Section>

          <Section title={`Ngữ cảnh đưa vào mô hình (${debug.context.length})`}>
            <ol className="flex flex-col gap-1.5">
              {debug.context.map((c, i) => (
                <ContextRow key={c.id} item={c} n={i + 1} locate={(id) => where.get(id)} />
              ))}
            </ol>
          </Section>

          {debug.first_draft && (
            <Section title="Bản nháp đầu" badge={<PassBadge passed={debug.first_draft.check.passed} />}>
              <p className="border bg-surface px-3.5 py-3 text-base leading-[1.6] whitespace-pre-wrap text-fg-2 italic">
                {debug.first_draft.content}
              </p>
              <Issues check={debug.first_draft.check} />
            </Section>
          )}

          {debug.check && (
            <Section title="Kiểm tra câu trả lời cuối" badge={<PassBadge passed={debug.check.passed} />}>
              <dl className={DL}>
                <dt className={DT}>Lỗi (E)</dt>
                <dd>{debug.check.errors.length}</dd>
                <dt className={DT}>Cảnh báo (W)</dt>
                <dd>{debug.check.warnings.length}</dd>
                <dt className={DT}>Mã được trích</dt>
                <dd className="font-mono text-[13px] leading-[1.8] break-all">
                  {debug.check.cited_ids.length === 0
                    ? "—"
                    : debug.check.cited_ids.map((id) => (
                        <span key={id} className="block">
                          {id}
                        </span>
                      ))}
                </dd>
              </dl>
              <Issues check={debug.check} />
            </Section>
          )}

          <p className="border-t pt-3.5 text-sm text-fg-muted italic">
            Mô hình {msg.usage?.model ?? "—"} · cấu hình{" "}
            <span className="font-mono text-[13px] not-italic">{meta?.config_version ?? "—"}</span>
          </p>
        </div>
      )}
    </div>
  );
}
