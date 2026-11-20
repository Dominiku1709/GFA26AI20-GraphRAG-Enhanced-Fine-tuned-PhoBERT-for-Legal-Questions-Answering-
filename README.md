# GraphRAG-PhoBERT-LegalQA — App

Hệ thống hỏi đáp pháp luật về **Luật Bảo vệ dữ liệu cá nhân (91/2025/QH15)** và **Luật An ninh mạng (116/2025/QH15)** cùng các văn bản hướng dẫn, có trích dẫn căn cứ.
Pipeline: PhoBERT fine-tuned + BM25 (RRF) → GraphRAG trên Knowledge Graph (Neo4j) → Qwen3.5-4B (Ollama) → kiểm tra trích dẫn.

> Trạng thái: backend xong. Chế độ **tra cứu** chạy thật đầy đủ (S0–S4): PostgreSQL + Neo4j + engine đã port + Ollama, có cache, rate limit, admin, load test. Chế độ **phân tích tình huống** (C1–C3, thử nghiệm) chạy thật phía backend, bật bằng `CASE_ANALYSIS_ENABLED`; giao diện cho chế độ này đang làm. Chế độ mock vẫn dùng được cho frontend. Tiến độ: `docs/SESSION_LOG.md`.

## Cấu trúc
| Thư mục | Nội dung |
|---|---|
| `backend/` | FastAPI serving backend |
| `contract/` | API contract v2.2.0 — nguồn chuẩn (`openapi.yaml`, `API_CONTRACT.md`, `examples/`) |
| `frontend/` | Giao diện web (session riêng) |
| `data/` | Corpus (16 văn bản: 12 đang hiệu lực + 4 lịch sử chỉ metadata), Knowledge Graph CSV, tham số truy hồi đã chốt |
| `artifacts/` | Trọng số PhoBERT + chỉ mục — **không có trong git**, xem `artifacts/README.md` |
| `docs/` | PRD, nhật ký session, `ops/` (vận hành, demo), `loadtest/` (báo cáo load test) |

