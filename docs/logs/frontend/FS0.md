# FS0 — Contract v2.0.0 (2026-11-06 → 2026-11-06)

Đặc tả: `docs/PRD_FRONTEND.md` mục 13 (FS0) và phụ lục A. Log các phiên frontend nằm trong `docs/logs/frontend/` (mỗi phiên một file), không ghi vào `docs/SESSION_LOG.md`.

## Bối cảnh
- Contract trước phiên: v1.1.0, nên FS0 phải làm.
- Frontend là nhánh song song với backend. Backend S1 vẫn đang tạm dừng chờ đầu vào; người dùng cho làm FS0 trong lúc đó.
- Người dùng chọn **cách 1**: không đụng `backend/`. Backend sẽ lệch contract cho tới khi làm phụ lục C (sau FS6).
- `openapi-spec-validator` chạy tạm bằng `uvx`, không thêm vào dependency.
- Người dùng đã thêm `data/corpus/` (`documents.json`, `units.jsonl`), `data/graph/` và `data/qa/qa_dev.jsonl`. Đã kiểm: 16 văn bản, 4.487 đơn vị, không trùng id, không có `parent_id` mồ côi; 71 mã văn bản/đơn vị trong `contract/examples/` đều có trong corpus. Không có file `qa_test*`.

## Đã làm
- **0.0** Chuyển `PRD_FRONTEND.md` từ gốc repo vào `docs/`; sửa hai chỗ trong PRD (mục 13 và mốc sau FS6) để trỏ log về `docs/logs/frontend/`. Thêm `!docs/logs/` vào `.gitignore`, vì dòng `logs/` đang chặn cả `docs/logs/` (log runtime ở `logs/` vẫn bị chặn).
- **0.1** `contract/openapi.yaml` v2.0.0 theo phụ lục A:
  - Security: bỏ `ClientId`, thêm `UserBearer` và đặt làm security mặc định. `security: []` cho `/health`, `/meta`, `/auth/register`, `/auth/login`, `/admin/login`.
  - `/documents` và `/units/{unit_id}` phải đăng nhập, khai báo thêm `401`.
  - Thêm 4 endpoint `/auth/register`, `/auth/login`, `/auth/me`, `/documents/{doc_id}/outline`, tham số `DocId` và tag `auth`.
  - Thêm 6 schema (`User`, `RegisterRequest`, `LoginRequest`, `AuthToken`, `DocumentOutline`, `OutlineNode`).
  - `ErrorCode`: bỏ `CLIENT_ID_REQUIRED`, thêm `USERNAME_TAKEN`. Thay response `ClientIdRequired` bằng `UsernameTaken`; mọi `"400": ClientIdRequired` đổi thành `"401": Unauthorized`.
  - Sửa mô tả `NotFound`, `Unauthorized`, `info.description` và summary của hai endpoint hội thoại ("client" → "user").
  - Kết quả: 22 operation, 62 schema.
- **0.2** Ví dụ:
  - Thêm `auth_register_request.json`, `auth_login_request.json`, `auth_token.json`, `user.json`, `error_username_taken.json`.
  - Thêm `document_outline.json`: NĐ 332/2026, 4 Chương, 22 Điều, dựng bằng script từ `units.jsonl`. Script để ngoài repo vì chỉ dùng một lần; `gen:mock-corpus` ở FS1 sẽ làm việc tương tự.
  - Xoá `error_client_id_required.json`. `meta.json` `api_version` từ `1.0.0` thành `2.0.0`.
  - `validate_examples.py` thêm 5 dòng ánh xạ.
  - Giữ `error_unauthorized.json`: câu "Phiên đăng nhập không hợp lệ hoặc đã hết hạn." dùng được cho cả người dùng lẫn admin.
- **0.3** `contract/API_CONTRACT.md`:
  - Tiêu đề và bảng đầu file lên v2.0.0. Mục 1 thay Prism bằng MSW.
  - Mục 2: quy ước xác thực.
  - Mục 3: bảng 22 endpoint. Giữ số 1–18 để các tham chiếu "#11", "#12" vẫn đúng; endpoint mới là 19–22.
  - Mục 4.5: mẫu code gửi `Authorization`.
  - Mục 4.7: bỏ `CLIENT_ID_REQUIRED`, thêm `UNAUTHORIZED` và các lỗi của `/auth/*`.
  - Mục 7 tách thành 7.1 Người dùng và 7.2 Admin.
  - Mục 8 thêm quy tắc 12–16 (sở hữu theo `user_id`, argon2, hai secret, rate limit, outline). CORS bỏ `X-Client-Id`, thêm `X-Request-Id`.
  - Mục 10 ghi nguồn ví dụ mới; mục 11 cập nhật kết quả kiểm; mục 12 thêm dòng 2.0.0 ghi rõ breaking change.

