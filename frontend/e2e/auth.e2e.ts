import { BACKEND, expect, login, logout, PASSWORD, registerUser, test } from "./fixtures";

const stored = (page: import("@playwright/test").Page) =>
  page.evaluate(() => ({
    local: localStorage.getItem("lqa.auth") !== null,
    session: sessionStorage.getItem("lqa.auth") !== null,
  }));

test("E1: register → logout → login with and without “Ghi nhớ”", async ({ page, context }) => {
  const username = await registerUser(page);
  expect(await stored(page)).toEqual({ local: true, session: false }); // register = remember
  await expect(page.getByRole("button", { name: `Tài khoản ${username}` })).toBeVisible();

  await logout(page);
  expect(await stored(page)).toEqual({ local: false, session: false });

  // Without "Ghi nhớ": sessionStorage, kept on reload, gone in a new tab.
  await login(page, username, false);
  await expect(page).toHaveURL("/chat");
  expect(await stored(page)).toEqual({ local: false, session: true });
  await page.reload();
  await expect(page).toHaveURL("/chat");
  const otherTab = await context.newPage();
  await otherTab.goto("/chat");
  await expect(otherTab).toHaveURL("/login?next=%2Fchat");
  await otherTab.close();

  // With "Ghi nhớ": localStorage, a new tab is still logged in.
  await logout(page);
  await login(page, username, true);
  await expect(page).toHaveURL("/chat");
  expect(await stored(page)).toEqual({ local: true, session: false });
  const rememberedTab = await context.newPage();
  await rememberedTab.goto("/chat");
  await expect(rememberedTab).toHaveURL("/chat");
});

test("E1: wrong password and a taken username show the errors of PRD 9.3", async ({ page }) => {
  const username = await registerUser(page);
  await logout(page);
  await page.getByRole("textbox", { name: "Tên đăng nhập", exact: true }).fill(username);
  await page.getByRole("textbox", { name: "Mật khẩu", exact: true }).fill("sai-mat-khau");
  await page.getByRole("button", { name: "Đăng nhập" }).click();
  await expect(page.getByRole("alert")).toHaveText("Tên đăng nhập hoặc mật khẩu không đúng.");

  await page.goto("/register");
  await page.getByRole("textbox", { name: "Tên đăng nhập", exact: true }).fill(username.toUpperCase());
  await page.getByRole("textbox", { name: "Mật khẩu", exact: true }).fill(PASSWORD);
  await page.getByRole("textbox", { name: "Nhập lại mật khẩu", exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Đăng ký" }).click();
  const field = page.getByRole("textbox", { name: "Tên đăng nhập", exact: true });
  await expect(field).toHaveAttribute("aria-invalid", "true");
  await expect(page.getByText("Tên đăng nhập đã được sử dụng.")).toBeVisible();
});

test("E2: /chat without logging in → /login?next=/chat → back to /chat", async ({ page }) => {
  const username = await registerUser(page);
  await logout(page);
  await page.goto("/chat");
  await expect(page).toHaveURL("/login?next=%2Fchat");
  await login(page, username, true);
  await expect(page).toHaveURL("/chat");
  // Logged in: /login and /register send you on to the app.
  await page.goto("/register");
  await expect(page).toHaveURL("/chat");
});

test("token expired on the server ⇒ 401 ⇒ logged out with a toast, ?next= kept (FS2 DoD)", async ({ page }) => {
  test.skip(BACKEND, "edits the MSW database");
  await registerUser(page);
  // Expire every session in the mock db (PRD_FRONTEND FS2 DoD: edit expires_at in lqa.mockdb).
  await page.evaluate(() => {
    const db = JSON.parse(localStorage.getItem("lqa.mockdb")!);
    for (const s of db.sessions) s.expires_at = "2020-01-01T00:00:00.000Z";
    localStorage.setItem("lqa.mockdb", JSON.stringify(db));
  });
  await page.reload(); // RequireAuth calls GET /auth/me ⇒ 401
  await expect(page).toHaveURL("/login?next=%2Fchat");
  await expect(page.getByText("Phiên đăng nhập đã hết hạn.")).toBeVisible();
  expect(await page.evaluate(() => localStorage.getItem("lqa.auth"))).toBeNull();
});