## Cài đặt
Cần: Python 3.13 + [uv](https://docs.astral.sh/uv/), Docker Desktop (WSL2), Ollama native, Node (cho frontend). Máy demo: Windows 11, RTX 4050 Laptop 6 GB.

```bash
cp .env.example .env           # đổi mọi secret `change-me...`; máy đã có PostgreSQL native chiếm 5432 thì đặt POSTGRES_PORT=5433
cd backend && uv sync --all-groups
ollama pull qwen3.5:4b         # digest phải là d8b0f5e9760c (`ollama list`)
```

## Chạy backend ở chế độ mock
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

## Hạ tầng thật: PostgreSQL + pgvector, Neo4j, Redis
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

Cả app trong container (API + web/nginx): `docker compose --profile app up -d --build --wait`. Web ở `127.0.0.1:${WEB_PORT}` (mặc định 8080), API ở `127.0.0.1:${API_PORT}` (mặc định 8000); chế độ mock hay thật theo `QA_MODE` trong `.env`.
Dừng: `docker compose --profile app down` (giữ dữ liệu) · thêm `-v` để xoá cả volume.

## Chạy hỏi đáp thật
Cần thêm: artifacts PhoBERT (`artifacts/README.md`), vector đã nạp vào `passages`, đồ thị đã nạp vào Neo4j, Ollama native có `qwen3.5:4b` (digest `d8b0f5e9760c`).

```bash
cd backend
uv run python scripts/migrate_vectors.py     # một lần: faiss.index -> bảng passages
uv run python scripts/load_graph.py          # một lần: data/graph -> Neo4j
QA_MODE=real uv run uvicorn app.main:app     # hoặc đặt QA_MODE=real trong .env
```
Engine nạp khoảng 20–40 giây sau khi API lên; trong lúc đó `/health` báo `engine: loading` và câu hỏi nhận 503 `ENGINE_NOT_READY`. Ollama tắt thì câu hỏi `llm` tự trả lời bằng trích nguyên văn kèm cảnh báo `LLM_UNAVAILABLE`, `/health` báo `degraded`. Hàng đợi: một câu chạy tại một thời điểm, tối đa `QA_MAX_QUEUE` câu chờ, chờ ước lượng quá `QA_MAX_WAIT_SECONDS` thì 503 `BUSY`.

## Cache, rate limit, admin, vận hành
| Việc | Cách hoạt động |
|---|---|
| Cache câu trả lời | Redis, 7 ngày (`CACHE_TTL_SECONDS`). Chỉ trả từ cache khi câu hỏi giống hệt (sau khi che PII), cùng bộ sinh, cùng `config_version` và cùng ngày áp dụng. Câu có cảnh báo hệ thống thì không cache. Redis tắt: vẫn trả lời, kèm cảnh báo `CACHE_UNAVAILABLE` |
| Rate limit | Redis: câu hỏi `RATE_LIMIT_LOOKUP` (10/phút) theo tài khoản; đăng nhập theo tên; đăng ký theo IP (khoá đã băm, TTL 60 giây); đăng nhập admin theo tên. Redis tắt: đếm trong tiến trình |
| Admin | `/admin/feedback`, `/admin/stats` đọc thẳng từ PostgreSQL (chế độ mock vẫn trả ví dụ) |
| Log | JSON một dòng, có `request_id`; không có IP, câu hỏi hay query string |
| Xoá dữ liệu | `uv run python scripts/purge_logs.py` (chạy thử) → thêm `--yes` để xoá: hội thoại người dùng đã xoá, và toàn bộ hội thoại sau `LOG_RETENTION_UNTIL`. Tài khoản giữ nguyên |
| Truy vấn mẫu | `docs/ops/queries.sql` |

## Demo (backend thật + frontend)
Từng bước, kèm danh sách kiểm tra trước buổi demo: `docs/ops/RUNBOOK.md`; trình bày gì, theo thứ tự nào: `docs/ops/DEMO_SCRIPT.md`. Tóm tắt (`.env`: `QA_MODE=real`, `APP_ENV=demo`, `WEB_PORT=8090`):
```bash
ollama serve                                           # nếu Ollama chưa chạy nền
docker compose --profile app up -d --build --wait      # thư mục gốc; mở Docker Desktop trước
```
Mở http://localhost:8090, chờ `/health` báo `engine: up` (~30–40 s).

## Load test
```bash
cd backend
uv run --group loadtest python loadtest/run.py                               # 1/3/5/10 user, bộ (a) + (b), ~40 phút
uv run --group loadtest python loadtest/run.py --questions <file>.jsonl      # bộ câu khác (mỗi dòng có "question")
```
Script tự bật API thật ở cổng 8013 (backend đang chạy ở 8000 không bị ảnh hưởng, nhưng hai bên dùng chung GPU). Kết quả thô ở `backend/loadtest/results/` (không commit). Báo cáo: `docs/loadtest/REPORT.md`.

## Xử lý sự cố
| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| `failed to connect to the docker API` | Docker Desktop chưa chạy | Mở Docker Desktop, chờ xong rồi `docker compose up -d --wait ...` |
| App không lên, báo `Thiếu hoặc lệch đầu vào: ...` | Thiếu artifacts / dữ liệu (PRD mục 3) | `uv run python scripts/verify_inputs.py`, đặt lại file bị báo; không tự tạo thay thế |
| Câu hỏi nhận 503 `ENGINE_NOT_READY` | Engine đang nạp (khoảng 30–40 giây sau khi API lên) | Chờ `/health` báo `engine: up` |
| `/health` `degraded`, `ollama: down`; câu trả lời có `LLM_UNAVAILABLE` | Ollama chưa chạy | `ollama serve`; câu hỏi vẫn được trả lời bằng trích nguyên văn |
| `/health` báo lệch digest model | Model khác bản đã đánh giá | `ollama pull qwen3.5:4b`, kiểm `ollama list` ra `d8b0f5e9760c` |
| `/health` `degraded`, `redis: down`; câu trả lời có `CACHE_UNAVAILABLE` | Redis tắt | `docker compose up -d redis`; trong lúc đó chạy không cache |
| `/health` `down`, `postgres: down` hoặc `neo4j: down` | Container tắt / sai cổng | `docker compose ps`; kiểm `POSTGRES_PORT` trong `.env`. Neo4j trục trặc lúc demo: `GRAPH_BACKEND=networkx` (chậm hơn, cùng kết quả) |
| Kết nối DB chậm vài giây mỗi lần | `localhost` trên Windows thử `::1` trước | Dùng `127.0.0.1` trong `.env` (mặc định đã vậy) |
| Câu hỏi nhận 503 `BUSY` | Hàng đợi đầy hoặc phải chờ quá `QA_MAX_WAIT_SECONDS` | Đúng thiết kế (một GPU, một câu một lúc); frontend tự cho thử lại sau `Retry-After` |
| Câu hỏi nhận 429 `RATE_LIMITED` | Quá `RATE_LIMIT_LOOKUP` (tra cứu, 10/phút) hoặc `RATE_LIMIT_CASE` (tình huống, 3/phút) cho một tài khoản | Chờ `Retry-After` giây |
| Tin nhắn kẹt `pending` sau khi tắt API giữa chừng | Tiến trình bị dừng khi đang trả lời | Khởi động lại API: tin `pending` cũ tự chuyển `failed` |
| `/meta` + log WARNING lệch `config_version` | Prompt hoặc `data/config/retrieval.json` đã bị sửa | Khôi phục file từ git; hai thứ này đóng băng |

## Nguồn số liệu
Mọi số liệu đánh giá trong luận văn lấy từ repo nghiên cứu `legal-graphrag` tại tag cố định. Repo này chỉ phục vụ hệ thống và được kiểm bằng parity test (PRD mục 12.2).

## Thông tin pháp lý
Thông tin chỉ nhằm tra cứu, không thay thế tư vấn pháp lý. Corpus là snapshot các văn bản ban hành/hiệu lực đến 13/09/2026.
