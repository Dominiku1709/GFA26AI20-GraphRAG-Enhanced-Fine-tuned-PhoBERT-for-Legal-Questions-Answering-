import AxeBuilder from "@axe-core/playwright";

import { expect, registerUser, test } from "./fixtures";

// PRD_FRONTEND FG5 / 12.1: no serious or critical axe violation on any screen, in both themes.
const PUBLIC = ["/", "/login", "/register", "/khong-co"];
const APP = [
  "/chat",
  "/chat/1668b312-14e6-58ec-ae77-627f28a85419",
  "/documents",
  "/documents/ND332_2026",
  "/documents/ND332_2026/ND332_2026.D9?hl=ND332_2026.D9.K4",
];

for (const scheme of ["light", "dark"] as const) {
  test(`axe, ${scheme}`, async ({ page }) => {
    test.setTimeout(120_000); // 9 pages × (load + axe): ~25 s here, several times that on a CI runner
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
  });
}
