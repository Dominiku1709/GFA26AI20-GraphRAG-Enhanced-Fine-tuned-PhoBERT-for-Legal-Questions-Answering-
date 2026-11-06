# Nhật ký session

Mỗi session thêm một mục mới ở **cuối file** theo mẫu. Session sau chỉ bắt đầu khi mục trước có dòng `Sign-off`.

## Mẫu
```
## S<n> — <tên> (<ngày bắt đầu> → <ngày kết thúc>)
### Đã làm
- …
### DoD (PRD mục 13)
- [x] …
- [ ] … (lý do)
### Kết quả kiểm tra
- ruff: …  | pytest: … passed / … failed | parity: …
### Vấn đề tồn đọng / quyết định phát sinh
- …
### Đề xuất (ngoài PRD, chưa làm)
- …
### Sign-off
- Người duyệt: … | Ngày: … | Ghi chú: …
```

---

## S(-1) — Khởi tạo repo (2026-11-03)
### Đã làm
- `docs/PRD.md`, `CLAUDE.md`, file cấu hình gốc (`.gitignore`, `.gitattributes`, `.editorconfig`, `.env.example`).
- Script tạo cây thư mục `init_dirs.ps1` / `init_dirs.sh` (nhóm tự chạy, tự init và push git).
- Đóng băng tham số truy hồi vào `data/config/retrieval.json` từ `chon_rrf.json` + `bm25_tham_so.json` (bản trong `streamlit_demo.zip`).
### Việc nhóm làm thủ công
- [ ] Chạy `init_dirs.ps1`, `git init`, commit, push.
- [ ] Copy `data/corpus/` (units.jsonl, documents.json) và `data/graph/` (nodes.csv, edges.csv) từ repo nghiên cứu.
### Vấn đề tồn đọng
- `retrieval.json` lấy từ bản zip demo → **đối chiếu với repo nghiên cứu tại tag ở bước S1.1** (cùng với `data/`).
- Bản zip thiếu `faiss.index` và trọng số PhoBERT F1-D2-s42 → lấy từ Drive trước S1.
- Câu hỏi mở Q1–Q4 (PRD mục 15).
### Sign-off
- Người duyệt: … | Ngày: … | Ghi chú: …

## S(-0.5) — API contract v1.0.0 (2026-11-04)
### Đã làm
- `contract/openapi.yaml` (OpenAPI 3.1, 18 endpoint, 56 schema), `contract/API_CONTRACT.md`, `contract/examples/` (40 file), `contract/validate_examples.py`.
- Ví dụ lấy từ kết quả thật Ch.19 (Q143, Q192, Q224, Q035); kiểm: spec hợp lệ, 61 payload khớp schema.
- PRD lên 1.1: mục 10 trỏ về contract; thêm D15–D19; cập nhật schema `messages` (state, first_draft, system_warnings…); S0 thêm test hợp đồng.
### Quyết định
- SSE: POST trả stream (D15). Admin: phương án B, mỗi admin một tài khoản (D16). Enum tiếng Anh, `system_warnings`, trường từ chối (D17). `state` cho tin nhắn (D18). Phuc làm frontend (D19).
### Sign-off
- Người duyệt: … | Ngày: … | Ghi chú: …

## S(-0.4) — API contract v1.1.0 (2026-11-05)
### Đã làm
- Theo báo cáo tiến độ Ch.21–22: thêm `SseStatus.eta_seconds`, `AdminStats.graph`, `Meta.prompt_sha`; `config_version` dùng `prompt_sha` (`b4c24a0975c8`).
- Đã kiểm `sha1(SYSTEM_V2)[:12] = b1907aa72cee` khớp `sha_system` trong metadata Ch.19.
- Spec hợp lệ; 62 payload ví dụ khớp schema. PRD lên 1.2 (thêm D20: không tự lọc mã thừa; thời gian tham khảo test Ch.21).
### Quyết định
- Không thêm `variant` (P/B1) cho demo. `confidence` để bàn sau (dự kiến v1.2.0).
### Sign-off
- Người duyệt: … | Ngày: … | Ghi chú: …

