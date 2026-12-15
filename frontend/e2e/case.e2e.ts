// Case-analysis mode, experimental (PRD_FRONTEND 9.4, 9.5.5, 9.6, 9.8, FD21-FD24; 12.2 E18-E22).
import type { Page } from "@playwright/test";

import { ask, expect, registerUser, test, useScenario, withRealDelays } from "./fixtures";

const SITUATION =
  "Công ty tôi bán danh sách số điện thoại khách hàng cho đối tác, không hỏi ý kiến khách. Có vi phạm không?";
const modeGroup = (page: Page) => page.getByRole("group", { name: "Chế độ trả lời" });
const caseButton = (page: Page) => modeGroup(page).getByRole("button", { name: "Phân tích tình huống" });
const lookupButton = (page: Page) => modeGroup(page).getByRole("button", { name: "Tra cứu" });
const card = (page: Page) => page.getByRole("region", { name: "Phân tích tình huống" });
const helpful = (page: Page) => page.getByRole("button", { name: "Câu trả lời hữu ích" });

async function askCase(page: Page, scenario: string): Promise<void> {
  await useScenario(page, scenario);
  await registerUser(page);
  await caseButton(page).click();
  await ask(page, SITUATION);
}

test("E18: case analysis - six steps with “Trích tình tiết”, then the IRAC card, facts and technical panel", async ({
  page,
}) => {
  await withRealDelays(page);
  await askCase(page, "case_answered");
  await expect(page.getByRole("listitem").filter({ hasText: /^Trích tình tiết/ })).toBeVisible();
  await expect(page.getByRole("listitem").filter({ hasText: /^Phân tích IRAC/ })).toBeVisible();

  await expect(card(page)).toBeVisible({ timeout: 30_000 });
  await expect(card(page).getByText("Thử nghiệm", { exact: true })).toBeVisible();
  await expect(card(page).getByText("Có dấu hiệu vi phạm", { exact: true })).toBeVisible();
  for (const heading of ["Vấn đề", "Quy định", "Áp dụng", "Kết luận", "Cần làm rõ thêm"])
    await expect(card(page).getByRole("heading", { name: heading, exact: true })).toBeVisible();
  await expect(card(page).getByText("Không đáp ứng", { exact: true }).filter({ visible: true }).first()).toBeVisible();
  await expect(card(page).getByText(/chưa được đánh giá định lượng/)).toBeVisible();

  // Facts are folded by default; unknown values are left out.
  const facts = card(page).getByRole("button", { name: "Tình tiết đã nhận diện" });
  await expect(facts).toHaveAttribute("aria-expanded", "false");
  await facts.click();
  for (const chip of ["Chủ thể dữ liệu", "Quảng cáo", "Im lặng (không trả lời)", "Không thu tiền"])
    await expect(card(page).getByRole("listitem").filter({ hasText: chip }).first()).toBeVisible();
  const chips = page.locator(`[id="${await facts.getAttribute("aria-controls")}"]`);
  await expect(chips.getByText("Chưa rõ", { exact: true })).toHaveCount(0); // data_type is unknown here

  // Chips jump to their legal-basis card, as in lookup mode.
  await card(page)
    .getByRole("button", { name: /^Căn cứ 4:/ })
    .first()
    .click();
  await expect(page.getByRole("region", { name: "Căn cứ pháp lý" }).getByRole("listitem").nth(3)).toBeFocused();

  await page.getByRole("button", { name: "Chi tiết kỹ thuật" }).click();
  const panel = page.getByRole("heading", { name: "Kiểm tra phân tích" });
  await expect(panel).toBeVisible();
  await expect(page.getByRole("heading", { name: "Tình tiết đã nhận diện" })).toBeVisible();
  await expect(page.getByText("Lần gọi LLM")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Kiểm tra câu trả lời cuối" })).toHaveCount(0);
});

test("E19: out of scope - only the refusal, no application table and no legal basis", async ({ page }) => {
  await askCase(page, "case_out_of_scope");
  await expect(helpful(page)).toBeVisible();
  await expect(card(page).getByText("Ngoài phạm vi văn bản", { exact: true })).toBeVisible();
  await expect(card(page).getByText(/Không tìm thấy căn cứ trong các văn bản/)).toBeVisible();
  await expect(card(page).getByRole("heading", { name: "Áp dụng" })).toHaveCount(0);
  await expect(card(page).getByRole("button", { name: "Tình tiết đã nhận diện" })).toHaveCount(0);
  await expect(page.getByRole("region", { name: "Căn cứ pháp lý" })).toHaveCount(0);
});

test("E20: rule-based frame - the explanation sits before “Vấn đề”; “Chưa tự kết luận (trích căn cứ)”", async ({
  page,
}) => {
  await askCase(page, "case_fallback");
  await expect(helpful(page)).toBeVisible();
  await expect(page.getByText("Khung đối chiếu", { exact: true })).toBeVisible(); // status badge
  await expect(card(page).getByText("Chưa tự kết luận (trích căn cứ)", { exact: true })).toBeVisible();
  const box = card(page).getByText(/chỉ trình bày khung đối chiếu và nguyên văn căn cứ, không tự kết luận/);
  await expect(box).toBeVisible();
  const before = await box.evaluate((el) => {
    const issue = Array.from(document.querySelectorAll("h4")).find((h) => h.textContent === "Vấn đề")!;
    return Boolean(el.compareDocumentPosition(issue) & Node.DOCUMENT_POSITION_FOLLOWING);
  });
  expect(before).toBe(true);
  // Lookup's explanation box is not shown for a case answer.
  await expect(page.getByText(/trả về nguyên văn các điều khoản liên quan/)).toHaveCount(0);
});

test("E21: switched off - no switch, no case cards; a case question with a stale /meta ⇒ toast, back to lookup", async ({
  page,
}) => {
  await registerUser(page); // /meta (case on) is now cached
  await expect(modeGroup(page)).toBeVisible();
  await expect(page.getByText("TÌNH HUỐNG", { exact: true })).toHaveCount(2);

  await useScenario(page, "case_disabled"); // the server turns it off; the page still has the old /meta
  await page.getByRole("button", { name: /Công ty tôi bán danh sách số điện thoại/ }).click();
  await expect(page.getByText("Chế độ phân tích tình huống đang tạm tắt.")).toBeVisible();
  await expect(caseButton(page)).toHaveCount(0); // /meta refetched: the case switch is gone (doc check may stay)
  await expect(page.getByRole("textbox", { name: "Câu hỏi" })).toHaveValue(/Công ty tôi bán danh sách/); // to resend

  await page.goto("/chat");
  await expect(page.getByText("ĐỊNH NGHĨA")).toBeVisible();
  await expect(page.getByText("TÌNH HUỐNG", { exact: true })).toHaveCount(0);
  await expect(caseButton(page)).toHaveCount(0);
});

test("E22: the mode is not kept across a reload (FD21)", async ({ page }) => {
  await registerUser(page);
  await caseButton(page).click();
  await expect(caseButton(page)).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("textbox", { name: "Câu hỏi" })).toHaveAttribute("placeholder", /Kể lại tình huống/);
  await page.reload();
  await expect(lookupButton(page)).toHaveAttribute("aria-pressed", "true");
  await expect(caseButton(page)).toHaveAttribute("aria-pressed", "false");
});
