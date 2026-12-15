import { expect, it, vi } from "vitest";

import spec from "../../../contract/openapi.yaml?raw";

import { WARNING_LABELS } from "./attachmentLabels";
import {
  ACTION_LABELS,
  CASE_LABELS,
  CONSENT_LABELS,
  DATA_TYPE_LABELS,
  DOMAIN_LABELS,
  FACT_SOURCE_LABELS,
  FORMAT_ISSUE_LABELS,
  labelOf,
  ROLE_LABELS,
  SECTION_LABELS,
  VERDICT_LABELS,
} from "./caseLabels";

/** `enum: [...]` of a component schema in contract/openapi.yaml. */
function enumOf(name: string): string[] {
  const match = new RegExp(`^ {4}${name}:\\n(?: {6}.*\\n)*? {6}enum: \\[([^\\]]+)\\]`, "m").exec(spec);
  if (!match) throw new Error(`enum ${name} not found in openapi.yaml`);
  return match[1]!.split(",").map((v) => v.trim());
}

it.each([
  ["CaseLabel", CASE_LABELS],
  ["ApplicationVerdict", VERDICT_LABELS],
  ["CaseRole", ROLE_LABELS],
  ["CaseDomain", DOMAIN_LABELS],
  ["CaseDataType", DATA_TYPE_LABELS],
  ["CaseAction", ACTION_LABELS],
  ["CaseConsent", CONSENT_LABELS],
  ["CaseFactSource", FACT_SOURCE_LABELS],
  ["FormatIssueCode", FORMAT_ISSUE_LABELS],
  ["CaseSection", SECTION_LABELS],
  ["AttachmentWarningCode", WARNING_LABELS], // v2.3.0
])("every %s value of the contract has a label", (name, labels) => {
  const values = enumOf(name);
  expect(values.length).toBeGreaterThan(1);
  expect(Object.keys(labels).sort()).toEqual([...values].sort());
});

it("an unknown value shows its raw code and warns, without throwing", () => {
  const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
  expect(labelOf(CASE_LABELS, "violation")).toBe("Có dấu hiệu vi phạm");
  expect(labelOf(CASE_LABELS, "new_label")).toBe("new_label");
  expect(warn).toHaveBeenCalledOnce();
  warn.mockRestore();
});
