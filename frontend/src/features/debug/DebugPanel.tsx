import { X } from "lucide-react";
import { useState, type ReactNode } from "react";

import type { CheckIssue, CitationCheck, ContextItem } from "@/api/types";
import { Button } from "@/components/ui/button";
import { getAssistantWithDebug, locate, meta } from "@/dummy/data";
import { formatDate, formatInt, formatMs, formatScore, formatSecondsShort } from "@/lib/format";
import { CHECK_LABELS, QUESTION_TYPE_LABELS, SOURCE_LABELS } from "@/lib/labels";
import { reasonSentence } from "@/lib/reason";
import { cn } from "@/lib/utils";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="border-t px-5 py-4">
      <h3 className="mb-3 text-xs font-semibold tracking-[.06em] text-fg-muted">{title}</h3>
      {children}
    </section>
  );
}

function Tile({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-control bg-surface-2 px-3 py-2.5">
      <div className="text-xs text-fg-muted">{label}</div>
      <div className="mt-0.5 text-[15px] font-semibold tabular-nums">{value}</div>
    </div>
  );
}

function PassBadge({ passed }: { passed: boolean }) {
  return (
    <span
      className={cn(
        "rounded-full px-2.5 py-0.5 text-xs font-semibold",
        passed ? "bg-success-soft text-success" : "bg-danger-soft text-danger",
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
        "rounded-control px-3 py-2 text-[13px]",
        error ? "bg-danger-soft text-danger-fg" : "bg-warn-soft text-warn-fg",
      )}
    >
      <span className="mr-2 font-mono font-medium">{issue.code}</span>
      {issue.sentence_index === 0 ? "Toàn câu trả lời" : `Câu ${issue.sentence_index}`}: {issue.message}
      {issue.score !== null && <span className="ml-1 font-mono">({formatScore(issue.score)})</span>}
    </li>
  );
  if (check.errors.length + check.warnings.length === 0) return null;
  return (
    <ul className="mt-3 space-y-1.5">
      {check.errors.map((e, i) => row(e, true, i))}
      {check.warnings.map((w, i) => row(w, false, 100 + i))}
    </ul>
  );
}

function ContextRow({ item, n }: { item: ContextItem; n: number }) {
  const [open, setOpen] = useState(false);
  const graph = item.source === "graph";
  return (
    <li className={cn("rounded-control", graph && "bg-graph-soft")}>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className="flex min-h-11 w-full items-start gap-2 px-3 py-2 text-left text-[13px]"
      >
        <span className="font-mono text-fg-muted">{n}</span>
        <span className="min-w-0 flex-1">
          <span className="font-medium">{item.location}</span>
          {graph && item.reason && <span className="block text-graph">{reasonSentence(item.reason, locate)}</span>}
        </span>
        <span className={cn("shrink-0 text-xs font-semibold", graph ? "text-graph" : "text-fg-muted")}>
          {SOURCE_LABELS.panel[item.source]}
        </span>
      </button>
      {open && <p className="px-3 pb-3 text-[13px] leading-relaxed whitespace-pre-line text-fg-2">{item.text}</p>}
    </li>
  );
}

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
  const msg = getAssistantWithDebug(conversationId, messageId);
  const debug = msg?.debug;
  const timings = msg?.timings_ms;

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex min-h-16 items-center gap-2 border-b px-5">
        <h2 className="flex-1 text-base font-semibold">Chi tiết kỹ thuật</h2>
        <Button variant="icon" aria-label="Đóng chi tiết kỹ thuật" onClick={onClose}>
          <X aria-hidden="true" className="size-5" />
        </Button>
      </div>

      {!msg || !debug ? (
        <p className="p-5 text-sm text-fg-muted">Chưa có dữ liệu kỹ thuật cho câu trả lời này.</p>
      ) : (
        <div className="min-h-0 flex-1 overflow-y-auto pb-6">
          <div className="grid grid-cols-3 gap-2 px-5 py-4">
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

          <Section title="PHÂN TÍCH CÂU HỎI">
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-[13px]">
              <dt className="text-fg-muted">Loại câu hỏi</dt>
              <dd>{QUESTION_TYPE_LABELS[debug.analysis.question_type]}</dd>
              <dt className="text-fg-muted">Ngày áp dụng</dt>
              <dd>{formatDate(debug.analysis.as_of)}</dd>
              <dt className="text-fg-muted">Gõ không dấu</dt>
              <dd>{debug.analysis.no_diacritics ? "Có" : "Không"}</dd>
              <dt className="text-fg-muted">Câu đã chuẩn hoá</dt>
              <dd>{debug.analysis.normalized_question}</dd>
              <dt className="text-fg-muted">Thực thể</dt>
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

          <Section title={`NGỮ CẢNH ĐƯA VÀO MÔ HÌNH (${debug.context.length})`}>
            <ol className="space-y-1">
              {debug.context.map((c, i) => (
                <ContextRow key={c.id} item={c} n={i + 1} />
              ))}
            </ol>
          </Section>

          {debug.first_draft && (
            <Section title="BẢN NHÁP ĐẦU">
              <PassBadge passed={debug.first_draft.check.passed} />
              <p className="mt-3 rounded-control bg-surface-2 p-3 text-[13px] leading-relaxed whitespace-pre-wrap text-fg-2">
                {debug.first_draft.content}
              </p>
              <Issues check={debug.first_draft.check} />
            </Section>
          )}

          <Section title="KIỂM TRA CÂU TRẢ LỜI CUỐI">
            <div className="flex flex-wrap items-center gap-3 text-[13px]">
              <PassBadge passed={debug.check.passed} />
              <span>{debug.check.errors.length} lỗi E</span>
              <span>{debug.check.warnings.length} cảnh báo W</span>
            </div>
            <Issues check={debug.check} />
            <p className="mt-3 text-[13px] text-fg-muted">Mã được trích</p>
            <p className="mt-1 font-mono text-[12.5px] break-all">{debug.check.cited_ids.join(", ") || "—"}</p>
          </Section>

          <p className="border-t px-5 pt-4 text-xs text-fg-muted">
            Mô hình {msg.usage?.model ?? "—"} · cấu hình <span className="font-mono">{meta.config_version}</span>
          </p>
        </div>
      )}
    </div>
  );
}
