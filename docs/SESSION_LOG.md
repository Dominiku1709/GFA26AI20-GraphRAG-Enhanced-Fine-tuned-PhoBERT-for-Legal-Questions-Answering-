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

## S1 — Hạ tầng + engine + parity (2026-11-06 → 2026-11-13) — parity lần 1 đạt, chờ quyết Pha B + sign-off
Người dùng cho làm trước 1.1–1.3 trong lúc chờ đầu vào; riêng 1.2 yêu cầu "môi trường thật", đã chốt là chạy Docker thật (đúng PRD D6), không cài native.
### Đã làm
- **1.1** `app/core/integrity.py` + `scripts/verify_inputs.py` (`--write` tạo `artifacts/manifest.json`, `--quick` chỉ kiểm tồn tại + kích thước để app dùng lúc khởi động). Script kiểm: `data/` theo `CHECKSUMS.sha256` (đường dẫn ghi tương đối với `data/` hoặc dạng `data/...` đều nhận); 5 file dữ liệu bắt buộc phải có mặt trong file checksum; artifacts theo manifest; `qa_dev.jsonl` đủ 50 câu; `reference_dev50.jsonl` đủ 50 dòng, đủ trường của PRD 12.2, và mọi `qid` đều có trong qa_dev; commit `chore(engine): vendor frozen engine source`; phát hiện file `qa_test*` chỉ qua tên, không mở file. Chạy trên repo hiện tại → **exit 1, thiếu toàn bộ đầu vào** (xem dưới).
- **1.2** `docker-compose.yml`: `pgvector/pgvector:0.8.7-pg18-trixie`, `neo4j:5.26.32-community` (LTS, heap 1 GB), `redis:8.8.4-alpine`. Tag đã kiểm trên Docker Hub ngày 2026-11-06. Có healthcheck và named volume; cổng chỉ mở trên 127.0.0.1. Profile `app` gồm `backend/Dockerfile` (`python:3.13.18-slim-trixie` + `ghcr.io/astral-sh/uv:0.13.7`, `uv sync --locked --no-dev`, user không phải root) và `.dockerignore`. `.env.example` thêm `NEO4J_HTTP_PORT`, `NEO4J_BOLT_PORT`, `REDIS_PORT`, `API_PORT`.
  **Chạy thật trên máy:** cả 3 dịch vụ healthy; image `legalqa-api` build được (torch `2.9.1+cpu`, version engine đúng pin); container API trả `/health` và `/meta` 200, từ trong container gọi được postgres/neo4j/redis, `alembic current` = `0001 (head)`.
- **1.3** `app/db/` (base có naming convention, `models.py` theo PRD 9.1, `session.py` async) + Alembic (template async; URL lấy từ `Settings`) + migration `0001`: `CREATE EXTENSION vector` và 4 bảng. Đã chạy upgrade → downgrade → upgrade; `alembic check` không thấy khác biệt giữa ORM và DB; `passages` chỉ có index btree, **không có index ANN** (D2).
- Test: `tests/integration/test_infra.py` (6 test chạy trên dịch vụ thật: schema, không có index ANN, truy vấn exact của PRD 9.1 kèm phá hoà bằng `ordinal`, ràng buộc CHECK và xoá dây chuyền, Neo4j, Redis) và `tests/unit/test_integrity.py` (12 test).

#### Làm thêm trong lúc chờ đầu vào (2026-11-06, người dùng: "cứ làm những gì có thể trước")
- `verify_inputs.py` bị lỗi `UnicodeEncodeError` khi in tiếng Việt trên console Windows (cp1252); đã chuyển stdout sang UTF-8.
- `qa_dev.jsonl` (50 câu) do nhóm đặt ở `data/qa/`; đã chép sang `backend/tests/parity/` theo PRD mục 3, theo yêu cầu của người dùng. `data/corpus/*` và `data/graph/*` đã có nhưng **chưa commit**, chờ `CHECKSUMS.sha256` xác nhận.
- **Một phần 1.6 — `repositories/vector_store.py` (`PgVectorIndex`)**: thay thế trực tiếp `faiss.IndexFlatIP`. `search(x, k)` trả `(scores float32, ordinals int64)` dạng (n, k); khi `k` vượt số dòng thì điền `-FLT_MAX` / `-1` như FAISS. Không lọc hiệu lực. Dùng engine đồng bộ (thêm `psycopg[binary]` 3.3.8 bằng `uv add`, `db/session.create_sync_engine`) vì engine chạy trong worker thread. Integration test so trực tiếp với faiss trên 4.056 vector × 768 chiều có 20 nhóm trùng: cùng thứ tự, điểm lệch < 1e-5. Một câu truy vấn k=50 mất khoảng 15 ms.
- **Một phần 1.7 — `core/parity.py` + `scripts/parity_check.py`**: cổng P1–P4 theo PRD 12.2. P2 chỉ chấp nhận đổi chỗ khi chênh điểm < 1e-5, kể cả hoà ở mục thứ 50, và liệt kê mọi lần đổi chỗ. Báo cáo Markdown ghi vào `docs/parity/`; trượt thì exit 1. Script hiện nhận file kết quả có sẵn; phần chạy engine mới để sinh file này làm cùng 1.6. 18 unit test dùng dữ liệu tự tạo.
- `fix(config)`: host mặc định đổi từ `localhost` sang `127.0.0.1` (trong `config.py`, `.env.example`, `.env` cục bộ). Trên Windows, `localhost` thử `::1` trước trong khi compose chỉ mở cổng trên 127.0.0.1, nên mỗi kết nối psycopg chờ khoảng 130 giây (asyncpg khoảng 2 giây). Bộ integration giảm từ 277 giây xuống 6,7 giây.

#### Đầu vào lấy từ repo nghiên cứu `legal-graphrag_20B` (2026-11-13, người dùng cung cấp đường dẫn)
- Rà repo (chỉ đọc). Repo chỉ có 7 commit trong ngày 12/11, HEAD là `a09a0c2`, **chưa có tag**. File engine tra cứu không đổi kể từ commit đầu `cb7cc5f`; các commit "S6" chỉ sửa nhánh tình huống. Kết quả kiểm: 4 file dữ liệu và `qa_dev` trùng từng byte với bản trong repo app; `prompt_sha` của `SYSTEM_V2` (đã `.format`) là `b1907aa72cee`, khớp contract; tham số truy hồi khớp `chon_rrf.json` + `bm25_tham_so.json`; version thư viện engine khớp pin. Không có file `qa_test*`.
- **Đầu vào — dữ liệu** (`d431f85`): `data/CHECKSUMS.sha256` cho 5 file (4 file dữ liệu tính từ repo nghiên cứu, `retrieval.json` tính từ bản trong repo app); commit corpus và đồ thị. Byte của file trong git khớp checksum, CSV giữ CRLF.
- **Đầu vào — artifacts** (`bb2219e`): chép model F1-D2-s42 và `faiss.index` + `meta.json` (15 file, 529 MB, hash khớp bản gốc) vào `artifacts/` (không vào git); `verify_inputs.py --write` tạo `artifacts/manifest.json`.
- **1.4 `scripts/migrate_vectors.py`**: đọc `meta.json` (`ids`, `status` là các danh sách song song) và `faiss.index` (bắt buộc là `IndexFlatIP`). Phần kiểm tra và ghi DB đặt ở `repositories/vector_store.py`: `passage_rows` kiểm độ dài, id trùng, `doc_id` phải có trong `documents.json`, vector đã chuẩn hoá L2; `replace_passages` thay cả bảng trong một transaction nên chạy lại bao nhiêu lần cũng được. `doc_id` lấy từ phần trước dấu chấm đầu tiên của id. **Chạy thật: 4.056 dòng, `ordinal` 0–4055, 12 văn bản; 20 truy vấn mẫu cho top-50 trùng FAISS ở 1000/1000 vị trí, điểm lệch 0.** Test: 6 unit test cho `passage_rows`; `test_infra` xoá tạm bảng trong transaction rollback, vì bảng giờ đã có dữ liệu thật.
- **Đầu vào — engine vendored** (`360ce79`, đúng tên commit `chore(engine): vendor frozen engine source`): 12 module tra cứu + `load_neo4j.py` lấy từ `src/` của repo nghiên cứu tại `a09a0c2`. Đã kiểm byte của từng file **trong git** trùng bản gốc (13/13); không có secret viết cứng (khoá API đọc từ biến môi trường), không tham chiếu `qa_test`. Commit trước đó (`7d9ac2c`) loại `app/engine` khỏi ruff (`extend-exclude`), vì `ruff --fix` / `ruff format` trong CI và hook pre-commit sẽ tự sửa code đóng băng. Xem lại việc loại trừ này ở Pha B.
- `verify_inputs.py`: chỉ còn thiếu `reference_dev50.jsonl`.
- **Đầu vào — tham chiếu parity** (`9f23afd`): viết `docs/parity/export_reference.py` và chạy bằng môi trường conda `legal_rag` của repo nghiên cứu. Code gốc được giữ nguyên; điểm duy nhất được thay là gọi `analyze(question, today=2026-11-03)` (PRD 8.3). Không dùng `answer(as_of=...)`, vì `as_of` ghi đè cả mốc thời gian nằm trong câu hỏi. Các điều kiện còn lại: CPU (đã assert), extractive, `cau_hinh_phan_iv`, networkx. Kết quả 50/50 câu ở trạng thái `du_phong` (đúng với chế độ extractive). **Chạy lần hai cho file trùng từng byte**, tức engine gốc tất định. Nguồn gốc ghi ở `reference_dev50.meta.json` (commit `a09a0c2`, src sạch, version thư viện). Lưu ý: script đánh giá Ch.19 từng dùng `as_of=2026-10-01`, tham chiếu này chỉ dùng cho parity.
- **1.5 `scripts/load_graph.py`** (`7a04f0c`): port từ `load_neo4j.py`. Đã kiểm bằng code rằng Cypher, whitelist, constraint và cỡ lô trùng bản gốc. Thêm bước kiểm số nút theo nhãn và số cạnh theo loại so với CSV. CSV không có cạnh trùng. **Nạp: 4.594 nút, 10.804 cạnh, khớp CSV**; chạy lại không `--wipe` thì không tạo thêm gì.
- **1.6 Port Pha A** (`5056ed3`). Diff so với `360ce79` chỉ gồm các mục PRD 8.2/8.3 cho phép: import tương đối và `__init__.py`; đường dẫn lấy từ `Settings`; `cau_hinh_phan_iv` đọc `retrieval.json`; `VectorIndex.load_pg` (bọc `PgVectorIndex`, meta lấy từ `passages`, chuẩn hoá bằng numpy thay `faiss.normalize_L2`); PhoBERT chạy CPU; `answer(question, *, generator, today, on_stage)` với 7 stage (`expanding_graph` phát trong `build_context`); khoá cho `_status_t`; `answer_gen._cay` chỉ công bố cây khi đã dựng xong (bản cũ để lộ dict còn dựng dở cho luồng khác); mặc định không ghi log file; bỏ `load_neo4j.py`. Không đổi thuật toán, hằng số, prompt hay regex.
- **1.7 Parity lần 1** (`39b384f` thêm `--run`; báo cáo `3cbfb71` ở `docs/parity/phase-a-*.md`): **P1–P4 đạt 50/50 với cả `networkx` và `neo4j`**; file của engine mới **trùng từng byte** với tham chiếu; không có đổi chỗ do hoà điểm.
- **Latency truy hồi** (gồm mở rộng đồ thị, 50 câu, đã có sẵn câu trả lời): Neo4j trung vị 89,6 ms, p95 582 ms; networkx trung vị 425–637 ms, p95 1.686–2.011 ms (hai lần chạy). Networkx chậm hơn có lẽ vì `NxGraph.refs(direction="in")` duyệt toàn bộ nút để tìm theo tiền tố id, trong khi Neo4j dùng index. Nạp engine: khoảng 19 giây (lần đầu sau khi chép model, đĩa còn lạnh: khoảng 200 giây).

### DoD (PRD mục 13)
- [x] P1–P4 đạt 50/50 với cả hai `GRAPH_BACKEND` (Pha A)
- [x] Số latency NxGraph vs Neo4j (ở trên và trong báo cáo)
- [x] Báo cáo parity đã commit (`docs/parity/phase-a-networkx.md`, `phase-a-neo4j.md`, kèm file kết quả)
- [ ] 1.8 Pha B + parity lần 2: **tạm bỏ qua** (người dùng quyết 2026-11-13; PRD 8.2 cho phép dừng ở Pha A). Tên tiếng Việt của engine ánh xạ sang tiếng Anh ở lớp `schemas`/mapper (contract mục 9). Người dùng yêu cầu **nhắc lại Pha B** ở các session sau.
  - _Quyết định 2026-11-16:_ người dùng **bỏ hẳn Pha B** (PRD 8.2: dừng ở Pha A). Engine giữ nguyên văn bản nghiên cứu, ruff tiếp tục bỏ qua `app/engine`, không nhắc lại nữa. C2.6 (Pha B nhánh tình huống) cũng không làm.

### Kết quả kiểm tra (2026-11-13, cuối S1 phần Pha A)
- ruff check + format: pass (`app/engine` không do ruff kiểm, xem `7d9ac2c`) | pytest (như CI): **245 passed / 0 failed** | pytest -m integration: 8 passed | verify_inputs: **ĐỦ đầu vào** | parity lần 1: **ĐẠT 50/50** (networkx, neo4j)

### Kết quả kiểm tra (2026-11-06, sau phần làm thêm)
- ruff: pass | pytest (như CI): 195 passed / **15 failed** | pytest -m integration: 8 passed | verify_inputs: exit 1 (thiếu đầu vào)
- 15 test fail là test contract và `client_id`. Nguyên nhân: contract đã lên **v2.0.0** (tài khoản người dùng + JWT thay `X-Client-Id`) nhưng backend vẫn làm theo v1.1.0. Người dùng chọn để nguyên (xem mục tồn đọng).

### Đầu vào còn thiếu (verify_inputs, 2026-11-06)
- `data/CHECKSUMS.sha256`: phải tính từ repo nghiên cứu tại tag đóng băng, không tính từ bản trong repo này.
- `artifacts/index/F1-D2-s42/{faiss.index, meta.json}`, `artifacts/models/F1-D2-s42/` (thư mục rỗng)
- `backend/tests/parity/reference_dev50.jsonl`
- commit `chore(engine): vendor frozen engine source`
- Đã có: `data/corpus/*`, `data/graph/*` (ngày sửa file 23/10, cần nhóm xác nhận đúng bản tại tag), `qa_dev.jsonl`.

