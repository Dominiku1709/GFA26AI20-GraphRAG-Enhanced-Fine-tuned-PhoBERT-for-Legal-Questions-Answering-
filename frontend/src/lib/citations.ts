// Split answer content into text and citation chips (contract 5.2, PRD_FRONTEND 10.5).
export type Segment = { type: "text"; value: string } | { type: "cite"; id: string; index: number };

const BRACKET = /\[([^[\]]+)\]/g;

export function parseCitations(content: string, citationIds: readonly string[]): Segment[] {
  const indexOf = new Map(citationIds.map((id, i) => [id, i + 1]));
  const out: Segment[] = [];
  const pushText = (value: string) => {
    if (!value) return;
    const last = out[out.length - 1];
    if (last?.type === "text") last.value += value;
    else out.push({ type: "text", value });
  };

  let cursor = 0;
  for (const match of content.matchAll(BRACKET)) {
    const start = match.index;
    pushText(content.slice(cursor, start));
    cursor = start + match[0].length;

    const tokens = (match[1] ?? "").split(/[;,]/).map((t) => t.trim());
    const known = tokens.filter((t) => indexOf.has(t));
    if (known.length === 0) {
      pushText(match[0]);
      continue;
    }
    const unknown = tokens.filter((t) => t && !indexOf.has(t));
    for (const id of known) out.push({ type: "cite", id, index: indexOf.get(id) ?? 0 });
    if (unknown.length) pushText(`[${unknown.join("; ")}]`);
  }
  pushText(content.slice(cursor));
  return out;
}

/** Content for the clipboard: each bracket of known codes becomes "(location; location)"; the rest is kept. */
export function citationsToText(content: string, citations: readonly { id: string; location: string }[]): string {
  const where = new Map(citations.map((c) => [c.id, c.location]));
  return content.replace(BRACKET, (whole, inner: string) => {
    const tokens = inner.split(/[;,]/).map((t) => t.trim());
    return tokens.every((t) => where.has(t)) ? `(${tokens.map((t) => where.get(t)).join("; ")})` : whole;
  });
}
