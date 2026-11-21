// Case-analysis part of the technical panel (PRD_FRONTEND 9.8, items 4′ and 5′).
import { ChevronDown } from "lucide-react";
import { useState } from "react";

import type { CaseCheck, CaseCheckIssue, CaseFacts } from "@/api/types";
import {
  ACTION_LABELS,
  CONSENT_LABELS,
  DATA_TYPE_LABELS,
  DOMAIN_LABELS,
  FACT_FIELD_LABELS,
  FACT_SOURCE_LABELS,
  FORMAT_ISSUE_LABELS,
  labelOf,
  PAID_LABELS,
  ROLE_LABELS,
  SECTION_LABELS,
} from "@/lib/caseLabels";
import { formatScore } from "@/lib/format";
import { cn } from "@/lib/utils";

import { DL, DT, PassBadge, Section } from "./parts";

/** 4′: every fact, `unknown` included, with where it came from (model or rule). */
export function CaseFactsTable({ facts }: { facts: CaseFacts }) {
  const rows: [keyof typeof FACT_FIELD_LABELS, string][] = [
    ["domain", labelOf(DOMAIN_LABELS, facts.domain)],
    ["role", labelOf(ROLE_LABELS, facts.role)],
    ["data_type", labelOf(DATA_TYPE_LABELS, facts.data_type)],
    ["actions", facts.actions.length ? facts.actions.map((a) => labelOf(ACTION_LABELS, a)).join(", ") : "—"],
    ["consent", labelOf(CONSENT_LABELS, facts.consent)],
    ["paid", facts.paid === null ? "Chưa rõ" : PAID_LABELS[facts.paid ? "true" : "false"]],
  ];
  return (
    <Section title="Tình tiết đã nhận diện">
      <table className="w-full border-collapse bg-surface text-base">
        <thead>
          <tr className="border-b text-left text-sm text-fg-muted italic">
            <th scope="col" className="px-3 py-2 font-normal">
              Trường
            </th>
            <th scope="col" className="px-3 py-2 font-normal">
              Giá trị
            </th>
            <th scope="col" className="px-3 py-2 font-normal">
              Nguồn
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([field, value]) => {
            const source = facts.source[field];
            return (
              <tr key={field} className="border-b align-top last:border-b-0">
                <th scope="row" className="px-3 py-2 text-left font-normal text-fg-muted italic">
                  {FACT_FIELD_LABELS[field]}
                </th>
                <td className="px-3 py-2">{value}</td>
                <td className="px-3 py-2 whitespace-nowrap">{source ? labelOf(FACT_SOURCE_LABELS, source) : "—"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </Section>
  );
}

function IssueRow({ issue, error }: { issue: CaseCheckIssue; error: boolean }) {
  return (
    <li
      className={cn(
        "flex gap-2.5 border px-3 py-2.5 text-base leading-normal",
        error ? "border-danger-border bg-danger-soft text-danger-fg" : "border-warn-border bg-warn-soft text-warn-fg",
      )}
    >
      <span className="shrink-0 pt-[3px] font-mono text-[13px]">{issue.code}</span>
      <span>
        {labelOf(SECTION_LABELS, issue.section)} · Câu {issue.sentence_index}: {issue.message}
        {issue.score !== null && <span className="ml-1">({formatScore(issue.score)})</span>}
      </span>
    </li>
  );
}

function CheckDetails({ check }: { check: CaseCheck }) {
  const issues = check.format_issues.length + check.errors.length + check.warnings.length;
  return (
    <>
      <dl className={DL}>
        <dt className={DT}>Lỗi định dạng</dt>
        <dd>{check.format_issues.length}</dd>
        <dt className={DT}>Lỗi (E)</dt>
        <dd>{check.errors.length}</dd>
        <dt className={DT}>Cảnh báo (W)</dt>
        <dd>{check.warnings.length}</dd>
        <dt className={DT}>Mã được trích</dt>
        <dd className="font-mono text-[13px] leading-[1.8] break-all">
          {check.cited_ids.length === 0
            ? "—"
            : check.cited_ids.map((id) => (
                <span key={id} className="block">
                  {id}
                </span>
              ))}
        </dd>
      </dl>
      {issues > 0 && (
        <ul className="flex flex-col gap-1.5">
          {check.format_issues.map((f, i) => (
            <li
              key={`f${i}`}
              className="flex gap-2.5 border border-warn-border bg-warn-soft px-3 py-2.5 text-base leading-normal text-warn-fg"
            >
              <span className="shrink-0 pt-[3px] font-mono text-[13px]">{f.code}</span>
              <span>
                {labelOf(FORMAT_ISSUE_LABELS, f.code)}
                {f.section && ` · ${labelOf(SECTION_LABELS, f.section)}`}: {f.message}
              </span>
            </li>
          ))}
          {check.errors.map((e, i) => (
            <IssueRow key={`e${i}`} issue={e} error />
          ))}
          {check.warnings.map((w, i) => (
            <IssueRow key={`w${i}`} issue={w} error={false} />
          ))}
        </ul>
      )}
    </>
  );
}

/** 5′: the check of the IRAC analysis, and of the rejected last LLM draft when the answer fell back to the frame. */
export function CaseCheckSection({ check }: { check: CaseCheck }) {
  const [open, setOpen] = useState(false);
  const last = check.last_llm_attempt;
  return (
    <Section title="Kiểm tra phân tích" badge={<PassBadge passed={check.passed} />}>
      <CheckDetails check={check} />
      {last && (
        <div className="border bg-surface">
          <button
            type="button"
            aria-expanded={open}
            onClick={() => setOpen((v) => !v)}
            className="flex min-h-11 w-full items-center gap-2 px-3 text-left text-base font-semibold"
          >
            <ChevronDown aria-hidden="true" className={cn("size-4 transition-transform", open && "rotate-180")} />
            <span className="flex-1">Lần sinh cuối của mô hình (bị loại)</span>
            <PassBadge passed={last.passed} />
          </button>
          {open && (
            <div className="flex flex-col gap-2.5 px-3 pb-3">
              <CheckDetails check={last} />
            </div>
          )}
        </div>
      )}
    </Section>
  );
}