### Vấn đề tồn đọng / quyết định phát sinh
- Máy demo có dịch vụ **PostgreSQL 18 cài native** (`postgresql-x64-18`) chiếm cổng 5432. Tôi không đụng vào dịch vụ đó; file `.env` cục bộ đặt `POSTGRES_PORT=5433` (`.env.example` vẫn để 5432 cho cả nhóm). Máy cũng có container cũ của dự án khác (n8n, postgres, redis), không đụng tới.
- Chọn Neo4j 5.26 LTS thay vì bản theo lịch 2026.10 để ổn định; driver `neo4j==6.4.1` hỗ trợ cả hai. Nếu repo nghiên cứu nạp đồ thị trên một bản Neo4j khác thì cần đối chiếu ở 1.5.
- Cột chỉ dành cho assistant mà PRD 9.1 không ghi NULL: đặt NOT NULL kèm giá trị mặc định (`citations`/`system_warnings` = `'[]'`, `effective_note` = `''`, `partial_refusal`/`cache_hit` = false). Riêng `state` và `config_version` cho phép NULL vì dòng user không có giá trị. `messages.reply_to` dùng `ON DELETE SET NULL`.
- 1.4 (`migrate_vectors.py`) chưa viết: cần cấu trúc thật của `meta.json` (`ids`, `status`, `info`), viết trước thì phải đoán. 1.5 (`load_graph.py`) được port từ `load_neo4j.py` vendored, nên chờ commit engine.
- Image API nặng 3,63 GB (torch CPU + transformers + scipy). Chấp nhận được vì profile `app` là tuỳ chọn.
- Docker Desktop do Claude tự mở (không đòi đăng nhập). Ba container hạ tầng **đang chạy** (`restart: unless-stopped`); container API đã gỡ.
- **Cần nhóm xác nhận: thứ tự phá hoà trong PRD 9.1.** PRD ghi `ORDER BY embedding <#> :q, ordinal` (tăng dần) và nói cột `ordinal` dùng "để phá hoà điểm giống FAISS". Đo thực tế với faiss-cpu 1.15.1, `IndexFlatIP` luôn xếp **id lớn hơn trước** khi hoà tuyệt đối (466/466 nhóm hoà; 4.056 × 768 chiều; k = 5/50/100). Tôi làm theo FAISS (`ordinal DESC`) và sửa `test_infra.py` cho khớp. Nếu theo đúng chữ trong PRD thì các đoạn có embedding trùng nhau sẽ đổi chỗ so với tham chiếu, làm lệch thứ hạng RRF và có thể trượt P2/P3. Đề xuất sửa câu SQL ở PRD 9.1 thành `ordinal DESC`.
- **Contract v2.0.0 mâu thuẫn với PRD 2.0**: contract có tài khoản người dùng, PRD 2.2/G5/D16 ghi người dùng ẩn danh. `docs/PRD_FRONTEND.md` phụ lục C ghi rằng sửa PRD backend là việc của nhóm và hoãn tới sau FS6. Ảnh hưởng lên S1: chỉ có migration `0001` đang dùng `conversations.client_id`, sau này thêm migration mới là xong. Người dùng chọn để 15 test đỏ cho tới khi PRD được cập nhật.
- Thêm dependency runtime `psycopg[binary]` (PRD 6 chỉ ghi asyncpg): engine cần truy vấn vector **đồng bộ** từ worker thread. Phần async (API, repositories) vẫn dùng asyncpg.
- Còn để ngỏ: có dừng ở Pha A hay không (quyết sau parity lần 1); chưa có git remote nên CI trên GitHub vẫn chưa kiểm.
- Dọn file thừa (2026-11-11, người dùng yêu cầu): xoá `PRD.md` ở gốc (trùng từng byte với `docs/PRD.md` v1.0 trong file zip bootstrap, nên zip được giữ làm bản lưu duy nhất của PRD 1.0); xoá `data/qa/qa_dev.jsonl` (trùng bản ở `backend/tests/parity/`, vị trí theo PRD mục 3); bỏ `.gitkeep` ở `tests/integration/` và `tests/parity/` vì thư mục đã có file. Giữ `init_dirs.*` vì PRD mục 7 liệt kê.

### Đề xuất (ngoài PRD, chưa làm) — chuẩn bị cho việc host sau S4
Nhóm cho biết (2026-11-11): sau S4 sẽ host cho khoảng 6 giảng viên dùng cùng lúc, có thể truy cập từ xa qua Cloudflare Tunnel (tên miền + HTTPS) → nginx trên máy demo. Giờ chưa viết code host; dưới đây là kết quả rà code hiện tại và các điểm nhóm cần chốt.

**Đã đạt, không cần sửa:**
- Mọi địa chỉ, cổng, URL đều đọc từ `Settings`/`.env`. Mặc định là `127.0.0.1`.
- Compose chỉ mở cổng của postgres, neo4j, redis (và cả api) trên `127.0.0.1`.
- SSE có `Cache-Control: no-cache` và `X-Accel-Buffering: no`, gửi heartbeat `: ping` mỗi 15 giây. Cloudflare cắt kết nối im lặng sau khoảng 100 giây nên 15 giây là đủ.

**Cần nhóm chốt:**
1. **`/docs`, `/redoc`, `/openapi.json` ở `APP_ENV=demo`.** Hiện ba trang này luôn bật. Đề xuất: tắt khi chạy demo. Việc nhỏ, có thể làm luôn trong SA.
2. **Chỉ chạy 1 worker uvicorn.** Hàng đợi, semaphore và rate limit ở chế độ mock nằm trong bộ nhớ của tiến trình; chạy nhiều worker thì mỗi worker có hàng đợi riêng và GPU sẽ bị gọi song song. Đề xuất: ghi rõ "1 worker" trong PRD host. Rate limit chuyển sang Redis đúng như S3.
3. **IP thật khi đứng sau proxy.** D29 tính rate limit `/auth/register` theo IP. Đứng sau nginx + tunnel thì mọi request đều mang IP `127.0.0.1`, nên mọi người dùng chung một bộ đếm. Cần lấy IP từ `CF-Connecting-IP` / `X-Forwarded-For`, nhưng **chỉ tin header này khi request đến từ proxy đã biết** (uvicorn `--proxy-headers --forwarded-allow-ips`). Danh sách proxy tin cậy nên đưa vào Settings.
4. **Bật/tắt đăng ký.** Đề xuất thêm `REGISTRATION_ENABLED` (mặc định `true`) để nhóm cấp sẵn tài khoản. Contract v2.0.0 chưa có mã lỗi cho trường hợp đăng ký đang tắt (ví dụ 403 `REGISTRATION_DISABLED`), và `/meta` chưa có cờ để frontend ẩn nút đăng ký. Cần tăng version contract, nhóm quyết.
5. **Không cho chạy demo với secret mặc định.** Đề xuất: khi `APP_ENV=demo`, app không khởi động nếu `USER_JWT_SECRET`, `ADMIN_JWT_SECRET` hoặc các mật khẩu DB còn để giá trị mẫu `change-me…`.
6. **`/admin/*` mở ra Internet.** Đã có JWT riêng và rate limit đăng nhập. Nhóm cân nhắc có giới hạn thêm ở nginx không, ví dụ chỉ cho IP của nhóm.
7. **Tải khi 6 người hỏi cùng lúc.** Hỏi tra cứu thì hàng đợi 8 chỗ là đủ. Hỏi tình huống (30–60 giây/câu) thì 6 câu cùng lúc có thể vượt mốc chặn ETA 150 giây (D28), và vài người sẽ nhận 503 `BUSY`. Load test S4 nên có kịch bản 6 người dùng để có số liệu thật.
8. **CORS.** Nếu nginx phục vụ cả frontend lẫn API trên cùng một tên miền thì CORS không cần thiết; nếu tách tên miền thì chỉ cần đặt `FRONTEND_ORIGINS`. Không phải sửa code.

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-13 | Ghi chú: duyệt S1 với parity lần 1 (Pha A) đạt 50/50 cả hai backend; tạm bỏ qua 1.8 Pha B, nhắc lại sau.

## SA — Tài khoản người dùng (contract v2.0.0) (2026-11-11 → 2026-11-11)
Theo PRD 2.1 mục 13, thứ tự là S0 → SA → S1. S1 đang tạm dừng vì chờ đầu vào, nên người dùng cho làm SA ngay (2026-11-11). C1–C3 (nhánh tình huống) để quyết sau S2.
### Đã làm
- **Chuẩn bị:** chép `artifacts/prd/v2.1/PRD.md` đè lên `docs/PRD.md`; `CLAUDE.md` đổi "PRD v2.0" thành v2.1.
- **A.1:** `contract/openapi.yaml` là 2.0.0, đủ điều kiện làm SA.
- **A.2:** `core/security.py` gom phần argon2 và JWT HS256 cho cả user lẫn admin. Token có claim `aud` (`user` hoặc `admin`), nên ngay cả khi hai secret vô tình giống nhau thì token loại này vẫn không dùng được cho loại kia. Thêm Settings: `USER_JWT_SECRET`, `USER_TOKEN_TTL_HOURS` = 12, `USER_TOKEN_TTL_REMEMBER_DAYS` = 30, `USER_LOGIN_RATE_LIMIT` và `REGISTER_RATE_LIMIT` (cả hai 5/phút). `API_VERSION` = 2.0.0.
- **A.3:** bỏ hẳn `X-Client-Id` khỏi deps, CORS, mã lỗi và test. Thêm dependency `get_current_user`, dùng scheme `UserBearer`. `/documents` và `/units/*` giờ cũng phải đăng nhập.
- **A.4:** `/auth/register` (trả 201, đăng nhập luôn như `remember = true`; tên đăng nhập được trim và chuyển chữ thường trước khi kiểm pattern; trùng tên thì 409 `USERNAME_TAKEN`), `/auth/login` (tên sai hay mật khẩu sai đều báo chung `INVALID_CREDENTIALS`, và tốn cùng thời gian xử lý), `/auth/me`. Rate limit đăng nhập theo username, đăng ký theo IP; ở mock bộ đếm nằm trong bộ nhớ, IP không bị lưu hay ghi log.
- **A.5:** mock lưu user trong bộ nhớ; hội thoại, tin nhắn và phản hồi đều lọc theo `user_id` (của người khác thì 404). Thêm `/documents/{doc_id}/outline`: dựng cây Chương → Mục → Điều từ `data/corpus/units.jsonl`, đọc file lần đầu có người gọi; không có file thì dùng `contract/examples/document_outline.json`. Văn bản không tồn tại hoặc không có toàn văn thì 404.
- **A.6:** ORM `User` + migration `0002`: tạo bảng `users`, xoá các hội thoại thử cũ, thay `client_id` bằng `user_id` (FK sang `users`, `ON DELETE CASCADE`, có index). Đã chạy upgrade → downgrade → upgrade trên Postgres thật; `alembic check` không thấy khác biệt.
- **A.7:** `tests/api/test_auth.py` (19 test), `tests/unit/test_outline.py`, test outline trong `test_system.py`, test contract đủ 22 endpoint. Mọi test api giờ đăng ký một user mới để lấy token.
- Theo ghi chú chuẩn bị host: tắt `/docs`, `/redoc` và `/openapi.json` khi `APP_ENV=demo` (có test).
- README: ví dụ curl đi theo luồng đăng ký → tạo hội thoại → hỏi.

### DoD (PRD 2.1, SA)
- [x] Test contract pass với v2.0.0 (22 endpoint; schema `User`, `RegisterRequest`, `LoginRequest`, `AuthToken`, `DocumentOutline`, `OutlineNode`).
- [x] Luồng đăng ký → đăng nhập → hỏi → xem lịch sử chạy được ở mock. Đã smoke test qua HTTP thật: SSE đủ chuỗi sự kiện; không có token thì 401.
- [x] Token người dùng gọi `/admin/*` → 401, và token admin gọi endpoint người dùng → 401 (`test_tokens_do_not_cross_over`).
- [x] Tài nguyên của người khác → 404.
- [x] `X-Client-Id` không còn trong code (`grep` không ra kết quả nào ngoài migration 0001 và 0002).

### Kết quả kiểm tra
- ruff check + format: pass | pytest (như CI): **236 passed / 0 failed** (15 test đỏ trước đây đã hết) | pytest -m integration: 8 passed | validate_examples: 67 payload, 0 lỗi.

### Vấn đề tồn đọng / quyết định phát sinh
- Rate limit đăng ký lấy IP từ `request.client.host`. Đứng sau nginx/tunnel thì đây là IP của proxy, nên mọi người dùng chung một bộ đếm. Trong code đã ghi `shortcut:` và đề xuất xử lý có ở mục "Đề xuất" của S1 (điểm 3).
- Mock chỉ giữ user trong bộ nhớ: khởi động lại server thì token cũ báo 401 và frontend phải đăng ký lại. Đúng thiết kế mock; bảng `users` thật được dùng từ S2.
- Mức rate limit 5/phút cho đăng nhập và đăng ký là tôi tự chọn (contract không quy định con số). Nhóm muốn đổi thì sửa trong `.env`.

### Đề xuất (ngoài PRD, chưa làm)
- Bật/tắt đăng ký (`REGISTRATION_ENABLED`): xem điểm 4 trong mục "Đề xuất" của S1. Cần thêm mã lỗi vào contract.

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-13 | Ghi chú: duyệt SA.

**Sau SA: quay lại S1 (vẫn chờ 4 đầu vào của nhóm).** _(2026-11-13: S1 đã xong và được duyệt.)_

**Session tiếp theo: S2 — Dịch vụ hỏi đáp thật (tra cứu).** Nhắc: Pha B (1.8) đang tạm bỏ qua.

## S2 — Dịch vụ hỏi đáp thật (tra cứu) (2026-11-13 → 2026-11-13)
Người dùng xác nhận danh sách việc ("làm S2 đi") và chọn bỏ qua Pha B để làm S2 trước.

### Đã làm
- **2.6 Che PII** (`core/privacy.py`): che email → `[EMAIL]`, số điện thoại VN → `[SĐT]`, CMND 9 số / CCCD 12 số → `[SỐ GIẤY TỜ]`. Không che số hiệu văn bản (`13/2023/NĐ-CP`, `ND332_2026.D9.K5`), số tiền (`50.000.000 đồng`, `100000000 đồng`), mã số thuế có hậu tố. Test hai chiều. Các chỗ được che trước khi ghi: câu hỏi, tiêu đề hội thoại (cả khi người dùng tự đổi), ghi chú phản hồi, và trong câu trả lời: `content`, `first_draft.content`, `analysis.normalized_question` / `retrieval_query`, vì LLM có thể chép lại câu hỏi.
- **2.1 Repositories** (`repositories/postgres.py`): `PostgresRepository` có đúng các hàm của bản in-memory (user, hội thoại, tin nhắn, phản hồi), nên service không cần biết đang chạy mock hay thật. Phần user (`create_user`, `get_user*`) là `user_repo` của PRD 2.1. Các record dataclass chuyển sang `repositories/records.py`; `Repository` = in-memory | Postgres. Migration **0003** thêm `messages.seq` (identity), vì câu hỏi và câu trả lời có thể trùng `created_at`; lịch sử phân trang theo `seq`. Test tích hợp chạy trong transaction rồi rollback.
- **2.3 Hàng đợi** (`services/queue.py`, `QaQueue`): FIFO, `QA_MAX_CONCURRENCY` = 1, dùng chung cho mọi câu (cả `extractive`). D28: chặn khi đã đủ `QA_MAX_QUEUE` (8) câu chờ, hoặc khi ETA của vị trí mới lớn hơn `QA_MAX_WAIT_SECONDS` (150, Settings mới). Bị chặn thì trả 503 `BUSY` kèm `Retry-After` **trước khi** lưu gì vào DB. Sự kiện `queued` gửi lại mỗi khi vị trí đổi. Lịch sử ETA lấy 20 `ms_total` gần nhất từ DB lúc khởi động, rồi cập nhật dần trong bộ nhớ. Mock cũng đi qua hàng đợi này.
- **2.2 `qa_service` + engine thật** (`services/lookup_engine.py`):
  - Lifespan dựng service; engine nạp trong thread nền (đo được khoảng 40 giây). Trong lúc nạp, `/health` báo `engine: loading` và câu hỏi nhận 503 `ENGINE_NOT_READY` kèm `Retry-After`.
  - Mỗi câu chạy trong `ThreadPoolExecutor`; `on_stage` chuyển về event loop bằng `call_soon_threadsafe`.
  - Lỗi khi đang gọi LLM được nhận ra qua bước cuối là `generating`/`regenerating`. Khi đó service hỏi lại bằng `extractive`, phát `fallback`, gắn `LLM_UNAVAILABLE` (không kết nối được ngay lần gọi đầu) hoặc `LLM_FAILED` (các trường hợp còn lại). Lỗi ở bước khác vẫn là `failed` / `INTERNAL`.
  - Ánh xạ đầu ra engine sang contract theo API_CONTRACT mục 9 (status, check, issue, citation, context, analysis, usage, first_draft).
  - Settings Ollama được chuyển sang biến môi trường mà `llm_backends` đóng băng đang đọc, nên **engine không bị sửa**.
  - App khởi động ở `QA_MODE=real` thì chạy `quick_check` trước; thiếu đầu vào là dừng và nêu tên file. `config_version` được lưu kèm từng câu trả lời.
- **2.4 Vòng đời tin nhắn:** assistant `pending` → `completed` / `failed` (lưu `error`; `completed_at` để null khi failed, đúng ví dụ contract). Client ngắt thì task vẫn chạy xong và lưu. Khi khởi động, các tin `pending` còn sót từ lần chạy trước được đánh dấu `failed`, để frontend không phải poll mãi.
- **2.5 Endpoint thật:** hội thoại, tin nhắn, phản hồi chạy trên Postgres qua cùng `ConversationService`: tiêu đề 60 ký tự đã che PII, xoá mềm, cursor, 409 `INVALID_STATE`, 404 khi là tài nguyên của user khác. Test tích hợp `test_api_real.py` chạy API thật trên Postgres với `LegalQA` giả.
- **2.7:**
  - `CorpusDocumentService`: `/documents`, `/units/{id}` (Khoản có điểm thì ghép lời dẫn + `a) …`; Điều dùng `full_text`), outline. Kết quả **trùng từng trường** với `documents.json`, `unit.json`, `document_outline.json` của contract.
  - `SystemService`: `/health` kiểm thật postgres / neo4j / redis / ollama (có model `qwen3.5:4b`, so digest) / engine, timeout 3 giây; khi `GRAPH_BACKEND=networkx` thì neo4j là `disabled`.
  - `/meta` tính `prompt_sha` và `config_version` từ prompt và file thật, đếm corpus thật; lệch giá trị đã đánh giá thì log WARNING.