## S(-0.3) — PRD 1.3 (2026-11-06)
### Đã làm
- Vá 7 chỗ hở giữa PRD 1.2 và contract v1.1.0: admin thật (S0 0.5b đăng nhập, S3 3.5 thống kê + feedback); `eta_seconds` (2.2b); kiểm `prompt_sha`/`config_version` lúc khởi động (2.5b); vòng đời tin nhắn pending/completed/failed + khôi phục (2.2c); chi tiết endpoint thật (2.3); kịch bản mock cho demo (10.1, `MOCK_SCENARIO`); test hợp đồng là một mức test riêng (12.1); phạm vi 2.1.
### Sign-off
- Người duyệt: … | Ngày: … | Ghi chú: …

## S(-0.2) — PRD 2.0 (2026-11-06)
### Đã làm
- Viết lại PRD chỉ tập trung vào repo app: bỏ bối cảnh đề tài và các bước làm ở repo khác; thêm mục 3 "Đầu vào có sẵn" (dữ liệu + `data/CHECKSUMS.sha256`, mã nguồn engine vendored thành một commit riêng, artifacts, file tham chiếu parity, Ollama); `verify_inputs.py` thay `verify_artifacts.py`; bỏ `export_reference.py` (file tham chiếu là đầu vào do nhóm cung cấp).
- Giữ đánh số mục 1–15 và mã quyết định D1–D20 để `CLAUDE.md` và nhật ký cũ vẫn tham chiếu đúng. Việc trong session đánh số lại (S0: 0.1–0.7; S2: 2.1–2.7).
### Việc nhóm làm trước S1
- [ ] Tạo `data/CHECKSUMS.sha256` sau khi đối chiếu `data/` với bản đóng băng.
- [ ] Commit `chore(engine): vendor frozen engine source` (12 file + `load_neo4j.py`) vào `backend/app/engine/`.
- [ ] Đặt artifacts; đưa `qa_dev.jsonl` và `reference_dev50.jsonl` vào `backend/tests/parity/`.
### Sign-off
- Người duyệt: … | Ngày: … | Ghi chú: …

**Session tiếp theo: S0 — Nền móng + contract (mock).**

## S0 — Nền móng + contract (mock) (2026-11-06 → 2026-11-06)
### Đã làm
- **0.0 (chuẩn bị, đã được duyệt):** giải nén `contract/` (openapi.yaml, API_CONTRACT.md, 40 ví dụ, validate_examples.py) từ `artifacts/repo_update_contract_v1.1.0.zip`; thay `CLAUDE.md`, `docs/PRD.md` (2.0), `docs/SESSION_LOG.md`, `artifacts/README.md` bằng bản `artifacts/v2/`; `.env.example` lấy bản trong zip contract; `git init` + commit đầu. Chưa push (chưa có remote).
- **0.1:** `backend/` bằng `uv init` (Python 3.13.12). Engine deps pin cứng theo PRD 6; serving/tooling do `uv add` chọn (fastapi 0.162.0, sse-starlette 3.6.0, pydantic 2.14.3, …, xem `uv.lock`). Các nhóm: `dev`, `loadtest` (locust), `migrate` (faiss-cpu 1.15.1). Trên Linux, torch lấy từ index PyTorch CPU (`2.9.1+cpu`, không kéo gói nvidia); Windows vẫn dùng PyPI.
- **0.2:** ruff (line-length 120, E/F/I/UP/B/SIM); `.pre-commit-config.yaml` (hook local `uv run ruff`); `.github/workflows/ci.yml` (`actions/checkout@v7`, `astral-sh/setup-uv@v10.3.3`; đã kiểm tag và tên input trên GitHub): ruff + `validate_examples.py` + pytest trừ integration/parity.
- **0.3:** `core/config.py` (Settings đọc `.env` ở gốc repo và ở `backend/`; đường dẫn tương đối tính từ `backend/`); `core/errors.py` (mọi lỗi đều là `ErrorResponse`, gồm 404/405/422 mặc định và 500; `INPUT_EMPTY`/`INPUT_TOO_LONG`); middleware ASGI thuần cho `X-Request-Id` (nhận giá trị client gửi nếu an toàn) và `X-Mock-Scenario`; CORS theo contract 8.5.
- **0.4:** `schemas/`: tên class trùng tên schema của contract; `extra="forbid"`; luôn trả đủ trường (`null` thay vì bỏ trường); thời gian ISO UTC dạng `…sss Z`.
- **0.5:** đủ 18 endpoint ở `QA_MODE=mock`, lưu in-memory. SSE theo contract mục 4: tạo tin nhắn `pending` trước `message.created`; xử lý chạy trong task riêng nên client ngắt vẫn chạy xong và lưu; heartbeat `: ping`; `queued` kèm `eta_seconds` tính theo công thức 8.9 (`services/queue.py`). Kịch bản mock: `answered`, `fallback`, `refused`, `partial_refusal`, `llm_unavailable`, `failed`, `busy`, `queued`, `random`. `/openapi.json` có `x-sse-events` và các schema `Sse*`.
- **0.6:** `scripts/hash_password.py` (getpass, nhập hai lần); đọc `ADMIN_ACCOUNTS`; `admin_auth.py` (argon2, JWT HS256, 8 giờ, so thời gian bằng hash giả khi username không tồn tại); rate limit đăng nhập in-memory 5 lần/phút theo username; `/admin/me`. `/admin/feedback` (lọc `score`, cursor) và `/admin/stats` (`from`/`to`) trả dữ liệu từ `contract/examples/`.
- **0.7:** 167 test gồm unit, api và contract. Test contract so `/openapi.json` với `openapi.yaml`: path, method, operationId, mã response, media type, security, tham số, request body, tên schema; với từng schema so trường bắt buộc, enum, nullable, format, pattern, min/max (đã thử cố tình làm lệch để chắc test bắt được). Thêm vào đó, **mọi response trong test api đều được hook tự validate theo contract**, kể cả từng khung SSE; mã HTTP không có trong contract làm test fail. README có phần chạy mock.

