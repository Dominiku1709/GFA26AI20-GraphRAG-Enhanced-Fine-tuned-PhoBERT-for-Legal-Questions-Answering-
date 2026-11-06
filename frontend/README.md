# frontend/

Chưa triển khai — làm ở session riêng.

Hợp đồng API: `docs/PRD.md` mục 10 và `/docs` (OpenAPI) của backend. Trong lúc backend chưa xong, chạy backend với `QA_MODE=mock`.

Lưu ý:
- Sinh `client_id` (UUID v4) một lần, lưu localStorage, gửi header `X-Client-Id` mọi request.
- Nhận SSE bằng `fetch` + ReadableStream (vd `@microsoft/fetch-event-source`), không dùng `EventSource` (chỉ hỗ trợ GET).