- README: thêm mục "Chạy hỏi đáp thật (S2)", sửa dòng version contract (1.1.0 → 2.0.0).

### DoD (PRD mục 13)
Kiểm bằng script với API `QA_MODE=real` + Postgres + Neo4j + Ollama thật (2026-11-13):
- [x] Hỏi end-to-end: `answered`, 1 lần gọi LLM, khoảng 7,7 giây/câu; chuỗi stage `analyzing → retrieving → expanding_graph → generating → verifying`.
- [x] 2 request đồng thời (một `llm`, một `extractive`) ra đúng bộ sinh của từng request.
- [x] Câu phải chờ nhận `queued` có `eta_seconds` (`queue_position` 1, `queue_wait` 7,4 giây).
- [x] Ngắt client rồi `GET` tin nhắn → `completed`, có `debug` khi `include_debug=true`.
- [x] Hàng đợi đầy → 503 `BUSY` + `Retry-After`: gửi 11 câu cùng lúc, 9 câu được trả lời (1 chạy + 8 chờ), 2 câu nhận BUSY, `details = {queue_size: 8}`.
- [x] `/meta`: `prompt_sha = b1907aa72cee`, `config_version = b4c24a0975c8`, 4.056 đoạn, 16 văn bản / 12 còn hiệu lực.
- [x] Mọi response thật (JSON, từng sự kiện SSE, lỗi, lịch sử) được validate với schema contract.
- Thêm: Ollama không kết nối được → `/health` `degraded` (`ollama: down`), câu `llm` trả `fallback` / `extractive` kèm `LLM_UNAVAILABLE`.

### Kết quả kiểm tra
- ruff check + format: pass | pytest (như CI): **281 passed / 0 failed** | pytest -m integration: **18 passed** | `git diff 8e7bcc8 -- backend/app/engine data/config` rỗng → engine và cấu hình đóng băng không đổi, không cần chạy lại parity.
- Log server: không có dòng nào chứa nội dung câu hỏi.

### Vấn đề tồn đọng / quyết định phát sinh
- **Ollama trên máy demo là 0.40.9** (`/api/version`), PRD ghi 0.40.6 (Q5). Digest model vẫn đúng `d8b0f5e9760c` và `/health` có kiểm digest. Nhóm quyết giữ 0.40.9 hay hạ về 0.40.6.
- **Chi tiết lỗi BUSY:** PRD 11.2 ghi `details {queue_size, eta_seconds}`, nhưng contract v2.0.0 chỉ có `{queue_size}`. Theo quy tắc "contract thắng", tôi chỉ trả `queue_size`, còn thời gian chờ nằm ở header `Retry-After`. Nếu muốn thêm `eta_seconds` thì phải tăng version contract (có thể làm chung trong C1).
- **ETA trộn `llm` và `extractive`:** trung bình 20 câu gần nhất gồm cả câu trích nguyên văn (khoảng 0,4 giây), nên ETA có thể thấp hơn thực tế (lần đo DoD ra 3 giây trong khi thực chờ 7,4 giây). Contract 8.9 quy định đúng công thức này, nên tôi giữ nguyên. Tách ETA theo `mode` sẽ làm ở C3.
- Thông báo của mã E/W (`CheckIssue.message`) là chuỗi tiếng Việt có dấu, viết theo bảng mục 6 của contract và các ví dụ (engine chỉ có chuỗi không dấu).
- Trích dẫn "cấp cha" (engine cho phép trích Khoản khi ngữ cảnh chỉ có Điểm của Khoản đó) thì engine để trống `nguon` / `ly_do`. Service lấy `source` / `reason` của đoạn con đầu tiên trong ngữ cảnh. Lỗi này lộ ra ở lần chạy thật đầu tiên.
- Redis lúc này chỉ được `/health` ping. Cache và rate limit câu hỏi bằng Redis là việc của S3; rate limit đăng nhập/đăng ký vẫn ở bộ nhớ tiến trình.
- `/admin/stats` và `/admin/feedback` vẫn trả dữ liệu mẫu ở chế độ real (S3, việc 3.x).
- Test tích hợp `test_api_real.py` ghi user `it.*` vào DB dev rồi xoá ở cuối module. Các user `dod.*` / `e2e.*` do script DoD tạo vẫn còn trong DB dev, dữ liệu thử nên xoá lúc nào cũng được.

### Đề xuất (ngoài PRD, chưa làm)
- Lưu script DoD S2 (đang nằm ở scratchpad) thành `backend/scripts/smoke_real.py` để S4 dùng lại, nếu nhóm thấy cần.

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-16 | Ghi chú: duyệt S2 ("làm được gì trước thì hãy làm"). Quyết định Q5: **giữ Ollama 0.40.9** trên máy demo (digest model vẫn `d8b0f5e9760c`).

**Session tiếp theo: S3** (làm trước C1–C3 vì C2 còn thiếu đầu vào của nhóm: mã nguồn nhánh tình huống, `cases_mau.jsonl`, kết quả S5). Nhắc: Pha B (1.8) vẫn đang tạm bỏ qua.

## S3 — Cache, rate limit, admin, vận hành (2026-11-16 → 2026-11-16)
Người dùng chọn làm việc làm được ngay ("làm được gì trước thì hãy làm"), tức S3 trước C1–C3. Đây là đổi thứ tự so với PRD mục 13 (`S2 → C1 → C2 → C3 → S3`). Phần dính tới `mode` (cache key, rate limit, ETA theo chế độ) làm theo PRD 9.3 / D29 nhưng hiện chỉ có `lookup`; C3 sẽ thêm `case_analysis`.

Việc (PRD 2.0 S3 + PRD 2.1 9.3 / D29):
- 3.1 `cache_service`: key `qa:{mode}:{config_version}:{generator}:{sha256(normalized_question)}`, TTL 7 ngày; không cache `failed` / có `system_warnings`; Redis tắt ⇒ chạy không cache.
- 3.2 Rate limit bằng Redis: câu hỏi theo `user_id` + `mode` (`RATE_LIMIT_LOOKUP` 10/phút), `/auth/login` theo username, `/auth/register` theo IP (chỉ bộ đếm), `/admin/login` theo username.
- 3.3 `stats_service` thật: `/admin/feedback` và `/admin/stats` bằng SQL.
- 3.4 Log JSON + `request_id`; `scripts/purge_logs.py`; `docs/ops/queries.sql`.

### Đã làm
- **3.1 Cache câu trả lời** (`services/cache_service.py`):
  - Key theo PRD 9.3: `qa:{mode}:{config_version}:{generator}:{sha256(normalized_question)}`, TTL `CACHE_TTL_SECONDS` (7 ngày). `normalized_question` tính đúng như `analyze()` của engine: `expand_abbr(normalize_text(q))`. Engine không bị sửa.
  - **Kiểm thêm khi đọc:** chỉ dùng bản cache khi câu hỏi gốc (đã che PII) và `as_of` trùng. Lý do: engine còn đọc câu hỏi gốc (bước kiểm tra trích dẫn, câu trích nguyên văn) và câu chưa mở rộng viết tắt (truy hồi tầng 1). Hai câu cùng `normalized_question` vẫn có thể ra kết quả khác, và câu ngày hôm qua có thể khác hiệu lực hôm nay. Không trùng thì coi như miss, bản cache bị ghi đè.
  - Thứ tự xử lý như PRD 5.2: rate limit → cache → (miss) hàng đợi / 503 BUSY. Câu lấy từ cache không vào hàng đợi, không có stage SSE (`message.created` → `answer` → `done`), `cache_hit = true`, `llm_calls` và token bằng 0, không tính vào ETA.
  - Không cache khi `failed` hoặc có `system_warnings`. Mọi thứ trong Redis đã che PII, kể cả chuỗi được băm làm key.
  - Redis tắt: vẫn trả lời bình thường, kèm cảnh báo `CACHE_UNAVAILABLE` (enum đã có trong contract), `/health` báo `degraded`.
- **3.2 Rate limit bằng Redis** (`services/rate_limit.py`, `RedisRateLimiter`):
  - Fixed window: `INCR` + `EXPIRE NX` + `TTL` trong một transaction.
  - Câu hỏi theo `user_id` + `mode` (`RATE_LIMIT_LOOKUP` = 10/phút; biến cũ `RATE_LIMIT` đổi tên theo PRD D29); `/auth/login` theo username; `/auth/register` theo IP; `/admin/login` theo username. Khoá của bộ đếm đăng ký là sha256 của IP, nên IP không nằm trong Redis lẫn DB/log.
  - Vượt → 429 `RATE_LIMITED` + `Retry-After`, trước khi lưu gì. Redis tắt → đếm trong tiến trình, vẫn chặn brute-force. Chế độ mock đếm trong bộ nhớ.
- **3.3 Admin thật** (`repositories/stats.py`, `StatsService`):
  - `/admin/stats` gồm một câu SQL dùng `FILTER` + `percentile_cont` và một câu đếm mã lỗi kiểm tra. Kỳ thống kê là các ngày UTC, `to` tính cả ngày.
  - Định nghĩa (ghi ở đầu file): token chỉ tính câu có gọi LLM; latency và `llm_calls_avg` bỏ câu lấy từ cache; tỉ lệ đồ thị theo contract 8.10 (mẫu số 0 ⇒ `null`).
  - `/admin/feedback`: mới nhất trước, cursor theo (`updated_at`, `message_id`), lọc `score`, không trả `user_id`/`username`, ẩn phản hồi của hội thoại người dùng đã xoá.
- **3.4 Vận hành:**
  - Log JSON một dòng (`ts`, `level`, `logger`, `request_id`, `msg`), áp cho cả log của uvicorn.
  - **Tắt access log của uvicorn** vì dòng đó in IP của client. Thay bằng dòng truy cập của `RequestIdMiddleware`: method, path (không có query string), status, thời gian.
  - `scripts/purge_logs.py`: mặc định chạy thử, `--yes` mới xoá. Luôn xoá hội thoại đã xoá mềm; sau `LOG_RETENTION_UNTIL` xoá toàn bộ hội thoại (tin nhắn, phản hồi xoá theo cascade). Tài khoản giữ nguyên.
  - `docs/ops/queries.sql`: 9 truy vấn mẫu, đã chạy thử trên DB dev.
- README: thêm mục "Cache, rate limit, admin, vận hành (S3)".

### DoD (PRD 2.0 S3)
- [x] Câu lặp lại trả từ cache, `cache_hit = true`, < 100 ms phía server. Đo trên hệ thống thật (Postgres + Neo4j + Redis + Ollama, 2026-11-16): lần đầu 14,5 giây (2 lần gọi LLM), lần lặp lại **18,9 ms** phía server, cả vòng HTTP 57 ms, nội dung giống hệt.
- [x] 429 đúng: 10 câu đầu trong một phút được trả lời, câu 11 nhận 429 `RATE_LIMITED`, `Retry-After = 59`. Hai tiến trình API dùng chung bộ đếm trong Redis (test tích hợp).
- [x] `/admin/stats` và `/admin/feedback` khớp đếm tay trên fixture có đủ `answered` / `fallback` / `refused` / `failed` / `pending` / cache hit / câu ngoài kỳ / đoạn đồ thị (`tests/integration/test_stats.py`, từng con số được ghi kèm cách tính trong test).
- [x] Mẫu số 0 ⇒ `null`: kỳ không có câu nào cho mọi tỉ lệ, trung bình, phân vị là `null`, đếm là 0.
- [x] Test pass (bên dưới).

### Kết quả kiểm tra
- ruff check + format: pass | pytest (như CI): **283 passed** | pytest -m integration: **26 passed** (Redis thật dùng DB 15, không đụng DB 0 của dev) | engine và `data/config` không đổi so với `8e7bcc8`, không cần chạy lại parity.
- Log server khi chạy DoD: JSON, không có nội dung câu hỏi, không có IP client.

### Vấn đề tồn đọng / quyết định phát sinh
- **Làm S3 trước C1–C3**, đổi thứ tự so với PRD mục 13. Khi làm C3 cần: thêm `case_analysis` vào key cache và bộ đếm rate limit (đã có chỗ cho `mode`), `RATE_LIMIT_CASE`, ETA theo chế độ.
- **Cache khắt khe hơn chữ của PRD 9.3:** key giữ đúng PRD, nhưng khi đọc phải trùng thêm câu gốc và `as_of` (lý do ở 3.1). Hệ quả: câu không ghi ngày cụ thể chỉ được dùng lại trong cùng một ngày (UTC), vì `as_of` mặc định là hôm nay. Muốn nới thì nhóm quyết; nới là chấp nhận câu trả lời từ cache có thể khác câu engine tự trả lời.
- **Câu lấy từ cache:** `usage.llm_calls = 0`, token 0, `retrieval = 0`, vì không gọi gì. Nội dung, căn cứ, `debug` (ngữ cảnh, bản nháp, `tries`) giữ nguyên của lần trả lời gốc.
- **`CACHE_UNAVAILABLE`:** khi Redis tắt, mọi câu trả lời đều kèm cảnh báo này, nên frontend sẽ hiện banner vàng. Contract có sẵn mã này nên tôi dùng. Nếu thấy phiền cho người dùng thì có thể chỉ báo ở `/health`, nhưng việc đó cần nhóm quyết.
- Lịch sử ETA vẫn giữ trong bộ nhớ, nạp từ DB lúc khởi động. PRD 9.3 có ghi một mục Redis cho việc này, nhưng chỉ có một tiến trình API nên chưa cần; khi chạy nhiều tiến trình mới phải chuyển.
- Máy dev đang có dòng `RATE_LIMIT=10/minute` trong `.env` (file không commit). Biến này giờ bị bỏ qua, vì mặc định `RATE_LIMIT_LOOKUP` cũng là 10/phút. Nên sửa tên trong `.env` cho khớp `.env.example`.
- Thêm vài tài khoản thử `dod.*` vào DB dev. Đây là dữ liệu thử, xoá lúc nào cũng được.

### Đề xuất (ngoài PRD, chưa làm)
- Khi host qua Cloudflare Tunnel + nginx: IP của request là IP của proxy, nên rate limit đăng ký sẽ gộp mọi người làm một. Cần đọc header IP thật từ proxy tin cậy (đã có ghi chú `shortcut:` ở `api/v1/auth.py`).
- Lưu script DoD S2/S3 (đang ở scratchpad) thành `backend/scripts/smoke_real.py` để S4 dùng lại.

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-16 | Ghi chú: duyệt S3. Chưa chọn session tiếp theo (S4 hay C1–C3); người dùng muốn được nhắc lại. Cache khắt khe và banner `CACHE_UNAVAILABLE` giữ như hiện tại cho tới khi nhóm quyết khác.

**Session tiếp theo: chưa chọn — S4 (load test + tài liệu) hoặc C1–C3 (nếu nhóm đã có đủ đầu vào nhánh tình huống).** _(2026-11-16: người dùng chọn S4.)_

## S4 — Load test + tài liệu (2026-11-16 → 2026-11-16) — DoD đạt (rút gọn, bỏ bộ c)
Người dùng chọn S4 ("tạm thời hãy làm S4 đi"), C1–C3 để sau. Người dùng chưa có bộ câu hỏi "thật" và sẽ bổ sung sau. Vì vậy bộ câu là tham số của load test; lần chạy này dùng `qa_dev.jsonl` (50 câu, đúng PRD 12.4 "câu DEV"). Bộ (c) (20% tình huống) bỏ, vì chưa có nhánh tình huống; PRD mục 13 cho phép rút gọn S4.

Việc (PRD 2.0 S4 + 12.4):
- 4.1 `backend/loadtest/locustfile.py` + script chạy: 1 / 3 / 5 / 10 user, bộ (a) câu không trùng, (b) 50% câu lặp; mỗi user ảo đăng ký tài khoản riêng.
- 4.2 `docs/loadtest/REPORT.md`: p50/p95, throughput, tỉ lệ 429/503, cache hit, VRAM đỉnh, độ lệch `eta_seconds`.
- 4.3 README hoàn chỉnh (cài đặt, chạy mock/thật, demo, xử lý sự cố) + `docs/ops/`.

