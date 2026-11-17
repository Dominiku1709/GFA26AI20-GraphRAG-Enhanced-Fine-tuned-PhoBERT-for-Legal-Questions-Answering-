// npm run test:e2e:backend [-- playwright args]: the E2E specs against the backend mock (PRD_FRONTEND 12.2, FS7).
// A script rather than `E2E_TARGET=backend playwright test`, which does not run in cmd / PowerShell.
import { spawnSync } from "node:child_process";

const { status } = spawnSync("npx", ["playwright", "test", ...process.argv.slice(2)], {
  stdio: "inherit",
  shell: true,
  env: { ...process.env, E2E_TARGET: "backend" },
});
process.exit(status ?? 1);
