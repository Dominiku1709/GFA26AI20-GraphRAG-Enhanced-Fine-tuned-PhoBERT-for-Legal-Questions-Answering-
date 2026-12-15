# FS6b — Chế độ phân tích tình huống, thử nghiệm (2026-11-21) — XONG, đã sign-off (2026-12-15)

Đặc tả: `docs/PRD_FRONTEND.md` (v1.4) mục 13 (FS6b), 9.4, 9.5.1, 9.5.5, 9.6, 9.8, 10.9.4–10.9.5, 12.2 (E18–E22), phụ lục B.2, FD21–FD26; contract v2.2.0 mục 5.5. Mọi code nằm trong `frontend/`, không chạm `backend/`.

## Quyết định của người dùng (2026-11-21)
- Duyệt danh sách việc FS6b ("duyệt FS6b, làm luôn đi"). Backend đã duyệt C3 ngày 2026-11-20.
- Bỏ 2 `test.fixme` trong bước 6b.9 (backend mock đã phục vụ mọi unit).

## Đã làm
- **6b.1** `info.version` = 2.2.0; `npm run gen:api` không ra thay đổi (type đã có `case_analysis`). Thêm export type `Case*`, `ApplicationItem`, `AnswerMode`… vào `api/types.ts`.
- **6b.2** `lib/caseLabels.ts`: nhãn phụ lục B.2, nhãn stage và 6 bước của chế độ tình huống, các câu cố định (chân thẻ, hộp giải thích, placeholder, gợi ý, toast). `labelOf()`: giá trị lạ ⇒ hiện mã thô + `console.warn`, không crash. Unit test đọc enum trực tiếp từ `contract/openapi.yaml` (10 enum), backend thêm giá trị mới mà thiếu nhãn ⇒ test đỏ.
- **6b.3**
  - `ModeToggle` ("Tra cứu" | "Phân tích tình huống" + "Thử nghiệm", `aria-pressed`, khoá khi đang xử lý) ở hàng dưới ô nhập. Chế độ tình huống: placeholder "Kể lại tình huống…" và dòng gợi ý "tối đa 3 câu/phút".
  - `prefs.mode` không persist (FD21; unit test). Request gửi kèm `mode`; chế độ tình huống chỉ gửi khi `/meta.case_analysis.enabled`.
  - FD24: `/meta` tắt (hoặc chưa tải) ⇒ ẩn công tắc và 2 thẻ mẫu tình huống. `409 MODE_UNAVAILABLE` ⇒ toast "Chế độ phân tích tình huống đang tạm tắt.", về "Tra cứu", tải lại `/meta`, câu hỏi trả về ô nhập để gửi lại.
  - Trang mới: 6 thẻ mẫu (lưới 3 cột từ 1024 px). Thẻ "TÌNH HUỐNG" có nhãn "Thử nghiệm", bấm ⇒ chuyển công tắc rồi gửi; thẻ tra cứu đưa công tắc về "Tra cứu".
- **6b.4** `StageProgress` theo `mode` của câu trả lời (biết từ lúc `pending`): 6 bước, nhãn stage B.2, nhãn "Thử nghiệm", dòng soạn lại / khung đối chiếu, chân "thường mất 30–60 giây".
- **6b.5** `CaseAnalysisCard` (dựng từ `case_analysis`, không tách `content`):
  - Đầu thẻ: "Phân tích tình huống" + `CaseLabelBadge` + "Thử nghiệm".
  - `CaseFactsSummary` gập sẵn, bỏ giá trị `unknown` / `null`.
  - Hộp giải thích khung đối chiếu (2 câu theo `generator`), đặt trước "Vấn đề"; có `system_warnings` thì dùng banner như tra cứu.
  - Vấn đề, Quy định (chip), `ApplicationTable` (bảng từ 768 px, thẻ nhỏ dưới 768 px; dòng `verdict = null` gộp 3 cột; ô `null` ⇒ "—"), Kết luận (chip), "Cần làm rõ thêm", dòng chân FD23.
  - `out_of_scope` ⇒ chỉ đầu thẻ + câu từ chối.
  - Đầu câu trả lời: badge "Khung đối chiếu" thay "Trích nguyên văn", thêm nhãn kết luận và "Thử nghiệm". Dòng phụ: `usage.model = "extractive"` ⇒ "Trích nguyên văn".
  - `case_analysis = null` ⇒ hiện `content` + `console.warn`. Câu xã giao ở chế độ tình huống vẫn là tin nhắn thường.
