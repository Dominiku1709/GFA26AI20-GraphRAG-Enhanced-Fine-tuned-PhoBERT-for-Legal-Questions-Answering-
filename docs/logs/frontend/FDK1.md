# FDK1 — Tệp đính kèm, giao diện (2026-12-15) — XONG, đã sign-off (2026-12-15)

Nhánh `feat/attachments` (không làm trên `main`, chưa push). Đặc tả: `docs/PRD.md` phụ lục E.9, E.3.5, E.7; contract v2.3.0 (mục 5.6, quy tắc 22–26); `docs/PRD_FRONTEND.md` v1.5 (FD28–FD32, 9.6, 10.6, 10.9.4, 12.2, mục 13 FDK1). Mọi code nằm trong `frontend/`, không chạm `backend/` và contract.

## Quyết định của người dùng (2026-12-15)
"ok theo khuyến nghị, bong bóng làm sau":
1. Lỗi kiểu bong bóng chatbot **làm sau**; FDK1 giữ toast / dòng lỗi dưới composer như các lỗi hiện có (FD31).
2. Trang mới `/chat`: tệp đầu tiên tạo hội thoại rồi mới tải lên (FD29).
3. 📎 chỉ hiện khi **cả** `/meta.attachments.enabled` và `/meta.doc_check.enabled` bật (FD28, chặt hơn E.9).
4. Không làm kéo-thả, dán ảnh (AT9) (FD32).

