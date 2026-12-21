# FDK2 — Kiểm tra văn bản, giao diện — phần 1 XONG, đã sign-off (2026-12-21); phần 2 XONG, đã sign-off (2026-12-21)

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
- Phần 2: xem bên dưới.
- Push nhánh `feat/attachments`: người dùng tự làm; CI chưa chạy lần nào trên nhánh này.
- Bong bóng lỗi kiểu chatbot: vẫn hoãn (FD31).

## Sign-off phần 1
Người duyệt: người dùng (PhucTH) | Ngày: 2026-12-21 | Ghi chú: Duyệt sau khi chạy đủ kiểm tra cuối phiên; nhánh `feat/attachments` chưa push, chưa chạy CI

---

# Phần 2 — kết quả kiểm tra văn bản (2026-12-21)

Đặc tả: `docs/PRD.md` E.5, E.9 (`DocCheckCard`); contract v2.3.0 mục 5.7, quy tắc 23, 8.25–8.26, bảng enum mục 6; ví dụ thật `assistant_message_doc_check.json`; `docs/PRD_FRONTEND.md` v1.7 (9.6, 10.9, 12.2 E23 / E26, mục 13 FDK2.8–2.14, B.3).

## Quyết định của người dùng (2026-12-21)
"ok theo khuyến nghị, giữ câu contract, làm cả bấm mở đoạn":
1. Câu trạng thái giữ theo contract 4.4: "Đang kiểm tra các căn cứ được viện dẫn…" (prompt ghi "Đang đối chiếu căn cứ…").
2. Bấm "Tệp n · trang p · đoạn k" của một căn cứ ⇒ mở trình xem tới đúng đoạn; dải tệp trong lịch sử cũng mở trình xem.

## Đã làm
| Việc | Commit | Nội dung |
|---|---|---|
| FDK2.8 | `5b5767e` | MSW: bỏ phần giả `/meta.doc_check` + 409; `/meta.doc_check` từ `meta.json` (`attachments_off` ⇒ tắt); câu `doc_check` hợp lệ ⇒ `message.created` → `checking_references` → `answer` (ví dụ thật, `attachment_ids` theo request) → `done`; chỉ `rate_limited` áp vào (quy tắc 8.26); unit test mock viết lại |
| FDK2.9 | `93e85f0` | Nhãn kết quả căn cứ / con số theo contract 6 (`Record` trên enum sinh từ contract: thiếu giá trị ⇒ lỗi kiểu), `DOC_CHECK_TEXTS`, `chunkLabel` + test |
| (sửa test) | `b6588c1` | `modes.test.ts` tự đặt `doc_check: null`: từ DK2 `meta.json` có `doc_check` bật nên 2 test cũ hỏng |
| FDK2.10–2.11 | `7875784` | `DocCheckCard` (tóm tắt, căn cứ, con số, câu miễn trừ); mã mở trang Điều `?hl=`; `OpenInViewer`; trình xem nhận `ViewerTarget` (từ khay hoặc từ server), cuộn tới và viền đoạn; `AssistantMessage` hiện thẻ, `refused` ⇒ `content`, không huy hiệu "Đã kiểm tra trích dẫn"; `StageProgress` một dòng |
| FDK2.12 | `839f744` | `MessageFiles` dưới câu hỏi (từ `attachment_ids` của câu trả lời), xám khi hết hạn; câu trả lời tạm mang `attachment_ids` |
| FDK2.13 | `b8dfd85` | E23 kết thúc ở thẻ kết quả; E26 mới; axe trên thẻ; `DOC_CHECK_ENABLED=true` ở đích backend; `withDocCheck` thay bằng `withFilesOff` (E30) |
| FDK2.14 | (commit này) | `PRD_FRONTEND.md` v1.7; phần này của log |

## Lệch PRD / ghi chú
- **`attachment_ids` chỉ có ở câu trả lời.** Prompt ghi "tin user và tin assistant đều có", nhưng contract `UserMessage` không có trường này (backend có lưu trong DB nhưng không trả qua API). Không đổi contract: dải tệp lấy từ câu trả lời có `reply_to` là câu hỏi đó.
- **`refused` chưa có test**: contract không có ví dụ, backend mock luôn đọc ra cùng một văn bản có căn cứ. Chỉ đọc code: hiện `content` như câu từ chối khác.
- **Kết quả `out_of_corpus` / `unresolved` và con số `match` / `not_checkable`** chưa xuất hiện trong ví dụ ⇒ nhãn và màu chỉ kiểm bằng kiểu dữ liệu.
- Thẻ dùng **danh sách**, không dùng bảng như chữ "bảng căn cứ" của E.9, để không tràn ở 390 px.
- Câu `doc_check` hiện `content` khi thiếu khối `doc_check`: `content` đã có câu miễn trừ, frontend vẫn thêm `disclaimer` ⇒ có thể lặp một câu (không gặp với server đúng contract).

## Chạy cuối phiên (phần 2)
- `npm run lint`, `typecheck`, `prettier --check .`: sạch.
- `npm run test`: 15 file, 79 test qua.
- `npm run build` + `check:no-msw`: qua, `dist/` không có MSW. JS tải ban đầu **200,1 KB gzip** (phần 1: 198,5 KB; giới hạn 250 KB).
- E2E `attachments.e2e.ts`: MSW 36/36; backend mock 33 qua + 3 bỏ qua (E29 chỉ MSW). E26 qua ở backend, nơi bộ kiểm tra chạy thật: ra đúng 6 căn cứ và 1 con số như ví dụ.
- E2E toàn bộ, MSW (4 luồng): **142 qua, 2 hỏng** (E1 và E15, cùng ở 1440 px, cùng lỗi `toHaveURL`; 12,8 phút). Chạy lại riêng 2 test này 3 lần ở cả 3 khổ: **27/27 qua** ⇒ chập chờn khi máy tải nặng, không do FDK2 (hai test không đụng phần tệp).
- E2E toàn bộ, backend mock (2 luồng, như CI): **126 qua, 18 bỏ qua** (kịch bản chỉ MSW có), 0 lỗi (12,3 phút).

## DoD FDK2 phần 2
- [x] E26 qua trên MSW và backend mock (backend chạy bộ kiểm tra thật).
- [x] E1–E31 vẫn qua trên cả 2 đích (E1, E15 chập chờn một lần ở MSW, chạy lại qua).
- [x] axe 0 lỗi serious / critical trên thẻ kết quả, sáng và tối.

## Sign-off phần 2
Người duyệt: người dùng (PhucTH) | Ngày: 2026-12-21 | Ghi chú: Duyệt sau khi chạy đủ kiểm tra cuối phiên (E1, E15 chập chờn một lần ở MSW, chạy lại qua); nhánh `feat/attachments` chưa push, chưa chạy CI
