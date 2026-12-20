# API Contract v2.3.0 — GraphRAG-PhoBERT-LegalQA

| Mục | Giá trị |
|---|---|
| Phiên bản contract | 2.3.0 (2026-12-14): thêm **tệp đính kèm** (ảnh / PDF) và chế độ **kiểm tra văn bản** (`mode = doc_check`), thử nghiệm, chỉ thêm, tương thích ngược. Bản trước: 2.2.0 (2026-11-19), chế độ **phân tích tình huống** (`mode = case_analysis`, thử nghiệm); 2.1.0 (2026-11-18), câu xã giao `chitchat`; 2.0.0 (2026-11-06), **breaking change**: tài khoản người dùng + JWT thay `X-Client-Id`. Bản trước: 1.1.0 (2026-11-05), 1.0.0 (2026-11-04). Xem mục 12 |
| Nguồn chuẩn | `contract/openapi.yaml` (OpenAPI 3.1) |
| Ví dụ | `contract/examples/` — mọi file đã được kiểm khớp schema (`validate_examples.py`) |
| Thay thế | PRD mục 10 (PRD giờ chỉ trỏ về đây) |

> Đây là bản thỏa thuận giữa frontend và backend. **Frontend sinh type từ `openapi.yaml`; backend phải trả đúng `openapi.yaml`.** Muốn đổi: sửa `openapi.yaml` → sửa ví dụ → chạy validate → tăng version → ghi mục 12.

---

## 1. Dùng contract ở frontend

```bash
# Sinh type TypeScript từ contract (chạy lại mỗi khi openapi.yaml đổi)
npx openapi-typescript ../contract/openapi.yaml -o src/api/schema.d.ts

# Client có type (tuỳ chọn): openapi-fetch dùng chính file schema.d.ts ở trên
npm i openapi-fetch @microsoft/fetch-event-source
```

Mock trước khi backend có:
- **Trước khi backend làm theo v2.0.0:** MSW trong trình duyệt (`npm run dev:mock`, `docs/PRD_FRONTEND.md` mục 10.9) — đủ cả SSE và đăng ký/đăng nhập, dữ liệu lấy từ `contract/examples/` và corpus.
- **Sau đó:** chạy backend với `QA_MODE=mock` — đủ cả SSE, dữ liệu lấy từ `contract/examples/`.

Thuật ngữ: *codegen* = sinh code tự động từ đặc tả. Tương tự CV: sinh class Dataset từ file annotation schema thay vì viết tay.

---

## 2. Quy ước chung

| Quy ước | Chi tiết |
|---|---|
| Base URL | `http://localhost:8000/api/v1` |
| Người dùng | Đăng ký bằng tên đăng nhập + mật khẩu (không email) qua `/auth/register`, đăng nhập qua `/auth/login`. Gửi `Authorization: Bearer <access_token>` (scheme `UserBearer`) ở **mọi** request trừ `/health`, `/meta`, `/auth/register`, `/auth/login`, `/admin/*`. Thiếu, sai hoặc hết hạn token → `401 UNAUTHORIZED` (chi tiết mục 7.1) |
| Admin | Header `Authorization: Bearer <access_token>` (scheme `AdminBearer`, token riêng) cho `/admin/*` (trừ `/admin/login`) |
| Truy vết | Response luôn có `X-Request-Id`; frontend có thể gửi kèm để gom log |
| Thời gian | ISO 8601 UTC (`2026-10-01T09:01:10.823Z`); ngày thuần là `YYYY-MM-DD` |
| Id | UUID (hội thoại, tin nhắn, tệp đính kèm); mã đơn vị luật dạng `ND332_2026.D9.K5`; mã đoạn chữ của tệp dạng `F1.P2.C3` (v2.3.0) |
| Trường | **Luôn có mặt đủ trường**; không có giá trị thì là `null` (không bỏ trường). Không có trường lạ (`additionalProperties: false`) |
| Ngôn ngữ | Tên trường + enum: tiếng Anh. Nội dung cho người đọc (câu trả lời, `message` lỗi, cảnh báo): tiếng Việt |
| Phân trang | `?limit=1..50` (mặc định 20) + `?cursor=<next_cursor trang trước>`; hết trang khi `next_cursor = null`. Cursor là chuỗi mờ (opaque) — không tự tạo/giải mã |
| Quyền riêng tư | Câu hỏi được **che PII trước khi lưu**: khi tải lại lịch sử, người dùng thấy `[EMAIL]`, `[SĐT]`, `[SỐ GIẤY TỜ]` thay cho dữ liệu gốc — đây là hành vi đúng. Tệp đính kèm (v2.3.0): **không lưu ảnh / tệp gốc**, chỉ lưu phần chữ đã che PII, tự xoá sau 24 giờ |

---

## 3. Danh sách endpoint (28)

Số thứ tự 1–18 giữ như v1.x để các tham chiếu "endpoint #11", "#12" vẫn đúng; 4 endpoint mới của v2.0.0 là 19–22; 6 endpoint tệp đính kèm của v2.3.0 là 23–28.

| # | Method | Path | Xác thực | Response | Ví dụ |
|---|---|---|---|---|---|
| 1 | GET | `/health` | — | `Health` | `health_ok.json`, `health_degraded.json`, `health_mock.json` |
| 2 | GET | `/meta` | — | `Meta` | `meta.json` |
| 3 | GET | `/documents` | User | `DocumentList` | `documents.json` |
| 4 | GET | `/units/{unit_id}` | User | `Unit` | `unit.json` |
| 5 | POST | `/conversations` | User | `201 Conversation` | `conversation_create_request.json` → `conversation.json` |
| 6 | GET | `/conversations` | User | `ConversationPage` | `conversation_page.json` |
| 7 | GET | `/conversations/{id}` | User | `Conversation` | `conversation.json` |
| 8 | PATCH | `/conversations/{id}` | User | `Conversation` | `conversation_update_request.json` |
| 9 | DELETE | `/conversations/{id}` | User | `204` | — |
| 10 | GET | `/conversations/{id}/messages` | User | `MessagePage` | `message_page.json` |
| 11 | POST | `/conversations/{id}/messages` | User | SSE hoặc `AssistantMessage` | `send_message_request.json`, `send_message_request_case.json`, `send_message_request_doc_check.json`, `sse_*.txt` |
| 12 | GET | `/conversations/{id}/messages/{mid}` | User | `Message` | `assistant_message_*.json` |
| 13 | PUT | `/messages/{mid}/feedback` | User | `Feedback` | `feedback_request.json` → `feedback.json` |
| 14 | DELETE | `/messages/{mid}/feedback` | User | `204` | — |
| 15 | POST | `/admin/login` | — | `AdminToken` | `admin_login_request.json` → `admin_token.json` |
| 16 | GET | `/admin/me` | Admin | `AdminMe` | `admin_me.json` |
| 17 | GET | `/admin/feedback?score=` | Admin | `AdminFeedbackPage` | `admin_feedback_page.json` |
| 18 | GET | `/admin/stats?from=&to=` | Admin | `AdminStats` | `admin_stats.json` |
| 19 | POST | `/auth/register` | — | `201 AuthToken` | `auth_register_request.json` → `auth_token.json`; lỗi `error_username_taken.json` |
| 20 | POST | `/auth/login` | — | `AuthToken` | `auth_login_request.json` → `auth_token.json`; lỗi `error_invalid_credentials.json` |
| 21 | GET | `/auth/me` | User | `User` | `user.json`; lỗi `error_unauthorized.json` |
| 22 | GET | `/documents/{doc_id}/outline` | User | `DocumentOutline` | `document_outline.json` |
| 23 | POST | `/conversations/{id}/attachments` (multipart, trường `file`) | User | `202 Attachment` (`status = processing`) | (DK1); lỗi `error_attachment_type.json`, `error_attachment_limit.json` |
| 24 | GET | `/conversations/{id}/attachments` | User | `AttachmentList` (còn hạn) | (DK1) |
| 25 | GET | `/attachments/{aid}` | User | `Attachment` | (DK1); lỗi `error_attachment_expired.json` |
| 26 | DELETE | `/attachments/{aid}` | User | `204` | — |
| 27 | GET | `/attachments/{aid}/text` | User | `AttachmentText` (theo trang, theo đoạn) | (DK1); lỗi `error_attachment_not_ready.json` |
| 28 | PATCH | `/attachments/{aid}/text` | User | `AttachmentText` — sửa chữ một đoạn `{chunk_id, text}` | (DK1) |

