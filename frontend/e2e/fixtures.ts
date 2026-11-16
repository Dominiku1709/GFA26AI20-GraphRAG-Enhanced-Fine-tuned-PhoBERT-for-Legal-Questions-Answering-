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
