import {
  ask,
  countQuestionPosts,
  expect,
  openHistory,
  recordTexts,
  registerUser,
  test,
  useScenario,
  withRealDelays,
} from "./fixtures";

const QUESTION = "Nộp hồ sơ xin giấy phép kinh doanh sản phẩm an ninh mạng thì chờ bao lâu?";
// exact: the StageProgress footer also says "…sau khi đã kiểm tra trích dẫn" (getByText is substring + any case).
const answeredBadge = (page: import("@playwright/test").Page) =>
  page.getByText("Đã kiểm tra trích dẫn", { exact: true });

test("E3: answered — stages shown in order, then the checked answer; the conversation gets its title", async ({
  page,
}) => {
  await withRealDelays(page);
  // Record every label the StageProgress live region shows; checking them one by one would race the stream.
  await page.addInitScript(() => {
    const seen: string[] = [];
    (window as unknown as { stages: string[] }).stages = seen;
    new MutationObserver(() => {
      const text = document.querySelector("[aria-live=polite]")?.textContent;
      if (text && seen.at(-1) !== text) seen.push(text);
    }).observe(document, { subtree: true, childList: true, characterData: true });
  });
  await registerUser(page);
  await ask(page, QUESTION);
  await expect(page).toHaveURL(/\/chat\/[0-9a-f-]{36}$/);
  await expect(page.getByText(QUESTION)).toBeVisible(); // the question shows at once
  await expect(answeredBadge(page)).toBeVisible({ timeout: 30_000 });

  const stages = await page.evaluate(() => (window as unknown as { stages: string[] }).stages);
  // "Đang xếp hàng…" comes only when there is a queue (contract 4.2), so it is not required here.
  const expected = [
    "Đang phân tích câu hỏi…",
    "Đang tìm điều luật liên quan…",
    "Đang mở rộng theo đồ thị tri thức…",
    "Đang soạn câu trả lời…",
    "Đang kiểm tra trích dẫn…",
  ];
  let i = 0;
  for (const label of stages) if (label === expected[i]) i++;
  expect(i, `stages seen: ${stages.join(" → ")}`).toBe(expected.length); // all of them, in this order

  await openHistory(page);
  await expect(page.getByRole("link", { name: QUESTION.slice(0, 60) })).toHaveCount(1); // title = first 60 chars
});

test("E3: a sample card sends straight away", async ({ page }) => {
  await registerUser(page);
  await page.getByRole("button", { name: /Mua bán dữ liệu cá nhân trái phép/ }).click();
  await expect(page).toHaveURL(/\/chat\/[0-9a-f-]{36}$/);
  await expect(answeredBadge(page)).toBeVisible();
});

test("E8: failed — error box, “Thử lại” sends the same question again", async ({ page }) => {
  await useScenario(page, "failed");
  await registerUser(page);
  await ask(page, QUESTION);
  const box = page.getByRole("alert").filter({ hasText: "Đã xảy ra lỗi khi xử lý câu hỏi" });
  await expect(box).toBeVisible();
  await useScenario(page, "answered");
  const posts = countQuestionPosts(page);
  await box.getByRole("button", { name: "Thử lại" }).click();
  await expect(answeredBadge(page)).toBeVisible();
  expect(posts()).toBe(1);
  await expect(page.getByText(QUESTION)).toHaveCount(2); // asked twice: once failed, once answered
});

test("E9: busy — toast, send locked for Retry-After, the question goes back into the composer", async ({ page }) => {
  await useScenario(page, "busy");
  await registerUser(page);
  await ask(page, QUESTION);
  // Retry-After is the server's choice (MSW 10 s, backend mock 15 s); details.eta_seconds is optional (v2.2.0)
  await expect(
    page.getByText(/^Hệ thống đang bận(?: \(ước tính chờ \d+ giây\))?, vui lòng thử lại sau \d+ giây\.$/),
  ).toBeVisible();
  await expect(page.getByText(/Vui lòng thử lại sau \d+ giây\./)).toBeVisible();
  await expect(page.getByRole("textbox", { name: "Câu hỏi" })).toHaveValue(QUESTION);
  await expect(page.getByRole("button", { name: "Gửi câu hỏi" })).toBeDisabled();
});

test("E10: queued — position and countdown, then the answer", async ({ page }) => {
  await useScenario(page, "queued"); // the 2 s between queue events stay even with the mock delays off
  const seen = await recordTexts(page, /Đang xếp hàng — vị trí \d|còn khoảng \d+ giây/);
  await registerUser(page);
  await ask(page, QUESTION);
  await expect(page.getByText("Đang xếp hàng — vị trí 2")).toBeVisible();
  await expect(answeredBadge(page)).toBeVisible({ timeout: 15_000 });
  const texts = await seen();
  const at = (text: string) => texts.indexOf(text);
  expect(at("Đang xếp hàng — vị trí 2"), texts.join(" → ")).toBeGreaterThanOrEqual(0);
  expect(at("Đang xếp hàng — vị trí 1"), texts.join(" → ")).toBeGreaterThan(at("Đang xếp hàng — vị trí 2"));
  expect(
    texts.some((t) => t.startsWith("còn khoảng")),
    texts.join(" → "),
  ).toBe(true);
});

test("E11: stream drops after message.created — the answer is polled; only ONE POST is sent", async ({ page }) => {
  await useScenario(page, "drop");
  await registerUser(page);
  const posts = countQuestionPosts(page);
  await ask(page, QUESTION);
  await expect(answeredBadge(page)).toBeVisible({ timeout: 15_000 }); // 3rd poll, ~6 s
  expect(posts()).toBe(1);
});

test("E11b: rate_limited — countdown from Retry-After, send locked", async ({ page }) => {
  await useScenario(page, "rate_limited");
  await registerUser(page);
  await ask(page, QUESTION);
  await expect(page.getByText(/Vui lòng thử lại sau 1[0-5] giây\./)).toBeVisible();
  await expect(page.getByRole("button", { name: "Gửi câu hỏi" })).toBeDisabled();
});

test("E11b: not_ready — re-sent automatically exactly once after Retry-After", async ({ page }) => {
  await useScenario(page, "not_ready");
  await registerUser(page);
  const posts = countQuestionPosts(page);
  await ask(page, QUESTION);
  await expect(page.getByText("Hệ thống đang khởi động…")).toBeVisible();
  await expect(answeredBadge(page)).toBeVisible({ timeout: 15_000 });
  expect(posts()).toBe(2);
});

test("Reduced motion: the stage spinner is a still dot (PRD 11.1)", async ({ page }) => {
  await withRealDelays(page);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await registerUser(page);
  await ask(page, QUESTION);
  const spinner = page.locator("[aria-live=polite]").locator("xpath=preceding-sibling::span[1]");
  await expect(spinner).toBeVisible();
  const style = await spinner.evaluate((el) => {
    const s = getComputedStyle(el);
    return `${s.animationName} ${s.width} ${s.borderTopWidth}`;
  });
  expect(style).toBe("none 10px 0px");
});
