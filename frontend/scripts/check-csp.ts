// PRD_FRONTEND 11.3: nginx's CSP allows the inline theme script by its sha256. Run after `npm run build`:
// fails when index.html's inline script changed and nginx.conf was not updated (the theme would be blocked).
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";

const read = (path: string) => readFileSync(new URL(path, import.meta.url), "utf8");
const html = read("../dist/index.html");
const nginx = read("../nginx.conf");

const hashes = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(
  ([, body]) =>
    `'sha256-${createHash("sha256")
      .update(body ?? "")
      .digest("base64")}'`,
);
const missing = hashes.filter((h) => !nginx.includes(h));
if (hashes.length === 0 || missing.length) {
  console.error(`nginx.conf script-src is missing ${missing.join(" ") || "(no inline script found)"}`);
  process.exit(1);
}
console.log(`CSP covers the ${hashes.length} inline script(s)`);
