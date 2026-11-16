# FS4 — Luồng hỏi đáp SSE (2026-11-16) — XONG, chờ sign-off

Đặc tả: `docs/PRD_FRONTEND.md` (v1.3) mục 13 (FS4), 9.5, 9.5.1, 10.4, 10.6, FD9, FD10, FD25; `contract/API_CONTRACT.md` mục 4. Mọi code nằm trong `frontend/`, không chạm `backend/`.

## Quyết định của người dùng (2026-11-16)
- Duyệt FS3. Duyệt danh sách việc FS4.

## Đã làm
- **4.0** Cài `@microsoft/fetch-event-source` 2.0.1.
- **4.1** SSE và reducer:
  - `api/sse.ts` — `streamAnswer()`:
    - Gửi `Authorization`, `X-Request-Id`, `Accept: text/event-stream`; `openWhenHidden: true`, vì nếu không thư viện tự đóng rồi POST lại khi tab bị ẩn.
    - `onopen`: nếu response không phải stream ⇒ ném `ApiError`, không mở stream. 401 ⇒ đăng xuất.
    - `onerror` luôn `throw`, nên thư viện **không bao giờ gửi lại POST**.
    - Kết quả trả về: `"ended"` (đã nhận `done`/`error`, hoặc người dùng huỷ) hoặc `"dropped"` (rớt mạng, hoặc stream đóng sớm).
  - `stores/streams.ts`: `streamReducer` thuần, trạng thái theo từng hội thoại: `idle → sending → streaming → (answer/error) idle`, rớt ⇒ `recovering{deadline}`. Store giữ `AbortController` của mỗi phiên, khoá gửi chung sau 429/503 (giới hạn tính theo người dùng), và câu hỏi bị "trả về ô nhập".
  - Đăng xuất ⇒ huỷ mọi phiên SSE (10.3).
  - 9 unit test phủ mọi chuyển trạng thái, gồm hạn chờ FD25 = 180 s + ETA cuối.
- **4.2** Gửi câu hỏi (`features/chat/api.ts`):
  - Hội thoại chỉ được tạo khi gửi câu đầu tiên (FD10). Cache tin nhắn được dựng sẵn rỗng để trang không phải gọi lấy danh sách trống.
  - Tin tạm hiện ngay. `message.created` ⇒ thay tin tạm bằng bản server đã che PII, rồi chèn câu trả lời `pending`. `answer` ⇒ thay bằng câu trả lời (`setQueryData`, không gọi lại API). `error` ⇒ chuyển `failed`. `message.created` và `done` ⇒ làm mới lịch sử (tiêu đề tự đặt).
  - `StageProgress`: đồng hồ tính từ lúc gửi; đếm ngược xếp hàng tính từ lúc nhận ETA, về 0 thì hiện "sắp tới lượt…"; nhớ là đã soạn lại.
  - Thẻ câu hỏi mẫu **gửi ngay** (sửa chỗ lệch ở FS3).
  - "Thử lại" trên câu lỗi gửi lại đúng câu hỏi gốc (`reply_to`).
- **4.3** Trang hội thoại đọc dữ liệu thật:
  - `useInfiniteQuery` cho tin nhắn và hội thoại. Cuộn lên đầu ⇒ tải trang cũ hơn, giữ nguyên chỗ đang đọc.
  - Mở hội thoại ⇒ cuộn xuống cuối. Có tin mới khi đang ở gần cuối (≤ 120 px) ⇒ tự cuộn; đang đọc ở trên ⇒ nút "Tin nhắn mới ↓".
  - Hội thoại không tồn tại ⇒ toast + về `/chat` (9.10).
  - Dòng phụ TopBar: `as_of` của câu trả lời mới nhất · ngày dữ liệu.
- **4.4** Khôi phục:
  - Rớt sau `message.created` ⇒ hỏi lại `GET …/messages/{id}` mỗi 2 s tới khi xong, tối đa 180 s + ETA cuối (FD25). Quá hạn ⇒ "Chưa nhận được câu trả lời. Hãy tải lại sau." + nút "Tải lại".
  - Rớt trước `message.created` ⇒ tải lại lịch sử; câu hỏi chưa có ở server ⇒ trả về ô nhập + toast.
  - Mở lại hội thoại còn câu `pending` ⇒ tự hỏi lại như trên.
  - Rời trang ⇒ huỷ stream phía client (server vẫn xử lý xong). Việc huỷ hoãn 1 nhịp để chế độ StrictMode của React và bước chuyển `/chat` → `/chat/:id` ngay sau khi gửi không cắt nhầm stream.
- **4.5** Lỗi trước khi stream mở:
  - `BUSY` ⇒ toast "Hệ thống đang bận, vui lòng thử lại sau {n} giây.", khoá gửi theo `Retry-After`.
  - `RATE_LIMITED` ⇒ khoá gửi, đếm ngược "Vui lòng thử lại sau {n} giây." dưới ô nhập.
  - `ENGINE_NOT_READY` ⇒ toast "Hệ thống đang khởi động…", tự gửi lại **đúng 1 lần** sau `Retry-After`.
  - `INPUT_EMPTY` / `INPUT_TOO_LONG` ⇒ báo dưới ô nhập. `NOT_FOUND` ⇒ về `/chat`.
  - Mọi trường hợp: câu hỏi được trả lại vào ô nhập.
