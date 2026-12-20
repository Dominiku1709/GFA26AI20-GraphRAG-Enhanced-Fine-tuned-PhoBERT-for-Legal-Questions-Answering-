# FDK2 — Kiểm tra văn bản, giao diện — phần 1 XONG (2026-12-21), chờ sign-off; phần 2 làm được (DK2 đã duyệt 2026-12-20)

Nhánh `feat/attachments` (không làm trên `main`, chưa push). Đặc tả: `docs/PRD.md` phụ lục E.9 (`AttachmentViewer`); contract v2.3.0 (#27–#28, mục 5.6); `docs/PRD_FRONTEND.md` v1.6 (9.6, 10.9, 12.2 E31, mục 13 FDK2, B.3). Mọi code nằm trong `frontend/`, không chạm `backend/` và contract.

## Quyết định của người dùng (2026-12-16)
"ok làm FDK2 phần 1, đồng ý E31":
1. FDK2 tách 2 phần. Phần 1 (trình xem chữ) làm ngay, vì endpoint #27–#28 và ví dụ `attachment_text.json` đã có. Phần 2 (`DocCheckCard`, E26) chờ backend DK2, vì contract chưa có ví dụ câu trả lời `doc_check` và không được viết tay.
2. Test E2E mới tên **E31** (chỉ có trong `PRD_FRONTEND`, PRD backend E.9 không có).

## Đã làm
| Việc | Commit | Nội dung |
|---|---|---|
| FDK2.1 | `1630273` | MSW: `GET` / `PATCH /attachments/{id}/text` (#27–#28). Chữ lấy từ `attachment_text.json`, đổi `F1.` thành `F{index}.` như mock backend; chỉ trả khi tệp `ready`; `PATCH` kiểm `chunk_id`, độ dài 1–2000, đoạn không có ⇒ 422 "Không có đoạn này trong tệp.", che PII lại rồi lưu. Type `AttachmentText*`. 1 unit test mock |
| FDK2.2–2.5 | `71eb35f` | `useAttachmentText`, `saveChunk` (410 ⇒ thẻ xám), khoá cache `attachmentText`. `AttachmentViewer` (`Sheet` bên phải): ảnh của người dùng hoặc "Tệp gốc không được lưu…", chữ theo trang / đoạn, ⚠ trang có cảnh báo `LOW_CONFIDENCE`, nhãn "Đã sửa", sửa một đoạn (ô nhập 2000 ký tự, "Huỷ" / "Lưu", lỗi dưới đoạn), focus đi theo nút / ô nhập và quay về nút đã mở bảng. Thẻ tệp: "Xem chữ" sau trạng thái; dòng `LOW_CONFIDENCE` thêm "Mở trình xem để kiểm tra". Nhãn `VIEWER_TEXTS` |
| FDK2.6 | `a0de6be` | E2E E31 (mở, đọc, sửa đoạn 2, thấy "[SĐT]" + "Đã sửa", focus, mở lại còn bản sửa); axe sáng / tối trong trình xem (đang đọc và đang sửa) |
| (sửa test) | `9325e89` | Ở đích backend, chờ trong `attachments.e2e.ts` tối đa 30 giây (backend đọc từng tệp một, 2,4–3 giây mỗi tệp; 4 worker xếp hàng quá 10 giây ⇒ E23 hỏng ở 1024 px). E23 đọc body của lần tải lên ngay khi có (một lần gặp "Response has been disposed") |
| FDK2.7 | (commit này) | `PRD_FRONTEND.md` v1.6; log này |

## Kết quả kiểm tra
- `tsc -b`, eslint, prettier: sạch.
- Vitest: 78 test qua (thêm 1 test mock cho #27–#28).
- E2E `attachments.e2e.ts`: MSW 33/33; backend mock 30 qua + 3 bỏ qua (E29 chỉ MSW).
- Kiểm bằng mắt (MSW, 390 và 1440 px): thẻ "Xem chữ", bảng xem chữ, đang sửa. Ở 390 px chữ "Xem chữ" từng gãy 2 dòng, đã sửa (dòng trạng thái không còn là flex).

## Lệch PRD / ghi chú
- **Giới hạn 2000 ký tự mỗi đoạn** lấy từ schema `AttachmentTextUpdate` của contract (hằng số trong `AttachmentViewer.tsx`), vì `/meta.attachments` không có số này.
- **⚠ theo trang** dựa vào cảnh báo `LOW_CONFIDENCE` server gửi, không tự so `page.confidence` với `warn_confidence`. Không ví dụ contract nào có `LOW_CONFIDENCE`, nên ⚠ và "Mở trình xem để kiểm tra" **chưa có test** (chỉ đọc code).
- **Trình xem chỉ mở từ khay** (thẻ còn trong bộ nhớ). Sau khi tải lại trang khay trống (FD30), nên trường hợp "chỉ còn phần chữ" của E.9 chỉ gặp với PDF hoặc tệp hết hạn. Dải tệp trên tin nhắn trong lịch sử thuộc phần 2.
- **Bảng là `Sheet` modal**, không phải cột cố định như `DebugPanel`: một tệp xem một lúc, dùng được ở mọi khổ màn.
- Ảnh 1×1 của test bị phóng hết chiều ngang bảng (`w-full`); ảnh thật không bị ảnh hưởng.

## Chạy cuối phiên
- `npm run lint`, `typecheck`, `prettier --check .`: sạch.
- `npm run test`: 14 file, 78 test qua.
- `npm run build` + `check:no-msw`: qua, `dist/` không có MSW. JS tải ban đầu **198,5 KB gzip** (FDK1: 198,9 KB; giới hạn 250 KB). Vite vẫn cảnh báo chunk `index` > 500 KB trước nén.
- E2E MSW (4 luồng, 2026-12-21): **141/141 qua** (10,1 phút). Lần chạy 2026-12-16 bị bỏ: thư mục làm việc bị chuyển sang `main` giữa chừng.
- E2E backend mock (2 luồng, như CI, 2026-12-21, backend đã có DK2): **123 qua, 18 bỏ qua** (kịch bản chỉ MSW có), 0 lỗi (10,9 phút).

## DoD FDK2 phần 1
- [x] E31 qua trên MSW và backend mock.
- [x] E1–E30 vẫn qua trên cả 2 đích.
- [x] axe 0 lỗi serious / critical trong trình xem (đang đọc và đang sửa), sáng và tối.

## Còn tồn đọng
- **Phần 2** (`DocCheckCard`, stage `checking_references`, dải tệp trong lịch sử, MSW trả `doc_check` thật, E26): DK2 đã duyệt 2026-12-20, contract có `assistant_message_doc_check.json`; liệt kê việc và chờ xác nhận sau sign-off phần 1. E23 hiện vẫn chờ 409 ở cả 2 đích (backend E2E chưa bật `doc_check`), sẽ đổi ở phần 2.
- Push nhánh `feat/attachments`: người dùng tự làm; CI chưa chạy lần nào trên nhánh này.
- Bong bóng lỗi kiểu chatbot: vẫn hoãn (FD31).

## Sign-off
Người duyệt: | Ngày: | Ghi chú:
