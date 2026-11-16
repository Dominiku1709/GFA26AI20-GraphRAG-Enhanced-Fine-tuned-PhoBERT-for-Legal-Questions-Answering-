# GraphRAG-PhoBERT-LegalQA — App

Hệ thống hỏi đáp pháp luật về **Luật Bảo vệ dữ liệu cá nhân (91/2025/QH15)** và **Luật An ninh mạng (116/2025/QH15)** cùng các văn bản hướng dẫn, có trích dẫn căn cứ.
Pipeline: PhoBERT fine-tuned + BM25 (RRF) → GraphRAG trên Knowledge Graph (Neo4j) → Qwen3.5-4B (Ollama) → kiểm tra trích dẫn.

> Trạng thái: **S3 — cache, rate limit, admin, vận hành** (trên nền S2: `QA_MODE=real` với PostgreSQL + Neo4j + engine đã port + Ollama); chế độ mock vẫn dùng được cho frontend. Backend được xây theo từng session trong `docs/PRD.md` mục 13. Tiến độ: `docs/SESSION_LOG.md`.

## Cấu trúc
| Thư mục | Nội dung |
|---|---|
| `backend/` | FastAPI serving backend |
| `contract/` | API contract v2.0.0 — nguồn chuẩn (`openapi.yaml`, `API_CONTRACT.md`, `examples/`) |
| `frontend/` | Giao diện web (session riêng) |
| `data/` | Corpus (16 văn bản: 12 đang hiệu lực + 4 lịch sử chỉ metadata), Knowledge Graph CSV, tham số truy hồi đã chốt |
| `artifacts/` | Trọng số PhoBERT + chỉ mục — **không có trong git**, xem `artifacts/README.md` |
| `docs/` | PRD, nhật ký session |

## Chạy backend ở chế độ mock (S0)
Không cần model, PostgreSQL, Neo4j, Redis hay Ollama. Dữ liệu trả về lấy từ `contract/examples/`.

```bash
cd backend
uv sync --all-groups
uv run uvicorn app.main:app --reload      # http://localhost:8000/docs
```

Cấu hình qua `.env` ở thư mục gốc (chép từ `.env.example`). Mặc định `QA_MODE=mock`, `APP_ENV=dev`.

| Muốn | Cách |
|---|---|
| Chọn kịch bản trả lời | Header `X-Mock-Scenario: answered \| fallback \| refused \| partial_refusal \| llm_unavailable \| failed \| busy \| queued \| random` (chỉ khi `APP_ENV=dev`), hoặc biến `MOCK_SCENARIO` |
| Câu trả lời nhanh khi phát triển | `MOCK_DELAY_MIN=0`, `MOCK_DELAY_MAX=0` |
| Tài khoản admin | `uv run python scripts/hash_password.py <username>` → dán dòng in ra vào `ADMIN_ACCOUNTS` (bọc nháy đơn) |

`random` chọn ngẫu nhiên một trong `answered`, `fallback`, `refused`, `partial_refusal`, `llm_unavailable`. Riêng khi gửi `generator: "extractive"` thì trả câu trích nguyên văn. Tài khoản và hội thoại lưu trong bộ nhớ, mất khi tắt server (đăng ký lại sau mỗi lần khởi động; tên đã có thì `/auth/register` trả 409, dùng `/auth/login`).

Thử nhanh luồng SSE (đăng ký → tạo hội thoại → hỏi):
```bash
API=http://127.0.0.1:8000/api/v1
TOKEN=$(curl -s -X POST $API/auth/register -H "Content-Type: application/json" \
  -d '{"username": "thu.nghiem", "password": "mat-khau-123"}' | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
AUTH="Authorization: Bearer $TOKEN"
CONV=$(curl -s -X POST $API/conversations -H "$AUTH" | python -c "import sys, json; print(json.load(sys.stdin)['id'])")
curl -N -X POST $API/conversations/$CONV/messages \
  -H "$AUTH" -H "Accept: text/event-stream" -H "Content-Type: application/json" \
  -H "X-Mock-Scenario: queued" -d '{"content": "Thoi han cap giay phep?"}'
```

Kiểm tra (như CI):
```bash
uv run ruff check . && uv run ruff format --check .
uv run pytest -m "not integration and not parity"
python ../contract/validate_examples.py ..
```

## Hạ tầng thật: PostgreSQL + pgvector, Neo4j, Redis (S1)
Cần Docker Desktop (WSL2). Ollama chạy native trên máy, không nằm trong compose.

