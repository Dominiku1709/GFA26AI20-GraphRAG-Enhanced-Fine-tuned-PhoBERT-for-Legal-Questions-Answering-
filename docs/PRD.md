# PRD — GraphRAG-PhoBERT-LegalQA App · Backend

| Mục | Giá trị |
|---|---|
| Phiên bản | 2.0 (viết lại, chỉ tập trung vào repo app) |
| Ngày | 2026-11-06 |
| Trạng thái | Sẵn sàng triển khai S0 |
| Phạm vi tài liệu | Phần `backend/` của repo `graphrag-phobert-legalqa-app`. Frontend có đặc tả riêng |
| Thứ tự ưu tiên khi mâu thuẫn | `contract/openapi.yaml` (API) → tài liệu này → `CLAUDE.md` (quy trình làm việc) |
| Người đọc | Claude Code + nhóm phát triển |

> Mọi session phải đọc `CLAUDE.md` và mục 13 trước khi viết code. Repo này **không import, không gọi, không phụ thuộc** bất kỳ repo nào khác; mọi thứ bên ngoài đi vào qua các đầu vào ở mục 3.

---

## 1. Sản phẩm

Backend HTTP phục vụ hệ thống hỏi đáp pháp luật về **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15**, **Luật An ninh mạng 116/2025/QH15** và các văn bản hướng dẫn (corpus cố định, mốc 13/09/2026). Mỗi câu hỏi đi qua một **engine đã đóng băng**: phân tích câu hỏi → truy hồi tầng 1 RRF(BM25 + PhoBERT F1-D2-s42) → mở rộng theo đồ thị tri thức (GraphRAG) → sinh câu trả lời bằng Qwen3.5-4B (Ollama) → kiểm tra trích dẫn → sinh lại một lần hoặc trích nguyên văn. Backend bọc engine đó thành dịch vụ nhiều người dùng, lưu trữ bằng cơ sở dữ liệu thật, theo đúng API contract.

### 1.1 Mục tiêu
| ID | Mục tiêu | Đo bằng |
|---|---|---|
| G1 | API đúng `contract/openapi.yaml` v1.1.0 | Test hợp đồng pass; CI xanh |
| G2 | Dữ liệu trong cơ sở dữ liệu thật: PostgreSQL + pgvector (vector, hội thoại, phản hồi, nhật ký) và Neo4j (đồ thị) | Lúc chạy không đọc file `faiss.index` |
| G3 | **Câu trả lời trùng engine đã đóng băng** — đổi hạ tầng không được đổi kết quả | Parity 50/50 câu (mục 12.2) |
| G4 | Phục vụ nhiều người dùng có kiểm soát: hàng đợi, cache, rate limit, báo bận | Load test có p50/p95 (mục 12.4) |
| G5 | Quyền riêng tư: không tài khoản người dùng, không lưu IP, che PII trước khi ghi | Unit test `privacy`; rà schema DB |

### 1.2 Không phải mục tiêu
- Không cải thiện độ chính xác, không train lại, không đổi tham số truy hồi, prompt, model.
- Không viết frontend trong các session S0–S4.
- Không triển khai cloud; đích chạy là **máy demo** (mục 11.4).

### 1.3 Use case
| UC | Mô tả |
|---|---|
| UC1 | Frontend sinh `client_id` (UUID v4) → tạo hội thoại |
| UC2 | Gửi câu hỏi → nhận tiến trình qua SSE (kể cả vị trí và thời gian chờ khi xếp hàng) → nhận câu trả lời **đã qua kiểm tra trích dẫn** + danh sách căn cứ |
| UC3 | Bấm căn cứ → xem nguyên văn Điều/Khoản/Điểm, văn bản nguồn, hiệu lực |
| UC4 | Đặt / bỏ 👍👎 kèm ghi chú |
| UC5 | Xem lại, đổi tên, xoá hội thoại của mình; lấy lại câu trả lời khi rớt mạng |
| UC6 | Chọn bộ sinh `llm` hoặc `extractive` (không cần GPU) |
| UC7 | Bật chế độ gỡ lỗi: ngữ cảnh, lý do GraphRAG kéo đoạn vào, kết quả kiểm tra, bản nháp đầu, token, thời gian |
| UC8 | Admin đăng nhập → xem phản hồi và thống kê vận hành |

---

## 2. Phạm vi

### 2.1 Trong phạm vi
- 18 endpoint theo contract: hệ thống (`/health`, `/meta`), văn bản (`/documents`, `/units/{id}`), hội thoại, tin nhắn (SSE + JSON, lấy lại một tin nhắn), phản hồi, admin chỉ đọc (đăng nhập, phản hồi, thống kê).
- Engine: port 12 module đã đóng băng vào `backend/app/engine/` (mục 8).
- Hạ tầng: PostgreSQL + pgvector, Neo4j, Redis (cache + rate limit), Ollama native.
- Script: kiểm đầu vào, chuyển vector vào pgvector, nạp đồ thị, parity, tạo hash mật khẩu admin, xoá nhật ký hết hạn.
- Test: unit, api, hợp đồng, integration, parity, load.

### 2.2 Ngoài phạm vi
| Hạng mục | Lý do |
|---|---|
| OCR / hỏi trên tài liệu người dùng tải lên | Cần index tức thời + cập nhật đồ thị; vượt thiết kế corpus cố định |
| Hội thoại nhiều lượt (viết lại câu hỏi theo ngữ cảnh) | Engine là single-turn; lịch sử chỉ để lưu và hiển thị |
| Tài khoản người dùng cuối | Người dùng ẩn danh; chỉ admin đăng nhập |
| Semantic cache | Câu gần nghĩa có thể khác mức phạt → chỉ exact cache |
| Cập nhật corpus | Corpus cố định |
| Lọc mã trích dẫn thừa, reranker, mọi "cải tiến" engine | Làm câu trả lời khác engine đã đóng băng (D20) |
| Độ tin cậy câu trả lời (`confidence`) | Chờ quyết định, dự kiến contract v1.2.0 |

