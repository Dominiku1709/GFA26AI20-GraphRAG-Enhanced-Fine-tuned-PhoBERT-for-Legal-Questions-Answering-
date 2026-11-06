# FS0 — Contract v2.0.0 (2026-11-06 → …)

Đặc tả: `docs/PRD_FRONTEND.md` mục 13 (FS0) và phụ lục A. Log các phiên frontend nằm trong `docs/logs/frontend/` (mỗi phiên một file), không ghi vào `docs/SESSION_LOG.md`.

## Bối cảnh
- Contract trước phiên: v1.1.0, nên FS0 phải làm.
- Frontend là nhánh song song với backend. Backend S1 vẫn đang tạm dừng chờ đầu vào; người dùng cho làm FS0 trong lúc đó.
- Người dùng chọn **cách 1**: không đụng `backend/`. Backend sẽ lệch contract cho tới khi làm phụ lục C (sau FS6).
- `openapi-spec-validator` chạy tạm bằng `uvx`, không thêm vào dependency.

## Đã làm
- **0.0** Chuyển `PRD_FRONTEND.md` từ gốc repo vào `docs/`; sửa hai chỗ trong PRD (mục 13 và mốc sau FS6) để trỏ log về `docs/logs/frontend/`. Thêm `!docs/logs/` vào `.gitignore` vì dòng `logs/` đang chặn cả `docs/logs/` (log runtime ở `logs/` vẫn bị chặn).
