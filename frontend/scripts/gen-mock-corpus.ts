// Build src/mocks/fixtures/corpus.json (units + outlines) from ../data/corpus for the MSW mock (PRD_FRONTEND 10.9.5).
// Run: npm run gen:mock-corpus. Mapping follows contract/API_CONTRACT.md section 9 and rules 7 and 16.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import type { DocumentList, DocumentOutline, OutlineNode, Unit } from "../src/api/types.ts";

interface CorpusRow {
  id: string;
  doc_id: string;
  level: "chuong" | "muc" | "dieu" | "khoan" | "diem";
  number: string;
  parent_id: string | null;
  order: number;
  heading: string;
  lead: string;
  text: string;
  status: "con_hieu_luc" | "het_hieu_luc";
  path: string[];
  full_text?: string;
}

export interface MockCorpus {
  units: Record<string, Unit>;
  outlines: Record<string, DocumentOutline>;
}

const LEVEL = { chuong: "chapter", muc: "section", dieu: "article", khoan: "clause", diem: "point" } as const;
const LABEL = { chuong: "Chương", muc: "Mục", dieu: "Điều", khoan: "khoản", diem: "điểm" } as const;
const OUTLINE_LEVELS = new Set<CorpusRow["level"]>(["chuong", "muc", "dieu"]);

export function buildCorpus(rows: CorpusRow[], documents: DocumentList): MockCorpus {
  const shortTitle = new Map(documents.items.map((d) => [d.doc_id, d.short_title]));
  const byId = new Map(rows.map((r) => [r.id, r]));
  const children = new Map<string, CorpusRow[]>();
  for (const r of [...rows].sort((a, b) => a.order - b.order)) {
    if (r.parent_id) children.set(r.parent_id, [...(children.get(r.parent_id) ?? []), r]);
  }

  // "điểm a khoản 2 Điều 9 NĐ 332/2026": the unit and its ancestors up to the article; chapter/section stand alone.
  const location = (r: CorpusRow): string => {
    const parts = [`${LABEL[r.level]} ${r.number}`];
    for (let p = r; p.level === "khoan" || p.level === "diem";) {
      const parent = p.parent_id ? byId.get(p.parent_id) : undefined;
      if (!parent) break;
      parts.push(`${LABEL[parent.level]} ${parent.number}`);
      p = parent;
    }
    return `${parts.join(" ")} ${shortTitle.get(r.doc_id) ?? r.doc_id}`;
  };

  // Contract rule 7: an article/clause with sub-units = lead-in + its sub-units (article: full_text).
  const text = (r: CorpusRow): string => {
    if (r.full_text) return r.full_text;
    const kids = children.get(r.id) ?? [];
    if (r.level === "khoan" && kids.length)
      return [r.lead || r.text, ...kids.map((k) => `${k.number}) ${k.text}`)].join("\n");
    return r.text;
  };

  const units: Record<string, Unit> = {};
  for (const r of rows) {
    units[r.id] = {
      id: r.id,
      doc_id: r.doc_id,
      document_short_title: shortTitle.get(r.doc_id) ?? r.doc_id,
      level: LEVEL[r.level],
      number: r.number,
      location: location(r),
      heading: r.heading,
      path: r.path,
      text: text(r),
      parent_id: r.parent_id,
      children_ids: (children.get(r.id) ?? []).map((k) => k.id),
      status: r.status === "con_hieu_luc" ? "in_force" : "expired",
    };
  }

  // Contract rule 16: chapter → section → article, document order, no clauses/points.
  const node = (r: CorpusRow): OutlineNode => ({
    id: r.id,
    level: LEVEL[r.level] as OutlineNode["level"],
    number: r.number,
    heading: r.heading,
    children: (children.get(r.id) ?? []).filter((k) => OUTLINE_LEVELS.has(k.level)).map(node),
  });
  const outlines: Record<string, DocumentOutline> = {};
  for (const r of [...rows].sort((a, b) => a.order - b.order)) {
    if (!OUTLINE_LEVELS.has(r.level) || (r.parent_id && byId.has(r.parent_id))) continue;
    (outlines[r.doc_id] ??= { doc_id: r.doc_id, items: [] }).items.push(node(r));
  }
  return { units, outlines };
}

const here = dirname(fileURLToPath(import.meta.url));
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const unitsPath = resolve(here, "../../data/corpus/units.jsonl");
  const out = resolve(here, "../src/mocks/fixtures/corpus.json");
  if (!existsSync(unitsPath)) {
    console.warn(`Không thấy ${unitsPath}: mock chỉ dùng documents.json + unit.json trong contract/examples.`);
    process.exit(0);
  }
  const rows = readFileSync(unitsPath, "utf8")
    .split("\n")
    .filter((l) => l.trim())
    .map((l) => JSON.parse(l) as CorpusRow);
  const documents = JSON.parse(
    readFileSync(resolve(here, "../../contract/examples/documents.json"), "utf8"),
  ) as DocumentList;
  const corpus = buildCorpus(rows, documents);
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, JSON.stringify(corpus));
  console.log(`${Object.keys(corpus.units).length} units, ${Object.keys(corpus.outlines).length} outlines → ${out}`);
}
