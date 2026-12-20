// E2E (PRD_FRONTEND 12.2): one set of specs, two targets. Default: MSW in the browser (`npm run dev:mock`).
// E2E_TARGET=backend (`npm run test:e2e:backend`): `npm run dev` proxying to the backend in QA_MODE=mock.
import { defineConfig, devices } from "@playwright/test";

const PORT = 5174; // not 5173, so a dev server left running does not get reused by mistake
const API_PORT = 8010; // not 8000, same reason
const BACKEND = process.env.E2E_TARGET === "backend";

const web = (command: string, env: Record<string, string> = {}) => ({
  command: `${command} -- --port ${PORT} --strictPort`,
  url: `http://localhost:${PORT}`,
  env,
  reuseExistingServer: !process.env.CI,
});

// Backend mock, no database or model. Env overrides the root .env; limits are raised for the many E2E users
// coming from one address. The mock spreads MOCK_DELAY over the stages (about 0.4-0.5 s each, queue events 1.35 s
// apart): with 0.3-0.6 s in total, frames 50-100 ms apart reached a slow CI runner together and only the last
// stage rendered (E3, E10 and the reduced-motion test failed there).
const api = {
  command: `uv run uvicorn app.main:app --port ${API_PORT}`,
  cwd: "../backend",
  url: `http://localhost:${API_PORT}/api/v1/health`,
  reuseExistingServer: false,
  env: {
    APP_ENV: "dev",
    QA_MODE: "mock",
    MOCK_SCENARIO: "answered",
    MOCK_DELAY_MIN: "2.4",
    MOCK_DELAY_MAX: "3.0",
    CASE_ANALYSIS_ENABLED: "true", // FS6b: E18-E22 (off by default in the backend)
    ATTACHMENTS_ENABLED: "true", // FDK1, FDK2: E23-E31 (both off by default in the backend)
    DOC_CHECK_ENABLED: "true",
    REGISTER_RATE_LIMIT: "10000/minute",
    USER_LOGIN_RATE_LIMIT: "10000/minute",
    RATE_LIMIT_LOOKUP: "10000/minute",
  },
};

export default defineConfig({
  testDir: "e2e",
  testMatch: "**/*.e2e.ts", // not *.spec/*.test: those are picked up by Vitest
  fullyParallel: true,
  timeout: 60_000, // some flows wait on real stage timing or 2 s polls; CI runners are slower
  expect: { timeout: BACKEND ? 10_000 : 5_000 }, // a backend mock answer takes up to 3 s, 5.7 s when queued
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
  webServer: BACKEND
    ? [api, web("npm run dev", { VITE_PROXY_TARGET: `http://localhost:${API_PORT}` })]
    : web("npm run dev:mock"),
});
