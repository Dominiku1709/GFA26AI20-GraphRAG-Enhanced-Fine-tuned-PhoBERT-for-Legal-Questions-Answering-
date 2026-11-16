import { expect, openHistory, registerUser, seedConversations, test } from "./fixtures";

test("E0: home page without login — all blocks, only /meta is called, links go the right way", async ({ page }) => {
  const calls: string[] = [];
  page.on("request", (r) => {
    const { pathname } = new URL(r.url());
    if (pathname.startsWith("/api/v1/")) calls.push(pathname);
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "Trợ lý pháp luật về dữ liệu cá nhân và an ninh mạng",
  );
  await expect(page.getByRole("heading", { name: "LegalQA có thể làm gì cho bạn?" })).toBeVisible();
  await expect(page.locator("#cach-hoat-dong")).toBeVisible();
  await expect(page.locator("#pham-vi")).toBeVisible();
  await expect(page.getByRole("contentinfo")).toBeVisible();
  await expect(page.getByText("Phiên bản hiện tại hỗ trợ 12 văn bản còn hiệu lực đến ngày 13/09/2026:")).toBeVisible();
  expect([...new Set(calls)]).toEqual(["/api/v1/meta"]);

  await page.getByRole("link", { name: "Đăng ký sử dụng" }).first().click();
  await expect(page).toHaveURL("/register");
  await page.goto("/");
  await page.getByRole("contentinfo").getByRole("link", { name: "Tra cứu văn bản" }).click();
  await expect(page).toHaveURL("/login?next=%2Fdocuments");
});

test("E12: history — load more, rename, delete", async ({ page }) => {
  await registerUser(page);
  const titles = Array.from({ length: 21 }, (_, i) => `e2e hội thoại ${String(i + 1).padStart(2, "0")}`);
  await seedConversations(page, titles);
  await page.reload();
  await openHistory(page);

  const items = page.getByRole("link", { name: /^e2e hội thoại / });
  await expect(items).toHaveCount(20); // limit=20, newest first
  await page.getByRole("button", { name: "Tải thêm" }).click();
  await expect(items).toHaveCount(21);
  await expect(page.getByRole("button", { name: "Tải thêm" })).toHaveCount(0);

  await page.getByRole("button", { name: "Đổi tên: e2e hội thoại 21" }).click();
  const dialog = page.getByRole("dialog", { name: "Đổi tên cuộc trò chuyện" });
  await dialog.getByRole("textbox").fill("Giấy phép kinh doanh ANM");
  await dialog.getByRole("button", { name: "Lưu" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Giấy phép kinh doanh ANM" })).toBeVisible();

  await page.getByRole("button", { name: "Xoá: e2e hội thoại 20" }).click();
  await page.getByRole("dialog", { name: "Xoá cuộc trò chuyện" }).getByRole("button", { name: "Xoá" }).click();
  await expect(page.getByRole("link", { name: "e2e hội thoại 20" })).toHaveCount(0);
  await expect(items).toHaveCount(19);
});

test("E12: empty history", async ({ page }) => {
  await registerUser(page);
  await openHistory(page);
  await expect(page.getByText("Chưa có cuộc trò chuyện nào.")).toBeVisible();
});

test("E17: no horizontal scroll; menu and history sheets open and close", async ({ page }) => {
  await registerUser(page);
  for (const path of ["/", "/chat", "/documents", "/documents/ND332_2026", "/khong-co"]) {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow, `horizontal scroll on ${path}`).toBeLessThanOrEqual(0);
  }
  await page.goto("/chat");
  const width = page.viewportSize()?.width ?? 0;
  if (width < 1024) {
    await page.getByRole("button", { name: "Mở menu" }).click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toHaveCount(0);
  }
  if (width < 1280) {
    await page.getByRole("button", { name: "Lịch sử trò chuyện" }).click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toHaveCount(0);
  }
});
