// Files for "Kiểm tra văn bản" and its answer (PRD backend E.5, E.9; contract 5.6, 5.7; PRD_FRONTEND 12.2 E23-E31).
// MSW answers with contract/examples/assistant_message_doc_check.json; the backend mock runs the real check on the
// text of the same sample image, so both give the same six references.
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";

import { attach, BACKEND, expect as baseExpect, PNG, registerUser, test, useScenario, withFilesOff } from "./fixtures";

// The backend reads one file at a time (OCR_MAX_PARALLEL=1), 2.4-3 s each in the mock: with 4 local workers
// a file can wait past 10 s behind the files of other tests.
const expect = baseExpect.configure({ timeout: BACKEND ? 30_000 : 5_000 });

const QUESTION = "Kiểm tra giúp tôi các căn cứ được viện dẫn trong văn bản này.";
const modeButton = (page: Page, name: string) =>
  page.getByRole("group", { name: "Chế độ trả lời" }).getByRole("button", { name, exact: true });
const tray = (page: Page) => page.getByRole("list", { name: "Tệp đính kèm" });
const chip = (page: Page) => tray(page).getByRole("listitem");
const send = (page: Page) => page.getByRole("button", { name: "Gửi câu hỏi" });
const question = (page: Page) => page.getByRole("textbox", { name: "Câu hỏi" });
const image = (name = "van-ban.png") => ({ name, mimeType: "image/png", buffer: PNG });
const card = (page: Page) => page.getByRole("region", { name: "Kết quả kiểm tra văn bản" });
const sentFiles = (page: Page) => page.getByRole("list", { name: "Tệp gửi kèm" });
const isPost = (path: RegExp) => (r: { method(): string; url(): string }) =>
  r.method() === "POST" && path.test(new URL(r.url()).pathname);

async function openDocCheck(page: Page, scenario = "attachment_ready"): Promise<void> {
  await useScenario(page, scenario);
  await registerUser(page);
  await modeButton(page, "Kiểm tra văn bản").click();
}

test("E23: the first file creates the conversation, ⏳ until ready, then the question goes with mode and id", async ({
  page,
}) => {
  await openDocCheck(page);
  await expect(page.getByText(/^Tệp chỉ được đọc thành chữ/)).toBeVisible(); // privacy notice from /meta
  await question(page).fill(QUESTION);

  // body read at once: a later .json() can find it disposed (seen once on the backend target, 1024 px)
  const uploaded = page
    .waitForResponse((r) => isPost(/\/attachments$/)(r.request()))
    .then((r) => r.json() as Promise<{ id: string }>);
  await attach(page, image());
  const { id } = await uploaded;
  await expect(page).toHaveURL(/\/chat\/[^/]+$/);
  await expect(question(page)).toHaveValue(QUESTION); // the draft follows to the new conversation
  await expect(chip(page)).toContainText(/Đang (tải lên|đọc)…/);
  await expect(page.getByText("Đang đọc chữ trong tệp, gửi được khi tệp sẵn sàng.")).toBeVisible();
  await expect(send(page)).toBeDisabled();

  await expect(chip(page)).toContainText("Sẵn sàng");
  await expect(chip(page)).toContainText("Tệp 1 · van-ban.png");
  await expect(page.getByText("1/20 tệp trong hội thoại")).toBeVisible();
  const asked = page.waitForRequest(isPost(/\/messages$/));
  await send(page).click();
  expect((await asked).postDataJSON()).toMatchObject({ content: QUESTION, mode: "doc_check", attachment_ids: [id] });
  await expect(card(page)).toBeVisible();
  await expect(tray(page)).toHaveCount(0); // the sent file left the tray…
  await expect(sentFiles(page)).toContainText("Tệp 1 · van-ban.png"); // …and shows under the question
});

test("E24: a wrong type or a file over max_mb is stopped before upload, with the reason", async ({ page }) => {
  await openDocCheck(page);
  let uploads = 0;
  page.on("request", (r) => void (isPost(/\/attachments$/)(r) && uploads++));
  await attach(page, { name: "ghi-chu.txt", mimeType: "text/plain", buffer: Buffer.from("xin chào") });
  await expect(page.getByText("“ghi-chu.txt” không phải JPEG, PNG, PDF.")).toBeVisible();
  await attach(page, { name: "lon.png", mimeType: "image/png", buffer: Buffer.alloc(10 * 1024 * 1024 + 1) });
  await expect(page.getByText("“lon.png” lớn hơn 10 MB.")).toBeVisible();
  await expect(tray(page)).toHaveCount(0);
  await expect(page).toHaveURL("/chat"); // no file taken, no conversation made
  expect(uploads).toBe(0);
});

