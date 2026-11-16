// E2E against the MSW mock (PRD_FRONTEND 12.2). The backend target (E2E_TARGET=backend) comes with FS7.
import { defineConfig, devices } from "@playwright/test";

const PORT = 5174; // not 5173, so a dev server left running does not get reused by mistake

export default defineConfig({
  testDir: "e2e",
  testMatch: "**/*.e2e.ts", // not *.spec/*.test: those are picked up by Vitest
  fullyParallel: true,
  timeout: 60_000, // some flows wait on real stage timing or 2 s polls; CI runners are slower
  // More workers overload the Vite dev server (pages load as hundreds of separate modules); CI runners have 4 vCPU.
  workers: process.env.CI ? 2 : 4,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: { baseURL: `http://localhost:${PORT}`, trace: "retain-on-failure" },
  // PRD_FRONTEND 7 and E17: every spec runs at 390, 1024 and 1440 px.
  projects: [
    { name: "390", use: { ...devices["Desktop Chrome"], viewport: { width: 390, height: 844 } } },
    { name: "1024", use: { ...devices["Desktop Chrome"], viewport: { width: 1024, height: 768 } } },
    { name: "1440", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
  ],
  webServer: {
    command: `npm run dev:mock -- --port ${PORT} --strictPort`,
    url: `http://localhost:${PORT}`,
    reuseExistingServer: !process.env.CI,
  },
});