### DoD (PRD mục 13)
- [x] `uv run uvicorn app.main:app` chạy được (đã smoke test qua HTTP thật: SSE `queued` → `answer` → `done`, có `: ping`, header đúng).
- [x] `/docs` hiện đủ 18 endpoint (test `test_paths_and_methods`, `test_docs_page`).
- [x] Test contract pass (62/62) và `validate_examples.py`: 62 payload, 0 lỗi.
- [x] SSE mock khớp `sse_answered.txt` (kịch bản `queued`), `sse_fallback.txt`, `sse_error.txt`: cùng trình tự event/stage, payload trùng ví dụ trừ id, thời gian và `as_of`.
- [x] Mọi kịch bản mock chạy (test riêng cho từng kịch bản).
- [x] Admin: đúng mật khẩu → token; sai → 401 `INVALID_CREDENTIALS`; token hết hạn, sai chữ ký hoặc user đã bị xoá → 401 `UNAUTHORIZED`.
- [ ] CI xanh trên GitHub: **chưa kiểm được** vì repo chưa có remote. Đã mô phỏng trên bản clone sạch (`uv sync --locked --group dev` → ruff → validate → pytest) và tất cả xanh.

### Kết quả kiểm tra
- ruff check: pass | ruff format --check: pass | pytest `-m "not integration and not parity"`: 167 passed / 0 failed | parity: không thuộc S0.