- **6b.6** Panel kỹ thuật: ô "Lần gọi LLM"; "Tình tiết đã nhận diện" (bảng Trường / Giá trị / Nguồn, có cả `domain` và `unknown`); "Kiểm tra phân tích" (badge, lỗi định dạng F1–F4/LLM, E, W/KL1 kèm phần và câu, mã được trích, khối gập "Lần sinh cuối của mô hình (bị loại)"). Các khối dùng chung chuyển sang `features/debug/parts.tsx`.
- **6b.7** FD25: giới hạn chờ khôi phục 300 s (tình huống) / 180 s (tra cứu) + ETA cuối; câu `pending` thấy khi mở lại hội thoại lấy giới hạn theo `mode` của nó. Unit test cho cả 2 chế độ.
- **6b.8** MSW: kịch bản `case_answered`, `case_fallback`, `case_out_of_scope`, `case_disabled`, `case_rate_limited`; handler đọc và kiểm `mode`; `/meta` mock tắt chế độ khi `case_disabled`; câu trả lời giữ `mode` của request.
- **6b.9**
  - E2E `e2e/case.e2e.ts`: **E18** (6 bước, thẻ IRAC, tình tiết, chip, panel), **E19**, **E20** (hộp giải thích nằm trước "Vấn đề"), **E21** (MSW, `/meta` cũ trong cache ⇒ toast, công tắc biến mất, câu hỏi về ô nhập), **E22**.
  - Test axe kiểm thêm một hội thoại có đủ 3 kiểu câu trả lời tình huống, cả 2 theme; thời gian chờ tối đa của test này nâng lên 180 s.
  - Backend mock E2E: bật `CASE_ANALYSIS_ENABLED` trong `playwright.config.ts`, thêm 3 kịch bản `case_*` vào danh sách backend có; E21 tự bỏ qua ở backend.
  - Bỏ 2 `test.fixme` (E3 và E15 ở backend mock).

## Lệch PRD / ghi chú
- **Câu từ chối ngoài phạm vi**: PRD 9.5.5 (i) ghi `/meta.texts.case_refusal`, contract v2.2.0 đặt ở `/meta.case_analysis.refusal`. Làm theo contract; không có `/meta` thì dùng `case_analysis.conclusion`.
- **`facts.source = rule_and_llm`** (contract) không có nhãn trong B.2; đặt "Quy tắc + Mô hình".
- **Component test** (Testing Library) không làm, giống quyết định ở FS5. Mọi ví dụ `assistant_message_case_*.json` được kiểm trong trình duyệt thật qua E2E + axe ở 2 theme, 3 khổ.
- **Hiệu ứng gõ chữ (FD27)** không áp dụng cho thẻ IRAC: thẻ có cấu trúc (bảng, chip) nên hiện ngay toàn bộ.
- Dòng chân thẻ dùng 14 px thay 13 px (8.2 cấm chữ < 14 px), như câu miễn trừ ở FS5.
- MSW: `case_fallback` / `case_out_of_scope` không có file SSE thật, dùng các bước của `sse_case_answered.txt` (ngoài phạm vi: rút gọn). Khoảng chờ sau `generating` vẫn 2–4 s như tra cứu (PRD ghi 4–8 s), để E2E không chậm thêm.
- PRD 9.8 ghi "Câu {sentence_index}" cho lỗi trong thẻ tình huống; dữ liệu thật có `sentence_index = 0` (câu đầu của phần), nên panel hiện "Câu 0". Giữ đúng chữ PRD.

## Sửa trong lúc kiểm tra
- **E14 hỏng 1 lần ở 1024 px khi chạy cả bộ** (4 luồng): panel kỹ thuật là chunk tải muộn, FS6b thêm vài module nên lần mở đầu trên server dev chậm hơn 5 s. Chạy riêng qua 15/15. Đã nới thời gian chờ bước đầu sau khi mở panel lên 15 s.

## Mốc cứng sau FS6b
UI hoàn tất với MSW. Không làm thêm tính năng UI ngoài PRD.

## Kiểm tra cuối phiên (2026-11-21)
- lint, typecheck, prettier, unit test (69): qua.
- E2E `case.e2e.ts`: 15/15 (5 test × 3 khổ). axe (có thêm câu trả lời tình huống) ở 390 và 1440: qua.
- E2E cả bộ, MSW (4 luồng): 107 qua, 1 hỏng (E14 ở 1024, xem trên; đã sửa, chạy lại qua). Backend mock (2 luồng như CI, `CASE_ANALYSIS_ENABLED=true`): 93 qua, 15 bỏ qua (kịch bản chỉ có ở MSW, gồm E21); E3 và E15 đã chạy với backend sau khi bỏ `test.fixme`.
- **Chạy thật** (Docker + nginx, `QA_MODE=real`, Ollama `qwen3.5:4b`, `/meta.case_analysis.enabled = true`): bấm thẻ mẫu "Công ty tôi bán danh sách số điện thoại…" ⇒ công tắc chuyển sang tình huống rồi gửi. Bước hiện: trích tình tiết (1 s) → tìm điều luật (15 s) → phân tích IRAC (18 s) → kiểm tra trích dẫn (39 s). Kết quả: `answered`, "Đã kiểm tra trích dẫn" + nhãn "Cần thêm thông tin" + "Thử nghiệm", "Qwen3.5-4B · 38,6 giây"; thẻ IRAC đủ Vấn đề / Quy định / Áp dụng (4 dòng) / Kết luận / Cần làm rõ thêm, 10 chip, 5 thẻ căn cứ (1 "Đính kèm theo quy tắc"). Panel: "Lần gọi LLM" 2, "Tình tiết đã nhận diện", "Kiểm tra phân tích". Console sạch (không lỗi, không cảnh báo, không vi phạm CSP).

## Sign-off
- Người duyệt: người dùng (PhucTH) | Ngày: 2026-12-15 | Ghi chú: Duyệt sau khi đã push và CI xanh (2026-11-21); ghi trên nhánh `feat/attachments` vì không commit vào `main`