- **4.6** E2E (`e2e/chat.e2e.ts`, 3 khổ):
  - **E3**: thấy đủ các bước đúng thứ tự (xếp hàng → phân tích → tìm điều luật → mở rộng đồ thị → soạn → kiểm tra), rồi badge "Đã kiểm tra trích dẫn", tiêu đề 60 ký tự trong lịch sử. Thêm trường hợp thẻ mẫu gửi ngay.
  - **E8**: khung lỗi, "Thử lại" gửi lại đúng 1 POST và nhận câu trả lời.
  - **E9**: toast bận, nút gửi bị khoá, câu hỏi về lại ô nhập.
  - **E10**: "Đang xếp hàng — vị trí 2", đếm ngược, vị trí 1, rồi câu trả lời.
  - **E11**: rớt stream ⇒ hỏi lại 3 lần ⇒ có câu trả lời; **chỉ 1 POST**.
  - **E11b**: `rate_limited` đếm ngược và khoá; `not_ready` tự gửi lại đúng 1 lần (tổng 2 POST).
- Phụ:
  - Mock: khi tắt độ trễ (`lqa.mockNoDelay`), khoảng cách 2 s giữa các sự kiện xếp hàng vẫn được giữ, vì E10 cần thấy chúng.
  - Playwright: giới hạn 60 s mỗi test.
  - Xoá `useDummyStage` và phần dummy hội thoại không còn dùng.
  - `AssistantMessage` lấy câu miễn trừ từ `/meta`.

## Sửa trong lúc làm
- **Bài test tự lừa mình**: ban đầu E2E chờ `getByText("Đã kiểm tra trích dẫn")`. Hàm này mặc định khớp **chuỗi con, không phân biệt hoa thường**, nên khớp luôn dòng chân của khung tiến trình ("…sau khi đã kiểm tra trích dẫn"). Test qua dù câu trả lời chưa về. Đã đổi sang khớp chính xác badge; lúc đó mới lộ 2 lỗi thật về thời gian chờ, và đã sửa.
- Kiểm từng nhãn bước theo thứ tự bị trượt khi nhiều test chạy song song (mỗi bước chỉ 300–900 ms). Đã đổi sang ghi lại mọi nhãn bằng `MutationObserver`, rồi so thứ tự sau khi có câu trả lời.
- Đã theo dõi request để xác nhận kịch bản `drop`: 1 POST, sau đó 3 lần GET cách nhau khoảng 2 s, có câu trả lời ở giây thứ 6,5.

## Kiểm tra cuối phiên (2026-11-16)
- `lint`, `typecheck`, `prettier --check`, `test` (42/42), `test:e2e` (54/54 = 18 kịch bản × 3 khổ, khoảng 4,4 phút trên máy dev), `build`, `check:no-msw` đều pass; `gen:api` không tạo diff.
- Bundle ban đầu **187,9 KB gzip**, cộng chunk icon 13,3 KB, tổng khoảng 201 KB (≤ 250 KB).
- Đã chụp và xem lại: xếp hàng (1440 px), đang soạn (390 px), câu trả lời có 2 thẻ căn cứ, thẻ đồ thị màu teal (1440 px).

## DoD FS4 (PRD 1.3 mục 13)
- [x] Mọi kịch bản MSW ở 10.9.4 chạy đúng trên UI: `answered`, `queued`, `failed`, `busy`, `rate_limited`, `not_ready`, `drop` có E2E. `fallback`, `refused`, `partial_refusal`, `llm_unavailable` đi cùng luồng `answered`; phần hiển thị riêng của chúng được kiểm ở FS5 (E4–E7).
- [x] E11 chứng minh chỉ có 1 POST
- [x] Không có cảnh báo React trong console: đã gom console ở 4 kịch bản (`answered`, `drop`, `failed`, `busy`) qua gửi câu, mở lịch sử, rời trang. Chỉ có dòng trình duyệt tự ghi "Failed to load resource: 503" ở `busy` (đúng kịch bản), không có lỗi hay cảnh báo nào từ app.
- [ ] CI xanh trên GitHub: chờ người dùng push. Lưu ý: bước E2E giờ chạy 54 test, trên CI (2 worker) có thể mất khoảng 8–12 phút.

## Lệch PRD / ghi chú
- Câu trả lời thấy ở trạng thái `pending` khi mở lại trang không có SSE nên không biết đang ở bước nào; tạm hiện "Đang phân tích câu hỏi…" cho tới khi xong (`shortcut` có ghi trong code).
- Chưa làm trạng thái `answered` riêng giữa `answer` và `done` như sơ đồ 10.4: `answer` đưa thẳng về `idle`, `done` chỉ làm mới lịch sử. Hành vi người dùng thấy không đổi.
- Commit `chore(web)` của 4.0 lỡ chứa cả việc xoá `src/dummy/useDummyStage.ts` (đã `git rm` từ trước nên nằm sẵn trong vùng chờ commit); commit đó một mình không build được. Chưa push, nhưng tôi không viết lại lịch sử.

## Vấn đề tồn đọng
- Thẻ căn cứ vẫn tìm "Điều chứa căn cứ" theo mẫu id (dummy, 10.7 làm ở FS5/FS6). Panel kỹ thuật hiện "Chưa có dữ liệu kỹ thuật…" cho hội thoại thật (FS6).
- `npm audit`: còn các lỗi mức moderate trong `typescript-eslint` (có từ FS1).
- Không chạy backend trong phiên này nên không có mục "Vấn đề cho backend".

## Sign-off
- Người duyệt: … | Ngày: … | Ghi chú: …
