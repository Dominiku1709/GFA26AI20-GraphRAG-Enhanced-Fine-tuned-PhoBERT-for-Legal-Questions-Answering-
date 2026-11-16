import { test as base, expect, type Page } from "@playwright/test";

/** Every test starts with the mock delays off (localStorage["lqa.mockNoDelay"], PRD_FRONTEND 10.9.2). */
export const test = base.extend({
  page: async ({ page }, run) => {
    await page.addInitScript(() => localStorage.setItem("lqa.mockNoDelay", "1"));
    await run(page);
  },
});
export { expect };

/** Picks the MSW scenario for the next questions (PRD_FRONTEND 12.2). */
export async function useScenario(page: Page, name: string): Promise<void> {
  await page.addInitScript((scenario) => localStorage.setItem("lqa.mockScenario", scenario), name);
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

/** Turns the mock delays back on (stages and queue need real timing to be seen). Call before page.goto. */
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