---

## 3. Đầu vào có sẵn (nhóm cung cấp, không phải việc của Claude Code)

| Đầu vào | Vị trí trong repo | Cần từ | Trong git? | Cách kiểm |
|---|---|---|---|---|
| API contract v1.1.0 | `contract/` | S0 | Có | `python contract/validate_examples.py .` |
| Corpus | `data/corpus/units.jsonl`, `documents.json` | S1 | Có | `data/CHECKSUMS.sha256` |
| Đồ thị | `data/graph/nodes.csv`, `edges.csv` (giữ nguyên CRLF) | S1 | Có | `data/CHECKSUMS.sha256` |
| Tham số truy hồi đóng băng | `data/config/retrieval.json` | S1 | Có | `data/CHECKSUMS.sha256` |
| Danh sách checksum dữ liệu | `data/CHECKSUMS.sha256` (định dạng `sha256sum`) | S1 | Có | nhóm tạo từ bản đóng băng |
| Mã nguồn engine đóng băng | 12 file + `load_neo4j.py`, chép nguyên văn vào `backend/app/engine/` thành **một commit riêng** `chore(engine): vendor frozen engine source` | S1 | Có | so diff với commit đó |
| Trọng số PhoBERT F1-D2-s42 | `artifacts/models/F1-D2-s42/` | S1 | Không | `artifacts/manifest.json` |
| Chỉ mục FAISS + metadata | `artifacts/index/F1-D2-s42/faiss.index`, `meta.json` | S1 (chỉ để chuyển vào pgvector) | Không | `artifacts/manifest.json` |
| Bộ câu hỏi parity | `backend/tests/parity/qa_dev.jsonl` (50 câu) | S1 | Có | 50 dòng |
| Kết quả tham chiếu parity | `backend/tests/parity/reference_dev50.jsonl` (đặc tả ở 12.2) | S1 | Có | 50 dòng, đủ trường |
| Ollama + model | Ollama **0.40.6** native, `qwen3.5:4b` digest **d8b0f5e9760c** | S2 | — | `ollama --version`, `ollama list` |

Thiếu đầu vào nào ⇒ Claude Code **dừng và báo**, không tự tạo thay thế, không lấy dữ liệu từ nơi khác.
**Cấm tuyệt đối:** đọc, tạo, chép bất kỳ file `qa_test*` nào.

---

## 4. Các quyết định đã chốt

| ID | Quyết định | Lý do |
|---|---|---|
| D1 | Repo app độc lập; engine được chép vào (vendored), không import từ ngoài | Repo sạch, tự chạy được |
| D2 | **PostgreSQL + pgvector** thay FAISS; tìm **exact** (không tạo index HNSW/IVFFlat) | FAISS gốc là `IndexFlatIP` (exact); 4.056 vector quét toàn bộ vẫn nhanh; giữ đúng kết quả |
| D3 | **Neo4j** cho đồ thị; giữ `networkx` làm cấu hình dự phòng (`GRAPH_BACKEND`) | Truy vấn nhiều bước; dự phòng khi Neo4j chậm/lệch |
| D4 | **Single-turn**; lịch sử chỉ để lưu và hiển thị | Đúng hành vi engine |
| D5 | Không OCR | Mục 2.2 |
| D6 | **Ollama native trên Windows**; Docker chỉ cho postgres / neo4j / redis (api tuỳ chọn) | Giữ đúng phiên bản + digest đã kiểm; tránh GPU passthrough WSL2 |
| D7 | Port engine **không đổi logic**, kiểm bằng parity | G3 |
| D8 | Monorepo `backend/` + `frontend/`, chung `docker-compose.yml` | Demo một lệnh |
| D9 | Code + JSON API tiếng Anh; nội dung cho người đọc tiếng Việt | Contract |
| D10 | Artifacts nặng không vào git; có `artifacts/manifest.json` + sha256 | Repo nhẹ, tái lập được |
| D11 | Tooling: uv, ruff, pre-commit, pytest, GitHub Actions | Chuẩn hoá môi trường |
| D12 | Phần hiệu lực văn bản còn sót trong engine (`valid_at`, `effective_note`, lỗi E3) **giữ nguyên khi port**; quyết định giữ/xoá sau parity lần 1 (Q2) | Không trộn port với đổi hành vi |
| D13 | **Không stream token thô** của LLM; câu trả lời gửi một lần **sau** kiểm tra trích dẫn | Không lộ bản nháp chưa kiểm chứng |
| D14 | Contract-first: `contract/openapi.yaml` là nguồn chuẩn; S0 hiện thực + mock | Frontend làm song song |
| D15 | SSE: `POST` trả stream trực tiếp; rớt mạng thì `GET /conversations/{id}/messages/{mid}` | Không phải giữ job phía server |
| D16 | Admin chỉ đọc: tài khoản trong `.env` (`ADMIN_ACCOUNTS`, hash argon2), JWT 8 giờ | Người dùng cuối vẫn ẩn danh |
| D17 | Enum API tiếng Anh; `check` có `refused` / `partial_refusal` / `self_written_refusal`; cảnh báo hệ thống tên `system_warnings` | Contract |
| D18 | Tin nhắn trả lời có `state` `pending` / `completed` / `failed`, tạo ngay khi bắt đầu xử lý | Khôi phục khi rớt mạng |
| D19 | Frontend sinh type từ `openapi.yaml` | Lệch contract lộ ra lúc build |
| D20 | Không tự lọc mã trích dẫn thừa hay sửa câu trả lời của engine | G3 |

---

## 5. Kiến trúc