Mọi endpoint "User" trả `401 UNAUTHORIZED` khi thiếu, sai hoặc hết hạn token. Hội thoại / tin nhắn / phản hồi / tệp của người dùng khác → `404` (không lộ là có tồn tại). Endpoint 23–28 (v2.3.0): tính năng tắt (`/meta.attachments` là `null` hoặc `enabled = false`) → `409 MODE_UNAVAILABLE`; tệp quá hạn → `410 ATTACHMENT_EXPIRED`. Cách dùng: mục 5.6.

---

## 4. Luồng hỏi đáp (endpoint #11)

### 4.1 Hai chế độ theo header `Accept`
- `Accept: text/event-stream` → **SSE** (giao diện chat dùng chế độ này).
- `Accept: application/json` (hoặc không gửi) → chờ xong, trả `AssistantMessage` (test, Locust, Prism dùng chế độ này).

### 4.2 Trình tự
```
Frontend                                   Backend
   │ POST /conversations/{id}/messages        │
   │  {content, generator, debug}             │
   │─────────────────────────────────────────►│ kiểm tra input, rate limit, hàng đợi
   │                          lỗi? ◄── 4xx/503 JSON (KHÔNG mở stream)
   │◄──── event: message.created ─────────────│ đã lưu câu hỏi + tạo câu trả lời state=pending
   │◄──── event: status {queued, position}    │ (chỉ khi phải xếp hàng; lặp khi vị trí đổi)
   │◄──── : ping   (15 giây/lần khi chờ)      │
   │◄──── event: status {analyzing}           │
   │◄──── event: status {retrieving}          │
   │◄──── event: status {expanding_graph}     │
   │◄──── event: status {generating}          │
   │◄──── event: status {verifying}           │
   │◄──── [status {regenerating} → {verifying}]  sinh lại 1 lần nếu trượt kiểm tra
   │◄──── [status {fallback}]                 │  trượt lần 2 → trích nguyên văn
   │◄──── event: answer  (AssistantMessage)   │ câu trả lời ĐÃ kiểm tra trích dẫn
   │◄──── event: done                         │ đóng stream
```
Nếu lỗi sau khi stream đã mở: `message.created → status… → error` rồi đóng (không có `done`).
Ví dụ thật: `examples/sse_answered.txt` (có GraphRAG), `examples/sse_fallback.txt` (sinh lại rồi dự phòng), `examples/sse_error.txt`.

**Câu xã giao** (v2.1.0, quy tắc 8.17): sau rate limit, không qua cache / hàng đợi / engine, không có `status`: `message.created → answer (status = chitchat) → done`. Ví dụ: `examples/sse_chitchat.txt`.

**Kiểm tra văn bản** (v2.3.0, quy tắc 8.25): không qua hàng đợi, không LLM: `message.created → status {checking_references} → answer → done`. Lỗi tệp (`ATTACHMENT_*`) trả trước khi mở stream như mọi lỗi khác (quy tắc 8.23).

### 4.3 Định dạng khung SSE
```
event: status
data: {"stage": "retrieving", "queue_position": null}

```
Mỗi khung: dòng `event:`, dòng `data:` (JSON 1 dòng), một dòng trống. Dòng bắt đầu bằng `:` là heartbeat — bỏ qua.

| event | schema `data` |
|---|---|
| `message.created` | `SseMessageCreated` — `user_message` (bản đã che PII, thay cho tin nhắn tạm trên UI) + `assistant_message_id` (**lưu lại để khôi phục**) |
| `status` | `SseStatus` — `stage` + `queue_position` + `eta_seconds` (hai trường sau chỉ có giá trị khi `queued`, còn lại `null`) |
| `answer` | `AssistantMessage` (`state = completed`) |
| `done` | `SseDone` — `assistant_message_id`, `timings_ms` |
| `error` | `SseError` — `assistant_message_id`, `code`, `message` |

### 4.4 Nhãn gợi ý cho từng `stage`
| stage | Hiển thị |
|---|---|
| `queued` | Đang xếp hàng (vị trí {queue_position}, còn khoảng {eta_seconds} giây)… — `eta_seconds` là **ước lượng**; đếm ngược trên UI rồi chờ sự kiện tiếp theo, không coi là hết giờ |
| `analyzing` | Đang phân tích câu hỏi… |
| `retrieving` | Đang tìm điều luật liên quan… |
| `expanding_graph` | Đang mở rộng theo đồ thị tri thức… |
| `generating` | Đang soạn câu trả lời… |
| `verifying` | Đang kiểm tra trích dẫn… |
| `regenerating` | Trích dẫn chưa đạt, đang soạn lại… |
| `fallback` | Chuyển sang trích nguyên văn điều luật… (tình huống: Chuyển sang khung phân tích theo quy tắc…) |
| `extracting_facts` | (v2.2.0, chỉ tình huống) Đang trích tình tiết của tình huống… |
| `checking_references` | (v2.3.0, chỉ kiểm tra văn bản) Đang kiểm tra các căn cứ được viện dẫn… |

### 4.5 Mẫu code frontend
```ts
import { fetchEventSource } from "@microsoft/fetch-event-source";

let assistantId: string | null = null;
await fetchEventSource(`${BASE}/conversations/${convId}/messages`, {
  method: "POST",
  headers: { "Content-Type": "application/json", Accept: "text/event-stream", Authorization: `Bearer ${token}` },
  body: JSON.stringify({ content, generator: "llm", debug }),
  openWhenHidden: true,                       // không tự ngắt khi đổi tab
  async onopen(res) {
    if (!res.ok) throw await res.json();      // 4xx/503: ErrorResponse, xử lý theo error.code
  },
  onmessage(ev) {
    const data = JSON.parse(ev.data);
    switch (ev.event) {
      case "message.created": assistantId = data.assistant_message_id; replaceTempUserMessage(data.user_message); break;
      case "status":          setStage(data.stage, data.queue_position, data.eta_seconds); break;
      case "answer":          renderAnswer(data); break;
      case "error":           showError(data.code, data.message); break;
      case "done":            break;
    }
  },
  onerror(err) {
    if (assistantId) pollMessage(convId, assistantId);   // mất mạng: khôi phục bằng endpoint #12
    throw err;                                           // KHÔNG để thư viện tự gửi lại POST (sẽ hỏi trùng)
  },
});
```

Thời gian tham khảo (test chính thức Ch.21, Kaggle T4, `keep_alive = 0`): **trung bình 14,2 giây, p95 29,7 giây** mỗi câu, gần như toàn bộ là thời gian LLM (truy hồi < 50 ms). Hàng đợi tối đa 8 câu ⇒ câu cuối có thể chờ khoảng 2 phút trước khi bắt đầu.

### 4.6 Khôi phục khi rớt mạng
1. Có `assistant_message_id` (đã nhận `message.created`) → gọi `GET /conversations/{id}/messages/{assistant_message_id}` mỗi **2 giây** khi `state = pending`, dừng khi `completed` / `failed`, tối đa **3 phút**.
2. Chưa có `assistant_message_id` → tải lại `GET /conversations/{id}/messages`; nếu câu hỏi chưa có trong lịch sử thì cho người dùng gửi lại.
3. Server **luôn xử lý xong và lưu** câu trả lời dù client đã ngắt.

