# FS5 — Hiển thị câu trả lời (2026-11-16) — XONG, đã sign-off

Đặc tả: `docs/PRD_FRONTEND.md` (v1.3) mục 13 (FS5), 9.5, 9.5.2–9.5.4, 10.5, 10.7, 12.1, 12.2 (E3–E7, E13). Mọi code nằm trong `frontend/`, cộng thêm 1 dòng ở job `frontend` của `.github/workflows/ci.yml`. Không chạm `backend/`.

## Quyết định của người dùng (2026-11-16)
- Duyệt FS4. Duyệt danh sách việc FS5 ("okay bắt đầu").
- Component test bằng Testing Library + jsdom (PRD 12.1): **không làm**, theo đề nghị của tôi. Người dùng trả lời "okay bắt đầu" mà không chọn riêng câu này. Lý do: mọi file `assistant_message_*.json` đã được render trong trình duyệt thật qua E2E và axe ở cả 2 theme (xem 5.5). Nếu cần làm đúng chữ PRD thì là việc riêng.

## Đã làm
- **5.1** Unit test (`src/lib/*.test.ts`, 13 test):
  - `parseCitations`: đủ các trường hợp tối thiểu ở 10.5 (một mã; `[A; B]`; `[A, B]`; mã không tồn tại; `[1]`, `[EMAIL]`; mã lặp lại; không có mã), cộng thêm **mọi** file `contract/examples/assistant_message_*.json`: mọi mã trong nội dung đều thành chip, không mã nào bị sót lại dưới dạng chữ.
  - Câu lý do GraphRAG: thay `{seed}` bằng vị trí; khi chưa tải xong thì hiện mã; trường hợp 2 bước và `concept`.
  - `lib/format`: ngày theo giờ Việt Nam và số kiểu Việt Nam (10.8).
- **5.2** Rà `AssistantMessage` theo bảng 9.5: badge, hộp giải thích khi trích nguyên văn, banner cảnh báo hệ thống, khung `effective_note`, "Trả lời một phần", khung lỗi. Mọi phần đã có từ FS1/FS4 và đúng bảng, **không cần sửa code**. Đã kiểm bằng E2E E4–E8 và axe.
- **5.3** Căn cứ:
  - `features/documents/units.ts`:
    - `useUnit(id)` gọi `GET /units/{id}`, cache theo `['unit', id]`, không bao giờ cũ (dữ liệu văn bản không đổi khi app đang chạy).
    - `articleOf(id)` đi ngược `parent_id` tới cấp Điều, mỗi bước dùng chung cache trên (10.7).
  - Thẻ căn cứ bỏ hẳn dữ liệu dummy:
    - link "Xem toàn văn Điều n →" lấy số Điều từ unit thật;
    - câu lý do của thẻ đồ thị hiện vị trí thật của `seed` và `via`.
  - Chip trích dẫn: bấm ⇒ cuộn tới thẻ, **chuyển focus vào thẻ** để người dùng bàn phím theo được, nháy viền 1 lần (màu teal cho thẻ đồ thị).
  - CI: chạy `npm run gen:mock-corpus` trước E2E (`data/corpus` có trong git, mất dưới 1 giây). Thiếu bước này thì mock chỉ có 1 unit mẫu, nên link Điều và câu lý do trên CI sẽ khác máy dev.
  - Xoá `articleOf` trong dummy, không còn ai dùng.
- **5.4** `FeedbackBar` thật:
  - 👍/👎 gọi `PUT`/`DELETE …/feedback` (`rateAnswer` trong `features/chat/api.ts`). Giao diện đổi ngay (sửa thẳng tin nhắn trong cache). Lỗi ⇒ trả về trạng thái trước + toast theo bảng 10.6.
  - Request đánh giá của cùng một câu trả lời được **gửi lần lượt**, và phản hồi của server không ghi đè cache. Không làm vậy thì bấm 👍 rồi bỏ 👍 thật nhanh có thể tới server sai thứ tự (server lưu 👍 trong khi giao diện hiện "chưa chọn"), hoặc phản hồi PUT về muộn bật lại nút.
  - Chọn 👎 ⇒ mở ô "Góp ý thêm (không bắt buộc)", tối đa 500 ký tự, có bộ đếm. "Gửi" ⇒ `PUT {score: -1, note}`; "Bỏ qua" để đóng. Ô góp ý tự cuộn vào tầm nhìn khi mở (nếu không, nó nằm sau ô nhập).
  - "Sao chép": `citationsToText` (`lib/citations.ts`, có unit test) thay mã bằng `(vị trí)`, rồi toast "Đã sao chép". Không sao chép được ⇒ toast báo.