test("E25: an ID document ⇒ dialog; “Gỡ tệp” removes it, “Vẫn dùng” keeps it with the warning", async ({ page }) => {
  await openDocCheck(page, "attachment_warning");
  await attach(page, image("giay-to.png"));
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("Tệp có vẻ là giấy tờ tùy thân");
  const deleted = page.waitForRequest((r) => r.method() === "DELETE" && /\/attachments\//.test(r.url()));
  await dialog.getByRole("button", { name: "Gỡ tệp" }).click();
  await deleted;
  await expect(dialog).toHaveCount(0);
  await expect(tray(page)).toHaveCount(0);

  await attach(page, image("giay-to.png"));
  await dialog.getByRole("button", { name: "Vẫn dùng" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(chip(page)).toContainText("Có vẻ là giấy tờ tùy thân");
  await question(page).fill(QUESTION);
  await expect(send(page)).toBeEnabled();
});

test("E26: document check ⇒ the card: summary, references, the fine that does not match; chunks and codes open", async ({
  page,
}) => {
  await openDocCheck(page);
  await attach(page, image());
  await expect(chip(page)).toContainText("Sẵn sàng");
  await question(page).fill(QUESTION);
  await send(page).click();
  const result = card(page);
  await expect(result).toContainText(
    "Đã kiểm tra 6 căn cứ được viện dẫn: 4 hợp lệ, 1 hết hiệu lực, 1 không tồn tại, 0 ngoài phạm vi dữ liệu.",
  );
  const refs = result.getByRole("list", { name: "Căn cứ được viện dẫn" }).getByRole("listitem");
  await expect(refs).toHaveCount(6);
  await expect(refs.nth(1)).toContainText("Nghị định số 13/2023/NĐ-CP");
  await expect(refs.nth(1)).toContainText("Hết hiệu lực");
  await expect(refs.nth(4)).toContainText("Không tồn tại");
  const fine = result.getByRole("list", { name: "Đối chiếu con số" }).getByRole("listitem");
  await expect(fine).toHaveCount(1);
  await expect(fine).toContainText("150.000.000 đồng");
  await expect(fine).toContainText("Không khớp");
  await expect(fine).toContainText("Quy định: từ 70.000.000 đồng đến 100.000.000 đồng");
  await expect(result).toContainText("Hệ thống chỉ kiểm tra căn cứ được viện dẫn");

  // contract 5.7: the chunk of a reference opens in the viewer (text only: the file left the tray)
  await refs.nth(4).getByRole("button", { name: "Tệp 1 · trang 1 · đoạn 4" }).click();
  const viewer = page.getByRole("dialog", { name: "Tệp 1 · van-ban.png" });
  await expect(viewer).toContainText("Tệp gốc không được lưu");
  await expect(viewer.getByRole("listitem").filter({ hasText: "Đoạn 4" })).toBeInViewport();
  await page.keyboard.press("Escape");

  // the code opens its article, the unit highlighted
  await refs.nth(3).getByRole("link", { name: "ND330_2026.D53.K3.Pa" }).click();
  await expect(page).toHaveURL(/\/documents\/ND330_2026\/ND330_2026\.D53\?hl=ND330_2026\.D53\.K3\.Pa$/);
  await page.goBack();
  await page.reload(); // from the history: the card and the file under the question
  await expect(card(page)).toBeVisible();
  await expect(sentFiles(page)).toContainText("Tệp 1 · van-ban.png");
});

test("E27: document check without a usable file ⇒ Gửi stays locked", async ({ page }) => {
  await openDocCheck(page, "attachment_failed");
  await question(page).fill(QUESTION);
  await expect(page.getByText("Hãy đính kèm văn bản cần kiểm tra (nút ghim bên trái) rồi gửi.")).toBeVisible();
  await expect(send(page)).toBeDisabled();
  await question(page).press("Enter");
  await expect(question(page)).toHaveValue(QUESTION); // not sent

  await attach(page, image());
  await expect(chip(page)).toContainText("Không đọc được chữ trong tệp đính kèm");
  await expect(send(page)).toBeDisabled();
});

for (const mode of ["Tra cứu", "Phân tích tình huống"]) {
  test(`E28: 📎 in “${mode}” ⇒ no file picker, a hint and a switch to document check`, async ({ page }) => {
    await registerUser(page);
    await modeButton(page, mode).click();
    let picker = false;
    page.on("filechooser", () => (picker = true));
    await page.getByRole("button", { name: "Đính kèm tệp" }).click();
    const hint = page.getByRole("status").filter({ hasText: "Tệp dùng ở chế độ Kiểm tra văn bản." });
    await hint.getByRole("button", { name: "Chuyển sang Kiểm tra văn bản" }).click();
    await expect(modeButton(page, "Kiểm tra văn bản")).toHaveAttribute("aria-pressed", "true");
    await expect(question(page)).toHaveAttribute("placeholder", /^Đính kèm văn bản rồi nhập yêu cầu/);
    await expect(hint).toHaveCount(0);
    expect(picker).toBe(false);
  });
}

test("E29: a file past its time ⇒ 410 on send ⇒ grey chip and the reason", async ({ page }) => {
  await openDocCheck(page, "attachment_expired"); // MSW only
  await attach(page, image());
  await expect(chip(page)).toContainText("Sẵn sàng");
  await page.waitForTimeout(2_000); // the MSW file expires 2.5 s after upload; the mock has no clock to move
  await question(page).fill(QUESTION);
  await send(page).click();
  await expect(page.getByText("Tệp đính kèm đã quá 24 giờ nên đã bị xoá. Vui lòng tải tệp lên lại.")).toBeVisible();
  await expect(chip(page)).toContainText("Đã hết hạn, hãy tải tệp lên lại");
  await expect(question(page)).toHaveValue(QUESTION);
  await expect(send(page)).toBeDisabled();
});

test("E30: files off ⇒ no 📎 and no “Kiểm tra văn bản”", async ({ page }) => {
  await withFilesOff(page);
  await registerUser(page);
  await expect(modeButton(page, "Phân tích tình huống")).toBeVisible();
  await expect(modeButton(page, "Kiểm tra văn bản")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Đính kèm tệp" })).toHaveCount(0);
});

test("E31: “Xem chữ” ⇒ the text by page and chunk; a corrected chunk is saved, masked again, “Đã sửa”", async ({
  page,
}) => {
  await openDocCheck(page);
  await attach(page, image());
  const open = chip(page).getByRole("button", { name: "Xem chữ" });
  await open.click();
  const viewer = page.getByRole("dialog", { name: "Tệp 1 · van-ban.png" });
  await expect(viewer.getByRole("img", { name: "Ảnh của Tệp 1 · van-ban.png" })).toBeVisible(); // the user's own copy
  await expect(viewer.getByRole("heading", { name: "Trang 1" })).toBeVisible();
  const chunks = viewer.getByRole("listitem");
  await expect(chunks).toHaveCount(5); // contract/examples/attachment_text.json
  await expect(chunks.nth(1)).toContainText("Căn cứ Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15;");

  await viewer.getByRole("button", { name: "Sửa đoạn 2" }).click();
  const box = viewer.getByRole("textbox", { name: "Nội dung đoạn 2" });
  await expect(box).toBeFocused();
  const text = "Căn cứ Nghị định số 13/2023/NĐ-CP; liên hệ 0912345678";
  await box.fill(text);
  const saved = page.waitForRequest((r) => r.method() === "PATCH");
  await viewer.getByRole("button", { name: "Lưu" }).click();
  expect((await saved).postDataJSON()).toEqual({ chunk_id: "F1.P1.C2", text });
  await expect(chunks.nth(1)).toContainText("Căn cứ Nghị định số 13/2023/NĐ-CP; liên hệ [SĐT]"); // masked by the server
  await expect(chunks.nth(1)).toContainText("Đã sửa");
  await expect(viewer.getByRole("button", { name: "Sửa đoạn 2" })).toBeFocused();

  await page.keyboard.press("Escape");
  await expect(viewer).toHaveCount(0);
  await expect(open).toBeFocused();
  await open.click(); // the correction is kept
  await expect(chunks.nth(1)).toContainText("liên hệ [SĐT]");
});

// PRD_FRONTEND FG5: no serious or critical axe violation: warning dialog, chips, viewer (reading and editing).
for (const scheme of ["light", "dark"] as const) {
  test(`axe, files, ${scheme}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: scheme });
    const check = async (where: string) => {
      const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
      const bad = violations
        .filter((v) => v.impact === "serious" || v.impact === "critical")
        .map((v) => `${where} ${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(" | ")}`);
      expect(bad).toEqual([]);
    };
    await openDocCheck(page, "attachment_warning");
    await attach(page, image());
    await expect(page.getByRole("dialog")).toBeVisible();
    await check("dialog");
    await page.keyboard.press("Escape"); // closing keeps the file
    await expect(chip(page)).toContainText("Có vẻ là giấy tờ tùy thân");
    await check("chips");
    await chip(page).getByRole("button", { name: "Xem chữ" }).click();
    await expect(page.getByRole("heading", { name: "Trang 1" })).toBeVisible();
    await check("viewer");
    await page.getByRole("button", { name: "Sửa đoạn 1" }).click();
    await check("viewer, editing");
    await page.keyboard.press("Escape");
    await question(page).fill(QUESTION);
    await send(page).click();
    await expect(card(page)).toBeVisible();
    await check("document check card");
  });
}
