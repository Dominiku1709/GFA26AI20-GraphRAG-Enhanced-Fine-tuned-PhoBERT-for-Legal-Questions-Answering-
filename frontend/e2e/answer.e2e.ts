// How a finished answer looks and what it lets the reader do (PRD_FRONTEND 9.5.2–9.5.4, 12.2 E3–E7, E13).
import type { Page } from "@playwright/test";

import { ask, expect, registerUser, test, useScenario } from "./fixtures";

const QUESTION = "Nộp hồ sơ xin giấy phép kinh doanh sản phẩm an ninh mạng thì chờ bao lâu?";
const badge = (page: Page, text: string) => page.getByText(text, { exact: true });
const citations = (page: Page) => page.getByRole("region", { name: "Căn cứ pháp lý" });

/** Registers, asks once (scenario set beforehand), waits until the answer is complete. */
async function answer(page: Page): Promise<void> {
  await registerUser(page);
  await ask(page, QUESTION);
  await expect(page.getByRole("button", { name: "Câu trả lời hữu ích" })).toBeVisible(); // FeedbackBar = completed
}

test("E3: chips jump to their card; the graph card has its label and reason; the article link", async ({ page }) => {
  await useScenario(page, "answered");
  await answer(page);
  await expect(badge(page, "Đã kiểm tra trích dẫn")).toBeVisible();
  const cards = citations(page).getByRole("listitem");
  await expect(cards).toHaveCount(2);

  await page.getByRole("button", { name: "Căn cứ 2: khoản 4 Điều 9 NĐ 332/2026" }).click();
  const graphCard = cards.nth(1);
  await expect(graphCard).toBeFocused();
  await expect(graphCard).toBeInViewport();
  await expect(graphCard.getByText("Từ đồ thị tri thức")).toBeVisible();
  // {seed} is shown by its location, loaded from GET /units/{seed}. In MSW that first loads the 4.9 MB mock corpus,
  // which took over 5 s on a CI runner (the raw id shows until then).
  await expect(graphCard.getByText("Được khoản 4 Điều 12 NĐ 332/2026 dẫn chiếu tới")).toBeVisible({ timeout: 15_000 });

  // Article found by walking parent_id (PRD_FRONTEND 10.7)
  await expect(cards.nth(0).getByRole("link", { name: "Xem toàn văn Điều 9 →" })).toHaveAttribute(
    "href",
    "/documents/ND332_2026/ND332_2026.D9?hl=ND332_2026.D9.K5",
  );
  await page.getByRole("button", { name: "Căn cứ 1: khoản 5 Điều 9 NĐ 332/2026" }).click();
  await expect(cards.nth(0)).toBeFocused();
});

test("E4: fallback — “Trích nguyên văn” and the explanation", async ({ page }) => {
  await useScenario(page, "fallback");
  await answer(page);
  await expect(badge(page, "Trích nguyên văn")).toBeVisible();
  await expect(page.getByText(/^Bản soạn bằng mô hình chưa vượt qua kiểm tra trích dẫn sau 2 lần/)).toBeVisible();
  await expect(citations(page)).toBeVisible();
});

test("E5: refused — “Không tìm thấy căn cứ”, no citation block", async ({ page }) => {
  await useScenario(page, "refused");
  await answer(page);
  await expect(badge(page, "Không tìm thấy căn cứ")).toBeVisible();
  await expect(citations(page)).toHaveCount(0);
});

test("E6: partial refusal — “Trả lời một phần”", async ({ page }) => {
  await useScenario(page, "partial_refusal");
  await answer(page);
  await expect(badge(page, "Trả lời một phần")).toBeVisible();
  await expect(badge(page, "Đã kiểm tra trích dẫn")).toBeVisible();
});

test("E7: LLM unavailable — system warning banner instead of the explanation", async ({ page }) => {
  await useScenario(page, "llm_unavailable");
  await answer(page);
  await expect(
    page.getByRole("status").filter({ hasText: "Không kết nối được mô hình ngôn ngữ (Ollama)" }),
  ).toBeVisible();
  await expect(page.getByText(/^Bản soạn bằng mô hình chưa vượt qua/)).toHaveCount(0);
  await expect(badge(page, "Trích nguyên văn")).toBeVisible();
});

