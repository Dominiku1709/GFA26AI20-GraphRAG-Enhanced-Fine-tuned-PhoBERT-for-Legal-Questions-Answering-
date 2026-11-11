// FD18: the demo build must not contain MSW. Run after `npm run build`.
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const dist = fileURLToPath(new URL("../dist/", import.meta.url));
const hits = readdirSync(dist, { recursive: true, encoding: "utf8" })
  .filter((f) => /\.(js|html|css|json)$/.test(f) || f.includes("mockServiceWorker"))
  .filter(
    (f) => f.includes("mockServiceWorker") || /mockServiceWorker|\bmsw\b/.test(readFileSync(join(dist, f), "utf8")),
  );
if (hits.length) {
  console.error(`MSW found in dist/: ${hits.join(", ")}`);
  process.exit(1);
}
console.log("dist/ has no MSW");