### Đã làm
- **4.1 Load test** (`backend/loadtest/`):
  - `locustfile.py`: mỗi user ảo đăng ký tài khoản, mở hội thoại, hỏi qua SSE như frontend, đọc 5–15 giây. Gặp 429/503 thì chờ `Retry-After`. Mỗi câu ghi một dòng JSON gồm HTTP, cache hit, thời gian cả vòng, `timings_ms`, `eta_seconds` đầu tiên và thời gian chờ thật.
  - `run.py`: chạy cả ma trận bằng một lệnh. Tự bật API thật ở cổng 8013, khởi động model trước, xoá cache `qa:*` trước mỗi lượt, đo VRAM bằng `nvidia-smi` mỗi giây, rồi xuất bảng Markdown.
  - Bộ câu là tham số `--questions` (mặc định `qa_dev.jsonl`), để nhóm thay bằng bộ câu thật sau.
  - Hàm tính phân vị và tổng hợp có unit test (`tests/unit/test_loadtest_summary.py`; phân vị khớp `percentile_cont` của PostgreSQL).
- **4.2 `docs/loadtest/REPORT.md`:** 8 lượt (1/3/5/10 user × bộ a/b), kèm điều kiện đo, nhận xét và giới hạn.
- **4.3 Tài liệu:**
  - README: thêm cài đặt, demo, load test, bảng xử lý sự cố (12 tình huống đã gặp hoặc đã thiết kế sẵn). Bỏ nhãn session ở tiêu đề.
  - `docs/ops/RUNBOOK.md`: khởi động, danh sách kiểm tra trước demo, xử lý sự cố giữa buổi, dữ liệu và quyền riêng tư, tắt máy.
  - `.gitignore`: thêm `backend/loadtest/results/` và `backup*.sql`.

### DoD (PRD 2.0 S4: bảng p50/p95, throughput, 429/503, cache hit, độ lệch ETA cho 1-3-5-10 user)
- [x] Đủ các cột cho 1/3/5/10 user, bộ (a) và (b), đo trên máy demo với Ollama thật. Tóm tắt:
  - Xử lý server p50 khoảng 2,3–3,0 s, p95 khoảng 8 s.
  - Sức chứa với câu mới khoảng 15–16 câu/phút. Có cache (bộ b, 10 user) đạt 28 câu/phút.
  - Cache hit về trong khoảng 45 ms.
  - 503 chỉ xuất hiện ở 10 user (2 và 1 lần); 429 bằng 0.
  - ETA báo dư trung bình 1,3–2,7 s.
  - VRAM khoảng 5,2 GB / 6,1 GB.
  - 425 câu trả lời, 0 lỗi.
- [ ] Bộ (c) (20% tình huống): bỏ, vì chưa có nhánh tình huống (PRD mục 13 cho phép rút gọn S4). Chạy bổ sung sau C1–C3.

### Kết quả kiểm tra
- ruff check + format: pass | pytest (như CI): **285 passed** | pytest -m integration: **26 passed** | engine và `data/config` không đổi so với `8e7bcc8`.

### Vấn đề tồn đọng / quyết định phát sinh
- **Bộ câu nhỏ:** 50 câu DEV bị dùng hết ở 5 và 10 user trước khi hết 240 giây, nên các lượt đó ngắn hơn và có ít mẫu hơn. Người dùng sẽ bổ sung bộ câu thật, rồi chạy lại bằng `run.py --questions <file>` và cập nhật REPORT.
  - _Cập nhật sau sign-off (2026-11-16):_ người dùng cung cấp 40 câu kiểu người dùng (`data/qa/cau_hoi_so_sanh_LLM_40.xlsx`, mã `N…`, thư mục `data/qa/` đã đưa vào `.gitignore`). Đã chạy lần đo 2 với 90 câu (40 + 50 DEV), không còn hết câu giữa chừng. Sức chứa với câu mới khoảng 11–12 câu/phút; ở 5 user, p50 11–17 s và p95 24–29 s; 503 chỉ có ở 10 user. Chi tiết: REPORT mục "Lần đo 2".
- Trong lúc load test, API chạy với `REGISTER_RATE_LIMIT=1000/minute`, vì mọi user ảo đăng ký từ `127.0.0.1`. Các thiết lập khác giữ nguyên `.env`.
- Số đo chỉ mang tính vận hành; không dùng phân bố answered/refused của lượt này làm số liệu chất lượng.
- DB dev có thêm các tài khoản `lt.*` do load test tạo (dữ liệu thử, xoá lúc nào cũng được; cùng nhóm với `dod.*` / `e2e.*`).

### Đề xuất (ngoài PRD, chưa làm)
- Load test qua Cloudflare Tunnel + nginx khi host, để đo thêm độ trễ mạng và kiểm SSE qua proxy.
- Frontend chưa có trang admin; hiện kiểm admin bằng `curl` (ghi trong RUNBOOK).

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-16 | Ghi chú: duyệt S4 bản rút gọn (bỏ bộ c). Chạy lại load test khi có bộ câu thật.

**Sau S4: hết các session của chế độ tra cứu. Còn lại: C1–C3 (khi nhóm có đầu vào nhánh tình huống), rồi chạy lại load test có bộ (c).** Pha B (1.8): đã bỏ hẳn (2026-11-16).

## Sau S4 — Sửa 2 vấn đề FS7 + chạy thử app trong Docker (2026-11-17)
Người dùng duyệt qua chat ("okay làm đi, chọn (a)"). Không đổi contract, không đụng engine, không sửa `frontend/`.

### Đã làm
- `7c0a29a` Mock `GET /units/{id}`: khi có `data/corpus/` thì trả mọi unit từ đó (corpus chứa đủ unit của examples); không có corpus thì như cũ. Test `test_unit_from_corpus` (`ND332_2026.D9`, `ND332_2026.D12.K4`). Giải quyết vấn đề 1 của `docs/logs/frontend/FS7.md`.
- `2784e9d` Service `api` trong compose đặt `FORWARDED_ALLOW_IPS: "*"`: uvicorn lấy IP từ `X-Forwarded-For` của nginx, giới hạn đăng ký tính theo từng người. Chọn `*` (phương án a) vì cổng API chỉ mở trên `127.0.0.1`. IP chỉ để đếm; access log của uvicorn vẫn tắt. Kiểm tay: 2 IP khác nhau đều 201, IP lặp 429. Giải quyết vấn đề 2 của FS7.
- Build image API lần đầu (3,69 GB) và chạy `--profile app` với `QA_MODE=real APP_ENV=demo` (qua file override tạm, không sửa `.env`):
  - `/health` mọi thành phần `up`, `/meta` đúng `b1907aa72cee` / `b4c24a0975c8`;
  - image không có `data/qa`;
  - 1 câu `llm` (answered, 4–5 trích dẫn, 10–14 s) và 1 câu `extractive` (fallback, 0,3 s), trực tiếp và qua nginx;
  - SSE qua nginx tới từng bước (0 → 1,0 → 7,3 → 13,6 s), không dồn cục;
  - nginx: `/` và route SPA trả 200; có CSP, `nosniff`, `no-referrer`.

### Vấn đề tồn đọng
- Cổng 8080 trên máy demo bị `AgentService` (phần mềm khác) chiếm; chạy web bằng `WEB_PORT=8090`.
- `.env` đang `QA_MODE=mock`, `APP_ENV=dev`: muốn chạy thật bằng Docker phải đổi 2 dòng này (hoặc dùng override).
- Tài khoản thử mới `dod.docker.*`: đã nằm trong lệnh dọn của RUNBOOK mục 4.
- Phần frontend (bỏ 2 `test.fixme`, ký 7.4/7.5) thuộc chat frontend.

## X1 — Câu xã giao, contract v2.1.0 (2026-11-18) — DoD đạt (phần backend)
Nguyên nhân: hỏi "xin chào" trên bản Docker thì nhận một câu trả lời về giấy phép ở NĐ 332/2026, gắn nhãn "Đã kiểm tra trích dẫn". Engine (đóng băng) không có cổng chặn theo độ liên quan nên vẫn truy hồi 6 đoạn; Qwen tóm tắt các đoạn đó; bước kiểm tra trích dẫn chỉ kiểm mã, không kiểm câu trả lời có khớp câu hỏi hay không.
Người dùng đã duyệt qua chat: cách "A + G" (luật cố định ở service + gợi ý ở giao diện); phương án (ii), tức trạng thái riêng `chitchat`; có nhóm câu không có chữ; có câu "luật sư / người thật" trong nhóm hỏi về hệ thống; giữ nguyên câu trả lời nháp; vẫn cho bấm 👍/👎. Ngoài PRD 2.1 ⇒ ghi thành PRD 2.2.0 (D31, phụ lục D, session X1).

### Đã làm
| Việc | Commit |
|---|---|
| X1.1 PRD 2.2.0: D31, phụ lục D, session X1; nhánh tình huống dời sang contract v2.2.0 | `1449422` |
| X1.2 Contract v2.1.0: `AnswerStatus.chitchat`, `AdminStats.questions.chitchat`, quy tắc 8.17, luồng SSE ngắn, ví dụ `assistant_message_chitchat.json` + `sse_chitchat.txt`. `validate_examples.py`: 71 payload, 0 lỗi; `openapi-spec-validator`: OK | `0fd90cd` |
| X1.3 `app/services/small_talk.py`: 5 nhóm (`greeting`, `about`, `thanks`, `goodbye`, `empty`), khớp cả câu sau khi bỏ dấu và từ đệm ở hai đầu. 32 test; **50 câu `qa_dev` không câu nào khớp** | `60edb67` |
| X1.4 `QaService`: câu xã giao đi sau rate limit, bỏ qua cache / `BUSY` / hàng đợi / engine, lưu như tin nhắn thường. Migration 0004 cho ràng buộc `status` (đã thử downgrade/upgrade). Bỏ khỏi ETA. 4 test API | `987f50a` |
| X1.5 `/admin/stats`: `questions.chitchat` đếm riêng; mọi số khác bỏ câu xã giao (kể cả phản hồi). Test tích hợp có hàng `chitchat` kèm phản hồi | `dfc8500` |

Câu "bạn là ai" ghi **12 văn bản đang có hiệu lực** (đếm văn bản có toàn văn từ `/documents`), không ghi "16 văn bản" như bản nháp, vì 4 văn bản hết hiệu lực chỉ có metadata.

### DoD
- [x] Đủ 5 nhóm của D.1; "xin chào, cho hỏi…" vẫn vào engine (test API và Docker).
- [x] Engine không đổi (`git diff` rỗng ở `app/engine`, `data/config`); **parity 50/50 ĐẠT** (Neo4j).
- [x] Chạy thử Docker chế độ thật qua nginx: 6 câu xã giao trả lời trong khoảng 0,05 s, đúng thứ tự `message.created → answer → done`; câu có lời chào kèm câu hỏi được trả lời bằng LLM (12 s, có trích dẫn).
- [ ] Frontend hiển thị `chitchat` và phần G: việc của chat frontend (PRD D.5).

### Kết quả kiểm tra
`ruff check`, `ruff format --check`: sạch. `pytest -m "not integration and not parity"`: 322 passed. `pytest -m integration`: 26 passed (sau `alembic upgrade head` lên 0004). Parity: ĐẠT.

### Vấn đề tồn đọng
- **Frontend chưa hiểu `chitchat`.** Cho tới khi chat frontend cập nhật lên contract v2.1.0, giao diện có thể hiện sai câu xã giao. Kiểu TypeScript sinh từ contract cũ không có giá trị này.
- DB demo phải chạy `alembic upgrade head` (lên 0004) trước khi chạy bản mới; nếu không, lưu câu xã giao sẽ lỗi ràng buộc.
- Câu vu vơ ngoài danh sách ("hôm nay ăn gì") và câu hỏi luật ngoài phạm vi vẫn qua engine, có thể nhận câu trả lời gượng. Đây là hạn chế cần ghi trong luận văn (D.6).
- Tài khoản thử mới `dod.x1.*` đã nằm trong lệnh dọn của RUNBOOK mục 4.

### Đề xuất (ngoài PRD, chưa làm)
- So khớp câu xã giao theo embedding (dùng lại PhoBERT) nếu thấy danh sách cố định bỏ sót nhiều cách nói.

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-18 | Ghi chú: duyệt phần backend; phần hiển thị `chitchat` và gợi ý (D.5) do chat frontend làm.

## R1 — Xuất kết quả trả lời ra JSON (2026-11-19) — DoD đạt
Người dùng muốn mỗi lần hỏi có kết quả lưu lại để xem, và mỗi lần chạy một bộ câu hỏi ra một file JSON. Rà repo: mọi câu hỏi và câu trả lời **đã lưu đủ** ở bảng `messages` (kể cả `analysis`, `context`, `check_result`, `first_draft`, token, thời gian, `config_version`); thứ còn thiếu là cách xem toàn bộ và xuất ra file. Người dùng chọn hướng A (script xuất từ DB, không đổi contract, không làm trang admin) ⇒ PRD 2.3.0 (D32, session R1).

### Đã làm
| Việc | Commit |
|---|---|
| Sửa trước: `API_VERSION` còn `2.0.0` từ X1 dù contract là v2.1.0 ⇒ `/meta` báo sai; test giờ đọc version từ `openapi.yaml` | `a33aff2` |
| Sửa trước: test contract tạo app bằng `.env` cục bộ, nên với `QA_MODE=real` thì 67 test lỗi vì cần DB; giờ dựng app mock riêng | `e8e57cd` |
| R1.1 PRD 2.3.0: D32, R1, quy định riêng tư cho file xuất (11.1); `.gitignore` thêm `/runs/` | `ad86813` |
| R1.2 `scripts/export_answers.py`: đọc DB, mỗi câu là `AssistantMessage` của contract (dùng lại `to_assistant_message`, có `debug`) + `qid`, `question`, `user`, `config_version`; phần `export` (bộ lọc, commit git), `backend`, `summary` theo chế độ. Bắt buộc `--user-prefix` hoặc `--all`; bỏ hội thoại người dùng đã xoá. `.dockerignore` thêm `runs`. Test integration | `ca3f885` |
| R1.3 `scripts/batch_ask.py`: đọc `.jsonl`/`.xlsx`, từ chối file TEST, một tài khoản `e2e.r.<tên>.<ngẫu nhiên>`, xoá cache khi bắt đầu lần chạy mới, chạy tiếp từ `runs/<tên>.progress.jsonl`, 429/503 ⇒ chờ `Retry-After`, 401 ⇒ đăng nhập lại; cuối cùng xuất `runs/<tên>.json`. `openpyxl` vào nhóm dev (`uv add`). 3 test (đọc file, thử lại, chạy tiếp) | `481dfa6` |

### R1.4 Chạy thật (Docker, `QA_MODE=real`, API 2.1.0, `config_version` b4c24a0975c8)
`batch_ask.py --name so_sanh_40 --questions cau_hoi_so_sanh_LLM_40.xlsx --generators llm extractive` ⇒ `runs/so_sanh_40.json` (80 câu, 0,7 MB, khoảng 10 phút).
- LLM: 36 `answered`, 2 `fallback` (N007, N092), 2 `refused` (N021, N033), giống hệt lần chạy tay ngày 18/11. 34 câu đạt ngay bản nháp đầu, 4 câu đạt sau khi sinh lại, 2 câu trượt cả hai lần nên trích nguyên văn. Thời gian xử lý p50 7,9 s, p95 23,0 s, TB 9,4 s (câu đầu 23 s vì Ollama vừa nạp model). 46 lần gọi LLM, 59.424 token vào, 9.733 token ra.
- Trích nguyên văn: 40 `fallback` (đúng nghĩa "trích nguyên văn"), khoảng 0,1 s/câu.
- 0 câu lấy từ cache; mọi câu có `debug` đủ (5 đoạn ngữ cảnh ở câu đầu).
- Xuất lại bằng `export_answers.py --user-prefix e2e.r.so_sanh_40.` cho cùng 80 câu và cùng `summary`.

### DoD
- [x] Một lệnh ra một file JSON có `run`, `export`, `backend`, `summary`, `results`.
- [x] Xuất lại cùng bộ lọc ra cùng `results`.
- [x] Test pass; `git diff 22a8d3a -- backend/app/engine contract data/config` rỗng.

### Kết quả kiểm tra
`ruff check`, `ruff format --check`: sạch. `pytest -m "not integration and not parity"`: 325 passed. `pytest -m integration`: 27 passed. Parity không chạy lại vì engine, contract và cấu hình không đổi.

