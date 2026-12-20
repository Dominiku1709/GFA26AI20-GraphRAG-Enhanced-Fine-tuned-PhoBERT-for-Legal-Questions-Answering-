// Result of a document check (PRD backend E.5, E.9 `DocCheckCard`; contract 5.7). Built from `doc_check` only.
import { Check, CircleHelp, TriangleAlert, X } from "lucide-react";
import type { ReactNode } from "react";
import { Link, useLocation } from "react-router";

import type { Attachment, AssistantMessage, DocCheckNumber, DocCheckReference, DocCheckResult } from "@/api/types";
import { useArticleOf } from "@/features/documents/units";
import { useMeta } from "@/features/system/useMeta";
import { chunkLabel, DOC_CHECK_TEXTS, NUMBER_RESULT_LABELS, REFERENCE_RESULT_LABELS } from "@/lib/attachmentLabels";
import { cn } from "@/lib/utils";

import { useAttachmentsById } from "./attachments";
import { OpenInViewer } from "./AttachmentViewer";
import { ExperimentalTag } from "./ModeToggle";

type Tone = "success" | "warn" | "danger" | "neutral";
const TONE: Record<Tone, string> = {
  success: "border-success-border bg-success-soft text-success",
  warn: "border-warn-border bg-warn-soft text-warn-fg",
  danger: "border-danger-border bg-danger-soft text-danger-fg",
  neutral: "border-border bg-surface-3 text-fg-2",
};
const ICON: Record<Tone, typeof Check> = { success: Check, warn: TriangleAlert, danger: X, neutral: CircleHelp };
const REFERENCE_TONE: Record<DocCheckReference["result"], Tone> = {
  ok: "success",
  expired: "warn",
  not_found: "danger",
  out_of_corpus: "neutral",
  unresolved: "neutral",
};
const NUMBER_TONE: Record<DocCheckNumber["result"], Tone> = {
  match: "success",
  mismatch: "danger",
  not_checkable: "neutral",
};

function ResultBadge({ tone, children }: { tone: Tone; children: ReactNode }) {
  const Icon = ICON[tone];
  return (
    <span className={cn("inline-flex items-center gap-1.5 border px-2 py-0.5 text-sm font-semibold", TONE[tone])}>
      <Icon aria-hidden="true" className="size-3.5" />
      {children}
    </span>
  );
}

/** Contract 5.7: the cited unit when `ok`, else the evidence; a whole document has no code. */
const codeOf = (r: DocCheckReference): string | null => {
  const code = r.result === "ok" ? r.unit_id : r.evidence_unit_id;
  return code && code !== r.document_id ? code : null;
};

/** The code opens its article with the unit highlighted (like a citation card); plain text until it resolves. */
function UnitCode({ code }: { code: string }) {
  const location = useLocation();
  const { data: article } = useArticleOf(code);
  const text = <span className="font-mono text-[15px]">{code}</span>;
  if (!article) return text;
  return (
    <Link
      to={`/documents/${article.doc_id}/${article.id}?hl=${encodeURIComponent(code)}`}
      state={{ from: `${location.pathname}${location.search}` }}
      className="inline-flex min-h-6 items-center text-accent underline underline-offset-2 hover:text-accent-hover"
    >
      {text}
    </Link>
  );
}

/** "Tệp 1 · trang 1 · đoạn 2": opens that chunk in the viewer while the file is still on the server. */
function ChunkLink({
  conversationId,
  chunkId,
  file,
}: {
  conversationId: string;
  chunkId: string;
  file: Attachment | null | undefined;
}) {
  const label = chunkLabel(chunkId);
  if (file)
    return (
      <OpenInViewer
        conversationId={conversationId}
        attachment={file}
        chunkId={chunkId}
        className="text-sm text-accent underline underline-offset-2 hover:no-underline"
      >
        {label}
      </OpenInViewer>
    );
  return (
    <span className="text-sm text-fg-muted">
      {label}
      {file === null && ` · ${DOC_CHECK_TEXTS.expired.toLowerCase()}`}
    </span>
  );
}