### 5.1 Tổng quan
```
Frontend (frontend/)
     │  HTTP JSON  +  SSE (fetch streaming)
     ▼
FastAPI (backend/app)
  api/v1 → services → repositories / engine
     │          │             ├──► PostgreSQL + pgvector  (conversations, messages, feedback, passages vector(768))
     │          │             └──► Neo4j                  (đồ thị tri thức)
     │          ├──► Redis   (exact cache, rate limit)
     │          └──► Ollama native trên máy (qwen3.5:4b)  localhost / host.docker.internal
```

### 5.2 Luồng một câu hỏi
```
POST /conversations/{id}/messages
 → validate (rỗng? > 1000 ký tự?) → rate limit (Redis, theo X-Client-Id)
 → lưu tin nhắn user (đã che PII) + tạo tin nhắn assistant state=pending → SSE message.created
 → tra cache (Redis)
     ├─ hit : điền kết quả cache vào tin nhắn assistant (cache_hit = true)
     └─ miss: vào hàng đợi (semaphore) — đầy → 503 BUSY (trước khi mở stream)
              ├─ khi chờ: SSE status queued {queue_position, eta_seconds}, heartbeat ": ping" 15 s
              └─ engine.answer() trong worker thread; on_stage → SSE status
 → cập nhật assistant state=completed (hoặc failed + error) → set cache (nếu đủ điều kiện)
 → SSE answer → done        (chi tiết: contract/API_CONTRACT.md mục 4)
```
Client ngắt kết nối ở bất kỳ bước nào: xử lý vẫn chạy xong và lưu.

### 5.3 Phân lớp
| Lớp | Thư mục | Được gọi bởi | Không được |
|---|---|---|---|
| API | `app/api/v1` | client | chứa logic nghiệp vụ, gọi DB trực tiếp |
| Schemas | `app/schemas` | api, services | import ORM |
| Services | `app/services` | api | viết SQL / Cypher |
| Repositories | `app/repositories` | services, engine (vector) | chứa logic nghiệp vụ |
| DB (ORM) | `app/db` | repositories | — |
| Engine | `app/engine` | services | biết về HTTP, FastAPI, Redis, DB phiên làm việc |
| Core | `app/core` | mọi lớp | import ngược các lớp trên |

---

## 6. Tech stack

**Chính sách version**
- Nhóm *engine* (ảnh hưởng kết quả): **pin đúng** như bảng dưới.
- Nhóm *serving / tooling*: `uv add` lấy bản ổn định mới nhất **tại S0**; `uv.lock` cố định lại.
- **Không tự bịa version.** Tag Docker image và version GitHub Action phải kiểm trên Docker Hub / GitHub trước khi ghi.

| Lớp | Công nghệ | Version |
|---|---|---|
| Ngôn ngữ | Python | 3.13 |
| Engine | torch 2.9.1 · transformers 5.16.1 · sentence-transformers 5.7.0 · numpy 2.5.3 · rank-bm25 0.2.2 · pyvi 0.1.1 · networkx 3.7 · neo4j 6.4.1 | **pin cứng** |
| Web | FastAPI, Uvicorn, sse-starlette | uv chọn ở S0 |
| Config / validation | Pydantic v2, pydantic-settings | uv chọn ở S0 |
| DB | SQLAlchemy 2.x (async) + asyncpg, Alembic, pgvector (gói Python) | uv chọn ở S0 |
| Cache / rate limit | redis (`redis.asyncio`), slowapi | uv chọn ở S0 |
| Admin | argon2-cffi, PyJWT | uv chọn ở S0 |
| HTTP client (Ollama) | httpx | uv chọn ở S0 |
| Test | pytest, pytest-asyncio, httpx, jsonschema, pyyaml, rfc3339-validator; Locust (nhóm `loadtest`) | uv chọn ở S0 |
| Lint / format | ruff, pre-commit | uv chọn ở S0 |
| Chỉ cho script chuyển vector | faiss-cpu 1.15.1 (nhóm `migrate`, không vào runtime) | pin cứng |
| Hạ tầng | PostgreSQL + pgvector (image `pgvector/pgvector`), Neo4j Community, Redis | tag kiểm ở S1 |
| LLM | Ollama 0.40.6, `qwen3.5:4b`, digest d8b0f5e9760c | cố định |

Nhóm dependency trong `pyproject.toml`: runtime, `dev`, `loadtest`, `migrate`.

---

## 7. Cấu trúc repo

```
graphrag-phobert-legalqa-app/
├── CLAUDE.md                     # quy trình làm việc cho Claude Code
├── README.md
├── contract/                     # API contract — nguồn chuẩn (openapi.yaml, API_CONTRACT.md, examples/, validate_examples.py)
├── docs/
│   ├── PRD.md                    # tài liệu này
│   ├── SESSION_LOG.md            # nhật ký + sign-off từng session
│   ├── parity/                   # báo cáo parity (S1)
│   ├── loadtest/                 # báo cáo load test (S4)
│   └── ops/                      # truy vấn SQL vận hành, hướng dẫn xử lý sự cố
├── backend/
│   ├── pyproject.toml, uv.lock
│   ├── alembic.ini, alembic/versions/
│   ├── app/
│   │   ├── main.py               # create_app(), lifespan: nạp engine một lần, kiểm toàn vẹn
│   │   ├── core/                 # config.py, errors.py, logging.py, privacy.py, integrity.py
│   │   ├── api/v1/               # router.py, system.py, documents.py, conversations.py, messages.py, feedback.py, admin.py
│   │   ├── schemas/              # khớp contract: system.py, document.py, conversation.py, message.py, feedback.py, admin.py, events.py, error.py
│   │   ├── db/                   # base.py, session.py, models.py   (ORM — không phải model ML)
│   │   ├── repositories/         # conversation_repo.py, message_repo.py, feedback_repo.py, vector_store.py
│   │   ├── services/             # qa_service.py, queue.py, cache_service.py, rate_limit.py, mock_engine.py, admin_auth.py, stats_service.py
│   │   └── engine/               # engine đã port (mục 8)
│   ├── scripts/                  # verify_inputs.py, migrate_vectors.py, load_graph.py, parity_check.py, hash_password.py, purge_logs.py
│   ├── tests/
│   │   ├── unit/  api/  contract/  integration/
│   │   └── parity/               # qa_dev.jsonl, reference_dev50.jsonl (đầu vào, mục 3)
│   └── loadtest/locustfile.py
├── data/                         # nhỏ, trong git; CHECKSUMS.sha256
├── artifacts/                    # KHÔNG vào git (trừ manifest.json, README.md)
├── frontend/
├── docker-compose.yml
├── init_dirs.ps1  init_dirs.sh
├── .env.example  .gitignore  .gitattributes  .editorconfig  .pre-commit-config.yaml
└── .github/workflows/ci.yml
```

---

## 8. Engine

### 8.1 Module
| File gốc (đã đóng băng) | Sau Pha B (`app/engine/`) | Ghi chú |
|---|---|---|
| `pipeline.py` | `pipeline.py` (`LegalQA`) | bỏ ghi log ra file, bỏ `sys.path` hack |
| `retrievers.py` | `retrieval.py` | chỉ giữ `BM25Retriever`, `DenseRetriever`, `rrf`; bỏ TF-IDF/LSA |
| `build_index.py` | thay bằng `repositories/vector_store.py` (`PgVectorIndex`) | cùng chữ ký `.search(qvec, k)` |
| `graph_api.py` | `graph_store.py` (`NxGraph`, `Neo4jGraph`) | |
| `graph_retrieval.py` | `graph_retrieval.py` | |
| `query_preprocess.py` | `query_analysis.py` | |
| `ner_rules.py` | `ner_rules.py` | bỏ phần `__main__` ghi file |
| `text_norm.py` | `text_norm.py` | chỉ giữ nhánh pyvi |
| `passages.py` | `passages.py` | |
| `answer_gen.py` | `generation.py` | giữ `PROMPT_VERSION = "v2"`, prompt nguyên văn |
| `citation_check.py` | `citation_check.py` | |
| `llm_backends.py` | `llm_client.py` | **chỉ Ollama**, `httpx.Client` đồng bộ (chạy trong worker thread) |
| `load_neo4j.py` | `scripts/load_graph.py` | script, không thuộc engine |

Logic còn giá trị của bản demo cũ (che PII, fallback khi Ollama tắt, giới hạn 1.000 ký tự) viết lại trong `core/privacy.py` và `services/qa_service.py`.

### 8.2 Port hai pha
- **Pha A (verbatim)**: từ commit vendored, chỉ sửa: đường dẫn → `Settings`; import tương đối; FAISS → `PgVectorIndex`; thay đổi giao diện ở 8.3. → **Parity lần 1**.
- **Pha B (clean)**: đổi tên file/hàm/biến sang tiếng Anh, xoá code chết, thêm type hint/docstring. **Không đổi thuật toán, hằng số, prompt, regex.** → **Parity lần 2**. Mỗi pha là commit riêng.
- Thiếu thời gian: dừng ở Pha A, ánh xạ tên ở lớp `schemas` (`contract/API_CONTRACT.md` mục 9).

### 8.3 Thay đổi giao diện được phép (không đổi kết quả)
1. `answer(question, *, generator: Literal["llm","extractive"], today: date | None = None, on_stage: Callable[[str], None] | None = None)`
   - `generator` là **tham số**, không đọc từ cấu hình dùng chung (tránh request này đổi bộ sinh của request khác).
   - `today` truyền xuống phân tích câu hỏi (mặc định hôm nay) để parity tái lập được.
   - `on_stage` gọi tại `analyzing`, `retrieving`, `expanding_graph` (trong `build_context`, trước khi mở rộng đồ thị), `generating`, `verifying`, `regenerating`, `fallback`.
2. `LegalQA` sau khi khởi tạo là **chỉ đọc**; trạng thái theo request nằm trong biến cục bộ; cache dùng chung (vd `_status_t`) phải an toàn đa luồng.
3. Mọi đường dẫn và URL đọc từ `Settings`.
4. Trả thêm dữ liệu cần cho contract mà không đổi kết quả: ngữ cảnh kèm `ly_do`, bản nháp đầu + kết quả kiểm tra, token theo từng lần gọi.

### 8.4 Thay đổi bị cấm
Đổi tham số truy hồi, prompt, regex, ngưỡng, thứ tự xử lý, logic kiểm tra trích dẫn / sinh lại / dự phòng; "tối ưu" thuật toán; thêm reranker hay bước lọc; đổi model.

### 8.5 Cấu hình đóng băng
| Tham số | Giá trị |
|---|---|
| Tầng 1 | RRF(BM25, PhoBERT F1-D2-s42): `rrf_k=10`, `rrf_n=50`, `rrf_w=2.0` (trọng số phía vector) |
| BM25 | `k1=0.9`, `b=0.3` |
| Dense | F1-D2-s42, dim 768, `max_seq_length=256`, tách từ pyvi trước khi encode, chuẩn hoá L2, **chạy trên CPU** |
| Ngữ cảnh | `m=5` đoạn tầng 1 + tối đa `e=3` đoạn mở rộng đồ thị, `n_seed=3` |
| Lọc hiệu lực | `only_valid=True` |
| Sinh lại | tối đa 2 lần gọi LLM, sau đó trích nguyên văn |
| LLM | `qwen3.5:4b`, `temperature=0`, `seed=42`, `num_ctx=8192`, `think=false`, `presence_penalty=0`, `frequency_penalty=0`, `repeat_penalty=1.0`, `num_predict=600`, prompt v2 |
| `prompt_sha` / `config_version` | `b1907aa72cee` / `b4c24a0975c8` (công thức: contract mục 8.6) |
| `keep_alive` | `30m` khi phục vụ; `0` khi chạy parity nhánh LLM (12.2) |
| Giới hạn câu hỏi | 1.000 ký tự |
| Corpus | 4.487 đơn vị → 4.056 đoạn; 16 văn bản = 12 đang hiệu lực + 4 lịch sử (chỉ metadata) |

### 8.6 Artifacts
`scripts/verify_inputs.py`: kiểm `data/` theo `data/CHECKSUMS.sha256`, kiểm `artifacts/` theo `artifacts/manifest.json` (`--write` để tạo manifest lần đầu), kiểm có đủ file đầu vào parity. Lúc khởi động app chạy bản kiểm nhanh (tồn tại + kích thước); thiếu ⇒ dừng với thông báo nêu rõ file nào.

---

## 9. Mô hình dữ liệu

### 9.1 PostgreSQL
```
conversations
  id            uuid PK default gen_random_uuid()
  client_id     uuid NOT NULL, INDEX
  title         text NULL       -- 60 ký tự đầu của câu hỏi đầu tiên (đã che PII)
  created_at    timestamptz default now()
  updated_at    timestamptz default now()
  deleted_at    timestamptz NULL -- xoá mềm; purge_logs.py xoá cứng

messages
  id                uuid PK
  conversation_id   uuid FK → conversations ON DELETE CASCADE, INDEX
  role              text CHECK (role IN ('user','assistant'))
  content           text NULL     -- đã che PII; NULL khi assistant chưa completed
  reply_to          uuid FK → messages NULL
  -- chỉ assistant:
  state             text CHECK (state IN ('pending','completed','failed'))
  status            text NULL CHECK (status IN ('answered','fallback','refused'))
  generator         text NULL CHECK (generator IN ('llm','extractive'))
  citations         jsonb         -- [Citation]
  check_result      jsonb NULL    -- CitationCheck
  context           jsonb NULL    -- [ContextItem]
  analysis          jsonb NULL    -- QuestionAnalysis
  first_draft       jsonb NULL    -- DraftCheck
  system_warnings   jsonb         -- [SystemWarning]
  effective_note    text
  partial_refusal   boolean
  as_of             date NULL
  error             jsonb NULL    -- MessageError khi failed
  tries             smallint NULL
  fallback          boolean NULL
  cache_hit         boolean
  usage_model       text NULL
  prompt_tokens     integer NULL
  completion_tokens integer NULL
  llm_calls         smallint NULL
  ms_queue_wait     real NULL
  ms_retrieval      real NULL
  ms_total          real NULL
  config_version    text
  created_at        timestamptz default now()
  completed_at      timestamptz NULL

feedback
  message_id   uuid PK FK → messages ON DELETE CASCADE   -- 1 phản hồi / câu trả lời
  score        smallint CHECK (score IN (-1, 1))
  note         text NULL       -- đã che PII
  created_at   timestamptz default now()
  updated_at   timestamptz default now()

passages
  id         text PK           -- vd L91_2025.D23.K1
  ordinal    integer UNIQUE    -- vị trí trong meta.json["ids"] (phá hoà điểm giống FAISS)
  doc_id     text INDEX
  status     text
  embedding  vector(768) NOT NULL
  -- KHÔNG tạo index ANN: exact search
```
Truy vấn vector: `SELECT id, -(embedding <#> :q) AS score FROM passages ORDER BY embedding <#> :q, ordinal LIMIT :k` (vector đã chuẩn hoá ⇒ inner product = cosine). `PgVectorIndex.search` **không lọc hiệu lực** (engine tự lọc).

Không lưu: IP, user agent, tên, email. `client_id` là UUID ngẫu nhiên do frontend sinh.

### 9.2 Neo4j
- Nạp `data/graph/nodes.csv`, `edges.csv` bằng `scripts/load_graph.py` (batch UNWIND/MERGE, idempotent, `--dry-run`, `--wipe`, constraints).
- Sau khi nạp: số node / cạnh theo nhãn khớp CSV.

### 9.3 Redis
| Key | Giá trị | TTL |
|---|---|---|
| `qa:{config_version}:{generator}:{sha256(normalized_question)}` | JSON phần nội dung câu trả lời (không gồm id, thời điểm, feedback) | 7 ngày |
| rate limit câu hỏi | bộ đếm theo `X-Client-Id` | 60 giây |
| rate limit đăng nhập admin | bộ đếm theo username | 60 giây |

`normalized_question` = kết quả chuẩn hoá của engine (`text_norm`). Không cache khi `state = failed` hoặc có `system_warnings`. Redis tắt ⇒ chạy không cache, `/health` báo `degraded`.

---

## 10. API

**Nguồn chuẩn: `contract/openapi.yaml` v1.1.0.** Hướng dẫn, luồng SSE, quy tắc backend (mục 8 của nó), ánh xạ tên engine → API (mục 9 của nó): `contract/API_CONTRACT.md`. Ví dụ đã kiểm: `contract/examples/`. **Khi khác nhau, contract thắng.**

| Nhóm | Endpoint |
|---|---|
| Hệ thống | `GET /health`, `GET /meta` |
| Văn bản | `GET /documents`, `GET /units/{unit_id}` |
| Hội thoại (`X-Client-Id`) | `POST /conversations`, `GET /conversations`, `GET` / `PATCH` / `DELETE /conversations/{id}` |
| Tin nhắn (`X-Client-Id`) | `GET` / `POST /conversations/{id}/messages`, `GET /conversations/{id}/messages/{mid}` |
| Phản hồi (`X-Client-Id`) | `PUT` / `DELETE /messages/{mid}/feedback` |
| Admin (Bearer JWT) | `POST /admin/login`, `GET /admin/me`, `GET /admin/feedback`, `GET /admin/stats` |

### 10.1 Chế độ mock
`QA_MODE=mock` ⇒ không nạp model, không cần Postgres/Neo4j/Redis/Ollama; `mock_engine.py` trả câu trả lời từ `contract/examples/assistant_message_*.json`, độ trễ giả 1–3 giây, phát đủ sự kiện SSE như `contract/examples/sse_*.txt`; hội thoại/tin nhắn lưu in-memory. Dùng cho frontend và test trong CI.

**Chọn kịch bản (chỉ khi `APP_ENV=dev` và `QA_MODE=mock`)**: header `X-Mock-Scenario` hoặc biến `MOCK_SCENARIO` ∈ `answered` · `fallback` · `refused` · `partial_refusal` · `llm_unavailable` · `failed` · `busy` (503 `BUSY`) · `queued` (2 sự kiện `queued` kèm `eta_seconds` rồi chạy) · `random` (mặc định). Header này **không có trong contract**: đọc bằng middleware, **không** khai báo làm tham số endpoint (để `/openapi.json` khớp contract); `APP_ENV=dev` thì thêm vào CORS allow-headers; `APP_ENV=demo` ⇒ bỏ qua.

### 10.2 Admin
- `ADMIN_ACCOUNTS` trong `.env`: `username:argon2_hash` cách nhau bằng dấu phẩy (username không phải email); `scripts/hash_password.py` tạo hash (nhập mật khẩu không hiện trên màn hình).
- JWT HS256 ký bằng `ADMIN_JWT_SECRET`, hết hạn `ADMIN_TOKEN_TTL_HOURS` (8); `/admin/login` giới hạn `ADMIN_LOGIN_RATE_LIMIT` (5/phút).
- Admin chỉ đọc; không bao giờ trả `client_id`.

---

## 11. Yêu cầu phi chức năng

### 11.1 Quyền riêng tư
- Che email, số điện thoại, số CCCD/CMND **trước khi ghi** (không che số hiệu văn bản và số tiền); unit test cả hai chiều.
- Không lưu IP; log ứng dụng không in nội dung câu hỏi ở mức INFO.
- `LOG_RETENTION_UNTIL=2026-12-31`; `scripts/purge_logs.py` xoá cứng hội thoại/tin nhắn/phản hồi sau mốc và bản ghi đã xoá mềm.

### 11.2 Đồng thời và hiệu năng
- Máy demo: Windows 11, RTX 4050 Laptop 6 GB VRAM ⇒ LLM xử lý **một câu tại một thời điểm** (`OLLAMA_NUM_PARALLEL=1`).
- `QA_MAX_CONCURRENCY=1`, `QA_MAX_QUEUE=8`; vượt ⇒ 503 `BUSY` + `Retry-After`. "Nhiều người dùng" = hàng đợi + cache + từ chối sớm, **không** phải sinh song song.
- PhoBERT chạy CPU; engine nạp một lần trong lifespan; `/health` báo `engine: loading` tới khi xong (khi đó gửi câu hỏi ⇒ 503 `ENGINE_NOT_READY`).
- Thời gian tham khảo đo trước đây (GPU T4, `keep_alive=0`): trung bình 14,2 s, p95 29,7 s, ~1.617 token/câu; truy hồi < 50 ms. Không có SLA; số thật đo ở S4.

### 11.3 Tính tái lập
- `keep_alive=30m` khi phục vụ nhanh hơn nhưng Ollama dùng lại bộ nhớ đệm prompt nên câu trả lời LLM có thể khác lần chạy `keep_alive=0`; parity nhánh LLM luôn chạy với `0`.
- `config_version` lưu kèm mỗi câu trả lời và nằm trong cache key; kiểm `prompt_sha` / `config_version` lúc khởi động (`core/integrity.py`), lệch ⇒ log WARNING nêu rõ.

### 11.4 Môi trường chạy
- Docker Desktop (WSL2) cho postgres / neo4j / redis; Neo4j giới hạn heap (~1 GB).
- Phát triển: `uv run uvicorn app.main:app --reload`; demo: profile `app` trong compose (tuỳ chọn).
- `OLLAMA_BASE_URL` = `http://localhost:11434` (native) hoặc `http://host.docker.internal:11434` (trong container).
- Code dùng `pathlib`, không giả định shell Unix; xuống dòng LF (trừ `data/**` giữ nguyên byte).

### 11.5 Quan sát
- Log JSON có `request_id` (header `X-Request-Id`, tự sinh nếu thiếu).
- Token, thời gian, số lần gọi LLM lưu theo từng câu trả lời; truy vấn mẫu trong `docs/ops/queries.sql`.

---

## 12. Kiểm thử

### 12.1 Mức test
| Loại | Phạm vi | CI? |
|---|---|---|
| unit | privacy, ánh xạ schema, cache key, rate limit, `rrf`, `PgVectorIndex` với vector giả, công thức `eta_seconds` / `config_version` | Có |
| api | mọi endpoint ở `QA_MODE=mock`, mọi kịch bản mock, mã lỗi | Có |
| contract | `/openapi.json` khớp `contract/openapi.yaml` (path, method, tên schema, trường bắt buộc, enum, nullable); `contract/validate_examples.py`; mọi response trong test api được validate bằng schema contract | Có |
| integration (`-m integration`) | Postgres / Neo4j / Redis thật qua compose | Không |
| parity (`-m parity`) | 12.2 | Không (cần artifacts) |
| load | 12.4 | Không |