### Vấn đề tồn đọng
- **Đồng hồ container lệch khoảng +2 phút so với máy** (Docker Desktop/WSL) và có lúc nhảy lùi; ngày 18/11 làm token bị từ chối (401) giữa lần chạy. `batch_ask` tự đăng nhập lại, nhưng người dùng trên web cũng có thể bị đăng xuất. Cách xử lý không cần sửa code: `wsl --shutdown` rồi mở lại Docker trước buổi demo.
- `runs/` chứa câu hỏi và tên tài khoản; `purge_logs.py` không xoá file, nên phải xoá tay trước `LOG_RETENTION_UNTIL` (PRD 11.1). `runs/<tên>.account.json` chứa mật khẩu tài khoản thử, không phải tài khoản thật.
- Câu trả lời `failed` vẫn được ghi là đã hỏi, nên chạy lại không hỏi lại câu đó; phần `summary` vẫn đếm nó là `failed`.
- `contract/examples/meta.json` còn ghi `api_version: 2.0.0` (ví dụ minh hoạ, frontend mock có thể dùng); sửa thì theo quy trình contract, cần người dùng duyệt.
- Tài khoản `e2e.r.*` đã nằm trong lệnh dọn của RUNBOOK mục 4 (`^(lt|dod|e2e)\.`).

### Đề xuất (ngoài PRD, chưa làm)
- Xuất thêm `.xlsx` từ file JSON (cột câu hỏi / trạng thái / câu trả lời / trích dẫn) để nhóm chấm tay.
- Trang admin xem và tải câu trả lời (hướng B) khi có PRD host; cần thông báo lưu trữ trên giao diện nếu admin xem câu của người dùng thật.

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-19 | Ghi chú: duyệt R1; chưa quyết sửa `contract/examples/meta.json` và xuất thêm Excel.

## C1 — Contract v2.2.0, nhánh phân tích tình huống (2026-11-19) — DoD đạt
Người dùng quyết bắt đầu nhánh tình huống (C1–C3) với nguồn ở repo nghiên cứu `a09a0c2` và thay S5 bằng lần chạy thật trên máy demo (chọn "a, có"). Trước C1 đã cập nhật PRD 2.4.0 (`faa7445`): rà repo nghiên cứu (chỉ tên file, phần import, changelog, hướng dẫn S5/S6; không mở `finetune/ket_qua/ch19/` và file `data/e2e_*_test.jsonl`). Kết quả: có đủ mã nguồn + 16 tình huống mẫu + `mock_llm.jsonl`; commit `166e5ee` không còn (lịch sử đã gộp), dùng HEAD `a09a0c2` (đã gồm S6, không đổi file tra cứu); `llm_backends.py` của app trùng byte với bản nghiên cứu nên đã có adapter; S5 chưa từng được gửi. Sha prompt tính lại từ code: `SYSTEM_FACTS` `c5671abff418`, `SYSTEM_IRAC` `df4fa4223d7a`. Enum tình tiết khớp 100% phụ lục B.3.

### Đã làm
| Việc | Commit |
|---|---|
| PRD 2.4.0: D33, mục 3, 8.7, phụ lục B theo S6; ví dụ tình huống dời sang C2.7/C3.7; bỏ C2.6 | `faa7445` |
| C1.1 `openapi.yaml` 2.2.0: `AnswerMode`, `SendMessageRequest.mode`, `AssistantMessage.mode` + `case_analysis`, 17 schema tình huống, `Meta.case_analysis`, `MODE_UNAVAILABLE` + response 409, `Stage.extracting_facts`, `CitationSource.attached`, `CheckIssueCode.KL1`, `llm_calls` ≤ 3, `DebugInfo.check` nullable, `BUSY.details.eta_seconds`. C1.2: mọi ví dụ trả lời thêm `mode`/`case_analysis`; `meta.json` lên 2.2.0; thêm `send_message_request_case.json`. C1.5: backend khớp ngay (xem dưới) | `caa2ff7` |
| C1.3 `API_CONTRACT.md` 2.2.0: 4.4, 4.7, mục mới 5.5, enum + nhãn tiếng Việt, quy tắc 8.18–8.21, mục 11, 12. PRD: ghi quyết định `Meta.case_analysis` | `336c03e` |

**Khác kế hoạch (C1.5):** đã chọn (a) "đánh dấu test chờ C3", nhưng khi làm mới thấy `mode`/`case_analysis` là trường bắt buộc nên **mọi** response sẽ lệch contract chứ không riêng test so `/openapi.json`. Thay vào đó backend khớp contract ngay: `app/schemas/case.py` (khai báo kiểu, không logic), tra cứu trả `mode = "lookup"`, `case_analysis = null`; `/meta.case_analysis = null`; gửi `mode = case_analysis` ⇒ `409 MODE_UNAVAILABLE` (có `shortcut:` tới C3). Không test nào bị đánh dấu bỏ qua.

**Khác PRD B.5:** câu từ chối chuẩn của tình huống nằm ở `Meta.case_analysis.refusal` (không ở `texts`) và cả khối được `null`, vì trước C2 backend không có câu này và không được chép tay. Đã ghi vào PRD.

### DoD
- [x] Spec hợp lệ (`openapi-spec-validator` 0.9.0); 72 payload ví dụ khớp schema, 0 lỗi.
- [x] Không xoá, không đổi tên trường nào của v2.0.0/v2.1.0; mục 12 ghi `llm_calls` (≤ 3), `DebugInfo.check` (nullable) và việc ví dụ tình huống bổ sung ở C2.7/C3.7.
- [x] `git diff faa7445 -- backend/app/engine data/config` rỗng.

### Kết quả kiểm tra
`ruff check`, `ruff format --check`: sạch. `pytest -m "not integration and not parity"`: 344 passed (thêm test 409). `pytest -m integration`: 27 passed. Parity không chạy lại (engine, cấu hình không đổi).

### Vấn đề tồn đọng
- **Frontend phải sinh lại type** từ `openapi.yaml` v2.2.0 (trường bắt buộc mới `mode`, `case_analysis`, `Meta.case_analysis`). Chỉ hiện chế độ tình huống khi `/meta.case_analysis?.enabled`; hiện backend luôn trả `null`.
- Chưa có ví dụ câu trả lời tình huống (C2.7, C3.7).
- Nhãn tiếng Việt của enum trong `API_CONTRACT.md` mục 6 là gợi ý; nhánh nghiên cứu có bảng `NHAN_VN` riêng, sẽ đối chiếu ở C2.

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-19 | Ghi chú: duyệt C1, đồng ý backend khớp contract ngay (409 tới C3) và `Meta.case_analysis.refusal`; cho làm C2 luôn.

## C2 — Mang engine tình huống sang app (2026-11-19) — DoD đạt
Người dùng: "Duyệt C1, làm C2 luôn".

### Đã làm
| Việc | Commit |
|---|---|
| C2.1 Commit vendor riêng `chore(engine): vendor case-reasoning source (Ch.20B)`: 4 file `src/case_*.py`, `irac.py` → `app/engine/case/`; `test_case.py`, `test_s6.py` → `tests/unit/case/`; `cases_mau.jsonl` (16), `mock_llm.jsonl` (10) → `tests/case/`. Đã so: 8/8 file trùng byte với `a09a0c2`; repo nghiên cứu sạch tại commit đó; không có secret | `325d14a` |
| C2.3 Pha A: import tương đối (bỏ `sys.path`); `CaseQA(LegalQA)` → `CaseEngine(qa)` nhận `LegalQA` đã nạp, `answer_case(question, *, llm, today, on_stage)`; bỏ định tuyến, `set_llm`, ghi log file, `llm_cfg`, chạy dòng lệnh. Thân `answer_case` so dòng với bản gốc: chỉ khác giao diện, `analyze(question, today=today)`, bỏ `_log` (+ gọi `on_stage`: analyzing, extracting_facts, retrieving, generating/regenerating, verifying, fallback). `case_config_version` = `c8aac2245fe4`; `verify_inputs.py` kiểm commit vendor tình huống + số dòng 2 file mẫu | `9c18840` |
| C2.4 + C2.2 Port test: import từ `app.engine`; `CaseEngine` trên `LegalQA()` chỉ BM25 (như test gốc), **MockLLM mới cho mỗi câu** (đúng thiết kế mỗi request một đối tượng LLM); 2 test định tuyến thay bằng 1 test "LegalQA dùng chung trả lời giống hệt trước và sau một câu tình huống"; `get_llm("mock")` bỏ khỏi test (đọc đường dẫn của repo nghiên cứu, MockLLM chỉ dùng trong test). Test adapter (`json_mode`, tra cứu không gửi `format`, `LLMError`) chính là C2.2, `llm_backends.py` không sửa. **Không phải đổi kỳ vọng nào** | `d617319` |
| C2.5 Parity sau khi thêm nhánh tình huống: P1–P4 **50/50** với neo4j và networkx; file kết quả **trùng byte** với lần chạy Pha A (S1), nên không commit lại, chỉ commit 2 báo cáo | `139351e` |

**Khác kế hoạch:** C2.7 (ví dụ `case_fallback`, `case_out_of_scope`) dời vào C3.7. Muốn có ví dụ đúng contract cần `case_mapper` (C3.2); làm ở C3 thì cả 3 ví dụ tình huống lấy qua API thật + `export_answers.py`, không cần script riêng dùng một lần. Đã ghi vào PRD (mục 13).

### DoD
- [x] Parity P1–P4 50/50 (hai `GRAPH_BACKEND`).
- [x] Test tình huống pass: 44 passed, 1 skipped (`test_d2_khong_tu_choi_nham_cau_tham_do`: bộ câu thăm dò không có trong repo app; ở repo nghiên cứu test này cũng tự bỏ qua khi thiếu file).
- [x] `git diff 0e7e5c3 -- backend/app/engine ':!backend/app/engine/case'` rỗng; file vendor trùng byte với `a09a0c2` (commit `325d14a`).

### Kết quả kiểm tra
`ruff check`, `ruff format --check`: sạch (2 file test port có `# ruff: noqa: E501` vì chuỗi văn bản luật dài giữ nguyên). `pytest -m "not integration and not parity"`: 389 passed, 1 skipped. `pytest -m integration`: 27 passed. Parity: ĐẠT ×2.

### Vấn đề tồn đọng
- `CaseEngine` chưa được nạp trong app và chưa có API (C3). `mode = case_analysis` vẫn trả 409.
- `on_stage` chưa báo `expanding_graph` cho tình huống (bước mở rộng đồ thị nằm trong `case_context` của code đóng băng); giao diện sẽ thấy `retrieving` rồi `generating`.
- `test_s6` gọi `answer_case` với `today` mặc định (ngày chạy test): câu cảnh báo "Luật ANM 2018 hết hiệu lực" luôn đúng sau 2026, không phụ thuộc ngày.

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-19 | Ghi chú: duyệt C2, đồng ý dời C2.7 vào C3.7; cho làm C3 luôn.

## C3 — Service + API + DB cho tình huống (2026-11-19) — DoD đạt, đã sign-off
Người dùng: "Duyệt C2, làm C3 luôn".

### Đã làm
| Việc | Commit |
|---|---|
| C3.1 Migration 0005: `messages.mode` (CHECK `lookup`/`case_analysis`; tin nhắn trả lời cũ = `lookup`), `case_analysis` jsonb, `ms_facts`; `mode` ghi từ lúc `pending`; lịch sử ETA theo chế độ; mapper trả `mode`, `case_analysis`, `debug` không có `CitationCheck` cho câu tình huống. Đã thử downgrade/upgrade | `07c2ab9` |
| C3.2–C3.4 `services/case_mapper.py` (PRD 8.7.6, B.3; giá trị lạ ⇒ KeyError); `LookupEngine` dựng `CaseEngine` sau `LegalQA`, mỗi câu một đối tượng LLM; `QaService` rẽ nhánh theo `mode`: `CASE_ANALYSIS_ENABLED` + engine hỗ trợ (không thì 409), `RATE_LIMIT_CASE` 3/phút, khoá + version cache theo chế độ, ETA theo chế độ (PRD 11.2), `case_config_version`; `BUSY.details.eta_seconds`; `/meta.case_analysis` ở chế độ thật; che PII trong `case_analysis`; LLM lỗi ⇒ khung dự phòng + `LLM_UNAVAILABLE`/`LLM_FAILED` (có cảnh báo nên không cache) | `c3d3a68` |
| Sửa lỗi lộ ra khi chạy thật: câu tình huống trích **đơn vị con** của đoạn trong ngữ cảnh (`expand_ids`) ⇒ `_origin` ném `StopIteration` ⇒ C07, C08 `failed`. Sửa + test; chạy lại C07, C08 ⇒ `answered` | `8c1deaf` |
| C3.5–C3.7 Mock `case_answered` / `case_fallback` / `case_out_of_scope` từ ví dụ thật (công tắc D30 dùng chung); `batch_ask.py --mode`; chạy thật 16 tình huống ⇒ 3 ví dụ + `sse_case_answered.txt` + `meta.json`; `CASE_DEFAULT_ETA_SECONDS` = 24; khung dự phòng bỏ câu hỏi do LLM viết (D25); `generator = extractive` khi LLM lỗi; `API_CONTRACT.md` 5.5, 10, 11, 12 | `a6fa696` |

### Chạy thật (Docker, `QA_MODE=real`, `CASE_ANALYSIS_ENABLED=true`, Qwen3.5-4B, 16 tình huống × 2 bộ sinh ⇒ `runs/cases_mau.json`)
- LLM (15 câu; C16 bị từ chối bằng quy tắc nên tính là `extractive`): 12 `answered` (4 vi phạm, 5 cần thêm thông tin, 3 phải thực hiện), 3 khung dự phòng (C01, C10, C14). Thời gian xử lý trung vị **23,8 s**, p95 53,7 s, TB 28,6 s (PRD ước 30–60 s). 35 lần gọi LLM; tổng token vào lớn nhất 7.062 cho 3 lần gọi ⇒ mỗi lần < 8192 − 1200.
- Trích nguyên văn: 15 khung dự phòng + C16 từ chối, khoảng 0,4 s/câu (thời gian ở client gồm cả chờ rate limit 3/phút).
- Không có lỗi 500, không cảnh báo LLM, 0 cache hit (đã xoá cache khi bắt đầu).
- Tắt Ollama, hỏi một câu tình huống: HTTP 200, khung dự phòng, `LLM_UNAVAILABLE`, 0,4 s.
- Hỏi lại C14 sau khi sửa D25: khung dự phòng, `follow_up_questions = []`.

### DoD
- [x] Hỏi end-to-end `mode = case_analysis` với Ollama thật (32 câu + SSE C02).
- [x] Request không `mode` ⇒ như trước: toàn bộ test tra cứu (api, contract, integration) không đổi kỳ vọng; engine không đổi (`git diff 0e64db0 -- backend/app/engine data/config` rỗng).
- [x] Hai chế độ không ảnh hưởng nhau: `LegalQA` chỉ đọc, mỗi câu một đối tượng LLM, hàng đợi chung tính ETA theo từng chế độ (test `test_eta_per_mode`; test "LegalQA dùng chung trả lời giống hệt trước và sau một câu tình huống"). Chưa chạy hai request đồng thời trên máy thật (GPU chỉ chạy 1 câu một lúc).
- [x] Ollama tắt ⇒ khung dự phòng, không 500 (máy thật + test).
- [x] DB không có trường chữ tự do của tình tiết: `case_analysis` chỉ có giá trị đóng + dòng IRAC; `su_kien`, `cau_hoi_phap_ly`, `thong_tin_con_thieu` (của LLM), `loi_llm`, `truy_van` không ra khỏi engine (test `test_llm_free_text_never_leaves_the_frame`).
- [x] Smoke 16/16 không lỗi (sau khi sửa `_origin`).
- [x] Đủ 3 ví dụ tình huống thật; 83 payload khớp schema, 0 lỗi.

### Kết quả kiểm tra
`ruff check`, `ruff format --check`: sạch. `pytest -m "not integration and not parity"`: 402 passed, 1 skipped. `pytest -m integration`: 27 passed. `validate_examples.py`: 83 payload, 0 lỗi. Parity không chạy lại (engine không đổi từ C2).

