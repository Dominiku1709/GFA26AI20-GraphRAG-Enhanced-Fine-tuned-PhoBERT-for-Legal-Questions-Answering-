// Technical panel and document reader, reached from an answer (PRD_FRONTEND 9.8, 9.9, 12.2 E14–E15).
import type { Page } from "@playwright/test";

import { ask, BACKEND, expect, registerUser, test, useScenario } from "./fixtures";

async function answer(page: Page): Promise<void> {
  await registerUser(page);
  await ask(page, "Nộp hồ sơ xin giấy phép kinh doanh sản phẩm an ninh mạng thì chờ bao lâu?");
  await expect(page.getByRole("button", { name: "Câu trả lời hữu ích" })).toBeVisible();
}

test("E14: technical panel of a fallback answer shows the first draft and its E6 error", async ({ page }) => {
  await useScenario(page, "fallback");
  await answer(page);
  await page.getByRole("button", { name: "Chi tiết kỹ thuật" }).click();
  await expect(page).toHaveURL(/[?&]debug=/);

  const panel = page.getByRole("heading", { name: "Chi tiết kỹ thuật" }).locator("xpath=../..");
  await expect(panel.getByRole("heading", { name: "Bản nháp đầu" })).toBeVisible();
  await expect(panel.getByText("E6", { exact: true }).first()).toBeVisible();
  await expect(panel.getByText(/^Mô hình .+ · cấu hình/)).toBeVisible();

  await page.getByRole("button", { name: "Đóng chi tiết kỹ thuật" }).click();
  await expect(page).not.toHaveURL(/debug=/);
});

test("E15: from a citation card to Điều 9 with the clause highlighted; outline; previous / next article", async ({
  page,
}) => {
  // Backend mock serves only the units of the contract examples, while its outline lists the whole corpus
  // (docs/logs/frontend/FS7.md, "Vấn đề cho backend"). Remove once the backend serves every unit.
  test.fixme(BACKEND, "backend mock: GET /units/{id} is 404 for units outside the examples");
  await answer(page);
  const answerUrl = page.url();
  await page.getByRole("link", { name: "Xem toàn văn Điều 9 →" }).first().click();
  await expect(page).toHaveURL("/documents/ND332_2026/ND332_2026.D9?hl=ND332_2026.D9.K5");

  await expect(page.getByRole("heading", { level: 2, name: /^Điều 9\. Cấp giấy phép/ })).toBeVisible();
  const cited = page.getByText("Được trích dẫn · tìm trực tiếp");
  await expect(cited).toHaveCount(1);
  await expect(cited).toBeInViewport(); // scrolled to the highlighted clause
  await expect(page.getByRole("navigation", { name: "Vị trí" })).toContainText("Chương II");

  await page.getByRole("link", { name: "Điều sau ›" }).click();
  await expect(page).toHaveURL("/documents/ND332_2026/ND332_2026.D10");
  await expect(page.getByRole("heading", { level: 2, name: /^Điều 10\./ })).toBeVisible();
  await page.getByRole("link", { name: "‹ Điều trước" }).click();
  await expect(page.getByRole("heading", { level: 2, name: /^Điều 9\./ })).toBeVisible();

  // Outline: Chương → Điều links
  await page.goto("/documents/ND332_2026");
  await expect(page.getByRole("heading", { name: "Mục lục" })).toBeVisible();
  await page.getByRole("link", { name: /^Điều 9\./ }).click();
  await expect(page).toHaveURL("/documents/ND332_2026/ND332_2026.D9");

  // "Quay lại câu trả lời" when arriving from an answer
  await page.goto(answerUrl);
  await page.getByRole("link", { name: "Xem toàn văn Điều 9 →" }).first().click();
  await page.getByRole("link", { name: "Quay lại câu trả lời" }).click();
  await expect(page).toHaveURL(answerUrl);
});