### 12.2 Parity (cổng bắt buộc của S1)
**Đầu vào tham chiếu** `backend/tests/parity/reference_dev50.jsonl` (nhóm cung cấp, mục 3), sinh bằng engine đóng băng gốc **trên máy demo**, encode trên **CPU**, `today = 2026-11-03`, `generator = extractive`, 50 câu `qa_dev.jsonl`. Mỗi dòng:
```
{qid, analysis, first_stage_top50: [[id, score], ...], context: [{id, nguon, ly_do}], answer, trang_thai, citations_ids, check}
```

**Cổng (đạt cả 50/50 câu)**:
| Cổng | Điều kiện |
|---|---|
| P1 | `analysis` trùng hoàn toàn |
| P2 | top-50 tầng 1 trùng id và thứ tự; chỉ chấp nhận đổi chỗ giữa các mục chênh điểm < 1e-5, phải liệt kê ra |
| P3 | `context` (id, thứ tự, nguồn, lý do) trùng hoàn toàn |
| P4 | `answer`, trạng thái, mã trích dẫn, `check` trùng hoàn toàn |

**Phụ (ghi nhận, không chặn)**: nhánh LLM với `keep_alive=0` — tỉ lệ trùng trạng thái và tập trích dẫn; latency truy hồi `NxGraph` vs `Neo4jGraph`.
Chạy 2 lần (cuối Pha A, cuối Pha B), với `GRAPH_BACKEND=neo4j` và `networkx`. Fail ⇒ không sang session sau. Báo cáo vào `docs/parity/`.

### 12.3 Dữ liệu test
Chỉ dùng `qa_dev.jsonl` (50 câu) và fixture tự tạo. **Không bao giờ dùng `qa_test`.**

### 12.4 Load test (S4)
- Locust trên máy demo, Ollama thật.
- 1 / 3 / 5 / 10 user ảo; hai bộ câu: (a) câu DEV không trùng (cache miss), (b) 50% câu lặp (cache hit).
- Đo: p50/p95 thời gian ra câu trả lời, throughput (câu/phút), tỉ lệ 429/503, cache hit rate, VRAM đỉnh, độ lệch `eta_seconds` so với thời gian chờ thật.
- Kết quả: `docs/loadtest/REPORT.md`.

---

## 13. Kế hoạch session

**Quy tắc chung**: đầu session liệt kê việc và chờ xác nhận; cuối session chạy `ruff check`, `ruff format --check`, `pytest` → ghi `docs/SESSION_LOG.md` → liệt kê DoD đạt/chưa → **dừng, chờ sign-off**. Không làm trước việc của session sau.

### S0 — Nền móng + contract (mock)
| # | Việc |
|---|---|
| 0.1 | `backend/`: `uv init`, Python 3.13, nhóm dependency (mục 6), pin engine deps |
| 0.2 | ruff (line-length 120, rules E,F,I,UP,B,SIM), pre-commit (hook local `uv run ruff`), `.github/workflows/ci.yml` (ruff + pytest trừ integration/parity) |
| 0.3 | Skeleton mục 7; `core/config.py` (Settings đọc `.env`); `core/errors.py` (`ErrorResponse` cho mọi lỗi, kể cả lỗi validate/404/405 mặc định); middleware `X-Request-Id`; CORS (contract 8.5) |
| 0.4 | `schemas/` khớp `contract/openapi.yaml` — đủ trường, `null` thay vì bỏ trường |
| 0.5 | Router đủ 18 endpoint ở `QA_MODE=mock` + SSE theo contract mục 4 (heartbeat, `queued` + `eta_seconds`) + kịch bản mock (10.1) |
| 0.6 | Admin thật: `hash_password.py`, đọc `ADMIN_ACCOUNTS`, `admin_auth.py` (JWT), rate limit đăng nhập (in-memory ở mock), `/admin/me`; `/admin/feedback`, `/admin/stats` trả mock từ `contract/examples/` |
| 0.7 | Test api + contract (12.1); README phần chạy mock |

**DoD**: `uv run uvicorn app.main:app` chạy; `/docs` đủ 18 endpoint; test contract pass; SSE mock khớp `sse_answered.txt` / `sse_fallback.txt` / `sse_error.txt`; mọi kịch bản mock chạy; admin: đúng mật khẩu → token, sai → 401 `INVALID_CREDENTIALS`, hết hạn → 401 `UNAUTHORIZED`; CI xanh.

### S1 — Hạ tầng + engine + parity
| # | Việc |
|---|---|
| 1.1 | `scripts/verify_inputs.py` (8.6); chạy, báo đầu vào thiếu/lệch (mục 3) — thiếu thì dừng |
| 1.2 | `docker-compose.yml` (postgres+pgvector, neo4j, redis; healthcheck; volume; profile `app`); hoàn thiện `.env.example` |
| 1.3 | `db/models.py` (9.1) + Alembic migration đầu tiên (`CREATE EXTENSION vector`) |
| 1.4 | `migrate_vectors.py`: `faiss.index` + `meta.json` → `passages` (đủ 4.056 dòng, `ordinal` khớp thứ tự, dim 768) |
| 1.5 | `load_graph.py`: nạp Neo4j, kiểm số node/cạnh |
| 1.6 | Port **Pha A** (từ commit vendored) + `PgVectorIndex` + thay đổi giao diện 8.3 |
| 1.7 | `parity_check.py` → **Parity lần 1** (neo4j + networkx) → báo cáo `docs/parity/` |
| 1.8 | Port **Pha B** → **Parity lần 2** (hoặc ghi quyết định dừng ở Pha A) |

**DoD**: P1–P4 đạt 50/50 với cả hai `GRAPH_BACKEND`; có số latency NxGraph vs Neo4j; báo cáo parity đã commit.