test("E13: feedback 👍 → undo 👍 → 👎 with a note sends the right PUT / DELETE", async ({ page }) => {
  const calls: string[] = [];
  page.on("request", (r) => {
    if (/\/messages\/[^/]+\/feedback$/.test(new URL(r.url()).pathname))
      calls.push(`${r.method()} ${r.postData() ?? ""}`);
  });
  await useScenario(page, "answered");
  await answer(page);
  const up = page.getByRole("button", { name: "Câu trả lời hữu ích" });
  const down = page.getByRole("button", { name: "Câu trả lời chưa tốt" });

  await up.click();
  await expect(up).toHaveAttribute("aria-pressed", "true");
  await up.click();
  await expect(up).toHaveAttribute("aria-pressed", "false");
  await down.click();
  await expect(down).toHaveAttribute("aria-pressed", "true");
  const note = page.getByRole("textbox", { name: "Góp ý thêm (không bắt buộc)" });
  await note.fill("Thiếu thời hạn kiểm tra hồ sơ.");
  await page.getByRole("button", { name: "Gửi", exact: true }).click();
  await expect(note).toHaveCount(0);

  await expect
    .poll(() => calls)
    .toEqual([
      'PUT {"score":1,"note":null}',
      "DELETE ",
      'PUT {"score":-1,"note":null}',
      'PUT {"score":-1,"note":"Thiếu thời hạn kiểm tra hồ sơ."}',
    ]);
  await page.reload(); // stored on the server
  await expect(page.getByRole("button", { name: "Câu trả lời chưa tốt" })).toHaveAttribute("aria-pressed", "true");
});

test("Copy: codes become locations; toast “Đã sao chép”", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await useScenario(page, "answered");
  await answer(page);
  await page.getByRole("button", { name: "Sao chép câu trả lời" }).click();
  await expect(page.getByText("Đã sao chép")).toBeVisible();
  const copied = await page.evaluate(() => navigator.clipboard.readText());
  expect(copied).toContain("(khoản 5 Điều 9 NĐ 332/2026)");
  expect(copied).not.toContain("[ND332_2026");
});

test("Small talk: a plain message - no badge, no citations, no technical panel, thumbs kept (contract 5.1)", async ({
  page,
}) => {
  await registerUser(page);
  await ask(page, "Xin chào!");
  const reply = page.getByRole("article", { name: /^Câu trả lời của/ });
  await expect(reply.getByRole("button", { name: "Câu trả lời hữu ích" })).toBeVisible();
  await expect(reply).toContainText("LegalQA");
  await expect(reply.getByText("Đã kiểm tra trích dẫn", { exact: true })).toHaveCount(0);
  await expect(reply.getByText(/Trích nguyên văn|giây/)).toHaveCount(0); // no status line
  await expect(citations(page)).toHaveCount(0);
  await expect(reply.getByRole("button", { name: "Chi tiết kỹ thuật" })).toHaveCount(0);
});

test("FD27, FD34: a new answer is typed out word by word, then its cards fade in; a click shows it whole; reopened, all at once", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await useScenario(page, "answered");
  await registerUser(page);
  const replies = page.getByRole("article", { name: /^Câu trả lời của/ });
  const helpful = (n: number) => replies.nth(n).getByRole("button", { name: "Câu trả lời hữu ích" });

  // Checked inside one frame: typing lasts ~2 s, a busy runner may take longer between two expect() calls.
  await ask(page, QUESTION);
  await page.waitForFunction(() => {
    const answer = document.querySelector("article");
    const busy = answer?.querySelector("[aria-busy=true]");
    // part of the text, no cards and no thumbs yet
    return (
      busy && busy.textContent !== "" && !answer?.querySelector("section, button[aria-label='Câu trả lời hữu ích']")
    );
  });
  await expect(helpful(0)).toBeVisible({ timeout: 30_000 }); // room for a slower MAX_TYPING_MS (AnswerContent.tsx)
  await expect(replies.nth(0).locator("[aria-busy=true]")).toHaveCount(0);
  // FD34: then the citation cards fade in one by one
  const delays = (n: number) =>
    replies
      .nth(n)
      .getByRole("region", { name: "Căn cứ pháp lý" })
      .getByRole("listitem")
      .evaluateAll((cards) => cards.map((c) => (c.classList.contains("card-enter") ? c.style.animationDelay : "")));
  expect(await delays(0)).toEqual(["0ms", "200ms"]);

  await ask(page, QUESTION);
  await page.waitForFunction(() => {
    const busy = document.querySelectorAll("article")[1]?.querySelector<HTMLElement>("[aria-busy=true]");
    busy?.click();
    return !!busy;
  });
  await expect(helpful(1)).toBeVisible();

  await page.reload();
  await expect(helpful(1)).toBeVisible();
  await expect(page.locator("article [aria-busy=true]")).toHaveCount(0);
  expect(await delays(1)).toEqual(["", ""]); // history: cards shown at once
});