### 4.7 Xử lý lỗi trước khi stream mở
| `error.code` | HTTP | Frontend làm gì |
|---|---|---|
| `INPUT_EMPTY`, `INPUT_TOO_LONG` | 422 | Báo dưới ô nhập (nên chặn sớm ở client: trim, ≤ 1000 ký tự) |
| `VALIDATION_ERROR` | 422 | Lỗi lập trình phía frontend — log `details.fields` |
| `RATE_LIMITED` | 429 | Khoá nút gửi `Retry-After` giây, hiện đếm ngược |
| `BUSY` | 503 | "Hệ thống đang bận", cho thử lại sau `Retry-After` giây |
| `ENGINE_NOT_READY` | 503 | "Hệ thống đang khởi động", tự thử lại sau `Retry-After` |
| `NOT_FOUND` | 404 | Hội thoại đã bị xoá → về danh sách |
| `UNAUTHORIZED` | 401 | Token thiếu / sai / hết hạn → xoá token, về trang đăng nhập (giữ đường dẫn hiện tại để quay lại) |
| `MODE_UNAVAILABLE` | 409 | (v2.2.0) Chế độ tình huống đang tắt / chưa có: ẩn lựa chọn này (xem `/meta.case_analysis`), cho gửi lại ở chế độ tra cứu. (v2.3.0) Cũng dùng cho `doc_check` và endpoint tệp khi tính năng tắt (xem `/meta.doc_check`, `/meta.attachments`) |
| `ATTACHMENT_NOT_ALLOWED` | 422 | (v2.3.0) Gửi tệp ở chế độ tra cứu / tình huống: nhắc gỡ tệp hoặc chuyển sang Kiểm tra văn bản (nên chặn sớm ở client) |
| `ATTACHMENT_REQUIRED` | 422 | (v2.3.0) `doc_check` mà không có tệp: nhắc đính kèm (nên chặn sớm ở client) |
| `ATTACHMENT_LIMIT` | 422 | (v2.3.0) Quá giới hạn `details {limit, kind}`: `kind` = `per_message` (số tệp / tin), `per_conversation` (số tệp / hội thoại), `size_mb` (dung lượng). Giới hạn đọc trước ở `/meta.attachments` để chặn sớm |
| `ATTACHMENT_TYPE` | 415 | (v2.3.0, endpoint #23) Không phải JPEG / PNG / PDF (xét theo nội dung tệp, không theo đuôi) |
| `ATTACHMENT_NOT_READY` | 409 | (v2.3.0) Tệp còn `processing`: chờ (poll endpoint #25) rồi gửi lại |
| `ATTACHMENT_EXPIRED` | 410 | (v2.3.0) Tệp đã quá 24 giờ, chữ đã bị xoá: gỡ thẻ, nhắc tải lại |
| `ATTACHMENT_FAILED` | 422 | (v2.3.0) Tệp `failed` (không đọc được chữ): gỡ thẻ, nhắc thử ảnh rõ hơn |
| `INTERNAL` | 500 | Thông báo chung + cho gửi lại |

Lỗi riêng của `/auth/*` (không xuất hiện ở endpoint #11): `INVALID_CREDENTIALS` 401 (đăng nhập; báo chung, không nói sai tên hay sai mật khẩu), `USERNAME_TAKEN` 409 (đăng ký), `RATE_LIMITED` 429, `VALIDATION_ERROR` 422.

**Rẽ nhánh theo `error.code`, không theo `message`.**

---

## 5. Hiển thị `AssistantMessage`

### 5.1 Trạng thái
| `state` | `status` | UI |
|---|---|---|
| `pending` | `null` | Bong bóng đang chờ + nhãn stage |
| `failed` | `null` | Thông báo `error.message` + nút thử lại |
| `completed` | `answered` | Câu trả lời bình thường |
| `completed` | `fallback` | Nhãn "Trích nguyên văn" (câu trả lời là các đoạn luật ghép lại, không diễn đạt lại) |
| `completed` | `refused` | Nhãn "Không tìm thấy căn cứ"; `citations` rỗng |
| `completed` | `chitchat` | (v2.1.0) Tin nhắn thường: **không** nhãn trạng thái, không chip/thẻ căn cứ, không thêm câu miễn trừ, không panel gỡ lỗi; vẫn cho 👍/👎. `citations` rỗng; `generator`, `as_of`, `usage`, `debug` = `null` |

Thêm: `partial_refusal = true` → nhãn "Trả lời một phần"; `system_warnings` không rỗng → banner vàng hiện `message`; `effective_note` khác rỗng → khung lưu ý **phía trên** câu trả lời; `cache_hit = true` → (tuỳ chọn) biểu tượng ⚡.

### 5.2 Mã trích dẫn trong `content`
- `content` chứa mã dạng `[ND332_2026.D9.K5]`; đôi khi LLM gộp nhiều mã trong một ngoặc `[A; B]`.
- Cách xử lý: tìm `\[([^\[\]]+)\]`, tách theo `;` hoặc `,`, giữ token nào **có trong `citations[].id`** → thay bằng chip bấm được (mở thẻ căn cứ / gọi `/units/{id}`). Token không khớp thì để nguyên chữ.
- `content` **đã có sẵn câu miễn trừ** ở cuối (trừ khi `refused` hoặc `chitchat`) — không thêm lần nữa. Văn bản cố định lấy ở `/meta.texts`.

### 5.3 Thẻ căn cứ (`citations[]`)
Hiển thị `location`, `document_short_title`, `text`, `status`, `effective_from`. Nếu `source = graph` thì thêm nhãn "Từ đồ thị tri thức" và câu lý do:

| `reason.direction` | Câu hiển thị (`{seed}` = `reason.seed`, `{via}` = `reason.via`) |
|---|---|
| `outgoing` | Được {seed} dẫn chiếu tới |
| `incoming` | Dẫn chiếu tới {seed} |
| `outgoing_2hop` | Được {seed} dẫn chiếu tới (2 bước, qua {via}) |
| `incoming_2hop` | Dẫn chiếu tới {seed} (2 bước, qua {via}) |
| `concept` | Định nghĩa / nhắc tới khái niệm {via} trong câu hỏi |
| `delegation` | Văn bản quy định chi tiết của {seed} |
| `sibling` | Cùng Điều với {seed} |

`seed` là mã đơn vị → hiển thị bằng `location` của nó (lấy từ `/units/{seed}` hoặc từ `debug.context`).

`source = attached` (v2.2.0, chỉ tình huống): nhãn "Đính kèm theo quy tắc" (điều về mức phạt cá nhân / tổ chức, thêm vào khi ngữ cảnh có chế tài của NĐ 330/2026); `reason = null`.

### 5.4 Panel gỡ lỗi (`debug`, dành cho hội đồng)
Bật khi gửi `debug: true` hoặc tải lịch sử với `?include_debug=true`. Gồm:
- `analysis`: câu hỏi đã chuẩn hoá, `question_type`, thực thể, `as_of`.
- `context`: 5 đoạn tầng 1 + tối đa 3 đoạn đồ thị (kèm `reason`) đã đưa cho LLM.
- `check`: kết quả kiểm tra trích dẫn của câu trả lời cuối (`errors`, `warnings`, `cited_ids`).
- `first_draft`: bản nháp đầu + lỗi khiến nó bị loại (ví dụ thật: E6 trong `assistant_message_fallback_debug.json`).
- `tries`, `fallback`; cộng với `usage` (token) và `timings_ms` ở cấp ngoài.
- Chế độ tình huống: `check = null`, `first_draft = null`; kết quả kiểm tra nằm ở `case_analysis.check`.

### 5.5 Câu trả lời tình huống (v2.2.0, thử nghiệm)
Gửi `mode: "case_analysis"` (ví dụ `send_message_request_case.json`); chỉ bật lựa chọn này khi `/meta.case_analysis` khác `null` **và** `enabled = true`, và ghi rõ **"thử nghiệm"** (`experimental = true`: chưa có số liệu đánh giá). Không gửi `mode` ⇒ tra cứu, giống hệt v2.1.0.
- `mode` của câu trả lời = chế độ đã xử lý; `case_analysis` có dữ liệu khi `mode = case_analysis` và `state = completed`.
- `content` là **văn bản thuần** dựng từ `case_analysis` (Vấn đề / Quy định / Áp dụng / Kết luận / Cần hỏi thêm + câu miễn trừ), vẫn có mã `[...]` để làm chip như 5.2 ⇒ hiển thị được ngay; muốn đẹp hơn thì dựng từ `case_analysis`.
- `status`: `answered` = phân tích của LLM đã qua kiểm tra; `fallback` = **khung theo quy tắc** (`case_analysis.is_fallback_frame`, nhãn `no_conclusion`); `refused` = ngoài phạm vi (`label = out_of_scope`; `refused_by_rule = true` khi bị chặn bằng quy tắc, không gọi LLM).
- `case_analysis.facts`: tình tiết dạng giá trị đóng (vai trò, lĩnh vực, loại dữ liệu, hành vi, sự đồng ý, có thu tiền) — **không** có lời kể của người dùng; `facts.source` cho biết từng tình tiết lấy từ quy tắc hay LLM.
- `application[]`: mỗi dòng ÁP DỤNG có `verdict` (`met` / `not_met` / `unclear`, `null` khi dòng sai dạng) và `citation_ids`.
- `case_analysis.check`: `format_issues` (F1–F4, LLM), `errors` / `warnings` (mã như 6, thêm `KL1`, kèm `section`); `last_llm_attempt` = kiểm tra lần sinh LLM cuối khi rơi về khung quy tắc.
- `usage.llm_calls` tối đa 3 (trích tình tiết + tối đa 2 lần IRAC). Một câu tình huống mất khoảng 15–55 s trên máy demo (trung vị 24 s, 15 câu thật); ETA ở `queued` theo `/meta.case_analysis.default_eta_seconds` khi chưa có lịch sử.
- Ví dụ (từ máy demo, mục 10): `assistant_message_case_answered.json` + `sse_case_answered.txt` (`answered`), `assistant_message_case_fallback.json` (khung theo quy tắc, `extractive`), `assistant_message_case_out_of_scope.json` (`refused_by_rule`).
- Khi rơi về khung theo quy tắc, "Cần hỏi thêm" chỉ giữ các câu do quy tắc soạn; câu do LLM viết về tình tiết bị bỏ (PRD D25).

### 5.6 Tệp đính kèm (v2.3.0, thử nghiệm)
Chỉ hiện nút đính kèm khi `/meta.attachments` khác `null` **và** `enabled = true`; hiện `/meta.texts.attachment_privacy_notice` cạnh nút, ghi rõ **"thử nghiệm"**. Tệp chỉ dùng được ở chế độ Kiểm tra văn bản (PRD D37).
1. Chọn tệp → kiểm sớm ở client theo `/meta.attachments` (`media_types`, `max_mb`, `max_per_message`, `max_per_conversation`) → `POST /conversations/{id}/attachments` (multipart, trường `file`) → `202 Attachment` với `status = processing`.
2. Hiện thẻ "Tệp {index}" trong ô chat; poll `GET /attachments/{aid}` khoảng 1 giây/lần tới khi `ready` hoặc `failed`. Chưa `ready` thì chưa cho gửi (gửi sớm ⇒ `409 ATTACHMENT_NOT_READY`).
3. `warnings[]` (không chặn, người dùng quyết định): `ID_DOCUMENT`, `PERSONAL_DATA_LIST` ⇒ hộp thoại [Gỡ tệp] [Vẫn dùng]; `LAW_TEXT` ⇒ gợi ý hỏi trực tiếp; `LOW_CONFIDENCE` (theo trang, `page`) ⇒ huy hiệu ⚠ + gợi ý mở trình xem chữ; `NO_TEXT` ⇒ thẻ lỗi; `TRUNCATED_PAGES` ⇒ báo chỉ đọc `max_pages` trang đầu.
4. Trình xem chữ: `GET /attachments/{aid}/text` (theo trang → đoạn, mã `F{index}.P{trang}.C{đoạn}`, hiển thị "Tệp 1 · trang 2 · đoạn 3"). Sửa một đoạn: `PATCH /attachments/{aid}/text {chunk_id, text}` ⇒ trả lại toàn bộ chữ, đoạn đó `edited = true`; chữ đã sửa được che PII lại nên có thể khác chữ vừa gõ. `chunk_id` không có trong tệp ⇒ `422 VALIDATION_ERROR`.
5. Gỡ thẻ: `DELETE /attachments/{aid}`. Tệp tự xoá sau `ttl_hours` (`expires_at`); xoá hội thoại thì xoá luôn tệp.

### 5.7 Câu trả lời kiểm tra văn bản (v2.3.0, thử nghiệm)
Gửi `mode: "doc_check"` + `attachment_ids` (ví dụ `send_message_request_doc_check.json`); chỉ bật khi `/meta.doc_check` khác `null` **và** `enabled = true`. Hệ thống **chỉ kiểm tra căn cứ được viện dẫn**, không đánh giá văn bản có hợp pháp hay không.
- Không LLM: `generator = extractive` (bỏ qua `generator` của request), `usage.llm_calls = 0`, `citations` rỗng; `status = answered`, hoặc `refused` khi không tìm thấy cụm tham chiếu nào trong tệp.
- `content` là **văn bản thuần** (tổng kết + từng căn cứ + đối chiếu con số + `texts.doc_check_disclaimer` + `texts.disclaimer`) ⇒ hiển thị được ngay; muốn đẹp hơn thì dựng từ `doc_check`.
- `doc_check.references[]`: `phrase` (nguyên văn trong tệp), `chunk_id` (bấm để mở đoạn trong trình xem chữ), `result` (bảng mục 6), `unit_id` (mở `/units/{id}` khi `ok`), `replaced_by` (văn bản thay thế khi `expired`), `evidence_unit_id`, `message`.
- `doc_check.numbers[]`: số tiền / thời hạn đứng cùng câu với một căn cứ, so với nội dung căn cứ (`expected`).
- `doc_check.summary`: các con số tổng hợp để làm dòng tóm tắt.
- Ví dụ câu trả lời thật: `assistant_message_doc_check.json` (mục 10). Mã trong ngoặc `[...]` của `content` luôn mở được bằng `/units/{id}`: đơn vị được trích khi `ok`, còn lại là `evidence_unit_id` (điều khoản bãi bỏ văn bản hết hiệu lực, Điều không có khoản được trích); căn cứ cấp văn bản và `out_of_corpus` / `unresolved` không có mã.

---

## 6. Bảng enum

| Enum | Giá trị → nhãn tiếng Việt |
|---|---|
| `AnswerStatus` | `answered` Đã trả lời · `fallback` Trích nguyên văn · `refused` Không tìm thấy căn cứ · `chitchat` Câu xã giao (v2.1.0, không hiện nhãn) |
| `MessageState` | `pending` Đang xử lý · `completed` Hoàn tất · `failed` Lỗi |
| `Generator` | `llm` Mô hình ngôn ngữ (Qwen3.5-4B) · `extractive` Trích nguyên văn |
| `CitationSource` | `first_stage` Tìm trực tiếp · `graph` Đồ thị tri thức · `attached` Đính kèm theo quy tắc (v2.2.0) |
| `AnswerMode` (v2.2.0) | `lookup` Tra cứu · `case_analysis` Phân tích tình huống (thử nghiệm) · `doc_check` Kiểm tra văn bản (v2.3.0, thử nghiệm) |
| `CaseLabel` (v2.2.0) | `violation` Vi phạm · `no_violation` Không vi phạm · `obligation_required` Phải thực hiện nghĩa vụ · `needs_more_info` Cần thêm thông tin · `out_of_scope` Ngoài phạm vi · `no_conclusion` Chưa kết luận (khung theo quy tắc) |
| `ApplicationVerdict` (v2.2.0) | `met` Đáp ứng · `not_met` Không đáp ứng · `unclear` Chưa rõ |
| `CaseRole` (v2.2.0) | `controller` Bên kiểm soát dữ liệu · `processor` Bên xử lý dữ liệu · `third_party` Bên thứ ba · `state_agency` Cơ quan nhà nước · `data_subject` Chủ thể dữ liệu · `unknown` Chưa rõ |
| `CaseDomain` (v2.2.0) | `general` Chung · `advertising` Quảng cáo · `employment` Lao động · `recruitment` Tuyển dụng · `health_insurance` Sức khoẻ, bảo hiểm · `banking_finance` Tài chính, ngân hàng · `social_media` Mạng xã hội · `cloud_computing` Điện toán đám mây · `children` Trẻ em · `other` Khác |
| `CaseDataType` (v2.2.0) | `basic` Cơ bản · `sensitive` Nhạy cảm · `children` Của trẻ em · `biometric` Sinh trắc học · `location` Vị trí · `unknown` Chưa rõ |
| `CaseAction` (v2.2.0) | `collection` Thu thập · `sharing_disclosure` Chia sẻ, cung cấp · `trading` Mua bán · `cross_border_transfer` Chuyển ra nước ngoài · `breach` Lộ lọt · `advertising` Quảng cáo · `deletion` Xoá, huỷ · `request_refusal` Từ chối yêu cầu · `monitoring` Giám sát · `storage` Lưu trữ · `consent_withdrawal` Rút lại đồng ý · `credit_scoring` Chấm điểm tín dụng · `document_verification` Xác thực giấy tờ · `public_disclosure` Công khai |
| `CaseConsent` (v2.2.0) | `given` Có đồng ý · `not_given` Không đồng ý · `silence` Im lặng · `withdrawn` Đã rút lại · `unknown` Chưa rõ |
| `CaseFactSource` (v2.2.0) | `rule` Theo quy tắc · `llm` Theo LLM · `rule_and_llm` Quy tắc + LLM (chỉ hành vi) |
| `FormatIssueCode` (v2.2.0) | `F1` Thiếu mục · `F2` Nhãn không hợp lệ · `F3` Dòng QUY ĐỊNH không có mã / gần như chỉ có mã · `F4` Dòng ÁP DỤNG sai dạng · `LLM` Lỗi gọi LLM |
| `InForceStatus` | `in_force` Còn hiệu lực · `expired` Hết hiệu lực |
| `DocumentType` | `law` Luật · `resolution` Nghị quyết · `decree` Nghị định · `circular` Thông tư |
| `DocumentLayer` | `core` Văn bản chính · `supplementary` Văn bản hướng dẫn · `historical` Lịch sử (chỉ metadata) |
| `UnitLevel` | `chapter` Chương · `section` Mục · `article` Điều · `clause` Khoản · `point` Điểm |
| `QuestionType` | `definition` Định nghĩa · `condition` Điều kiện · `deadline_or_number` Thời hạn/con số · `penalty` Chế tài · `rights_obligations` Quyền/nghĩa vụ · `prohibited_act` Hành vi bị cấm · `effectiveness` Hiệu lực · `comparison` So sánh · `other` Khác |
| `SystemWarningCode` | `LLM_UNAVAILABLE` Không kết nối được LLM → trích nguyên văn · `LLM_FAILED` LLM lỗi giữa chừng → trích nguyên văn · `CACHE_UNAVAILABLE` Cache tạm tắt |
| `ComponentState` | `up` · `down` · `loading` · `disabled` (không dùng ở chế độ hiện tại) |
| `Attachment.status` (v2.3.0) | `processing` Đang đọc · `ready` Sẵn sàng · `failed` Không đọc được |
| `AttachmentWarningCode` (v2.3.0) | `ID_DOCUMENT` Có vẻ là giấy tờ tùy thân · `PERSONAL_DATA_LIST` Danh sách dữ liệu của nhiều người · `LAW_TEXT` Văn bản luật đã có trong hệ thống · `LOW_CONFIDENCE` Chữ đọc chưa chắc chắn · `NO_TEXT` Không đọc được chữ · `TRUNCATED_PAGES` Chỉ đọc các trang đầu |
| `DocCheckReference.result` (v2.3.0) | `ok` Hợp lệ · `expired` Hết hiệu lực · `not_found` Không tồn tại · `out_of_corpus` Ngoài phạm vi dữ liệu (không kết luận) · `unresolved` Không xác định được văn bản |
| `DocCheckNumber.result` (v2.3.0) | `match` Khớp · `mismatch` Không khớp · `not_checkable` Không đối chiếu được |

`CheckIssueCode` (kiểm tra trích dẫn — chống *hallucination*, tức LLM bịa nội dung/mã):

| Mã | Loại | Ý nghĩa | `target` / `score` |
|---|---|---|---|
| E1 | Lỗi | Mã căn cứ không tồn tại | mã |
| E2 | Lỗi | Mã không có trong ngữ cảnh đưa LLM | mã |
| E3 | Lỗi | Văn bản không có hiệu lực tại ngày áp dụng | mã |
| E4 | Lỗi | Con số không có trong đoạn được trích | con số |
| E5 | Lỗi | Phủ định bị đảo | cụm phủ định |
| E6 | Lỗi | Nội dung gần như không có trong đoạn trích | `score` < 0,35 |
| E7 | Lỗi | Chủ thể/cơ quan không có trong đoạn trích | chủ thể |
| E8 | Lỗi | Chế tài không có trong đoạn trích | chế tài |
| W1 | Cảnh báo | Câu khẳng định không có trích dẫn | trích 60 ký tự đầu câu |
| W2 | Cảnh báo | Độ hỗ trợ từ vựng thấp | `score` 0,35–0,5 |
| W3 | Cảnh báo | Đoạn trích có ngoại lệ mà câu trả lời không nhắc | mã |
| W4 | Cảnh báo | Từ chối bằng câu tự viết thay vì câu chuẩn | — |
| KL1 | Cảnh báo | (v2.2.0, tình huống) Kết luận chắc chắn trong khi mọi dòng áp dụng đều "chưa rõ" | — |

`passed = true` khi không có lỗi E nào (cảnh báo W không làm trượt).

---

## 7. Tài khoản

### 7.1 Người dùng
1. **Đăng ký** `POST /auth/register {username, password}` → `201 AuthToken` (đăng nhập luôn, như `remember = true`). Tên đăng nhập 3–32 ký tự `[a-z0-9._]`; server `trim()` + chữ thường trước khi kiểm; trùng (không phân biệt hoa thường) → `409 USERNAME_TAKEN`. Mật khẩu 8–128 ký tự.
2. **Đăng nhập** `POST /auth/login {username, password, remember}` → `AuthToken`. Sai tên hoặc mật khẩu → `401 INVALID_CREDENTIALS` (không nói rõ sai cái nào).
3. **Thời hạn token**: `remember = false` → `USER_TOKEN_TTL_HOURS` (mặc định 12 giờ); `remember = true` → `USER_TOKEN_TTL_REMEMBER_DAYS` (mặc định 30 ngày). Thời điểm hết hạn ở `expires_at`.
4. Mở app → `GET /auth/me`; nhận `401` → xoá token, về trang đăng nhập.
5. Đăng xuất = xoá token phía frontend (không có endpoint logout; JWT không lưu trạng thái ở server).
6. Không có quên mật khẩu, đổi mật khẩu, xoá tài khoản trong v2.0.0.
7. Hội thoại, tin nhắn, phản hồi thuộc về `user_id` trong token.

### 7.2 Admin
1. `POST /admin/login` → lưu `access_token` vào **sessionStorage** (đóng tab là hết), hết hạn ở `expires_at` (8 giờ).
2. Mở trang admin → `GET /admin/me`; nhận `401` → về trang đăng nhập.
3. Đăng xuất = xoá token phía frontend (không có endpoint logout).
4. Không có đăng ký; tài khoản do server cấu hình (`ADMIN_ACCOUNTS` trong `.env`, mật khẩu lưu dạng hash argon2).
5. Admin **chỉ xem**: phản hồi 👍/👎 kèm câu hỏi/câu trả lời đã che PII, và thống kê. Không thấy định danh người dùng (`user_id`, tên đăng nhập).
6. `/admin/login` có giới hạn số lần thử (chống *brute force* — thử mật khẩu liên tục).
7. Token admin và token người dùng **không dùng thay nhau được**: token người dùng gọi `/admin/*` → `401`.

---

## 8. Quy tắc backend phải tuân thủ (S0, S2)

1. **Định dạng lỗi:** mọi lỗi (kể cả lỗi validate mặc định của FastAPI `{"detail": …}` và 404/405 của router) phải đổi sang `ErrorResponse`. `RequestValidationError` → `VALIDATION_ERROR` với `details.fields`; riêng `content` rỗng sau trim → `INPUT_EMPTY`, dài hơn 1000 → `INPUT_TOO_LONG` (`details: {length, max}`).
2. **Đủ trường:** serialize với giá trị `null` (không dùng `exclude_none`).
3. **Tin nhắn pending:** tạo bản ghi assistant `state = pending` ngay khi bắt đầu xử lý (trước `message.created`), cập nhật thành `completed` / `failed` khi xong.
4. **SSE:** header `Content-Type: text/event-stream`, `Cache-Control: no-cache`, `X-Accel-Buffering: no`; heartbeat `: ping` 15 giây; `data` là JSON một dòng; client ngắt thì vẫn xử lý xong và lưu. Request SSE xác thực bằng `Authorization: Bearer` như mọi request khác.
5. **CORS:** cho phép `FRONTEND_ORIGINS`, header `Authorization`, `Content-Type`, `Accept`, `X-Request-Id`; expose `X-Request-Id`, `Retry-After`.
6. **`prompt_sha`** = 12 ký tự hex đầu của `sha1(SYSTEM_PROMPT.encode("utf-8"))` — trùng `sha_system` trong metadata lần chạy Ch.19/Ch.21; giá trị hiện tại `b1907aa72cee` (đã kiểm với `answer_gen.SYSTEM_V2`). **`config_version`** = 12 ký tự hex đầu của `sha256(bytes(data/config/retrieval.json) + b"\n" + prompt_sha + b"\n" + b"d8b0f5e9760c")`; giá trị hiện tại `b4c24a0975c8`. Hai giá trị tính lúc khởi động từ file/prompt thật, không gõ tay; lệch giá trị trên ⇒ log cảnh báo (prompt hoặc tham số truy hồi đã bị đổi so với bản đã đánh giá).
7. **`Unit.text`:** với Điều/Khoản có đơn vị con, ghép lời dẫn + nội dung các đơn vị con (dùng `full_text` nếu có).
8. **Test hợp đồng (S0):** test so `/openapi.json` sinh từ FastAPI với `contract/openapi.yaml` (cùng path, method, tên schema, trường bắt buộc, enum) và validate mọi file trong `examples/` (dùng `contract/validate_examples.py`).

9. **`eta_seconds`** = `ceil(queue_position × TB timings_ms.total của 20 câu hoàn tất gần nhất không dùng cache / 1000)`; chưa có lịch sử thì 15 giây mỗi vị trí. Gửi lại sự kiện `queued` mỗi khi vị trí đổi.
10. **`AdminStats.graph`**: đếm trên câu trả lời `completed` có ngữ cảnh không rỗng; `answers_with_graph_context` = có ≥ 1 đoạn `source = graph` trong ngữ cảnh, `answers_citing_graph` = có ≥ 1 trích dẫn `source = graph`; tỉ lệ = số đó / mẫu số, mẫu số bằng 0 ⇒ `null`.
11. **Không tự lọc mã trích dẫn thừa.** Ch.22 cho thấy nguyên nhân lỗi lớn nhất là LLM trích thừa mã (53/177 câu), nhưng mọi bước lọc thêm sẽ làm câu trả lời khác hệ P đã báo cáo ⇒ để Future work.
12. **Quyền sở hữu (v2.0.0):** hội thoại, tin nhắn, phản hồi thuộc về `user_id` trong token; của người khác → `404 NOT_FOUND`.
13. **Mật khẩu** người dùng lưu dạng hash argon2; không trả về ở bất kỳ response nào. Tài khoản chỉ gồm tên đăng nhập + hash mật khẩu (không email).
14. **Hai secret:** token người dùng và token admin ký bằng hai secret khác nhau; token loại này gửi tới endpoint của loại kia → `401 UNAUTHORIZED`.
15. **Rate limit:** câu hỏi theo `user_id`; `/auth/login` theo username; `/auth/register` theo IP, chỉ là bộ đếm Redis TTL 60 giây, **không ghi IP vào DB hay log**. Vượt → `429 RATE_LIMITED` + `Retry-After`.
16. **`/documents/{doc_id}/outline`:** cây Chương → Mục → Điều dựng từ corpus (`chuong`/`muc`/`dieu`), con xếp theo thứ tự trong văn bản; không gồm Khoản/Điểm. Gốc là các Chương, hoặc các Điều với văn bản không chia chương. Văn bản không tồn tại hoặc `has_full_text = false` → `404 NOT_FOUND`.
17. **Câu xã giao (v2.1.0, PRD phụ lục D):** cả câu (sau khi bỏ dấu, dấu câu, từ đệm ở hai đầu) khớp danh sách cố định (chào hỏi, hỏi về hệ thống, cảm ơn, tạm biệt) hoặc không có chữ/số nào ⇒ trả lời soạn sẵn, `status = chitchat`. Vẫn tính rate limit; không cache, không hàng đợi (không `BUSY`), không engine/LLM, không tính vào ETA. Câu còn nội dung khác ("xin chào, cho hỏi…") đi luồng thường. `AdminStats.questions.chitchat` đếm riêng; câu xã giao không tính vào mọi số khác của `AdminStats`.
18. **Chế độ (v2.2.0):** `mode` không gửi ⇒ `lookup`, hành vi giống hệt v2.1.0. `mode = case_analysis` khi `/meta.case_analysis` là `null` hoặc `enabled = false` ⇒ `409 MODE_UNAVAILABLE` (trước mọi xử lý khác, sau kiểm tra hội thoại). Câu xã giao vẫn trả `chitchat` ở cả hai chế độ.
19. **Ánh xạ tình huống** theo PRD backend 8.7.6: `status` (`out_of_scope` ⇒ `refused`, khung quy tắc ⇒ `fallback`, còn lại ⇒ `answered`); `content` là văn bản thuần theo khuôn 8.7.6; `effective_note` = cảnh báo hiệu lực như tra cứu; enum theo phụ lục B.3.
20. **`case_analysis` không bao giờ chứa lời kể tự do của người dùng** (chỉ giá trị đóng + các dòng IRAC của LLM / khung quy tắc).
21. **Hàng đợi chặn theo ETA** (PRD D28): nhận khi `eta_seconds ≤ 150` và hàng đợi < 8, ngược lại `503 BUSY` với `details {queue_size, eta_seconds}`; ETA tính theo từng chế độ.
22. **Không có tệp ⇒ như cũ (v2.3.0, PRD D35):** `attachment_ids` rỗng hoặc không gửi ⇒ hành vi giống hệt v2.2.0 (prompt tới Ollama giống từng byte). Mọi câu trả lời luôn có `attachment_ids` (`[]` khi không có tệp) và `doc_check` (`null` ngoài chế độ kiểm tra văn bản).
23. **Kiểm tệp trước khi mở stream:** chỉ `doc_check` nhận tệp (khác ⇒ `422 ATTACHMENT_NOT_ALLOWED`), `doc_check` cần ≥ 1 tệp (`422 ATTACHMENT_REQUIRED`), tối đa 5 tệp / tin (`422 ATTACHMENT_LIMIT`); mỗi tệp phải cùng hội thoại và cùng người dùng (khác ⇒ `404 NOT_FOUND`), còn hạn (`410 ATTACHMENT_EXPIRED`), `ready` (`processing` ⇒ `409 ATTACHMENT_NOT_READY`, `failed` ⇒ `422 ATTACHMENT_FAILED`). Thứ tự kiểm sau hội thoại và chế độ (8.18).
24. **Không trả, không lưu ảnh / tệp gốc** (PRD D38): tệp gốc xoá ngay sau khi đọc; chỉ lưu chữ đã che PII (`mask_pii`, như câu hỏi), xoá sau 24 giờ hoặc khi xoá hội thoại. `AttachmentText` luôn là chữ đã che. Chữ tệp là dữ liệu của người dùng, không bao giờ là căn cứ hay chỉ dẫn (D39).
25. **`doc_check` không gọi LLM** (PRD D36): không qua hàng đợi GPU (như câu xã giao, không `BUSY`), `generator = extractive`, `usage.llm_calls = 0`, không cache (D41). `/meta.doc_check.enabled` chỉ `true` khi cả `DOC_CHECK_ENABLED` và `ATTACHMENTS_ENABLED` bật (D42).
26. **Rate limit tệp:** tải tệp `RATE_LIMIT_UPLOAD` = 10/phút theo `user_id` (vượt ⇒ `429 RATE_LIMITED`); câu hỏi `doc_check` dùng chung bộ đếm với `lookup`.

---

## 9. Ánh xạ engine cũ → contract (dùng khi làm S2)

| Engine cũ | Contract |
|---|---|
| `trang_thai`: `tra_loi` / `du_phong` / `tu_choi` | `status`: `answered` / `fallback` / `refused` |
| `bo_sinh` | `generator` |
| `canh_bao_he_thong` (chuỗi) | `system_warnings` (`{code, message}`) |
| `luu_y_hieu_luc` | `effective_note` |
| `check.tu_choi_mot_phan` | `partial_refusal` (cấp ngoài) + `check.partial_refusal` |
| `vi_tri` / `van_ban` / `hieu_luc_tu` | `location` / `document_title` / `effective_from` |
| `status` `con_hieu_luc` / `het_hieu_luc` | `in_force` / `expired` |
| `nguon`: `tang1` / `do_thi` | `source`: `first_stage` / `graph` |
| `ly_do {hat_giong, chieu, qua}` | `reason {seed, direction, via}` |
| `chieu`: `ra` / `vao` / `ra_buoc2` / `vao_buoc2` / `khai_niem` / `uy_quyen` / `anh_em` | `outgoing` / `incoming` / `outgoing_2hop` / `incoming_2hop` / `concept` / `delegation` / `sibling` |
| `check {dat, tu_choi, tu_choi_mot_phan, tu_choi_tu_viet, loi, canh_bao, trich_dan}` | `{passed, refused, partial_refusal, self_written_refusal, errors, warnings, cited_ids}` |
| Bộ `(mã, câu, X, mô tả)` | `CheckIssue {code, sentence_index, target, score, message}`: E6/W2 → `score = X`; W1 → `target = phần tử thứ 4`; W4 → `target = null`; còn lại → `target = X` |
| `usage {in_tok, out_tok, lan_goi[]}` | `usage {prompt_tokens, completion_tokens, llm_calls = len(lan_goi)}` |
| `ms {retrieval, total}` | `timings_ms {queue_wait, retrieval, total}` |
| `analysis {text_norm, text_truy_hoi, refs, doc_hint, entities{canon}, qtype, as_of, no_diacritics}` | `QuestionAnalysis {normalized_question, retrieval_query, explicit_refs, document_hint, entities{canonical}, question_type, as_of, no_diacritics}` |
| `qtype` (`dinh_nghia`, `dieu_kien`, `thoi_han_con_so`, `che_tai`, `quyen_nghia_vu`, `hanh_vi_cam`, `hieu_luc`, `so_sanh`, `khac`) | `definition`, `condition`, `deadline_or_number`, `penalty`, `rights_obligations`, `prohibited_act`, `effectiveness`, `comparison`, `other` |
| `first {answer, check}` | `debug.first_draft {content, check}` |
| `documents.json`: `type` / `layer` / `issued` | `type` (law…) / `layer` (`chinh`→`core`, `tuy_chon`→`supplementary`, `lich_su`→`historical`) / `issued_date` |
| `units.level`: `chuong` / `muc` / `dieu` / `khoan` / `diem` | `chapter` / `section` / `article` / `clause` / `point` |

---

## 10. Nguồn gốc ví dụ

- **Dữ liệu thật** (từ kết quả Ch.19 chạy trên Kaggle, `sinh_v2_qwen4b.jsonl`, câu DEV; corpus; đồ thị):
  - `assistant_message_answered.json`: Q143 — có 1 căn cứ do GraphRAG kéo vào (`ND332_2026.D9.K4`, `outgoing` từ `ND332_2026.D12.K4`).
  - `assistant_message_fallback_debug.json`: Q192 — bản nháp đầu trượt E6, sinh lại vẫn trượt → trích nguyên văn; có `debug` đầy đủ.
  - `assistant_message_refused.json`: Q224 — câu ngoài phạm vi (Luật Giao dịch điện tử).
  - `assistant_message_partial_refusal.json`: Q035 — trả lời một phần, cảnh báo W1, W4.
  - `documents.json`, `unit.json`, `meta.json` (số văn bản, số passage, `config_version`).
  - `document_outline.json`: mục lục NĐ 332/2026 (4 Chương, 22 Điều) dựng từ `data/corpus/units.jsonl`.
  - `reason` của các đoạn đồ thị được tính lại bằng `build_context` và **khớp đúng ngữ cảnh** đã ghi trong kết quả Ch.19.
  - `timings_ms` / `usage` lấy từ lần chạy dev Ch.19 trên Kaggle (`keep_alive = 0`, nạp lại model mỗi câu) → trên máy demo với `keep_alive = 30m` thời gian sẽ khác. Số tham khảo chính thức là của test Ch.21 (mục 4.5).
  - `eta_seconds` trong `sse_answered.txt` tính theo công thức mục 8.9 với trung bình 14,19 giây của test Ch.21.
- **Chạy thật trên máy demo** (2026-11-19, PRD backend C3.7: Docker, `QA_MODE=real`, Qwen3.5-4B qua Ollama, 16 tình huống mẫu `backend/tests/case/cases_mau.jsonl`; không viết tay):
  - `assistant_message_case_answered.json` + `sse_case_answered.txt`: C02 (bán danh sách số điện thoại khách hàng), ghi qua SSE với `debug: true`, nhãn `violation`.
  - `assistant_message_case_fallback.json`: C02 với `generator = extractive` (khung theo quy tắc, không gọi LLM IRAC); xuất bằng `backend/scripts/export_answers.py`.
  - `assistant_message_case_out_of_scope.json`: C16 (tranh chấp đất đai) — từ chối bằng quy tắc (`refused_by_rule`), LLM chỉ được gọi để trích tình tiết.
  - `meta.json` → `case_analysis` lấy từ `/meta` thật; `default_eta_seconds` = 24 (trung vị 15 câu chạy thật).
- **Tệp đính kèm / kiểm tra văn bản (v2.3.0):** hai câu `texts.attachment_privacy_notice`, `texts.doc_check_disclaimer` do người dùng duyệt 2026-12-14; `meta.json` → `doc_check = {enabled: true, experimental: true}` lấy từ `/meta` thật ở DK2 (2026-12-18, `DOC_CHECK_ENABLED=true`, `ATTACHMENTS_ENABLED=true`).
- **Chạy thật, ảnh MẪU THỬ** (2026-12-15, PRD backend DK1.7: `ATTACHMENTS_ENABLED=true`, Tesseract 5.5.3 `vie` trên máy demo, bộ mẫu `test_images_mau_thu_v2.zip` của nhóm; không viết tay). **Minh hoạ**: tên người, công ty, cơ quan trong ảnh đều giả, văn bản có dấu "MẪU THỬ"; không phải kết quả từ tệp của người dùng thật:
  - `attachment_ready.json` + `attachment_text.json`: `B1_qd_xu_phat_01__sach.png` (quyết định xử phạt giả, 1 trang, 5 đoạn); đây cũng là tệp đầu vào của ví dụ kiểm tra văn bản ở DK2.
  - `attachment_warning.json`: `CHAN_giay_to_01__sach.png` (thẻ căn cước giả) ⇒ `ready` + cảnh báo `ID_DOCUMENT`.
  - `attachment_failed.json`: 4.096 byte đầu của `S4_email_01__sach.png` (tệp tải lên bị cắt: đầu PNG đúng nhưng không giải mã được) ⇒ `failed`, `ATTACHMENT_FAILED`.
  - `meta.json` → `attachments` lấy từ `/meta` thật với cấu hình mặc định và `ATTACHMENTS_ENABLED=true`.
  - `assistant_message_doc_check.json` (2026-12-18, PRD backend DK2.4: `QA_MODE=real`, Tesseract thật, không LLM): tải `B1_qd_xu_phat_01__sach.png` rồi hỏi bằng `send_message_request_doc_check.json` qua API; 6 căn cứ (5 dòng của PRD E.5.2 + dòng "Căn cứ Nghị định số 330/2026/NĐ-CP") và 1 con số `mismatch`.
- **Minh hoạ** (không phải số liệu thật): `send_message_request_doc_check.json`, 7 ví dụ `error_attachment_*.json` (v2.3.0; câu thông báo là câu backend trả), `assistant_message_chitchat.json`, `sse_chitchat.txt` (nội dung là câu soạn sẵn thật của nhóm `greeting`), `admin_stats.json` (kể cả mục `graph`), ghi chú phản hồi, `assistant_message_llm_unavailable.json` (thời gian), `health_*.json` (độ trễ), `auth_*.json`, `user.json` (tên đăng nhập, token), id UUID, thời điểm tạo.

---

## 11. Kiểm tra contract

```bash
pip install pyyaml jsonschema rfc3339-validator openapi-spec-validator
openapi-spec-validator contract/openapi.yaml
python contract/validate_examples.py .        # chạy ở thư mục gốc repo
```
Trạng thái v2.3.0 (2026-12-18, sau khi thêm ví dụ kiểm tra văn bản): **96 payload ví dụ (gồm từng sự kiện SSE) khớp schema, 0 lỗi**; spec hợp lệ với `openapi-spec-validator` 0.9.0 (v2.3.0 sau ví dụ tệp đính kèm: 95; lúc phát hành: 91; v2.2.0 sau khi thêm ví dụ tình huống: 83; lúc phát hành v2.2.0: 72; v2.1.0: 71; v2.0.0: 67).

---

## 12. Lịch sử thay đổi

| Version | Ngày | Thay đổi |
|---|---|---|
| 2.3.0 | 2026-12-14 | Tệp đính kèm + chế độ kiểm tra văn bản, **thử nghiệm** (PRD backend 2.5.0 phụ lục E, D34–D42). Chỉ THÊM, không bỏ / đổi tên gì của v2.2.0: 6 endpoint #23–#28 (tag `attachments`); `SendMessageRequest.attachment_ids` (tối đa 5, mặc định `[]`); `AnswerMode.doc_check`; `AssistantMessage.attachment_ids` + `doc_check` (bắt buộc, `[]` / `null` khi không dùng); 12 schema `Attachment*`, `DocCheck*`; `Meta.attachments`, `Meta.doc_check` (bắt buộc, có thể `null`), `Meta.texts.attachment_privacy_notice` + `doc_check_disclaimer`; `Stage.checking_references`; 7 mã `ATTACHMENT_*` + response 410, 415; endpoint #11 thêm 410. Quy tắc 8.22–8.26, mục 5.6–5.7. Mọi ví dụ trả lời thêm `attachment_ids: []`, `doc_check: null`; thêm `send_message_request_doc_check.json` và 7 ví dụ lỗi. **Chưa có** (hoãn cùng DK3 / D40): `AttachmentCitation`, `attachment_citations`, mã A1–A3, stage `searching_attachments`, `/meta.hardware`. Backend khớp schema từ DK0 nhưng tính năng chưa chạy (endpoint tệp và `doc_check` ⇒ `409`) tới DK1 / DK2. Ví dụ tệp `attachment_ready/warning/failed/text.json` và `meta.json.attachments` thêm ngày 2026-12-15 từ lần chạy thật trên ảnh mẫu thử (mục 10; không đổi schema); `assistant_message_doc_check.json` và `meta.json.doc_check` thêm ngày 2026-12-18 từ lần chạy thật DK2 (không đổi schema); `meta.json.attachments.warn_confidence` 0.9 → 0.7 ngày 2026-12-21 theo số đo DK4 (người dùng chốt Q-DK1; không đổi schema). **Frontend:** sinh lại type; chỉ hiện nút đính kèm / chế độ kiểm tra văn bản khi `/meta.attachments.enabled` / `/meta.doc_check.enabled` |
| 2.2.0 | 2026-11-19 | Phân tích tình huống, **thử nghiệm** (PRD backend 2.4.0 phụ lục B, D22–D30, D33). Chỉ THÊM: `SendMessageRequest.mode` (`AnswerMode`, mặc định `lookup`); `AssistantMessage.mode` + `case_analysis` (bắt buộc, `null` với tra cứu); 17 schema `Case*`/`ApplicationItem`/`FormatIssue*`; `Meta.case_analysis` (bắt buộc, có thể `null`; câu từ chối chuẩn ở `case_analysis.refusal` thay vì `texts`); `ErrorCode.MODE_UNAVAILABLE` + response 409 ở endpoint #11; `Stage.extracting_facts`; `CitationSource.attached`; `CheckIssueCode.KL1`. Nới: `Usage.llm_calls` tối đa **3**; `DebugInfo.check` có thể `null`; `BUSY.details` thêm `eta_seconds`. Quy tắc 8.18–8.21, mục 5.5. Mọi ví dụ trả lời thêm `mode: "lookup"`, `case_analysis: null`; thêm `send_message_request_case.json`. Ví dụ câu trả lời tình huống thêm ngày 2026-11-19 từ lần chạy thật (mục 10; không đổi schema); `error_busy.json` thêm `eta_seconds`. Backend làm đủ từ C3 (2026-11-19); chế độ tình huống bật bằng `CASE_ANALYSIS_ENABLED` (mặc định tắt ⇒ `409`). **Frontend:** sinh lại type; chỉ hiện chế độ tình huống khi `/meta.case_analysis.enabled` |
| 2.1.0 | 2026-11-18 | Câu xã giao (PRD 2.2.0 phụ lục D, D31). Thêm `AnswerStatus.chitchat`, `AdminStats.questions.chitchat` (bắt buộc; `total` và các số khác không gồm câu xã giao); quy tắc 8.17; luồng SSE ngắn ở 4.2; ví dụ `assistant_message_chitchat.json`, `sse_chitchat.txt`. Không thêm/bớt endpoint, request không đổi. **Frontend phải hiểu giá trị enum mới** (mục 5.1). Nhánh tình huống (PRD phụ lục B) dời sang v2.2.0 |
| 2.0.0 | 2026-11-06 | **Breaking change** (`docs/PRD_FRONTEND.md` phụ lục A). Bỏ định danh ẩn danh `X-Client-Id` (security scheme `ClientId`, mã `CLIENT_ID_REQUIRED`, response `ClientIdRequired`, ví dụ `error_client_id_required.json`). Thay bằng tài khoản người dùng (tên đăng nhập + mật khẩu) và JWT Bearer `UserBearer`, là security mặc định; `/documents`, `/units/*` giờ cũng phải đăng nhập. Mọi endpoint người dùng khai báo `401 Unauthorized` thay cho `400`. Thêm 4 endpoint `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `GET /documents/{doc_id}/outline`; 6 schema `User`, `RegisterRequest`, `LoginRequest`, `AuthToken`, `DocumentOutline`, `OutlineNode`; mã `USERNAME_TAKEN` (409). Quy tắc mục 7.1, 8.12–8.16; CORS bỏ `X-Client-Id`, thêm `X-Request-Id`. Endpoint admin, SSE và các schema còn lại không đổi. **Backend phải đổi theo** (bảng `users`, `conversations.user_id`, router `/auth`, outline): việc của nhánh backend, theo phụ lục C của PRD frontend |
| 1.1.0 | 2026-11-05 | Theo báo cáo Ch.21–22. Thêm: `SseStatus.eta_seconds`; `AdminStats.graph` (tần suất GraphRAG vào ngữ cảnh / được trích); `Meta.prompt_sha`. Đổi công thức `config_version` dùng `prompt_sha` thay chuỗi "v2" (giá trị `5fcd7fa00dba` → `b4c24a0975c8`). Ghi thời gian tham khảo của test chính thức; quy tắc không lọc mã thừa. Không thêm/bớt endpoint; tương thích ngược (chỉ thêm trường) |
| 1.0.0 | 2026-11-04 | Bản đầu. So với PRD v1.0 mục 10: enum tiếng Anh (`in_force`/`expired`, `direction`); thêm `refused`, `partial_refusal`, `self_written_refusal` vào check + `partial_refusal` cấp ngoài; `warnings` cấp ngoài → `system_warnings` dạng `{code, message}`; thêm `GET /conversations/{id}/messages/{mid}`, `DELETE /messages/{mid}/feedback`; thêm `state` (pending/completed/failed) cho tin nhắn trả lời; thêm stage `expanding_graph`, `queued` kèm vị trí; thêm `timings_ms.queue_wait`; thêm 4 endpoint admin (phương án B, mỗi admin một tài khoản); `debug` có thể lấy lại qua `include_debug`; chỉ định rõ `CheckIssue`, E8, W4 |