Commit: `1dc1f9e` (0.0), `e263488` (0.1), `8af6cbb` (0.2), `6dd3d25` (0.3).

## DoD (PRD_FRONTEND mục 13, FS0)
- [x] `openapi-spec-validator contract/openapi.yaml` → `OK` (bản 0.9.0, qua `uvx`).
- [x] `python contract/validate_examples.py .` → 67 payload, 0 lỗi (62 − 1 + 6).
- [x] `API_CONTRACT.md` mục 12 có dòng 2.0.0 ghi rõ breaking change.
- [x] Báo nhóm phụ lục C: xem mục dưới.

## Kết quả kiểm tra
- spec: OK | examples: 67/0 lỗi | frontend: chưa có code (FS1).
- Backend `pytest -m "not integration and not parity"`: **15 failed / 170 passed**. Tất cả đều do lệch contract, đúng như dự kiến của cách 1:
  - 11 test trong `tests/contract/test_openapi.py`: thiếu path, schema, security scheme mới; `ErrorCode` khác.
  - 4 test `test_client_id_*` trong `tests/api/test_conversations.py`: backend trả 400, contract không còn mã này.
  - Các test api khác vẫn xanh, vì schema response không đổi.
- CI backend sẽ **đỏ** cho tới khi backend làm phụ lục C. Bước `validate_examples.py` trong CI vẫn xanh.

## Báo nhóm — phụ lục C (backend phải đổi theo contract v2.0.0)
Theo PRD_FRONTEND, việc này hoãn tới sau FS6. Phạm vi trong code backend hiện tại có khoảng 18 file dùng `client_id` / `X-Client-Id`:
- `app/api/deps.py`, `core/errors.py`, `main.py`: dependency JWT người dùng thay `X-Client-Id`; bỏ `CLIENT_ID_REQUIRED`; CORS allow-headers bỏ `X-Client-Id`.
- `api/v1/conversations.py`, `messages.py`, `feedback.py`, `responses.py`: lọc theo `user_id`; router `/auth/*` và `/documents/{doc_id}/outline`; `/documents`, `/units` phải đăng nhập.
- `services/conversation_service.py`, `qa_service.py`, `repositories/memory.py`: `client_id` → `user_id`; lưu user in-memory ở chế độ mock.
- `db/models.py` + migration `0002`: bảng `users`; `conversations.client_id` → `user_id` (FK).
- Test: `conftest.py`, `tests/api/*`, `tests/integration/test_infra.py`; thêm test auth và outline.
- `docs/PRD.md`: các mục G1, G5, 1.3, 2.2, 4 (D21), 9.1, 9.3, 10, 10.1, 13 S0, 12.4 theo bảng phụ lục C.
- Engine và parity không bị ảnh hưởng.

## Vấn đề tồn đọng / quyết định phát sinh
- Ngoài chữ của phụ lục A, tôi thêm ba điểm, đều suy ra trực tiếp từ phụ lục A hoặc PRD_FRONTEND:
  1. Token admin gửi tới endpoint người dùng cũng → 401 (hệ quả của việc dùng hai secret).
  2. CORS thêm `X-Request-Id` (frontend gửi header này theo PRD_FRONTEND 10.2; backend S0 đã cho phép).
  3. `Meta.api_version` đổi ví dụ trong schema thành `"2.0.0"`.
- `data/CHECKSUMS.sha256` vẫn rỗng, nên chưa xác nhận `data/` trùng bản đóng băng (việc của nhóm trước S1). Các file trong `data/corpus`, `data/graph`, `data/qa` **chưa commit**; nhóm quyết định.
- `qa_dev.jsonl` đang ở `data/qa/`, trong khi PRD backend cần ở `backend/tests/parity/` (việc của S1).
- File `PRD.md` cũ ở gốc repo vẫn để nguyên, không commit (như S0 đã ghi).

## Đề xuất (ngoài PRD, chưa làm)
- Contract: mã `METHOD_NOT_ALLOWED` cho 405 (đề xuất cũ từ S0, vẫn chưa làm).

## Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-06 | Ghi chú: duyệt FS0, giữ cả 3 điểm thêm ngoài phụ lục A. Cho sang FS1.
