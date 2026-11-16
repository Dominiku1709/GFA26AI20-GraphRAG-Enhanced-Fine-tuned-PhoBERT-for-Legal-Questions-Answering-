import { describe, expect, it } from "vitest";

import type { AssistantMessage } from "@/api/types";

import { citationsToText, parseCitations } from "./citations";

const IDS = ["A.D1", "B.D2.K3"];
const cite = (id: string) => ({ type: "cite", id, index: IDS.indexOf(id) + 1 });
const text = (value: string) => ({ type: "text", value });

// PRD_FRONTEND 10.5: the minimum cases.
describe("parseCitations", () => {
  it("one code", () => {
    expect(parseCitations("Xem [A.D1].", IDS)).toEqual([text("Xem "), cite("A.D1"), text(".")]);
  });

  it("several codes with ; or ,", () => {
    expect(parseCitations("[A.D1; B.D2.K3]", IDS)).toEqual([cite("A.D1"), cite("B.D2.K3")]);
    expect(parseCitations("[A.D1,B.D2.K3]", IDS)).toEqual([cite("A.D1"), cite("B.D2.K3")]);
  });

  it("unknown codes and brackets that are not codes stay as text", () => {
    expect(parseCitations("Số [1], thư [EMAIL], mã [X.D9].", IDS)).toEqual([text("Số [1], thư [EMAIL], mã [X.D9].")]);
  });

  it("a bracket mixing known and unknown codes: chips for the known, text for the rest", () => {
    expect(parseCitations("[A.D1; X.D9]", IDS)).toEqual([cite("A.D1"), text("[X.D9]")]);
  });

  it("a repeated code gets the same number each time", () => {
    expect(parseCitations("[B.D2.K3] và [B.D2.K3]", IDS)).toEqual([cite("B.D2.K3"), text(" và "), cite("B.D2.K3")]);
  });

  it("content without codes", () => {
    expect(parseCitations("Không có mã.", IDS)).toEqual([text("Không có mã.")]);
    expect(parseCitations("", IDS)).toEqual([]);
  });

  it("every code in the contract examples is one of the message's citations", () => {
    const examples = import.meta.glob<{ default: AssistantMessage }>(
      "../../../contract/examples/assistant_message_*.json",
      {
        eager: true,
      },
    );
    expect(Object.keys(examples).length).toBeGreaterThanOrEqual(7);
    for (const { default: m } of Object.values(examples)) {
      const ids = m.citations.map((c) => c.id);
      const segments = parseCitations(m.content ?? "", ids);
      const cited = new Set(segments.flatMap((s) => (s.type === "cite" ? [s.id] : [])));
      expect([...cited].sort()).toEqual([...ids].sort());
      // Nothing that looks like a known code is left as plain text.
      for (const s of segments) if (s.type === "text") for (const id of ids) expect(s.value).not.toContain(id);
    }
  });
});

describe("citationsToText", () => {
  const citations = [
    { id: "A.D1", location: "Điều 1 Luật A" },
    { id: "B.D2.K3", location: "khoản 3 Điều 2 NĐ B" },
  ];
  it("replaces codes with their location and keeps anything else", () => {
    expect(citationsToText("Xem [A.D1; B.D2.K3], số [1], mã [X.D9].", citations)).toBe(
      "Xem (Điều 1 Luật A; khoản 3 Điều 2 NĐ B), số [1], mã [X.D9].",
    );
  });
});