### Vấn đề tồn đọng
- **Dữ liệu chạy trước khi sửa D25** (C01, C10, C14 chế độ LLM): câu hỏi do LLM viết vẫn nằm trong tài khoản thử `e2e.r.cases_mau.*` và `runs/cases_mau.json`. Tài khoản bị xoá theo RUNBOOK mục 4; nên xoá luôn `runs/cases_mau.json` hoặc chạy lại.
- `.env` máy demo đã đặt `CASE_ANALYSIS_ENABLED=true` để chạy thật; mặc định trong code và `.env.example` là `false`. Nhóm quyết bật hay tắt cho buổi demo.
- **Frontend chưa có giao diện chế độ tình huống** (chọn chế độ, hiển thị IRAC, nhãn "thử nghiệm"): việc của chat frontend, theo `API_CONTRACT.md` mục 5.5.
- Chưa có số liệu chất lượng cho nhánh tình huống (PRD: "thử nghiệm", không đưa số liệu).
- `on_stage` của tình huống không có `expanding_graph` (C2).
- Tài khoản thử mới: `e2e.r.cases_mau.*`, `e2e.sse.*`, `e2e.down.*`, `e2e.c14.*` (đều nằm trong lệnh dọn `^(lt|dod|e2e)\.`).

### Đề xuất (ngoài PRD, chưa làm)
- Đánh giá chất lượng nhánh tình huống (ít nhất người chấm 16 câu mẫu) trước khi bỏ nhãn "thử nghiệm".

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-11-20 | Ghi chú: duyệt C3; nhánh tình huống xong phía backend.

## Bước 0 (tính năng đính kèm) — Đưa thiết kế vào PRD 2.5.0 (2026-12-14) — chỉ tài liệu, đã sign-off
Người dùng: đọc `docs/PRD_TINH_NANG_DINH_KEM.docx`, rà soát với app hiện tại, rồi "OK theo khuyến nghị, làm bước 0 trước". Bỏ đóng băng tính năng (từ 2026-11-23) cho riêng tính năng này.

### Đã làm
| Việc | Commit |
|---|---|
| `docs/PRD.md` 2.5.0: sửa D5, thêm D34–D42, mục 1, 2.1, 2.2, 3 (đầu vào mới), 13 (Bước 0, DK0, DK1, DK2, DK4; DK3 hoãn), phụ lục E (thiết kế đã chỉnh, E.12 liệt kê chỗ khác bản Word), lịch sử | (commit này) |
| `CLAUDE.md` (file local, bị `.gitignore`): bỏ "OCR" khỏi danh sách cấm, trỏ về phụ lục E | — |

Quyết định của người dùng (2026-12-14): bỏ đóng băng; contract v2.3.0 không gồm phần DK3; hoãn DK3 (tệp trong tình huống) và hồ sơ phần cứng; bỏ stage `reading_attachments`; giới hạn tệp ở `/meta.attachments`; `doc_check` không qua hàng đợi GPU, luôn `extractive`; không commit bản Word (chỉ giữ nội dung trong PRD).

### Rà soát bản Word (tóm tắt, chi tiết ở PRD E.4, E.12)
- Bản Word viết trên bản cũ: contract v2.2.0, D31–D39, quy tắc 16–20, sha IRAC `232b4aa72927` (trước S6), tên PRD cũ.
- DK3 vướng engine đóng băng (đã chạy thử `analyze()`): ngày trong tệp đổi `as_of` (2025-03-15 ⇒ loại L91, NĐ 330); `explicit_refs()` gán nhầm văn bản (NĐ 330 ⇒ `ND13_2023.D53.K9`); vòng sinh lại nằm trong `answer_case`; `num_ctx` là biến môi trường chung.
- Kết quả mong đợi của mẫu kiểm tra văn bản (6 dòng) khớp corpus: `ND330_2026.D53.K3.Pa` khung 70–100 triệu, Điều 53 NĐ 330 chỉ có K1–K5, `ND356_2025.D42.K2`, cạnh `THAY_THE` NĐ 356 → NĐ 13.
- `mask_pii` giữ số hiệu văn bản và số tiền; dãy 10 chữ số (mã số thuế) bị che thành `[SĐT]`.

### DoD
- [x] PRD có đủ quyết định, đầu vào, session, đặc tả cho DK0–DK2, DK4; các bảng markdown đủ cột.
- [x] Không đổi code, contract, engine, dữ liệu.

### Kết quả kiểm tra
Chỉ sửa tài liệu: không chạy ruff / pytest.

### Vấn đề tồn đọng
- **Đầu vào còn thiếu** (PRD mục 3): bộ ảnh mẫu thử `test_images_mau_thu_v2.zip` (cần cho DK1, DK2); số commit bộ đọc cụm tham chiếu Ch.10 (DK2); Tesseract + `vie` chưa cài. Đã nhận: `docs/B2_ocr_tesseract.zip` (`ocr_benchmark.py`, số đo), bản Word thiết kế + tổng hợp v0.4.
- Câu hỏi mới **Q-DK6** (PDF > 20 trang: từ chối hay đọc 20 trang đầu) — **đã chốt lúc sign-off**: đọc 20 trang đầu + `TRUNCATED_PAGES` (PRD E.3.1, E.7.3, E.13).
- Hai chỗ chỉnh thêm ngoài danh sách đã duyệt (sửa mâu thuẫn trong bản Word): cảnh báo chạy **trước** khi che PII (bản Word mục 4.5); `/meta.doc_check.enabled` cần cả `ATTACHMENTS_ENABLED`.
- Bản Word + zip + file khoá `.~lock.*` trong `docs/`: **đã thêm vào `.gitignore` lúc sign-off** (chỉ giữ trên máy).
- Phía frontend (FDK1, FDK2, E23–E30): việc của chat frontend, đặc tả ở PRD E.9.

### Đề xuất (ngoài PRD, chưa làm)
- DK3 sau bảo vệ: thêm đầu vào riêng cho chữ tệp trong engine tình huống (mặc định rỗng ⇒ hành vi cũ), cần nhóm đồng ý sửa engine + chạy lại parity và 16 tình huống mẫu.

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-12-14 | Ghi chú: duyệt bước 0; Q-DK6 = đọc 20 trang đầu; thêm `.gitignore` cho bản Word, zip, file khoá.

## DK0 (tính năng đính kèm) — Contract v2.3.0 (2026-12-14) — DoD đạt, chờ sign-off
Người dùng: "OK DK0, duyệt cả 2 câu, làm đủ 7 file". Làm trên nhánh `feat/attachments` (không đụng `main`, không push).