## Đã làm
| Việc | Commit | Nội dung |
|---|---|---|
| FDK1.1 | `6f9af49` | `gen:api` v2.3.0; type `Attachment`, `AttachmentList`, `AttachmentWarning*`; `lib/attachmentLabels.ts` (nhãn cảnh báo, trạng thái, câu cố định); nhãn stage `checking_references`; test lặp qua enum `AttachmentWarningCode` của openapi |
| FDK1.2 | `0e70a07` | `lib/modes.ts` (`enabledModes`, `effectiveMode`) + test; `ModeToggle` 3 lựa chọn, ẩn theo `/meta`, xuống dòng ở 390 px; toast `MODE_UNAVAILABLE` theo tên chế độ |
| FDK1.3 | `7b02853` | MSW: 4 endpoint tệp (#23–#26: tải lên 202, poll, danh sách, xoá), kiểm magic bytes, `max_mb`, `max_per_conversation`, 404 / 409 / 410; kịch bản `attachment_ready`, `attachment_warning`, `attachment_failed`, `attachment_expired`, `attachments_off`; `/meta.doc_check` bật |
| FDK1.4 + 1.6 | `0a7020e` | `stores/attachments.ts` (khay, không persist); `features/chat/attachments.ts` (tải, poll 1 s / 120 s, xoá, đếm); `AttachButton`, `AttachmentTray`, `AttachmentChip`; gửi kèm `attachment_ids`, tệp đã gửi rời khay; gửi khoá khi chưa có tệp sẵn sàng; gợi ý chuyển chế độ; trang mới tạo hội thoại khi chọn tệp; CSP `img-src` thêm `blob:` (ảnh thu nhỏ) |
| FDK1.5 | `0f4c85f` | `lib/pickCheck.ts` + test: kiểm loại, cỡ, số tệp theo `/meta.attachments` trước khi tải; lý do dưới composer |
| FDK1.7 | `81828c5` | Hộp thoại `ID_DOCUMENT` / `PERSONAL_DATA_LIST` ("Vẫn dùng" / "Gỡ tệp", Esc = giữ); dòng cảnh báo trên thẻ; dòng `attachment_privacy_notice` ở "Kiểm tra văn bản" |
| FDK1.8 | `42b7ec0` | `ATTACHMENT_*` khi gửi ⇒ `error.message` dưới composer, câu hỏi trả về ô nhập, khay được kiểm lại (hết hạn ⇒ thẻ xám) |
| FDK1.9 | (commit này) | `e2e/attachments.e2e.ts`: E23, E24, E25, E27, E28 (×2 chế độ), E29, E30 + axe sáng / tối (hộp thoại mở, thẻ có cảnh báo). `fixtures.ts`: 3 kịch bản tệp của backend, header kịch bản cho `POST …/attachments`, `withDocCheck`, `attach`, `PNG`. `playwright.config.ts`: `ATTACHMENTS_ENABLED=true`. MSW: câu hỏi `doc_check` được kiểm tệp theo quy tắc 23 trước 409 (để E29 thấy 410); tệp `attachment_expired` hết hạn sau 2,5 s. E21 sửa: kiểm nút "Phân tích tình huống" biến mất thay vì cả nhóm công tắc (nhóm còn "Kiểm tra văn bản") |
| FDK1.10 | (commit này) | `PRD_FRONTEND.md` v1.5; log này |

## Kết quả kiểm tra
- `tsc -b`, eslint, prettier: sạch.
- Vitest: 77 test qua (thêm test của `modes`, `pickCheck`, nhãn cảnh báo, lỗi `ATTACHMENT_EXPIRED`, 2 test mock tệp).
- E2E MSW (4 luồng): **138/138 qua** (6,0 phút), gồm E1–E22 cũ.
- E2E backend mock (2 luồng): **120 qua, 18 bỏ qua** (kịch bản chỉ MSW có, gồm E29 và E21), 0 lỗi (8,8 phút).
- Kiểm bằng mắt (MSW, 1440 và 390 px): gợi ý, đang đọc, sẵn sàng, hộp thoại; không có lỗi console.

## Lệch PRD / ghi chú
- **MSW bật `/meta.doc_check`** trong khi ví dụ contract còn `null` (backend chưa có DK2). Câu hỏi `doc_check` được kiểm tệp rồi trả 409 `MODE_UNAVAILABLE` như backend hiện nay. Đánh dấu `shortcut:` trong `handlers.ts`; FDK2 đổi thành câu trả lời thật.
- **Đích backend**: test sửa `/meta.doc_check` bằng `page.route` (`withDocCheck`), vì backend trả `null`. Gửi câu hỏi `doc_check` ở backend ⇒ 409, giống MSW.
- **E29 chỉ chạy ở MSW** (backend không có kịch bản hết hạn). Test đợi cố định 2 s để tệp mock hết hạn (mock không có đồng hồ để tua).
- **E30 ở backend** kiểm `/meta` gốc (`doc_check: null`) thay cho `attachments_off`.
- **Chưa làm (FDK2)**: endpoint đọc / sửa chữ (#27–#28), `AttachmentViewer`, gợi ý mở viewer khi `LOW_CONFIDENCE`, `DocCheckCard`, E26.
- **Lỗi kiểu bong bóng chatbot**: hoãn theo quyết định 1.
- **Khay không khôi phục sau khi tải lại trang** (FD30): tệp vẫn ở server, số "n/20" đúng, nhưng thẻ không hiện lại.
- `labelOf()` dùng chung với chế độ tình huống, câu `console.warn` của nó vẫn nhắc "case-analysis" khi gặp mã cảnh báo lạ (chỉ ở console).

## Chạy cuối phiên
- `npm run lint`, `typecheck`, `prettier --check .`: sạch.
- `npm run test`: 14 file, 77 test qua.
- `npm run build` + `check:no-msw`: qua, `dist/` không có MSW.
- JS tải ban đầu (theo `dist/index.html`): **198,9 KB gzip** (FS7: 188,7 KB; giới hạn 250 KB). Vite báo chunk `index` 524 KB trước nén (> 500 KB): chỉ là cảnh báo, chưa tách thêm.
- E2E: MSW 138/138; backend mock 120 qua + 18 bỏ qua.

## DoD FDK1
- [x] E23–E25, E27–E30 qua trên MSW; trên backend mock qua (E29 chỉ MSW).
- [x] E1–E22 vẫn qua trên cả 2 đích.
- [x] axe 0 lỗi serious / critical (hộp thoại + thẻ tệp, sáng và tối).
- [x] Không số giới hạn nào hard-code (lấy từ `/meta.attachments`).
- [ ] Bong bóng lỗi kiểu chatbot: hoãn theo quyết định của người dùng.

## Còn tồn đọng
- Push nhánh `feat/attachments`: người dùng tự làm.
- FDK2 chờ backend DK2.
- Sign-off FS6b (chưa trả lời chính thức, không chặn FDK1).

## Sign-off
- Người duyệt: người dùng (PhucTH) | Ngày: 2026-12-15 | Ghi chú: Duyệt sau khi chạy đủ kiểm tra cuối phiên; nhánh `feat/attachments` chưa push, chưa chạy CI