### Vấn đề tồn đọng / quyết định phát sinh
- **405** dùng mã `NOT_FOUND` (HTTP vẫn 405) vì `ErrorCode` không có mã riêng cho trường hợp này.
- **Id sai định dạng trong path** (UUID, mã đơn vị) → 404 `NOT_FOUND`, không trả 422, vì contract không khai báo 422 cho các path đó.
- **Body không đọc được** (không phải UTF-8): FastAPI mặc định trả 400, đã đổi sang 422 `VALIDATION_ERROR` vì contract dành 400 cho `CLIENT_ID_REQUIRED`. Lỗi này lộ ra khi smoke test bằng curl trên Git Bash.
- **Chế độ JSON khi xử lý lỗi:** trả 200 `AssistantMessage` với `state=failed` và `error`, không trả 500. Lý do: schema cho phép và client nhận được id tin nhắn.
- `ComponentHealth.latency_ms`/`detail` không bắt buộc trong contract; backend khai báo đúng như vậy nhưng vẫn luôn trả hai trường này.
- `/admin/stats` khi không truyền `from`: dùng `to − 30 ngày` theo đúng chữ trong contract. Riêng `admin_stats.json` minh hoạ khoảng 29 ngày; không ảnh hưởng gì.
- CORS cho thêm `X-Request-Id` vào allow-headers, ngoài 4 header ở contract 8.5, vì contract mục 2 nói frontend có thể gửi kèm header này.
- Hash argon2 có chứa dấu phẩy (`m=65536,t=3,p=4`), nên `ADMIN_ACCOUNTS` chỉ được tách tại dấu phẩy đứng ngay trước `username:$argon2`. Trong `.env` phải bọc giá trị bằng nháy đơn (đã ghi trong `.env.example`; docker compose ở S1 cũng cần lưu ý điều này).
- Mock: `random` chỉ chọn trong 5 kiểu câu trả lời (không gồm `failed`/`busy`/`queued`). `generator=extractive` + `random` → câu trích nguyên văn. Kịch bản chỉ định cụ thể luôn được ưu tiên hơn `generator`. Ví dụ nào không có `debug` thì tự dựng `debug` cho khớp với `citations`. `timings_ms.total` và `queue_wait` là thời gian đo thật của mock; `retrieval` lấy từ ví dụ.
- Để sang session sau đúng theo PRD: che PII (S2 2.6), nên mock hiện lưu nguyên văn câu hỏi trong bộ nhớ; rate limit câu hỏi (S3 3.2); `prompt_sha`/`config_version` ở `/meta` đang lấy từ `meta.json`, việc tính thật qua `core/integrity.py` làm ở S2 2.7. `QA_MODE=real` hiện làm app dừng ngay lúc khởi động với thông báo rõ.
- File thừa ở gốc repo, **không commit và không xoá**: `PRD.md` (bản PRD cũ) và `graphrag-phobert-legalqa-app_bootstrap.zip`. Nhóm quyết định xoá hay giữ.
- Đặt repo trong thư mục rất sâu trên Windows có thể gây lỗi `DLL load failed … filename too long` khi nạp argon2; gặp khi chạy thử ở thư mục tạm, cách xử lý là đặt `UV_PROJECT_ENVIRONMENT` ở đường dẫn ngắn. Thư mục repo hiện tại chạy bình thường.
- Starlette 1.10 cảnh báo `httpx` + TestClient đã deprecated (gợi ý dùng `httpx2`). Chỉ là cảnh báo, chưa đổi.

### Đề xuất (ngoài PRD, chưa làm)
- Contract: `examples/meta.json` còn ghi `api_version: "1.0.0"` trong khi contract đã là 1.1.0; có thể cập nhật ở lần tăng version tới.
- Contract: cân nhắc thêm mã `METHOD_NOT_ALLOWED` vào `ErrorCode` (hiện 405 dùng `NOT_FOUND`).

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-06 | Ghi chú: duyệt S0; cho bắt đầu S1 với 1.1–1.3 trong lúc chờ đầu vào. CI trên GitHub vẫn chưa kiểm (chưa có remote).

## S1 — Hạ tầng + engine + parity (2026-11-06 → …) — ĐANG TẠM DỪNG, chờ đầu vào
Người dùng cho làm trước 1.1–1.3 trong lúc chờ đầu vào; riêng 1.2 yêu cầu "môi trường thật", đã chốt là chạy Docker thật (đúng PRD D6), không cài native.
### Đã làm
- **1.1** `app/core/integrity.py` + `scripts/verify_inputs.py` (`--write` tạo `artifacts/manifest.json`, `--quick` chỉ kiểm tồn tại + kích thước để app dùng lúc khởi động). Script kiểm: `data/` theo `CHECKSUMS.sha256` (đường dẫn ghi tương đối với `data/` hoặc dạng `data/...` đều nhận); 5 file dữ liệu bắt buộc phải có mặt trong file checksum; artifacts theo manifest; `qa_dev.jsonl` đủ 50 câu; `reference_dev50.jsonl` đủ 50 dòng, đủ trường của PRD 12.2, và mọi `qid` đều có trong qa_dev; commit `chore(engine): vendor frozen engine source`; phát hiện file `qa_test*` chỉ qua tên, không mở file. Chạy trên repo hiện tại → **exit 1, thiếu toàn bộ đầu vào** (xem dưới).
- **1.2** `docker-compose.yml`: `pgvector/pgvector:0.8.7-pg18-trixie`, `neo4j:5.26.32-community` (LTS, heap 1 GB), `redis:8.8.4-alpine`. Tag đã kiểm trên Docker Hub ngày 2026-11-06. Có healthcheck và named volume; cổng chỉ mở trên 127.0.0.1. Profile `app` gồm `backend/Dockerfile` (`python:3.13.18-slim-trixie` + `ghcr.io/astral-sh/uv:0.13.7`, `uv sync --locked --no-dev`, user không phải root) và `.dockerignore`. `.env.example` thêm `NEO4J_HTTP_PORT`, `NEO4J_BOLT_PORT`, `REDIS_PORT`, `API_PORT`.
  **Chạy thật trên máy:** cả 3 dịch vụ healthy; image `legalqa-api` build được (torch `2.9.1+cpu`, version engine đúng pin); container API trả `/health` và `/meta` 200, từ trong container gọi được postgres/neo4j/redis, `alembic current` = `0001 (head)`.
