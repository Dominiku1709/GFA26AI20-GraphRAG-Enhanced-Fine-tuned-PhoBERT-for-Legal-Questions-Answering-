import { expect, it } from "vitest";

import type { Meta } from "@/api/types";

import meta from "../../../contract/examples/meta.json";

import { effectiveMode, enabledModes } from "./modes";

const base = meta as unknown as Meta; // case analysis on, attachments on, doc_check null (contract example)
const docCheck = { enabled: true, experimental: true } as Meta["doc_check"];

it("offers a mode only while /meta has it on; document check also needs attachments", () => {
  expect(enabledModes(undefined)).toEqual(["lookup"]);
  expect(enabledModes(base)).toEqual(["lookup", "case_analysis"]);
  expect(enabledModes({ ...base, doc_check: docCheck })).toEqual(["lookup", "case_analysis", "doc_check"]);
  expect(enabledModes({ ...base, doc_check: docCheck, attachments: null })).toEqual(["lookup", "case_analysis"]);
});

it("a mode that is off falls back to lookup", () => {
  expect(effectiveMode("doc_check", base)).toBe("lookup");
  expect(effectiveMode("case_analysis", base)).toBe("case_analysis");
  expect(effectiveMode("case_analysis", undefined)).toBe("lookup");
});