### S2 — Dịch vụ hỏi đáp thật
| # | Việc |
|---|---|
| 2.1 | Repositories (conversation, message, feedback) + test integration |
| 2.2 | `qa_service`: lifespan nạp engine; worker thread; cầu nối `on_stage` → SSE (`asyncio.Queue` + `loop.call_soon_threadsafe`); fallback extractive khi Ollama tắt/lỗi (`system_warnings` `LLM_UNAVAILABLE` / `LLM_FAILED`) |
| 2.3 | `services/queue.py`: semaphore + giới hạn hàng đợi + 503 `BUSY`; sự kiện `queued` với `queue_position` + `eta_seconds` (contract 8.9) mỗi khi vị trí đổi; heartbeat 15 s; đo `queue_wait` |
| 2.4 | Vòng đời tin nhắn: tạo assistant `pending` trước `message.created` → `completed` / `failed` (lưu `error`); client ngắt vẫn chạy xong và lưu; `GET /conversations/{id}/messages/{mid}` (`include_debug`) |
| 2.5 | Endpoint hội thoại/tin nhắn/phản hồi thật: tiêu đề tự đặt (60 ký tự đầu, đã che PII), xoá mềm, phân trang cursor (trang đầu = mới nhất, `next_cursor` = cũ hơn), `PUT`/`DELETE` feedback (409 `INVALID_STATE` khi chưa `completed`), 404 khi khác `client_id` |
| 2.6 | `core/privacy.py` + test; mọi chỗ ghi DB đi qua che PII |
| 2.7 | `/documents`, `/units/{id}` (ghép đơn vị con, contract 8.7), `/health` (quy tắc `ok`/`degraded`/`down`), `/meta` + `core/integrity.py` (contract 8.6) |

**DoD**: hỏi end-to-end với Postgres + Neo4j + Ollama thật; 2 request đồng thời (1 `llm`, 1 `extractive`) ra đúng bộ sinh của từng request; ngắt client rồi `GET` tin nhắn → `completed`; hàng đợi đầy → 503 `BUSY` + `Retry-After`; câu chờ nhận `queued` có `eta_seconds`; `/meta` trả `prompt_sha = b1907aa72cee`, `config_version = b4c24a0975c8`; mọi response thật qua validate schema contract.

### S3 — Cache, rate limit, admin, vận hành
| # | Việc |
|---|---|
| 3.1 | `cache_service` (key 9.3; không cache khi `failed` / có `system_warnings`; Redis tắt ⇒ bỏ qua) |
| 3.2 | Rate limit câu hỏi theo `X-Client-Id` (429 `RATE_LIMITED` + `Retry-After`); rate limit đăng nhập admin chuyển sang Redis |
| 3.3 | `stats_service`: `/admin/feedback` (lọc `score`, cursor, đã che PII, không `client_id`); `/admin/stats` bằng SQL theo `from`/`to`: `questions`, `generator`, `feedback`, `graph` (contract 8.10), `tokens` (TB, p95), `latency_ms` (p50/p95 bằng `percentile_cont`, bỏ câu cache), `llm_calls_avg`, `check_issues` |
| 3.4 | Log JSON + `request_id`; `purge_logs.py`; `docs/ops/queries.sql` |

**DoD**: câu lặp lại trả từ cache (`cache_hit=true`, < 100 ms phía server); 429 đúng; `/admin/stats` và `/admin/feedback` khớp đếm tay trên fixture có đủ `answered` / `fallback` / `refused` / có đoạn đồ thị; mẫu số 0 ⇒ `null`; test pass.

### S4 — Load test + tài liệu
| # | Việc |
|---|---|
| 4.1 | `loadtest/locustfile.py` theo 12.4; chạy trên máy demo |
| 4.2 | `docs/loadtest/REPORT.md` |
| 4.3 | README hoàn chỉnh (cài đặt, chạy mock/thật, demo, xử lý sự cố) + `docs/ops/` |

**DoD**: bảng p50/p95, throughput, 429/503, cache hit, độ lệch ETA cho 1-3-5-10 user.

**Thứ tự cắt nếu thiếu thời gian**: S4 rút gọn → Pha B → phần `/admin/stats` nâng cao. **Không cắt** parity S1.

---

## 14. Rủi ro

| Rủi ro | Ảnh hưởng | Giảm thiểu |
|---|---|---|
| Đầu vào (mục 3) thiếu hoặc lệch checksum | Không chạy được S1 / parity sai | `verify_inputs.py` chạy đầu S1; thiếu thì dừng |
| `Neo4jGraph` khác hành vi hoặc chậm hơn `NxGraph` | Parity fail / latency cao | Parity riêng từng backend; dự phòng `GRAPH_BACKEND=networkx` |
| Sai số float pgvector vs FAISS làm đổi thứ tự | P2/P3 fail | Cột `ordinal`; dung sai 1e-5; liệt kê ca khác |
| Port làm đổi hành vi ngầm (import, ngày mặc định, cache dùng chung) | Kết quả lệch | Tham số `today`; parity 2 lần; `LegalQA` chỉ đọc |
| 6 GB VRAM, LLM tuần tự | Chờ lâu khi đông | Hàng đợi + ETA + cache + 503 |
| SSE bị proxy/tunnel cắt khi im lặng lâu | Mất tiến trình | Heartbeat 15 s; khôi phục bằng `GET` tin nhắn |
| Thời gian ít | Trễ | Chỉ làm việc trong PRD; thứ tự cắt ở mục 13 |

---

## 15. Câu hỏi mở (không chặn S0)
| ID | Câu hỏi | Mặc định |
|---|---|---|
| Q2 | Sau parity lần 1: giữ hay xoá phần hiệu lực còn sót (`effective_note`, E3, lọc theo ngày)? | Giữ nguyên |
| Q3 | Tên repo GitHub, public hay private? | `graphrag-phobert-legalqa-app`, private |
| Q4 | Nơi lưu artifacts cố định? | Drive nhóm |
