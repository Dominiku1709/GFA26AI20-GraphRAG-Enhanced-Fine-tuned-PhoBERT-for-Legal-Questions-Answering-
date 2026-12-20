import { test as base, expect, type Page } from "@playwright/test";

/**
 * Every test starts with the mock delays off (localStorage["lqa.mockNoDelay"], PRD_FRONTEND 10.9.2) and with reduced
 * motion, so answers appear whole instead of being typed out (FD27); the typing test turns it back on.
 */
export const test = base.extend({
  page: async ({ page }, run) => {
    await page.addInitScript(() => localStorage.setItem("lqa.mockNoDelay", "1"));
    await page.emulateMedia({ reducedMotion: "reduce" });
    await run(page);
  },
});
export { expect };

/** Which server answers: MSW in the browser (default) or the backend in QA_MODE=mock (PRD_FRONTEND 12.2, FS7). */
export const BACKEND = process.env.E2E_TARGET === "backend";
// Scenarios of the backend mock (backend/app/core/config.py MockScenarioName); the others exist only in MSW.
const BACKEND_SCENARIOS = new Set([
  "answered",
  "fallback",
  "refused",
  "partial_refusal",
  "llm_unavailable",
  "failed",
  "busy",
  "queued",
  "case_answered",
  "case_fallback",
  "case_out_of_scope",
  "attachment_ready",
  "attachment_warning",
  "attachment_failed",
]);
const scenarioOf = new WeakMap<Page, string>();

/**
 * Picks the scenario for the next questions and uploads: localStorage for MSW; the X-Mock-Scenario header on
 * POST …/messages and …/attachments for the backend. MSW-only scenarios skip the test on the backend. Can be called
 * again mid-test to switch.
 */
export async function useScenario(page: Page, name: string): Promise<void> {
  test.skip(BACKEND && !BACKEND_SCENARIOS.has(name), `scenario "${name}" exists only in MSW`);
  if (BACKEND) {
    if (!scenarioOf.has(page)) {
      await page.route(/\/api\/v1\/conversations\/[^/]+\/(messages|attachments)$/, (route) => {
        const headers = { ...route.request().headers(), "x-mock-scenario": scenarioOf.get(page)! };
        return route.request().method() === "POST" ? route.continue({ headers }) : route.continue();
      });
    }
    scenarioOf.set(page, name);
    return;
  }
  await page.addInitScript((scenario) => localStorage.setItem("lqa.mockScenario", scenario), name);
  if (page.url().startsWith("http")) await page.evaluate((s) => localStorage.setItem("lqa.mockScenario", s), name);
}

/**
 * Attachments (and so document check) off. MSW: scenario `attachments_off`. Backend: the E2E server has them on,
 * so its /meta is patched here. Call before page.goto.
 */
export async function withFilesOff(page: Page): Promise<void> {
  if (!BACKEND) return useScenario(page, "attachments_off");
  await page.route("**/api/v1/meta", async (route) => {
    const response = await route.fetch();
    const meta = (await response.json()) as { attachments: object; doc_check: object };
    const off = {
      attachments: { ...meta.attachments, enabled: false },
      doc_check: { ...meta.doc_check, enabled: false },
    };
    await route.fulfill({ response, json: { ...meta, ...off } });
  });
}

/** A 1×1 PNG: the mocks check the first bytes, not the name. */
export const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==",
  "base64",
);

/** Picks files through the 📎 button (the page must be in "Kiểm tra văn bản"). */
export async function attach(
  page: Page,
  ...files: { name: string; mimeType: string; buffer: Buffer }[]
): Promise<void> {
  const chooser = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: "Đính kèm tệp" }).click();
  await (await chooser).setFiles(files);
}

/** A fresh contract-valid username: 3–32 of [a-z0-9._]. */
export const newUsername = () => `e2e_${Date.now()}_${Math.floor(Math.random() * 1000)}`;

export const PASSWORD = "matkhau-e2e-123";

export async function registerUser(page: Page, username = newUsername()): Promise<string> {
  await page.goto("/register");
  await page.getByRole("textbox", { name: "Tên đăng nhập", exact: true }).fill(username);
  await page.getByRole("textbox", { name: "Mật khẩu", exact: true }).fill(PASSWORD);
  await page.getByRole("textbox", { name: "Nhập lại mật khẩu", exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Đăng ký" }).click();
  await expect(page).toHaveURL("/chat");
  return username;
}

export async function logout(page: Page): Promise<void> {
  await page.getByRole("button", { name: /^Tài khoản / }).click();
  await page.getByRole("menuitem", { name: "Đăng xuất" }).click();
  await expect(page).toHaveURL("/login");
}

export async function login(page: Page, username: string, remember: boolean): Promise<void> {
  await page.getByRole("textbox", { name: "Tên đăng nhập", exact: true }).fill(username);
  await page.getByRole("textbox", { name: "Mật khẩu", exact: true }).fill(PASSWORD);
  const box = page.getByRole("checkbox", { name: "Ghi nhớ đăng nhập trên thiết bị này" });
  if ((await box.getAttribute("aria-checked")) !== String(remember)) await box.click();
  await page.getByRole("button", { name: "Đăng nhập" }).click();
}

/** History is an inline column from 1280 px; below that it opens as a sheet from the TopBar. */
export async function openHistory(page: Page): Promise<void> {
  if ((page.viewportSize()?.width ?? 0) < 1280) await page.getByRole("button", { name: "Lịch sử trò chuyện" }).click();
}

/** Creates conversations through the API (asking a question, the normal way, comes in FS4). */
export async function seedConversations(page: Page, titles: string[]): Promise<void> {
  await page.evaluate(async (list) => {
    const raw = localStorage.getItem("lqa.auth") ?? sessionStorage.getItem("lqa.auth");
    const { token } = JSON.parse(raw!) as { token: string };
    for (const title of list) {
      await fetch("/api/v1/conversations", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ title }),
      });
    }
  }, titles);
}

/** Turns the MSW delays back on (stages and queue need real timing to be seen). Call before page.goto.
 * The backend mock always has its delays (MOCK_DELAY_MIN/MAX in playwright.config.ts). */
export async function withRealDelays(page: Page): Promise<void> {
  await page.addInitScript(() => localStorage.removeItem("lqa.mockNoDelay"));
}

/** Types a question in the composer and sends it with Enter. */
export async function ask(page: Page, question: string): Promise<void> {
  await page.getByRole("textbox", { name: "Câu hỏi" }).fill(question);
  await page.getByRole("textbox", { name: "Câu hỏi" }).press("Enter");
}

/** Counts POST …/messages requests (E11: a dropped stream must never be re-sent). */
export function countQuestionPosts(page: Page): () => number {
  let n = 0;
  page.on("request", (r) => {
    if (r.method() === "POST" && /\/api\/v1\/conversations\/[^/]+\/messages$/.test(new URL(r.url()).pathname)) n++;
  });
  return () => n;
}

/**
 * Records, in order, each distinct match of `pattern` that shows up on the page. For UI states that last
 * only a moment: asserting them one by one races the stream when the machine is busy.
 */
export async function recordTexts(page: Page, pattern: RegExp): Promise<() => Promise<string[]>> {
  await page.addInitScript((source) => {
    const re = new RegExp(source, "g");
    const seen: string[] = [];
    (window as unknown as { seen: string[] }).seen = seen;
    new MutationObserver(() => {
      for (const m of document.body?.textContent?.matchAll(re) ?? []) if (!seen.includes(m[0])) seen.push(m[0]);
    }).observe(document, { subtree: true, childList: true, characterData: true });
  }, pattern.source);
  return () => page.evaluate(() => (window as unknown as { seen: string[] }).seen);
}