- **5.5** E2E (`e2e/answer.e2e.ts`, 3 khổ):
  - **E3**: bấm chip ⇒ thẻ được focus và nằm trong màn hình. Thẻ đồ thị có nhãn "Từ đồ thị tri thức" và câu "Được khoản 4 Điều 12 NĐ 332/2026 dẫn chiếu tới" (vị trí lấy từ API). Link `/documents/ND332_2026/ND332_2026.D9?hl=ND332_2026.D9.K5`.
  - **E4**: trích nguyên văn, có hộp giải thích.
  - **E5**: từ chối, không có khối căn cứ.
  - **E6**: trả lời một phần.
  - **E7**: LLM không sẵn sàng ⇒ banner, không có hộp giải thích.
  - **E13**: 👍 → bỏ 👍 → 👎 → gửi ghi chú ⇒ đúng `PUT {score:1}`, `DELETE`, `PUT {score:-1}`, `PUT {score:-1, note}`, đúng thứ tự. Tải lại trang thì 👎 vẫn được chọn.
  - Sao chép: clipboard chứa "(khoản 5 Điều 9 NĐ 332/2026)", không còn mã.

## Sửa trong lúc làm
- **Test axe không kiểm câu trả lời nào từ FS4**:
  - Test mở `/chat/1668b312-…` (id của dữ liệu mẫu). Từ FS4 dữ liệu là thật, người dùng mới không có hội thoại này, nên trang chuyển về `/chat` và axe chỉ kiểm trang trống.
  - Đã sửa: test axe tự tạo một hội thoại có đủ 6 loại câu trả lời (`answered`, `fallback`, `refused`, `partial_refusal`, `llm_unavailable`, `failed`) rồi kiểm ở cả 2 theme. Không có lỗi axe mức serious/critical.
- **E10 (xếp hàng) trượt 1 lần** ở khổ 1440 khi chạy cả bộ: lúc test kiểm "vị trí 1" thì câu trả lời đã về. Đã đổi sang ghi lại mọi chữ "vị trí…" / "còn khoảng…" đã hiện (helper `recordTexts` trong `e2e/fixtures.ts`), rồi so thứ tự sau khi xong. Chạy lặp 3 lần × 3 khổ đều qua.
- Luật lint `react-hooks` báo nhầm helper Playwright `useScenario` là React hook khi gọi trong hàm tên thường. Đã chuyển lệnh gọi vào trong từng test.

## Kiểm tra cuối phiên (2026-11-16)
- `lint`, `prettier --check`, `typecheck`, `test` (55/55), `test:e2e` (75/75 = 25 kịch bản × 3 khổ, khoảng 2,2 phút trên máy dev), `build`, `check:no-msw` đều pass; `gen:api` không tạo diff.
- Bundle ban đầu **179,4 KB gzip** (FS4: 187,9), cộng chunk icon 13,3 KB, tổng khoảng 193 KB (≤ 250 KB). Giảm vì thẻ căn cứ không còn kéo dữ liệu dummy vào chunk chính.
- Đã chụp và xem lại khổ 1440 (sáng) và 390 (tối): thẻ đồ thị viền teal, có nhãn chữ, icon và câu lý do; thẻ vừa nhảy tới có viền; ô góp ý.
- `git diff c28af8e -- backend/`: rỗng.

## DoD FS5 (PRD 1.3 mục 13)
- [x] Mọi file ví dụ hiển thị không lỗi ở cả 2 theme. Bằng chứng là E2E + axe trong trình duyệt thật (không phải component test, xem quyết định ở trên). `pending` và `failed` đã có từ FS4 (E8, E10).
- [x] Thẻ đồ thị có màu teal, nhãn chữ và câu lý do (E3 + ảnh chụp).
- [x] CI xanh trên GitHub (người dùng xác nhận 2026-11-17).

## Lệch PRD / ghi chú
- **Ô góp ý khi chọn 👎**: PRD ghi "popover". Tôi làm khung mở ngay dưới thanh đánh giá: cùng nội dung và hành vi, không có lớp nổi (trên điện thoại popover dễ bị bàn phím che).
- **`articleOf`**: PRD 10.7 ghi "`clause` ⇒ `parent_id`" (không gọi thêm). Tôi vẫn gọi `GET /units/{Điều}`, vì cần `number` để ghi "Điều n". Lần gọi này được cache chung với trang đọc văn bản (FS6).
- `PUT` gửi `"note": null` khi không có ghi chú (contract cho phép `null`).
- Lỗi `NOT_FOUND` khi đánh giá dùng câu chung của bảng 10.6 ("Cuộc trò chuyện không còn tồn tại."); câu trả lời bị xoá cùng hội thoại nên câu này vẫn đúng.
- Câu miễn trừ cỡ 15 px thay vì 13 px (từ FS1, đã ghi trong code: 8.2 cấm chữ thân < 14 px).
- Chế độ tình huống (9.5.5, `CaseAnalysisCard`) thuộc FS6b, chưa làm.

## Vấn đề tồn đọng
- Còn dummy: `DebugPanel` (dùng `locate`, `getAssistantWithDebug`) và các trang Tra cứu ⇒ FS6. Sau đó xoá `src/dummy/`.
- `npm audit`: còn các lỗi mức moderate trong `typescript-eslint` (có từ FS1).
- Không chạy backend trong phiên này nên không có mục "Vấn đề cho backend".

## Sign-off
- Người duyệt: người dùng (PhucTH) | Ngày: 2026-11-17 | Ghi chú: Duyệt sau khi CI xanh
