# FS6 — Panel kỹ thuật + Tra cứu văn bản (2026-11-17) — XONG, đã sign-off

Đặc tả: `docs/PRD_FRONTEND.md` (v1.3) mục 13 (FS6), 9.8, 9.9, 9.10, 10.7, 12.2 (E14, E15). Mọi code nằm trong `frontend/`, không chạm `backend/`.

## Quyết định của người dùng (2026-11-17)
- Duyệt FS5 (CI xanh). Duyệt danh sách việc FS6 ("okay bắt đầu FS6").
- Phần chế độ tình huống của panel (`CaseCheckSection`) thuộc FS6b, vẫn hoãn.

## Đã làm
- **6.1** Panel "Chi tiết kỹ thuật":
  - Lấy dữ liệu bằng `GET …/messages/{id}?include_debug=true` (`useDebugMessage` trong `features/chat/api.ts`), luôn gọi theo 9.8.
  - Đang tải ⇒ skeleton. Lỗi ⇒ "Không tải được dữ liệu." + "Thử lại". `debug = null` ⇒ "Chưa có dữ liệu kỹ thuật cho câu trả lời này."
  - Dòng chân lấy `config_version` từ `/meta`.
  - Câu lý do của dòng ngữ cảnh "Đồ thị" lấy vị trí từ chính danh sách ngữ cảnh, không gọi thêm API. Seed không có trong danh sách thì hiện mã.
- **6.2** Tra cứu văn bản (`features/documents/units.ts`: `useDocuments`, `useOutline`, `useUnits`; cache vô hạn vì corpus cố định):
  - Danh sách văn bản lấy từ `GET /documents`; mục lục lấy từ `GET /documents/{id}/outline`.
  - Trang đọc Điều tải unit Điều, rồi các Khoản, rồi các Điểm (song song, dùng chung cache `['unit', id]` với thẻ căn cứ). **Tải đủ cả Điều rồi mới hiện**, sau đó cuộn tới khoản hoặc điểm được tô (`?hl=`). Điểm được tô theo màu nguồn (teal nếu từ đồ thị).
  - "Điều trước / Điều sau" tính từ mục lục thật; "Quay lại câu trả lời" giữ như FS1.
  - Skeleton và khung lỗi ở cả 3 màn (9.10).
- **6.3** Xoá `src/dummy/` (gồm `data.ts` và `nd332_d9_units.json`). Không còn màn nào dùng dữ liệu giả ngoài lớp mock MSW.
- **6.4** E2E (`e2e/documents.e2e.ts`, 3 khổ):
  - **E14**: câu trả lời `fallback` ⇒ mở panel ⇒ thấy "Bản nháp đầu" và lỗi E6, có dòng chân; nút đóng xoá `?debug=`.
  - **E15**: từ thẻ căn cứ ⇒ `/documents/ND332_2026/ND332_2026.D9?hl=ND332_2026.D9.K5`. Đúng 1 khoản được tô, nằm trong màn hình. Breadcrumb có "Chương II". Điều sau (Điều 10) ⇒ Điều trước (Điều 9). Mục lục ⇒ link Điều 9. "Quay lại câu trả lời" ⇒ về đúng hội thoại.
  - Test axe kiểm thêm panel kỹ thuật (cả 2 theme).

## Sửa trong lúc làm
- **Breadcrumb mất "Chương"**: code FS1 cắt phần tử cuối của `Unit.path`, vì `path` trong dummy có chứa chính Điều. Với dữ liệu thật, `path` của một Điều chỉ chứa các cấp cha (contract, ví dụ `unit.json`), nên đã bỏ phép cắt.
- **Không cuộn tới khoản được tô** (E15 trượt ở 390 và 1440): trang cuộn ngay khi khoản xuất hiện, nhưng Điểm của các khoản phía trên tải về sau và đẩy khoản đó xuống. Đã đổi sang tải hết rồi mới hiện. `useUnits` báo "xong" cả khi có request lỗi (unit lỗi bị bỏ qua), nên trang không kẹt ở skeleton.

## Kiểm tra cuối phiên (2026-11-17)
- `lint`, `prettier --check`, `typecheck`, `test` (55/55), `test:e2e` (81/81 = 27 kịch bản × 3 khổ, khoảng 2,4 phút trên máy dev), `build`, `check:no-msw` đều pass; `gen:api` không tạo diff.
- JS tải ban đầu (theo `dist/index.html`): **188,7 KB gzip** (FS5 khoảng 193 KB), cộng CSS 12,5 KB; ≤ 250 KB. `DebugPanel` và các trang `/documents` là chunk riêng, chỉ tải khi mở.
- Đã chụp và xem lại: panel kỹ thuật (1440, sáng); trang đọc Điều 7 Luật ANM 2025 với điểm g được tô và đã cuộn tới (390, tối).
- `git diff 740ab0a -- backend/`: rỗng.

## DoD FS6 (PRD 1.3 mục 13)
- [x] Từ một câu trả lời mở được panel kỹ thuật (E14) và Điều gốc có khoản được tô (E15).
- [x] Tải lười đúng chunk: `DebugPanel-*.js`, `DocumentsLayout-*.js`, `DocumentOutlinePage-*.js`, `UnitReaderPage-*.js` không nằm trong `index.html`.
- [x] CI xanh trên GitHub (người dùng xác nhận 2026-11-17).

## Lệch PRD / ghi chú
- Trang đọc chỉ hiện Điều khi đã tải đủ Khoản và Điểm (PRD không nói). Đổi lại, trang không nhảy và cuộn đúng chỗ.
- Khoản có Điểm chỉ hiện dòng đầu của `text` làm câu dẫn (giữ như FS1, vì contract không có trường câu dẫn riêng).
- Mock trả `debug` của ví dụ `fallback` cho mọi câu trả lời không có debug riêng (PRD 10.9.5), nên trên mock panel của câu `answered` cũng hiện số liệu của câu fallback.

## Vấn đề tồn đọng
- `npm audit`: còn các lỗi mức moderate trong `typescript-eslint` (có từ FS1).
- Không chạy backend trong phiên này nên không có mục "Vấn đề cho backend".

## Sign-off
- Người duyệt: người dùng (PhucTH) | Ngày: 2026-11-17 | Ghi chú: Duyệt sau khi CI xanh
