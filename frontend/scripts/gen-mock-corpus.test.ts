import { expect, it } from "vitest";

import type { DocumentList } from "../src/api/types.ts";
import { buildCorpus } from "./gen-mock-corpus.ts";

const row = (id: string, level: string, number: string, parent_id: string | null, order: number, extra = {}) => ({
  id,
  doc_id: "ND332_2026",
  level,
  number,
  parent_id,
  order,
  heading: "",
  lead: "",
  text: "",
  status: "con_hieu_luc",
  path: [],
  ...extra,
});

it("maps corpus rows to contract units and a chapter → article outline", () => {
  const rows = [
    row("ND332_2026.CII", "chuong", "II", null, 1, { heading: "ĐIỀU KIỆN" }),
    row("ND332_2026.D9", "dieu", "9", "ND332_2026.CII", 2, { heading: "Cấp giấy phép", full_text: "Điều 9. …" }),
    row("ND332_2026.D9.K2", "khoan", "2", "ND332_2026.D9", 3, { lead: "Hồ sơ gồm:", text: "Hồ sơ gồm:" }),
    row("ND332_2026.D9.K2.Pa", "diem", "a", "ND332_2026.D9.K2", 4, { text: "Văn bản đề nghị;" }),
  ];
  const documents = { items: [{ doc_id: "ND332_2026", short_title: "NĐ 332/2026" }] } as DocumentList;
  const { units, outlines } = buildCorpus(rows as Parameters<typeof buildCorpus>[0], documents);

  expect(units["ND332_2026.D9.K2.Pa"]).toMatchObject({
    level: "point",
    location: "điểm a khoản 2 Điều 9 NĐ 332/2026",
    status: "in_force",
  });
  expect(units["ND332_2026.D9.K2"]).toMatchObject({
    text: "Hồ sơ gồm:\na) Văn bản đề nghị;",
    children_ids: ["ND332_2026.D9.K2.Pa"],
  });
  expect(units["ND332_2026.D9"]!.text).toBe("Điều 9. …");
  expect(outlines["ND332_2026"]!.items).toEqual([
    {
      id: "ND332_2026.CII",
      level: "chapter",
      number: "II",
      heading: "ĐIỀU KIỆN",
      children: [{ id: "ND332_2026.D9", level: "article", number: "9", heading: "Cấp giấy phép", children: [] }],
    },
  ]);
});
