import { ChevronDown } from "lucide-react";
import { useId, useState, type ReactNode } from "react";

import type {
  ApplicationItem,
  ApplicationVerdict,
  AssistantMessage,
  CaseAnalysis,
  CaseFacts,
  CaseLabel,
  Citation,
} from "@/api/types";
import { useMeta } from "@/features/system/useMeta";
import {
  ACTION_LABELS,
  CASE_LABELS,
  CASE_TEXTS,
  CONSENT_LABELS,
  DATA_TYPE_LABELS,
  labelOf,
  PAID_LABELS,
  ROLE_LABELS,
  VERDICT_LABELS,
} from "@/lib/caseLabels";
import { cn } from "@/lib/utils";

import { CitedText } from "./AnswerContent";
import { ExperimentalTag } from "./ModeToggle";

// Existing tokens only (9.5.5: no new colours); the badge always carries its text, colour is never the only cue.
const TONE = {
  danger: "border-danger-border bg-danger-soft text-danger-fg",
  success: "border-success-border bg-success-soft text-success",
  accent: "border-accent-border bg-accent-soft text-accent",
  warn: "border-warn-border bg-warn-soft text-warn-fg",
  neutral: "border-border bg-surface-3 text-fg-2",
} as const;

const LABEL_TONE: Record<CaseLabel, keyof typeof TONE> = {
  violation: "danger",
  no_violation: "success",
  obligation_required: "accent",
  needs_more_info: "warn",
  out_of_scope: "neutral",
  no_conclusion: "neutral",
};

const VERDICT_TONE: Record<ApplicationVerdict, keyof typeof TONE> = {
  met: "success",
  not_met: "danger",
  unclear: "warn",
};

function Tag({ tone, children }: { tone: keyof typeof TONE; children: ReactNode }) {
  return (
    <span className={cn("inline-flex items-center border px-2.5 py-0.5 text-sm font-semibold", TONE[tone])}>
      {children}
    </span>
  );
}

export function CaseLabelBadge({ label }: { label: CaseLabel }) {
  return <Tag tone={LABEL_TONE[label] ?? "neutral"}>{labelOf(CASE_LABELS, label)}</Tag>;
}

function VerdictBadge({ verdict }: { verdict: ApplicationVerdict }) {
  return <Tag tone={VERDICT_TONE[verdict] ?? "neutral"}>{labelOf(VERDICT_LABELS, verdict)}</Tag>;
}

/** Closed-value facts as chips; `unknown` / `null` are left out, and so is where each fact came from (9.5.5 b). */
function factChips(facts: CaseFacts): string[] {
  const known = (v: string) => v !== "unknown";
  return [
    ...(known(facts.role) ? [labelOf(ROLE_LABELS, facts.role)] : []),
    ...(known(facts.data_type) ? [labelOf(DATA_TYPE_LABELS, facts.data_type)] : []),
    ...facts.actions.map((a) => labelOf(ACTION_LABELS, a)),
    ...(known(facts.consent) ? [labelOf(CONSENT_LABELS, facts.consent)] : []),
    ...(facts.paid === null ? [] : [PAID_LABELS[facts.paid ? "true" : "false"]]),
  ];
}

function CaseFactsSummary({ facts }: { facts: CaseFacts }) {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const chips = factChips(facts);
  return (
    <div>
      <button
        type="button"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((v) => !v)}
        className="inline-flex min-h-11 items-center gap-2 text-[17px] font-semibold text-fg-2 hover:text-fg"
      >
        <ChevronDown aria-hidden="true" className={cn("size-4 transition-transform", open && "rotate-180")} />
        Tình tiết đã nhận diện
      </button>
      {open && (
        <ul id={panelId} className="flex flex-wrap gap-2 pt-1">
          {chips.length === 0 ? (
            <li className="text-[15px] text-fg-muted italic">Chưa nhận diện được tình tiết nào.</li>
          ) : (
            chips.map((c, i) => (
              <li key={i} className="border bg-surface-3 px-2 py-0.5 text-sm">
                {c}
              </li>
            ))
          )}
        </ul>
      )}
    </div>
  );
}

function Heading({ children }: { children: ReactNode }) {
  return <h4 className="font-display text-xl font-semibold">{children}</h4>;
}

const TH = "group-label py-2 pr-3 text-left align-bottom text-gold-strong";
const MALFORMED = "Dòng này không đúng định dạng đối chiếu.";