- **1.3** `app/db/` (base có naming convention, `models.py` theo PRD 9.1, `session.py` async) + Alembic (template async; URL lấy từ `Settings`) + migration `0001`: `CREATE EXTENSION vector` và 4 bảng. Đã chạy upgrade → downgrade → upgrade; `alembic check` không thấy khác biệt giữa ORM và DB; `passages` chỉ có index btree, **không có index ANN** (D2).
- Test: `tests/integration/test_infra.py` (6 test chạy trên dịch vụ thật: schema, không có index ANN, truy vấn exact của PRD 9.1 kèm phá hoà bằng `ordinal`, ràng buộc CHECK và xoá dây chuyền, Neo4j, Redis) và `tests/unit/test_integrity.py` (12 test).

### DoD (PRD mục 13) — chưa đạt, chưa có đầu vào
- [ ] P1–P4 đạt 50/50 với cả hai `GRAPH_BACKEND` (1.4–1.8 chưa làm)
- [ ] Số latency NxGraph vs Neo4j
- [ ] Báo cáo parity đã commit

### Kết quả kiểm tra
- ruff: pass | pytest (như CI): 179 passed | pytest -m integration: 6 passed | verify_inputs: exit 1 (thiếu đầu vào — đúng như dự kiến)

### Đầu vào còn thiếu (verify_inputs, 2026-11-06)
- `data/CHECKSUMS.sha256` (rỗng), `data/corpus/units.jsonl`, `data/corpus/documents.json`, `data/graph/nodes.csv`, `data/graph/edges.csv`
- `artifacts/index/F1-D2-s42/{faiss.index, meta.json}`, `artifacts/models/F1-D2-s42/` (thư mục rỗng)
- `backend/tests/parity/qa_dev.jsonl`, `reference_dev50.jsonl`
- commit `chore(engine): vendor frozen engine source`

### Vấn đề tồn đọng / quyết định phát sinh
- Máy demo có dịch vụ **PostgreSQL 18 cài native** (`postgresql-x64-18`) chiếm cổng 5432. Tôi không đụng vào dịch vụ đó; file `.env` cục bộ đặt `POSTGRES_PORT=5433` (`.env.example` vẫn để 5432 cho cả nhóm). Máy cũng có container cũ của dự án khác (n8n, postgres, redis), không đụng tới.
- Chọn Neo4j 5.26 LTS thay vì bản theo lịch 2026.10 để ổn định; driver `neo4j==6.4.1` hỗ trợ cả hai. Nếu repo nghiên cứu nạp đồ thị trên một bản Neo4j khác thì cần đối chiếu ở 1.5.
- Cột chỉ dành cho assistant mà PRD 9.1 không ghi NULL: đặt NOT NULL kèm giá trị mặc định (`citations`/`system_warnings` = `'[]'`, `effective_note` = `''`, `partial_refusal`/`cache_hit` = false). Riêng `state` và `config_version` cho phép NULL vì dòng user không có giá trị. `messages.reply_to` dùng `ON DELETE SET NULL`.
- 1.4 (`migrate_vectors.py`) chưa viết: cần cấu trúc thật của `meta.json` (`ids`, `status`, `info`), viết trước thì phải đoán. 1.5 (`load_graph.py`) được port từ `load_neo4j.py` vendored, nên chờ commit engine.
- Image API nặng 3,63 GB (torch CPU + transformers + scipy). Chấp nhận được vì profile `app` là tuỳ chọn.
- Docker Desktop do Claude tự mở (không đòi đăng nhập). Ba container hạ tầng **đang chạy** (`restart: unless-stopped`); container API đã gỡ.

### Sign-off
- Người duyệt: … | Ngày: … | Ghi chú: (S1 chưa xong — sign-off sau parity)