function Heading({ children }: { children: ReactNode }) {
  return (
    <h4 className="flex items-center gap-3.5 font-display text-xl font-semibold">
      {children}
      <span aria-hidden="true" className="h-px flex-1 bg-gold" />
    </h4>
  );
}

export function DocCheckCard({ msg, result }: { msg: AssistantMessage; result: DocCheckResult }) {
  const meta = useMeta();
  const byId = useAttachmentsById(msg.conversation_id);
  /** File of a chunk id (`F{index}`): undefined while unknown, null when it has expired. */
  const fileOf = (chunkId: string): Attachment | null | undefined => {
    if (!byId) return undefined;
    const index = Number(chunkId.split(".")[0]!.slice(1));
    return msg.attachment_ids.map((id) => byId.get(id)).find((a) => a?.index === index) ?? null;
  };
  const s = result.summary;
  const summary =
    `Đã kiểm tra ${s.total} căn cứ được viện dẫn: ${s.ok} hợp lệ, ${s.expired} hết hiệu lực, ` +
    `${s.not_found} không tồn tại, ${s.out_of_corpus} ngoài phạm vi dữ liệu` +
    (s.unresolved ? `, ${s.unresolved} không xác định được văn bản.` : ".");

  return (
    <section
      aria-label={DOC_CHECK_TEXTS.title}
      className="flex max-w-[860px] flex-col gap-5 border border-gold bg-surface px-5 py-6 outline outline-1 -outline-offset-[7px] outline-gold sm:px-7"
    >
      <div className="flex flex-wrap items-center gap-2.5">
        <h3 className="font-display text-[22px] font-bold">{DOC_CHECK_TEXTS.title}</h3>
        <ExperimentalTag />
      </div>
      <p className="text-[19px] leading-[1.6]">{summary}</p>

      <div className="flex flex-col gap-3">
        <Heading>{DOC_CHECK_TEXTS.references}</Heading>
        <ul aria-label={DOC_CHECK_TEXTS.references} className="flex flex-col gap-2.5">
          {result.references.map((r, i) => {
            const code = codeOf(r);
            return (
              <li key={i} className="flex flex-col gap-1.5 border bg-bg px-4 py-3">
                <p className="text-[18px] font-semibold">{r.phrase}</p>
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
                  <ResultBadge tone={REFERENCE_TONE[r.result]}>{REFERENCE_RESULT_LABELS[r.result]}</ResultBadge>
                  {code && <UnitCode code={code} />}
                  <ChunkLink conversationId={msg.conversation_id} chunkId={r.chunk_id} file={fileOf(r.chunk_id)} />
                </div>
                <p className="text-base text-fg-2">{r.message}</p>
              </li>
            );
          })}
        </ul>
      </div>

      {result.numbers.length > 0 && (
        <div className="flex flex-col gap-3">
          <Heading>{DOC_CHECK_TEXTS.numbers}</Heading>
          <p className="text-[17px]">
            {s.numbers_match} khớp, {s.numbers_mismatch} không khớp.
          </p>
          <ul aria-label={DOC_CHECK_TEXTS.numbers} className="flex flex-col gap-2.5">
            {result.numbers.map((n, i) => (
              <li key={i} className="flex flex-col gap-1.5 border bg-bg px-4 py-3">
                <p className="text-[18px]">
                  <span className="font-semibold">{n.value}</span>
                  {n.reference_phrase && ` ↔ ${n.reference_phrase}`}
                </p>
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
                  <ResultBadge tone={NUMBER_TONE[n.result]}>{NUMBER_RESULT_LABELS[n.result]}</ResultBadge>
                  {n.unit_id && <UnitCode code={n.unit_id} />}
                  <ChunkLink conversationId={msg.conversation_id} chunkId={n.chunk_id} file={fileOf(n.chunk_id)} />
                </div>
                {n.expected && (
                  <p className="text-base text-fg-2">
                    {DOC_CHECK_TEXTS.expected}: {n.expected}
                  </p>
                )}
                <p className="text-base text-fg-2">{n.message}</p>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="flex flex-col gap-1 border-t pt-3 text-sm text-fg-muted italic">
        <p>{meta?.texts.doc_check_disclaimer}</p>
        <p>{meta?.texts.disclaimer}</p>
      </div>
    </section>
  );
}
