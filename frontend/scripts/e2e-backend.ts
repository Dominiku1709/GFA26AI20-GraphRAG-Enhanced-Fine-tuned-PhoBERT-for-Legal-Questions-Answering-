// npm run test:e2e:backend [-- playwright args]: the E2E specs against the backend mock (PRD_FRONTEND 12.2, FS7).
// A script rather than `E2E_TARGET=backend playwright test`, which does not run in cmd / PowerShell.
// No shell: arguments such as -g "E16|E17" reach Playwright unchanged.
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const cli = fileURLToPath(new URL("../node_modules/@playwright/test/cli.js", import.meta.url));
const { status } = spawnSync(process.execPath, [cli, "test", ...process.argv.slice(2)], {
  stdio: "inherit",
  env: { ...process.env, E2E_TARGET: "backend" },
});
process.exit(status ?? 1);
