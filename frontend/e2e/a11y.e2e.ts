import AxeBuilder from "@axe-core/playwright";

import type { Page } from "@playwright/test";

import { ask, expect, registerUser, test, useScenario } from "./fixtures";

// PRD_FRONTEND FG5 / 12.1: no serious or critical axe violation on any screen, in both themes.
const PUBLIC = ["/", "/login", "/register", "/khong-co"];
const APP = ["/chat", "/documents", "/documents/ND332_2026", "/documents/ND332_2026/ND332_2026.D9?hl=ND332_2026.D9.K4"];

// One answer of every kind the contract examples show (DoD FS5, FS6b: each renders in both themes).
const ANSWERS = ["answered", "fallback", "refused", "partial_refusal", "llm_unavailable", "failed"];
const CASE_ANSWERS = ["case_answered", "case_fallback", "case_out_of_scope"];

/** Asks one question per kind in a new conversation (case answers in "Phân tích tình huống"); returns its path. */
async function conversationWithEveryAnswer(page: Page, answers: string[], caseMode = false): Promise<string> {
  await page.goto("/chat");
  if (caseMode) await page.getByRole("button", { name: "Phân tích tình huống" }).click();
  for (const [i, scenario] of answers.entries()) {
    await useScenario(page, scenario);
    await ask(page, `Câu hỏi thử số ${i + 1}`);
    const done = page.getByRole("button", { name: /^(Câu trả lời hữu ích|Thử lại)$/ });
    await expect(done).toHaveCount(i + 1, { timeout: 15_000 }); // over 5 s for the 4th answer on a CI runner
  }
  return new URL(page.url()).pathname;
}

for (const scheme of ["light", "dark"] as const) {
  test(`axe, ${scheme}`, async ({ page }) => {
    test.setTimeout(180_000); // 10 pages + 9 questions × (load + axe): ~60 s here, several times that on a CI runner
    await page.emulateMedia({ colorScheme: scheme });
    const check = async (path: string) => {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
      const bad = violations
        .filter((v) => v.impact === "serious" || v.impact === "critical")
        .map((v) => `${path} ${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(" | ")}`);
      expect(bad).toEqual([]);
    };
    for (const path of PUBLIC) await check(path);
    await registerUser(page);
    for (const path of APP) await check(path);
    await check(await conversationWithEveryAnswer(page, CASE_ANSWERS, true));
    await check(await conversationWithEveryAnswer(page, ANSWERS));
    // Technical panel of the first answer (inline at 1440, a sheet below 1280)
    await page.getByRole("button", { name: "Chi tiết kỹ thuật" }).first().click();
    await expect(page.getByRole("heading", { name: "Phân tích câu hỏi" })).toBeVisible();
    const url = new URL(page.url());
    await check(url.pathname + url.search);
  });
}