### Đã làm
| Việc | Commit |
|---|---|
| DK0.1 `contract/openapi.yaml` 2.3.0: 6 endpoint tệp (#23–#28, tag `attachments`), 12 schema `Attachment*` / `DocCheck*`, `SendMessageRequest.attachment_ids`, `AssistantMessage.attachment_ids` + `doc_check`, `AnswerMode.doc_check`, `Stage.checking_references`, 7 mã `ATTACHMENT_*`, response 410 / 415, `Meta.attachments` / `doc_check` / 2 câu `texts` | `38bec7b` |
| DK0.2 Ví dụ: thêm `attachment_ids: []`, `doc_check: null` vào 12 file câu trả lời + 4 file SSE (script, phần còn lại giữ nguyên từng byte); `meta.json` 2.3.0 + 2 câu đã duyệt; `send_message_request_doc_check.json`; 7 ví dụ lỗi `error_attachment_*.json` | `38bec7b` |
| DK0.3 `API_CONTRACT.md` 2.3.0: mục 2, 3 (28 endpoint), 4.2, 4.4, 4.7, 5.6 (tệp), 5.7 (`doc_check`), 6, 8 (quy tắc 22–26), 10, 11, 12 | `8564bdd` |
| DK0.5 Backend khớp contract: schema mới (`schemas/attachment.py`, `schemas/doc_check.py`), router `api/v1/attachments.py` (6 endpoint ⇒ 409), `doc_check` ⇒ 409, có tệp ở tra cứu / tình huống ⇒ 422 `ATTACHMENT_NOT_ALLOWED`, `/meta.attachments = null`, `/meta.doc_check = null`; test hợp đồng 28 endpoint + body multipart; 12 test mới | `555c561` |
| Ghi log | (commit này) |

Hai câu hiển thị người dùng duyệt (2026-12-14), nằm ở `meta.json` và `system_service.py` (có test so hai nơi):
- `attachment_privacy_notice`: "Tệp chỉ được đọc thành chữ để kiểm tra các căn cứ được viện dẫn. Ảnh và tệp gốc không được lưu; phần chữ đã che thông tin cá nhân và tự xoá sau 24 giờ hoặc khi bạn xoá hội thoại. Vui lòng không gửi giấy tờ tùy thân."
- `doc_check_disclaimer`: "Hệ thống chỉ kiểm tra căn cứ được viện dẫn, không đánh giá tính hợp pháp của văn bản."

### Chỗ chi tiết hơn / khác bản phác E.7.2 (cần người dùng xem)
- `Attachment.error` dùng `MessageError` (`{code, message}`, như lỗi của tin nhắn) thay cho `ErrorBody`: tệp đọc ở nền, không có `request_id`.
- Các object lồng nhau được đặt tên (`AttachmentChunk`, `AttachmentTextPage`, `AttachmentTextUpdate`, `DocCheckReference`, `DocCheckNumber`, `DocCheckSummary`) để frontend sinh type gọn; nội dung trường đúng E.7.2.
- Thêm cho đủ chặt (PRD chưa ghi): `ATTACHMENT_LIMIT.details.kind` = `per_message` / `per_conversation` / `size_mb`; chữ sửa một đoạn tối đa 2.000 ký tự; `chunk_id` không có trong tệp ⇒ 422; tệp của hội thoại khác ⇒ 404; endpoint #11 khai thêm 410 (tệp hết hạn lúc gửi).
- `unit_id` của `DocCheckReference` giữ mã mà cụm trỏ tới kể cả khi `not_found` (vd `ND330_2026.D53.K9`), `null` khi `unresolved` / `out_of_corpus`.

### DoD
- [x] Spec hợp lệ (`openapi-spec-validator` 0.9.0: OK).
- [x] Mọi ví dụ khớp schema: 91 payload, 0 lỗi (trước: 83).
- [x] Không xoá, không đổi tên trường nào của v2.2.0 (diff `openapi.yaml` chỉ thêm, trừ mô tả và `api_version` ví dụ).
- [x] Không gửi `attachment_ids` ⇒ như v2.2.0: toàn bộ test cũ giữ nguyên kỳ vọng và vẫn qua; `attachment_ids` không đi vào engine, cache hay prompt.

### Kết quả kiểm tra
- `uv run ruff check .` + `ruff format --check .`: sạch.
- `uv run pytest -m "not integration and not parity"`: **426 passed, 1 skipped** (trước DK0: 414 passed).
- `python contract/validate_examples.py .`: 91 payload, 0 lỗi.
- Chưa chạy `-m integration` (cần `docker compose up`) và parity: DK0 không đổi DB, engine, prompt.

### Vấn đề tồn đọng
- **Đầu vào còn thiếu** (như bước 0): `test_images_mau_thu_v2.zip`, số commit bộ đọc Ch.10, Tesseract + `vie`. DK1 cần cả ba.
- Endpoint tải tệp khai body multipart bằng tay (`openapi_extra`) vì chưa có `python-multipart`; DK1 thêm bằng `uv add` rồi đọc tệp thật (ghi `shortcut:` trong code).
- `mappers.py` luôn trả `attachment_ids = []`, `doc_check = null`: DK1.3 (migration 0006) thêm cột vào `messages` và ràng buộc `mode` thêm `doc_check` (hiện DB chỉ nhận `lookup`, `case_analysis`).
- Frontend: các trường mới là bắt buộc ⇒ chat frontend cần sinh lại type và cập nhật mock (MSW) theo ví dụ mới.
- ~~Thư mục `docs/B2_ocr_tesseract/` chưa nằm trong `.gitignore`~~ → đã thêm vào `.gitignore` (lúc sign-off).

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-12-14 | Ghi chú: Duyệt DK0; giữ cả 4 chỗ chi tiết hơn bản phác E.7.2; commit thay đổi `.gitignore`. Lỗi hiển thị dạng câu trả lời chatbot làm ở frontend (phương án A, backend không đổi). Tiếp theo: DK1 (đọc chữ từ tệp), chờ đủ 3 đầu vào.

## DK1 (tính năng đính kèm) — Đọc tệp + kho chữ (2026-12-14) — phần 1 xong, **chưa đóng**: chờ bộ ảnh mẫu thử
Người dùng: "OK DK1, theo khuyến nghị":
1. Làm trước phần không cần ảnh mẫu.
2. Đọc cả PDF scan, tối đa 5 trang (Q-DK4).
3. Tệp gốc chỉ nằm trong bộ nhớ.
4. `sha256` chỉ lưu, chưa xử lý tải trùng.

Làm trên nhánh `feat/attachments`, không push.

### Đã làm
| Việc | Commit |
|---|---|
| DK1.1 `uv add`: `python-multipart` (phụ thuộc chính), nhóm `attachments` gồm `pytesseract`, `opencv-python-headless`, `pdfplumber`, `pillow` (`default-groups` để `uv sync`, CI `--group dev` và image `--no-dev` đều cài). Cấu hình `ATTACHMENTS_ENABLED`, `TESSERACT_CMD`, `ATTACH_MAX_MB/PAGES/SCAN_PAGES/PER_CONVERSATION/TTL_HOURS`, `OCR_MAX_PARALLEL`, `OCR_WARN_CONF`, `RATE_LIMIT_UPLOAD` (`.env.example`). Dockerfile: `tesseract-ocr` + `tesseract-ocr-vie` (gói Debian) | `99696ad` |
| DK1.2 `app/attachments/`: `extract.py` (magic bytes; ảnh: xoay EXIF, chặn > 50 triệu điểm ảnh, thu nhỏ > 4.000 px, `preprocess_page()` port từ `ocr_benchmark.py`, Tesseract `vie --oem 1 --psm 3`; PDF: lớp chữ ≥ 50 ký tự lấy thẳng, trang scan render 200 dpi rồi OCR, tối đa 20 trang / 5 trang scan), `chunking.py` (đoạn theo `par_num` / dòng trống, > 120 từ tách theo câu, < 8 từ gộp, mã `F{n}.P{p}.C{c}`), `detectors.py` (6 cảnh báo, chạy trên chữ chưa che), `reader.py` (cảnh báo → cắt đoạn → che PII). 20 test đơn vị + 3 test Tesseract thật (`integration`) | `b60635a` |
| DK1.3 Migration 0006: bảng `attachments`, `attachment_chunks`; `messages.attachment_ids` (`uuid[]`, mặc định `{}`), `messages.doc_check`; ràng buộc `mode` thêm `doc_check`. Mapper đọc hai trường từ bản ghi | `2fc8d34` |
| DK1.4 Repository (in-memory + Postgres; khoá dòng hội thoại khi thêm tệp nên `index` và giới hạn 20 tệp/hội thoại không vỡ khi tải song song); `services/attachment_service.py`; 6 endpoint chạy thật. Thứ tự kiểm khi tải: tắt ⇒ 409 → hội thoại ⇒ 404 → rate limit ⇒ 429 → `Content-Length` ⇒ 422 `size_mb` → thiếu `file` ⇒ 422 → dung lượng thật ⇒ 422 → loại theo nội dung ⇒ 415 → số tệp ⇒ 422 `per_conversation` → 202. Đọc ở nền (semaphore riêng, luồng phụ), không qua hàng đợi GPU. Tệp người khác ⇒ 404; quá `expires_at` ⇒ 410 kể cả khi chưa bị xoá; xoá hội thoại (xoá mềm) ⇒ xoá luôn tệp; khởi động lại ⇒ tệp còn `processing` thành `failed`. 19 test API + 2 test Postgres | `af1b239`, `5dcec0f` |
| DK1.5 Cứ 10 phút xoá tệp hết hạn (chạy trong lifespan); `purge_logs.py` xoá luôn chữ của tệp hết hạn; `RATE_LIMIT_UPLOAD` theo `user_id`; `/meta.attachments` là object, `enabled` theo `ATTACHMENTS_ENABLED` | `af1b239`, `fa8341b` |

### Chưa làm: chờ `test_images_mau_thu_v2.zip`
- **DK1.6** mock theo kịch bản (ready / failed / cảnh báo). Mock cần ví dụ thật `attachment_*.json`, mà ví dụ chỉ có sau DK1.7. Tạm thời ở `QA_MODE=mock` mà bật `ATTACHMENTS_ENABLED`, hệ thống dùng bộ đọc thật nên cần Tesseract.
- **DK1.7** ví dụ `attachment_ready.json`, `attachment_failed.json`, `attachment_text.json` từ ảnh mẫu thật (ghi "minh hoạ", Q-DK5); test chạy Tesseract trên bộ mẫu (CER theo biến thể, cảnh báo đúng `expected.jsonl`).

### DoD
- [ ] Tải ảnh / PDF mẫu thử ⇒ `ready` với đoạn đúng trang: **chờ bộ mẫu**. Đã chạy thử trên PDF luật scan có sẵn (`data/raw/Data_docx/720888.pdf`, 2,4 MB): `ready` sau 9,3 giây, 5 trang, độ tin cậy 0,94, 65 đoạn (8–99 từ), cảnh báo `LAW_TEXT` + `TRUNCATED_PAGES` ở trang 6. Tệp 10,6 MB bị từ chối đúng `size_mb`.
- [ ] Mẫu S2 không báo `ID_DOCUMENT`: **chờ bộ mẫu**. Đã có test với câu kiểu S2 ("…chụp ảnh mặt trước căn cước…", không có số định danh) và không bị báo.
- [x] Không còn tệp gốc trên đĩa sau khi xử lý, kể cả khi lỗi:
  - Tệp gốc không bao giờ được ghi ra đĩa: form ≤ 16 MB nằm trong bộ nhớ, và bản sao duy nhất bị bỏ trong `finally`.
  - `pytesseract` tự xoá tệp tạm của nó. Đã có test kiểm thư mục tạm không thêm tệp nào, và lần chạy thử ở trên cũng vậy.
- [x] Request không có tệp giữ nguyên body gửi Ollama: DK1 không đụng `qa_service`, engine, prompt hay `retrieval.json` (diff với `3fc0172` rỗng ở `app/engine`, `data/config`, `contract`).
- [x] `ATTACHMENTS_ENABLED=false` ⇒ cả 6 endpoint trả 409 như DK0; mọi test cũ vẫn qua. `/meta.attachments` đổi từ `null` sang object có `enabled = false`, đúng E.7.4 ("null khi server chưa có tính năng").

### Kết quả kiểm tra
- `ruff check` + `ruff format --check`: sạch.
- `uv run pytest -m "not integration and not parity"`: **459 passed, 1 skipped** (sau DK0: 426).
- `uv run pytest -m integration` (docker compose + `TESSERACT_CMD`): **32 passed**. Thiếu `TESSERACT_CMD` thì 3 test Tesseract tự bỏ qua.
- `alembic upgrade head` → `downgrade 0005` → `upgrade head`: chạy được; `alembic check`: model khớp DB.
- `python contract/validate_examples.py .`: 91 payload, 0 lỗi. Contract không đổi trong DK1.
- Parity: không chạy, vì engine không đổi.

### Chỗ tự quyết (PRD chưa ghi rõ)
- Ảnh hoặc PDF không đọc được (hỏng, mã hoá, > 50 triệu điểm ảnh) và tệp không ra chữ (`NO_TEXT`) đều thành `status = failed`, `error = ATTACHMENT_FAILED` với câu của ví dụ `error_attachment_failed.json`. `NO_TEXT` vẫn nằm trong `warnings`.
- PDF có trang scan vượt quá 5 trang: dùng lại cảnh báo `TRUNCATED_PAGES`, `page` = trang scan đầu tiên bị bỏ (contract không có mã riêng).
- `Attachment.pages` = số trang **đã đọc**. Tổng số trang của tệp nằm trong câu cảnh báo `TRUNCATED_PAGES`.
- Độ tin cậy của một trang trong `AttachmentText` = trung bình độ tin cậy các đoạn (bảng E.8 không có cột theo trang). Ghi `shortcut:` trong code.
- Tên tệp: chỉ giữ phần tên cuối, chuẩn NFC, bỏ ký tự điều khiển, **che PII** (vd `CCCD 001203004567.png` ⇒ `CCCD [SỐ GIẤY TỜ].png`), tối đa 120 ký tự.
- `LAW_TEXT` so số hiệu văn bản corpus (`91/2025/QH15`…), coi `Đ` = `D` vì OCR hay đọc lẫn. Bảng có cột "điện thoại / địa chỉ / email" nhận theo dòng tiêu đề, không dựng ô (ghi `shortcut:`).

### Vấn đề tồn đọng
- **Thiếu đầu vào**: `test_images_mau_thu_v2.zip` (cho DK1.6, DK1.7, DoD). Số commit bộ đọc Ch.10 chỉ cần cho DK2.
- Tesseract đã cài ở máy demo (5.5.3, có `vie`) nhưng chưa nằm trong PATH ⇒ cần thêm `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe` vào `.env` (chưa sửa `.env` của người dùng). Bản đo của nhóm dùng 5.3.4.
- Giới hạn bộ nhớ khi phân tích form cố định 16 MB (`MultiPartParser.spool_max_size`). Nâng `ATTACH_MAX_MB` quá 15 thì phải nâng số này theo (ghi `shortcut:`).
- Sau khi tác vụ nền đã xoá tệp hết hạn, gọi lại sẽ trả 404 chứ không phải 410 (PRD E.8 chỉ bảo đảm 410 khi tác vụ chưa chạy). Frontend nên coi 404 của tệp cũ như "đã hết hạn".
- Chưa build lại image Docker để đo kích thước sau khi thêm Tesseract (E.11, "đo ở DK1").
- Frontend: `/meta.attachments` giờ là object, không còn `null` ⇒ frontend phải xét `enabled`, không chỉ xét `null` (contract 5.6 đã ghi cả hai).

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-12-15 | Ghi chú: Duyệt DK1 phần 1 (DK1.1–DK1.5); giữ cả 6 chỗ tự quyết. DK1 chưa đóng: DK1.6, DK1.7 và hai mục DoD chờ `test_images_mau_thu_v2.zip`.

## DK1 phần 2 — Bộ ảnh mẫu thử, ví dụ, mock (2026-12-15) — DoD DK1 đạt, chờ sign-off
Người dùng đã đặt `docs/test_images_mau_thu_v2.zip`; thư mục `docs/test_images/` trùng từng byte với tệp zip. Hai quyết định (chọn "1a, 2a"):
- **1a**: bộ mẫu để ngoài git, đã thêm vào `.gitignore`. Test dùng bộ mẫu tự bỏ qua khi máy không có.
- **2a**: theo PRD Q-DK5, ví dụ contract lấy từ ảnh mẫu thử và ghi rõ "minh hoạ". README của bộ mẫu ghi "KHÔNG dùng làm ví dụ kết quả thật": đã hiểu là không được coi chúng là kết quả từ tệp của người dùng thật.

### Đã làm
| Việc | Commit |
|---|---|
| `.gitignore` bộ mẫu | `b95bf26` |
| Đo bộ đọc trên 39 ảnh và tìm ra lỗi `PERSONAL_DATA_LIST`. Tesseract đọc mỗi ô của bảng thành một dòng, và số điện thoại trong mẫu bị che (`09xx xxx 001`), nên danh sách khách hàng bị bỏ sót ở 2/3 kiểu ảnh. Câu 7.1 của hợp đồng ("họ tên, số điện thoại, địa chỉ") lại bị báo nhầm. Cách sửa: tiêu đề bảng phải là dòng ≤ 10 từ, không có dấu phẩy, tên cột so sau khi bỏ dấu; thêm điều kiện ≥ 3 dòng có số điện thoại, kể cả số đã che | `666858f` |
| DK1.7 Ví dụ từ lần chạy thật: `attachment_ready.json` + `attachment_text.json` (B1 quyết định xử phạt giả), `attachment_warning.json` (thẻ căn cước giả ⇒ `ID_DOCUMENT`), `attachment_failed.json` (tệp PNG bị cắt); `meta.json.attachments` lấy từ `/meta` thật. `validate_examples.py` thêm 4 tệp; `API_CONTRACT.md` mục 10, 11 và dòng lịch sử 2.3.0 (không đổi schema, không tăng version, như cách làm của ví dụ tình huống ở 2.2.0) | `cdbd6cf` |
| DK1.7 Test bộ mẫu (`integration`): đọc đủ 39 ảnh; CER trung bình theo biến thể; cảnh báo chặn đúng `expected.jsonl`; PDF hợp đồng 2 trang qua API ⇒ `ready`, "Điều 7" nằm ở trang 2; không còn tệp trên đĩa (kiểm trong thư mục tạm riêng) | `76460ed`, `a3d7236` |
| DK1.6 Mock: `QA_MODE=mock` đọc tệp bằng kết quả của các ví dụ trên, không cần Tesseract. `X-Mock-Scenario` = `attachment_ready` (mặc định) / `attachment_warning` / `attachment_failed`; mã đoạn đổi theo số thứ tự tệp. Với câu hỏi, các kịch bản này như `random`. PRD 10.1 đã liệt kê | `a3d7236`, `b76a583` |

### Số đo trên 39 ảnh (Tesseract 5.5.3 `vie`, máy demo, CPU)
| Biến thể | CER trung bình (nhóm đo, E.3.3) | Giây/trang (trung vị) |
|---|---|---|
| Sạch | 0,038 (0,038) | 0,9 |
| Chất lượng thấp | 0,037 (0,038) | 1,0 |
| Chụp điện thoại | 0,151 (0,161) | 1,1 |

- Cảnh báo: `ID_DOCUMENT` chỉ ở thẻ căn cước giả (3/3), **không** ở S2 và S2_02; `PERSONAL_DATA_LIST` chỉ ở danh sách khách hàng giả (3/3); không có `LAW_TEXT` nào.
- `LOW_CONFIDENCE`: báo ở 3 ảnh xấu của hai mẫu CHAN, và **1 lần báo nhầm** ở ảnh sạch `L6_bai_dang_01` (độ tin cậy 0,8997, sát ngưỡng 0,90). Ngưỡng giữ 0,90, chờ nhóm đo lại trên laptop demo (Q-DK1).
- Ngưỡng CER trong test: sạch ≤ 0,05, chất lượng thấp ≤ 0,05, chụp điện thoại ≤ 0,20.

### DoD DK1
- [x] Tải ảnh / PDF mẫu thử ⇒ `ready` với đoạn đúng trang: 39 ảnh đều `ready`. PDF hợp đồng 2 trang (dựng từ 2 ảnh sạch) ⇒ `pages = 2`, Điều 7 ở `F1.P2.*`.
- [x] Mẫu S2 không báo `ID_DOCUMENT`: cả `S2_cccd_01` và `S2_cccd_02_ngan_hang`, ở 3/3 biến thể.
- [x] Không còn tệp gốc trên đĩa: thư mục tạm riêng trống sau khi đọc 39 ảnh và các PDF.
- [x] Request không tệp giữ nguyên body gửi Ollama: `qa_service`, `lookup_engine`, engine, `retrieval.json` không đổi từ `3fc0172`.
- [x] `ATTACHMENTS_ENABLED=false` ⇒ cả 6 endpoint trả 409, mọi test cũ vẫn qua.

### Kết quả kiểm tra
- `ruff check` + `ruff format --check`: sạch.
- `uv run pytest -m "not integration and not parity"`: **463 passed, 1 skipped**.
- `uv run pytest -m integration` (docker compose, `TESSERACT_CMD`, bộ mẫu): **36 passed**, chạy 2 lần liền.
  - Một lần chạy trước có 3 lỗi: chương trình khác ghi tệp `*.tmp` vào thư mục tạm chung của Windows.
  - Đã sửa test để kiểm trong thư mục tạm riêng.
- `python contract/validate_examples.py .`: **95 payload, 0 lỗi**. `openapi-spec-validator`: OK.
- Parity: không chạy, vì engine không đổi.

### Vấn đề tồn đọng
- `.env` chưa có `TESSERACT_CMD` (người dùng tự thêm).
- `LOW_CONFIDENCE` báo nhầm 1/39 ở ngưỡng 0,90 (Q-DK1 còn mở).
- Chat frontend cần biết:
  - 4 ví dụ mới;
  - `meta.json.attachments` giờ là object có `enabled = true`;
  - 3 kịch bản mock `attachment_*`.
- Chưa build lại image Docker để đo dung lượng (E.11).
- Tiếp theo là DK2 (kiểm tra văn bản). DK2 cần số commit của bộ đọc cụm tham chiếu Ch.10 (mục 3 PRD).

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-12-15 | Ghi chú: Duyệt DK1 phần 2; DK1 đóng (DoD đạt). Tiếp theo DK2, cần số commit bộ đọc cụm tham chiếu Ch.10.

## DK2 — Kiểm tra văn bản (`doc_check`) (2026-12-18) — DoD đạt, đã duyệt
Người dùng chọn bộ đọc cụm tham chiếu Ch.10 = repo nghiên cứu `legal-graphrag_20B`, commit `a09a0c2`, `src/extract_refs.py` ("OK DK2, dùng commit a09a0c2"). Lý do chọn: chạy lại file này trên corpus của app thì dựng ra đúng các cạnh tham chiếu của `data/graph`. Trước khi làm, repo được chuyển lại từ `main` (demo bản cũ ngày 16/12) về `feat/attachments`, và database được nâng lại lên 0006.

### Đã làm
| Việc | Commit |
|---|---|
| DK2.1 Chép nguyên văn `extract_refs.py` → `app/engine/doc_check/refs.py` (sha256 `4e25b10…`), commit riêng | `904b13b` |
| DK2.2 `doc_check.py` + `extra_refs.py`: mỗi cụm tự tìm văn bản của nó; thứ tự xét: hết hiệu lực → có → không tồn tại → ngoài corpus; đối chiếu số tiền / thời hạn; test đơn vị (bộ đọc chép về dựng lại đúng 946 cạnh tham chiếu của đồ thị; "Điều 11 đến Điều 16" ra 6 đích; cụm NĐ 330 đứng sau NĐ 13 không bị gán NĐ 13; mẫu B1) | `ebc78df` |
| DK2.3 Nối vào luồng hỏi đáp: `DOC_CHECK_ENABLED`, `/meta.doc_check`, kiểm tệp trước khi mở stream (quy tắc 23), stage `checking_references`, nội dung văn bản thuần E.5.3, không LLM / hàng đợi / cache, dùng chung bộ đếm rate limit với tra cứu; PRD 10.1 ghi chế độ mock | `08d3af9`, `8dc7db6` |
| Sửa 2 lỗi do test tích hợp bắt được khi database đã có một câu trả lời `doc_check`: (1) lúc khởi động server lấy thời gian cũ để ước lượng hàng đợi cho cả `doc_check` ⇒ `KeyError`, server thật không khởi động được; (2) trang thống kê admin lỗi 500 vì `context` là JSON `null` | `5728e02`, `8994766` |
| DK2.4 Test tích hợp bằng OCR thật trên ảnh B1; dấu ":" ở cuối dòng cũng kết thúc câu (OCR đọc dấu "." sau số tiền thành ":") | `4e1e43a`, `a98e6b9` |
| DK2.4 Ví dụ `assistant_message_doc_check.json` + `meta.json.doc_check` từ lần chạy thật (`QA_MODE=real`, Tesseract, ảnh `B1_qd_xu_phat_01__sach.png`); `API_CONTRACT.md` mục 5.7, 10, 11, dòng lịch sử 2.3.0 (không đổi schema) | `f12bc88` |
| DK2.4 Parity chạy lại; test hồi quy: câu không kèm tệp tới engine y như trước | `e1a018b`, `7240a19` |

### Kết quả trên mẫu B1 (OCR thật, Tesseract 5.5.3)
| Biến thể ảnh | 5 cụm của E.5.2 | Con số 150.000.000 đồng |
|---|---|---|
| Sạch | 5/5 đúng | `mismatch` với `ND330_2026.D53.K3.Pa` (khung 70–100 triệu) |
| Chất lượng thấp | 5/5 đúng | `mismatch` (đúng) |
| Chụp điện thoại | 4/5: OCR đọc "Nghị định sö 330" ⇒ `out_of_corpus` thay vì `not_found` | `mismatch` (đúng) |
- Thêm 1 dòng ngoài E.5.2: "Căn cứ Nghị định số 330/2026/NĐ-CP" ⇒ `ok`. Đây cũng là một căn cứ được viện dẫn trong tệp nên tổng là 6 căn cứ.
- Thời gian kiểm tra một câu: khoảng 3–5 ms (không LLM); nạp corpus 0,05 s lúc khởi động.

### DoD DK2
- [x] Mẫu kiểm tra văn bản ra đúng 6 dòng của E.5.2 (5 căn cứ + 1 con số), cộng thêm dòng "Căn cứ NĐ 330" ở trên.
- [x] `usage.llm_calls = 0`, `generator = extractive`, `citations = []`.
- [x] Parity 50/50 với neo4j và networkx (P1–P4); file kết quả giống từng byte lần chạy Pha A. Báo cáo: `docs/parity/dk2-neo4j.md`, `dk2-networkx.md`.
- [x] `git diff main..HEAD -- backend/app/engine ':!backend/app/engine/doc_check' data/config` rỗng.

### Kết quả kiểm tra
- `ruff check` + `ruff format --check`: sạch. Lưu ý: `app/engine/` bị loại khỏi ruff (engine đóng băng), nên 3 file mới trong `doc_check/` được mình chạy ruff riêng; CI không lint chúng.
- `uv run pytest -m "not integration and not parity"`: **486 passed, 1 skipped** (sau DK1: 463).
- `uv run pytest -m integration` (docker compose, `TESSERACT_CMD`, bộ mẫu): **37 passed**.
- `python contract/validate_examples.py .`: **96 payload, 0 lỗi** (`openapi.yaml` không đổi).
- Log server khi chạy thật: không có chữ của tệp hay nội dung câu hỏi.

### Chỗ tự quyết (PRD chưa ghi rõ)
1. Dòng "Căn cứ Nghị định số 330/2026/NĐ-CP" được báo như một căn cứ `ok` (tổng 6, E.5.2 chỉ liệt kê 5).
2. **Ghép con số với căn cứ:** cùng câu ⇒ cùng đoạn ⇒ nếu vẫn không có căn cứ nào chứa số cùng loại thì lấy căn cứ gần nhất **trước đó trong cùng tệp**. Bước cuối vượt chữ "cùng câu hoặc đoạn" của E.5.1, nhưng cần có nó thì mẫu B1 mới ra `mismatch`: số tiền nằm ở dòng sau Điều 1, cùng đoạn với khoản 9 (không tồn tại).
3. Chỉ xét số tiền / thời hạn trong đoạn có ít nhất một căn cứ (số đứng một mình không được liệt kê).
4. Dấu ":" ở cuối dòng cũng kết thúc câu (vì OCR hay đọc nhầm).
5. Tiêu đề "Điều 1." đứng đầu dòng là điều của chính văn bản trong tệp ⇒ bỏ qua, không báo `unresolved`.
6. Thêm cách đọc "Luật <tên> số N/YYYY/…" (bộ đọc Ch.10 chỉ đọc "Luật số …"), cùng file với khoảng / danh sách Điều.
7. Cùng một căn cứ lặp lại trong **một tệp** chỉ báo 1 lần; khác tệp thì báo riêng.
8. Mã trong ngoặc `[...]` của `content` luôn mở được: `ok` ⇒ đơn vị đó; hết hiệu lực ⇒ điều khoản bãi bỏ; không tồn tại ⇒ Điều gần nhất có thật. Căn cứ cấp văn bản không có mã.
9. Dòng tóm tắt chỉ thêm ", n chưa xác định được văn bản" khi n > 0 (mẫu E.5.3 không có chỗ cho `unresolved`).
10. Văn bản thay thế lấy từ `documents.json` (`replaced_by`); điều khoản bãi bỏ tìm bằng chữ (đơn vị của văn bản thay thế chứa số hiệu + "hết hiệu lực"), không truy vấn đồ thị.
11. Quá 5 tệp ⇒ `422 ATTACHMENT_LIMIT` `per_message` như quy tắc 23 (trước đây model request đổi thành `VALIDATION_ERROR`).
12. Mock: không có kịch bản riêng cho `doc_check`; mock và thật chạy cùng bộ kiểm tra trên `data/corpus`.
13. `doc_check` vẫn chờ engine nạp xong (503 `ENGINE_NOT_READY` trong khoảng 30–40 s đầu ở máy thật), giống câu xã giao.
14. Câu trả lời `doc_check` **được tính** vào thống kê admin (`answered`, `extractive`), không bị loại như câu xã giao.

### Vấn đề tồn đọng
- Ảnh chụp điện thoại: lỗi OCR có thể làm sai kết quả một cụm. Người dùng sửa được bằng trình xem chữ (FDK2).
- Database demo có thêm tài khoản test `dod.dk2_d4cff9` và 1 hội thoại `doc_check` (RUNBOOK mục 4 dọn được tài khoản `dod.*`).
- Chat frontend: FDK2 (`DocCheckCard`, E26) giờ làm được với backend thật và ví dụ `assistant_message_doc_check.json`. `meta.json.doc_check` giờ là object.
- Vẫn còn từ DK1: ngưỡng `LOW_CONFIDENCE` (Q-DK1); dung lượng image Docker.
- Tiếp theo theo PRD: DK4 (đo trên laptop demo + quay video dự phòng).

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-12-20 | Ghi chú: Duyệt DK2 ("duyệt"); giữ cả 14 chỗ tự quyết. DK2 đóng. Tiếp theo FDK2 (chat frontend), rồi DK4.

## DK4 phần 1 — Đo trên laptop demo (2026-12-20) — xong, đã duyệt
Người dùng chọn "OK DK4 phần 1". DK4 được tách 2 phần:
- **Phần 1** (đo) làm ngay, vì chỉ cần backend và bộ ảnh mẫu.
- **Phần 2** (kịch bản và quay video dự phòng) chờ FDK2 phần 2 ở chat frontend (thẻ `DocCheckCard`), vì video phải quay được thẻ đó.

Máy đo là laptop demo, giống lần load test S4.

### Đã làm
| Việc | Commit |
|---|---|
| DK4.1–DK4.3 Script `backend/loadtest/attachments.py`. Script tự chạy API thật và đo 3 thứ: OCR từng ảnh mẫu qua API (39 ảnh × 3 lượt), 20 câu `doc_check` trên ảnh B1, 20 câu tra cứu + 5 câu tình huống khi không có và khi có OCR liên tục. Dùng lại `percentile`, `wait_ready`, `warm_up` của `loadtest/run.py`. Kèm 4 test đơn vị cho phần tổng hợp | `1ee689f` |
| DK4.4 Dung lượng image API. Sửa `.dockerignore`: lần build đầu chép nhầm `data/raw` (143 MB, tài liệu gốc ở máy, app không dùng) vào image | `727ffde` |
| DK4.5 Báo cáo `docs/loadtest/ATTACHMENTS.md` | `eaa428a` |

### Kết quả chính (chi tiết ở `docs/loadtest/ATTACHMENTS.md`)
- OCR mỗi trang ảnh: p50 0,3 s, p95 0,5 s, ở cả 3 biến thể. 117/117 lượt `ready`.
- `doc_check`: server p50 1,6 ms, người dùng chờ p50 46 ms; 0 lần gọi LLM.
- Khi có OCR liên tục (245 tệp), câu tra cứu và tình huống không chậm đi ở mức đo được: truy hồi chậm thêm khoảng 0,03–0,07 s, còn tổng thời gian câu lệch trong mức dao động của LLM.
- Q-DK1 (ngưỡng cảnh báo độ tin cậy thấp):
  - Ở ngưỡng 0,90 có 1 cảnh báo thừa: `L6_bai_dang_01__sach`, độ tin cậy 0,8982.
  - Ngưỡng 0,88 vẫn bắt đủ 3 tệp đọc kém và hết cảnh báo thừa này.
  - Còn 1 tệp đọc kém mà không ngưỡng nào bắt được: B1 chụp điện thoại, độ tin cậy 0,947, CER 0,110.
- Image API: 3,69 GB → 4,50 GB trên ổ đĩa (nén: 778 MB → 1,00 GB). Thư viện Python của phần đọc tệp chiếm khoảng +480 MB, Tesseract khoảng +105 MB.

### Kiểm tra
- `ruff check` + `ruff format --check`: sạch.
- `pytest -m "not integration and not parity"`: **490 passed, 1 skipped**.
- Log server của lần đo (mức INFO) có 0 WARNING/ERROR và không có nội dung câu hỏi.
- Đã xoá 3 tài khoản thử `lt.*` do script tạo. Database còn 10 tài khoản (đã dọn 112 tài khoản thử ngày 2026-12-20 theo yêu cầu).

### Chỗ tự quyết
1. Đo API chạy native, không qua Docker, giống `loadtest/run.py`. Vì vậy OCR trong Docker (Tesseract 5.5.0) chưa đo.
2. Giới hạn số lượt được nâng lên 1000/phút trong lúc đo, vì một tài khoản gửi hết các câu.
3. Image đo dung lượng được build với tên riêng `legalqa-api:dk4-measure`, để không ghi đè image `latest` mà bản demo `main` đang dùng.
4. Mình tự bật Ollama khi người dùng nhắn "chạy đo".

### Vấn đề tồn đọng
- **Q-DK1**: người dùng chọn giữ 0,90 hay hạ xuống 0,88 (`OCR_WARN_CONF`; chỉ đổi giá trị mặc định ở config, contract không đổi).
- Chưa đo: OCR trong Docker, PDF scan nhiều trang, ảnh độ phân giải cao, nhiều người cùng tải tệp.
- DK4 phần 2 chờ FDK2 phần 2.
- Image `legalqa-api:dk4-measure` (4,5 GB): xoá khi xong DK4.

### Sign-off
- Người duyệt: người dùng (xác nhận qua chat, Claude ghi hộ) | Ngày: 2026-12-21 | Ghi chú: Duyệt DK4 phần 1; giữ cả 4 chỗ tự quyết. Q-DK1: người dùng chốt `OCR_WARN_CONF` = 0,70 (2026-12-21, `4e13d74`). Cùng lúc thử ảnh bài đăng Facebook của VIAGS (lưu ngoài git ở `docs/test_images/them/`): độ tin cậy 0,949, không cảnh báo, chữ đọc gần đúng hết; `doc_check` không thấy căn cứ nào (bài không viện dẫn luật).

## DK4 phần 2 — Kịch bản + video dự phòng cho Kiểm tra văn bản (2026-12-21) — xong phần Claude, chờ video + duyệt
Người dùng chọn "OK DK4 phần 2, dùng nhánh style/font, thêm vào .env". Làm trên nhánh `style/font`
(= `feat/attachments` + 10 commit font FT1), để video có giao diện sẽ dùng khi bảo vệ.

### Đã làm
| Việc | Commit |
|---|---|
| `.env` thêm `ATTACHMENTS_ENABLED=true`, `DOC_CHECK_ENABLED=true` (file gitignore, không commit) | — |
| Sửa lỗi chặn OCR trong Docker: `.env` có `TESSERACT_CMD` là đường dẫn Windows, `env_file` chép nguyên vào container Linux. Compose đặt lại `TESSERACT_CMD: ""` cho service `api` (rỗng = dùng `tesseract` trong PATH của image) | `395013e` |
| DK4.6 `docs/ops/DEMO_SCRIPT.md` mục 3b (bước O–S: ảnh B1 → 6 căn cứ, trình xem chữ, mã điều luật, cảnh báo giấy tờ tùy thân; câu nói mẫu; khi lỗi) và mục 7 (video dự phòng: chuẩn bị, cách quay, 5 cảnh) | `a0b4f70`, `a802354` |
| DK4.7 `docs/ops/RUNBOOK.md`: cờ bật tính năng, migration head 0006, 2 dòng kiểm tra (`/meta`, `tesseract --list-langs`), sự cố → video dự phòng / cờ tắt D42, quyền riêng tư của tệp | `a0b4f70` |
| DK4.8 Build lại `legalqa-api` + `legalqa-web` từ `style/font`, chạy thử O, P, S qua nginx (cổng 8090) bằng script tạm (ngoài repo, dùng `Account` của `loadtest/attachments.py`) | — |
| DK4.10 Xoá image `legalqa-api:dk4-measure` và tài khoản thử `lt.dk4.d2f97427` | — |

### Kết quả chạy thử trên Docker (Tesseract 5.5.0 trong image)
| Bước | Kết quả | Thời gian |
|---|---|---|
| O/P `B1_qd_xu_phat_01__sach.png` × 2 | Đúng E.5.2: 6 căn cứ, 4 hợp lệ, 1 hết hiệu lực, 1 không tồn tại (`ND330_2026.D53.K9`, đoạn 4), 150.000.000 đồng không khớp; `llm_calls = 0`; độ tin cậy 0,947, không cảnh báo | đọc 0,58–0,60 s; trả lời 29–45 ms |
| O/P `B1_qd_xu_phat_01__chup_dien_thoai.jpg` × 2 | **Khác mong đợi**: OCR đọc sai cụm "khoản 9 Điều 53" ⇒ `out_of_corpus` thay cho `not_found` (5 dòng còn lại và con số đúng); độ tin cậy 0,949 nên không có cảnh báo `LOW_CONFIDENCE` (khớp ghi chú Q-DK1 ở DK4 phần 1) | đọc 1,13 s (lần đầu) / 0,60 s; trả lời 45–85 ms |
| S `CHAN_giay_to_01__sach.png` | `ID_DOCUMENT`; xoá tệp 204 | đọc 0,25 s |

⇒ Kịch bản và video dùng ảnh **sạch**; ảnh chụp điện thoại chỉ đưa ra nếu hội đồng hỏi (DEMO_SCRIPT 3b).

### Kiểm tra
- `ruff check` + `ruff format --check`: sạch.
- `pytest -m "not integration and not parity"`: **490 passed, 1 skipped**.
- `/health` qua nginx: mọi thành phần `up`; `/meta`: `attachments.enabled`, `doc_check.enabled` đều `true`; migration `0006 (head)`; đồng hồ container lệch < 1 s.
- Log API của lần chạy thử: 195 dòng, toàn INFO, không có nội dung câu hỏi; 5 dòng "Attachment … ready" chỉ có mã tệp, số trang, số ký tự, thời gian.

### Chỗ tự quyết
1. Sửa `docker-compose.yml` (một dòng, `fix:`) thay vì bảo người dùng xoá `TESSERACT_CMD` khỏi `.env`: `.env` vẫn đúng cho API native.
2. Chạy thử bằng API (script) thay vì bấm trên giao diện; phần giao diện (thẻ kết quả, trình xem, hộp thoại) đã có E2E E23–E31 ở chat frontend. Lần bấm thật là lúc người dùng tập + quay video.
3. Đổi ảnh của bước O từ bản chụp điện thoại sang bản sạch sau khi thấy kết quả khác.
4. Không tự quay video: quay bằng Playwright cần sửa `frontend/` (việc của chat frontend).

### Vấn đề tồn đọng
- **DK4.9 video**: người dùng quay theo DEMO_SCRIPT mục 7, lưu ngoài git (`runs/video/`). DK4 đóng khi có video.
- Image `latest` giờ là bản `style/font` (có tính năng đính kèm). Muốn chạy lại bản `main` phải build lại từ `main`.
- Chưa đo: PDF scan nhiều trang trong Docker, nhiều người cùng tải tệp (như DK4 phần 1).

### Sign-off
- Người duyệt: | Ngày: | Ghi chú:

## Chuẩn bị demo — nghiệm thu câu hỏi thực tế (2026-12-21) — ngoài session PRD
Người dùng: "làm việc chuẩn bị demo trước" (việc 4a–4c của danh sách 2026-11-21). Chỉ tài liệu, không đổi code.

### Đã làm
| Việc | Commit |
|---|---|
| 4c Thử 5 câu gõ **không dấu** (N010, N060, N023, L11, L07) trên Docker qua nginx: **0/5 đúng** (3 từ chối, 1 nói "không có quy định", 1 trích nguyên văn sai chủ đề); cùng câu có dấu đều đúng. Kết quả `runs/khong_dau_21-12.json` (gitignore); đã xoá tài khoản thử | (commit này) |
| 4b `docs/eval/NGHIEM_THU_CAU_HOI_THUC_TE.md`: 3 lần chạy (R 21/11, L 21/11, K 21/12), kiểu lỗi, nguyên nhân, lời dặn, hướng sửa | (commit này) |
| 4a `docs/ops/DEMO_SCRIPT.md` mục 5: 2 dòng "Hội đồng tự gõ câu hỏi" (gõ có dấu, một khái niệm mỗi lần, hỏi về quy định) và "Câu gõ không dấu bị từ chối" | (commit này) |

### Vấn đề tồn đọng
- Cột "Bạn chấm" trong `runs/real_test_qa.xlsx` và `runs/real_test_luat.xlsx` còn trống.

### Đề xuất (ngoài PRD, chưa làm)
- 4 mức sửa ở `docs/eval/NGHIEM_THU_CAU_HOI_THUC_TE.md` mục 5 (gợi ý / cảnh báo câu không dấu ở frontend; nút "Hỏi từng khái niệm"; tách câu nhiều khái niệm; khôi phục dấu). Làm sau buổi bảo vệ; mức 3–4 cần chạy lại parity.