/** 9.5.5 (e): a table from 768 px, one small card per line below that (same reading order). */
function ApplicationTable({ rows, cite }: { rows: ApplicationItem[]; cite: (text: string) => ReactNode }) {
  const orDash = (v: string | null, render: (v: string) => ReactNode) => (v === null ? "—" : render(v));
  return (
    <>
      <table className="hidden w-full border-collapse text-[17px] leading-relaxed md:table">
        <thead>
          <tr className="border-b">
            <th scope="col" className={TH}>
              Tình tiết
            </th>
            <th scope="col" className={TH}>
              Điều kiện của quy định
            </th>
            <th scope="col" className={TH}>
              Đánh giá
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) =>
            row.verdict === null ? (
              <tr key={i} className="border-b">
                <td colSpan={3} className="py-2.5 text-fg-muted italic">
                  {row.line}
                  <span className="block text-sm not-italic">{MALFORMED}</span>
                </td>
              </tr>
            ) : (
              <tr key={i} className="border-b align-top">
                <td className="py-2.5 pr-3">{orDash(row.fact, (v) => v)}</td>
                <td className="py-2.5 pr-3">{orDash(row.condition, cite)}</td>
                <td className="py-2.5 whitespace-nowrap">
                  <VerdictBadge verdict={row.verdict} />
                </td>
              </tr>
            ),
          )}
        </tbody>
      </table>
      <ol className="flex flex-col gap-2.5 md:hidden">
        {rows.map((row, i) => (
          <li key={i} className="flex flex-col gap-1.5 border bg-bg px-3.5 py-3 text-[17px] leading-relaxed">
            {row.verdict === null ? (
              <p className="text-fg-muted italic">
                {row.line}
                <span className="block text-sm not-italic">{MALFORMED}</span>
              </p>
            ) : (
              <>
                <span className="group-label text-gold-strong">Tình tiết</span>
                <p>{orDash(row.fact, (v) => v)}</p>
                <span className="group-label text-gold-strong">Điều kiện của quy định</span>
                <p>{orDash(row.condition, cite)}</p>
                <span className="group-label text-gold-strong">Đánh giá</span>
                <p>
                  <VerdictBadge verdict={row.verdict} />
                </p>
              </>
            )}
          </li>
        ))}
      </ol>
    </>
  );
}

/** PRD_FRONTEND 9.5.5: built from `case_analysis` only, never by parsing `content` (FD22). */
export function CaseAnalysisCard({ msg, analysis }: { msg: AssistantMessage; analysis: CaseAnalysis }) {
  const meta = useMeta();
  const citations: Citation[] = msg.citations;
  const cite = (text: string) => <CitedText messageId={msg.id} text={text} citations={citations} />;
  const outOfScope = analysis.label === "out_of_scope";
  // (h) The frame box; a system warning (e.g. LLM unreachable) shows as the banner above instead (9.5.3).
  const frameBox = analysis.is_fallback_frame && !outOfScope && msg.system_warnings.length === 0;

  return (
    <section
      aria-label="Phân tích tình huống"
      className="flex max-w-[860px] flex-col gap-5 border border-gold bg-surface px-6 py-6 outline outline-1 -outline-offset-[7px] outline-gold sm:px-7"
    >
      <div className="flex flex-wrap items-center gap-2.5">
        <h3 className="font-display text-[22px] font-bold">Phân tích tình huống</h3>
        <CaseLabelBadge label={analysis.label} />
        <ExperimentalTag />
      </div>

      {outOfScope ? (
        <p className="text-[20px] leading-[1.75]">{meta?.case_analysis?.refusal ?? analysis.conclusion}</p>
      ) : (
        <>
          <CaseFactsSummary facts={analysis.facts} />
          {frameBox && (
            <p className="border bg-surface-3 px-4 py-3 text-base text-fg-2 italic">
              {msg.generator === "extractive" ? CASE_TEXTS.fallbackBoxExtractive : CASE_TEXTS.fallbackBox}
            </p>
          )}
          <div className="flex flex-col gap-2">
            <Heading>Vấn đề</Heading>
            <p className="text-[20px] leading-[1.75]">{analysis.issue}</p>
          </div>
          <div className="flex flex-col gap-2">
            <Heading>Quy định</Heading>
            <ul className="flex list-disc flex-col gap-1.5 pl-6 text-[18px] leading-[1.7]">
              {analysis.rules.map((rule, i) => (
                <li key={i}>{cite(rule)}</li>
              ))}
            </ul>
          </div>
          {analysis.application.length > 0 && (
            <div className="flex flex-col gap-2">
              <Heading>Áp dụng</Heading>
              <ApplicationTable rows={analysis.application} cite={cite} />
            </div>
          )}
          <div className="flex flex-col gap-2">
            <Heading>Kết luận</Heading>
            <p className="text-[20px] leading-[1.75]">{cite(analysis.conclusion)}</p>
          </div>
          {analysis.follow_up_questions.length > 0 && (
            <div className="flex flex-col gap-2 border border-warn-border bg-warn-soft px-4 py-3">
              <h4 className="font-display text-xl font-semibold text-warn-fg">Cần làm rõ thêm</h4>
              <ul className="flex list-disc flex-col gap-1 pl-6 text-[17px]">
                {analysis.follow_up_questions.map((q, i) => (
                  <li key={i}>{q}</li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}

      <p className="border-t pt-3 text-sm text-fg-muted italic">{CASE_TEXTS.footer}</p>
    </section>
  );
}