```bash
cp .env.example .env                        # máy đã có PostgreSQL native chiếm 5432: đặt POSTGRES_PORT=5433
docker compose up -d --wait postgres neo4j redis
cd backend
uv run alembic upgrade head                 # tạo extension vector + bảng (PRD 9.1)
uv run pytest -m integration                # kiểm 3 dịch vụ thật
uv run python scripts/verify_inputs.py      # kiểm đầu vào của nhóm (PRD mục 3); thiếu => exit 1
```

| Dịch vụ | Image | Địa chỉ trên máy |
|---|---|---|
| PostgreSQL 18 + pgvector 0.8.7 | `pgvector/pgvector:0.8.7-pg18-trixie` | `127.0.0.1:${POSTGRES_PORT}` |
| Neo4j 5.26 LTS Community | `neo4j:5.26.32-community` | Browser `http://localhost:7474`, Bolt `7687` |
| Redis 8.8 | `redis:8.8.4-alpine` | `127.0.0.1:6379` |

API trong container (tuỳ chọn): `docker compose --profile app up -d --build` (cổng 8000; hiện chạy chế độ mock).
Dừng: `docker compose down` (giữ dữ liệu) · `docker compose down -v` (xoá cả volume).

## Chạy hỏi đáp thật (S2)
Cần thêm: artifacts PhoBERT (`artifacts/README.md`), vector đã nạp vào `passages`, đồ thị đã nạp vào Neo4j, Ollama native có `qwen3.5:4b` (digest `d8b0f5e9760c`).

```bash
cd backend
uv run python scripts/migrate_vectors.py     # một lần: faiss.index -> bảng passages
uv run python scripts/load_graph.py          # một lần: data/graph -> Neo4j
QA_MODE=real uv run uvicorn app.main:app     # hoặc đặt QA_MODE=real trong .env
```
Engine nạp khoảng 20–40 giây sau khi API lên; trong lúc đó `/health` báo `engine: loading` và câu hỏi nhận 503 `ENGINE_NOT_READY`. Ollama tắt thì câu hỏi `llm` tự trả lời bằng trích nguyên văn kèm cảnh báo `LLM_UNAVAILABLE`, `/health` báo `degraded`. Hàng đợi: một câu chạy tại một thời điểm, tối đa `QA_MAX_QUEUE` câu chờ, chờ ước lượng quá `QA_MAX_WAIT_SECONDS` thì 503 `BUSY`.

## Cache, rate limit, admin, vận hành (S3)
| Việc | Cách hoạt động |
|---|---|
| Cache câu trả lời | Redis, 7 ngày (`CACHE_TTL_SECONDS`). Chỉ trả từ cache khi câu hỏi giống hệt (sau khi che PII), cùng bộ sinh, cùng `config_version` và cùng ngày áp dụng. Câu có cảnh báo hệ thống thì không cache. Redis tắt: vẫn trả lời, kèm cảnh báo `CACHE_UNAVAILABLE` |
| Rate limit | Redis: câu hỏi `RATE_LIMIT_LOOKUP` (10/phút) theo tài khoản; đăng nhập theo tên; đăng ký theo IP (khoá đã băm, TTL 60 giây); đăng nhập admin theo tên. Redis tắt: đếm trong tiến trình |
| Admin | `/admin/feedback`, `/admin/stats` đọc thẳng từ PostgreSQL (chế độ mock vẫn trả ví dụ) |
| Log | JSON một dòng, có `request_id`; không có IP, câu hỏi hay query string |
| Xoá dữ liệu | `uv run python scripts/purge_logs.py` (chạy thử) → thêm `--yes` để xoá: hội thoại người dùng đã xoá, và toàn bộ hội thoại sau `LOG_RETENTION_UNTIL`. Tài khoản giữ nguyên |
| Truy vấn mẫu | `docs/ops/queries.sql` |

## Nguồn số liệu
Mọi số liệu đánh giá trong luận văn lấy từ repo nghiên cứu `legal-graphrag` tại tag cố định. Repo này chỉ phục vụ hệ thống và được kiểm bằng parity test (PRD mục 12.2).

## Thông tin pháp lý
Thông tin chỉ nhằm tra cứu, không thay thế tư vấn pháp lý. Corpus là snapshot các văn bản ban hành/hiệu lực đến 13/09/2026.
