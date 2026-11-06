# CLAUDE.md — Luật làm việc cho Claude Code

Repo app GraphRAG-PhoBERT-LegalQA; việc của Claude Code là phần `backend/`. Đặc tả: `docs/PRD.md` (v2.0). API: `contract/openapi.yaml`.
Engine trong `backend/app/engine/` là **bản đóng băng**: câu trả lời phải trùng kết quả tham chiếu (parity, PRD 12.2). Repo không import hay gọi repo nào khác; dữ liệu bên ngoài chỉ vào qua các đầu vào ở PRD mục 3 — thiếu thì dừng và báo, không tự tạo thay thế.

## Trước khi làm bất cứ việc gì
1. Đọc `docs/PRD.md` (ít nhất mục 4, 8, 13), `contract/API_CONTRACT.md` (khi đụng tới API) và mục cuối của `docs/SESSION_LOG.md`.
2. Xác định **session hiện tại** (S0…S4) từ `docs/SESSION_LOG.md`. Chỉ làm việc thuộc session đó.
3. Nếu yêu cầu của người dùng mâu thuẫn với PRD → hỏi lại, không tự quyết.

## Quy trình session (bắt buộc)
- Đầu session: liệt kê các việc sẽ làm (theo bảng của session trong PRD mục 13) và **chờ xác nhận** trước khi viết code.
- Làm từng việc nhỏ, commit theo việc (Conventional Commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`).
- Cuối session: chạy kiểm tra (dưới đây) → ghi `docs/SESSION_LOG.md` (việc đã làm, DoD đạt/chưa, vấn đề tồn đọng) → **dừng và chờ sign-off**. Không bắt đầu session sau.

## Quy tắc cứng
- **Engine (`backend/app/engine/`)**: chỉ được port + refactor giao diện theo PRD 8.3. **Cấm** đổi tham số truy hồi, prompt, regex, ngưỡng, thứ tự xử lý, logic kiểm tra trích dẫn / sinh lại / dự phòng. Mọi thay đổi engine phải kèm chạy parity (PRD 12.2).
- `data/config/retrieval.json` đóng băng — không sửa tay.
- **`contract/openapi.yaml` là nguồn chuẩn của API.** Code phải khớp contract, không sửa contract cho khớp code. Muốn đổi contract → hỏi người dùng trước, rồi làm đúng quy trình ở `contract/API_CONTRACT.md` đầu file (sửa yaml → sửa examples → `python contract/validate_examples.py .` → tăng version → ghi lịch sử).
- **Không bao giờ đọc, tạo, hay copy `qa_test`** (tập test của luận văn). Chỉ dùng `qa_dev` (50 câu).
- Không commit artifacts (`artifacts/models`, `artifacts/index`), `.env`, log, dữ liệu người dùng.
- **Không tự bịa version** thư viện, tag Docker image, version GitHub Action: dùng `uv add` để resolve, kiểm tag trên Docker Hub / GitHub trước khi ghi. Engine deps pin đúng theo PRD mục 6.
- Không thêm tính năng ngoài PRD (OCR, multi-turn, đăng nhập, semantic cache, reranker…). Ý tưởng mới → ghi vào `docs/SESSION_LOG.md` mục "Đề xuất", không làm.
- Quyền riêng tư: che PII trước khi ghi DB; không lưu IP; không log nội dung câu hỏi ở mức INFO.
- Không stream token thô của LLM ra API (PRD D13).

## Quy ước code
- Python 3.13, type hint đầy đủ, ruff (line-length 120). Tên code + trường JSON API bằng **tiếng Anh**; chuỗi hiển thị cho người dùng bằng **tiếng Việt**.
- Phân lớp: `api → services → repositories/engine`; `api` không gọi DB trực tiếp; `engine` không biết FastAPI/Redis (PRD 5.3).
- `app/db/` là ORM (bảng DB), **không phải** model ML.
- Cấu hình chỉ qua `app/core/config.py` (pydantic-settings, đọc `.env`); không hard-code đường dẫn/URL.
- Mọi lỗi API theo `ErrorResponse` của contract (kể cả lỗi validate mặc định của FastAPI).

## Lệnh thường dùng (chạy trong `backend/`)
```bash
uv sync --all-groups                     # cài môi trường
uv run uvicorn app.main:app --reload     # chạy API (QA_MODE=mock để không cần model/DB)
uv run ruff check . && uv run ruff format --check .
uv run pytest -m "not integration and not parity"   # như CI
uv run pytest -m integration             # cần docker compose up
uv run pytest -m parity                  # cần artifacts + reference_dev50.jsonl
docker compose up -d postgres neo4j redis   # (chạy ở thư mục gốc repo)
```

## Môi trường demo
Windows 11, RTX 4050 Laptop 6 GB. Ollama chạy **native** (0.40.6, `qwen3.5:4b` digest `d8b0f5e9760c`). PhoBERT chạy CPU. LLM xử lý tuần tự.
Dùng đường dẫn `pathlib`, không giả định `/` hay shell Unix trong code Python.
