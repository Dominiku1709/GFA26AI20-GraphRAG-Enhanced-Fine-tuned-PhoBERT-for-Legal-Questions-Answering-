# PRD — GraphRAG-PhoBERT-LegalQA App · Backend

| Mục | Giá trị |
|---|---|
| Phiên bản | 2.5.0 |
| Ngày | 2026-12-14 (2.4: 2026-11-19, 2.3: 2026-11-19, 2.2: 2026-11-18, 2.1: 2026-11-11, 2.0: 2026-11-06) |
| Trạng thái | S0–S4, X1, R1, C1–C3 đã xong. Tính năng đính kèm (phụ lục E): bước 0 xong, session tiếp theo là **DK0** (mục 13) |
| Phạm vi tài liệu | Phần `backend/` của repo `graphrag-phobert-legalqa-app`. Frontend: `docs/PRD_FRONTEND.md` |
| Contract đích | **v2.3.0** = v2.2.0 (v2.0.0 tài khoản, `docs/PRD_FRONTEND.md` phụ lục A + v2.1.0 câu xã giao, phụ lục D + nhánh phân tích tình huống, phụ lục B; **đã làm**) + tệp đính kèm và chế độ Kiểm tra văn bản (phụ lục E) |
| Thứ tự ưu tiên khi mâu thuẫn | `contract/openapi.yaml` (API) → tài liệu này → `CLAUDE.md` (quy trình làm việc) |
| Người đọc | Claude Code + nhóm phát triển |

> Mọi session phải đọc `CLAUDE.md` và mục 13 trước khi viết code. Repo này **không import, không gọi, không phụ thuộc** bất kỳ repo nào khác; mọi thứ bên ngoài đi vào qua các đầu vào ở mục 3.

**Thay đổi so với 2.0** (chi tiết: phụ lục C):
1. Người dùng cuối có **tài khoản tối giản** (tên đăng nhập + mật khẩu, JWT), thay cho định danh ẩn danh `X-Client-Id`.
2. Thêm chế độ **phân tích tình huống** (IRAC) bên cạnh chế độ tra cứu. Chế độ tra cứu và engine đã đóng băng **không đổi**.
3. Hàng đợi chặn theo thời gian chờ ước lượng; rate limit riêng cho câu tình huống.
4. (2.2.0) **Câu xã giao** ("xin chào", "bạn là ai", "cảm ơn"…) nhận câu trả lời soạn sẵn, không qua engine (phụ lục D, D31).
5. (2.5.0) **Đính kèm tệp** ảnh / PDF (đọc chữ bằng OCR) và chế độ mới **Kiểm tra văn bản** (`doc_check`, không gọi LLM): phụ lục E, D34–D42. Dùng tệp trong chế độ phân tích tình huống (DK3) và hồ sơ phần cứng **hoãn**.

---

## 1. Sản phẩm

Backend HTTP phục vụ hệ thống hỏi đáp pháp luật về **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15**, **Luật An ninh mạng 116/2025/QH15** và các văn bản hướng dẫn (corpus cố định, mốc 13/09/2026). Có hai chế độ trả lời:

- **Tra cứu** (`lookup`, mặc định) — **engine đã đóng băng**: phân tích câu hỏi → truy hồi tầng 1 RRF(BM25 + PhoBERT F1-D2-s42) → mở rộng theo đồ thị tri thức (GraphRAG) → sinh câu trả lời bằng Qwen3.5-4B (Ollama) → kiểm tra trích dẫn → sinh lại một lần hoặc trích nguyên văn.
- **Phân tích tình huống** (`case_analysis`, thử nghiệm, người dùng tự bật) — người dùng kể một vụ việc: trích tình tiết có cấu trúc → truy hồi theo từng vấn đề (dùng lại tầng 1 + đồ thị của engine) → LLM phân tích theo khung **IRAC** (Vấn đề – Quy định – Áp dụng – Kết luận) kèm nhãn kết luận sơ bộ → kiểm tra định dạng + trích dẫn → sinh lại một lần hoặc **khung dự phòng** không tự kết luận.

Backend bọc hai nhánh thành dịch vụ nhiều người dùng có tài khoản, lưu trữ bằng cơ sở dữ liệu thật, theo đúng API contract.

### 1.1 Mục tiêu
| ID | Mục tiêu | Đo bằng |
|---|---|---|
| G1 | API đúng `contract/openapi.yaml` (v2.2.0; v2.3.0 từ DK0) | Test hợp đồng pass; CI xanh |
| G2 | Dữ liệu trong cơ sở dữ liệu thật: PostgreSQL + pgvector (người dùng, vector, hội thoại, phản hồi, nhật ký) và Neo4j (đồ thị) | Lúc chạy không đọc file `faiss.index` |
| G3 | **Chế độ tra cứu trùng engine đã đóng băng** — đổi hạ tầng và thêm nhánh tình huống không được đổi kết quả tra cứu | Parity 50/50 câu (mục 12.2), chạy lại sau khi thêm nhánh tình huống |
| G4 | Phục vụ nhiều người dùng có kiểm soát: hàng đợi có ETA, cache, rate limit, báo bận | Load test có p50/p95 (mục 12.4) |
| G5 | Quyền riêng tư: tài khoản chỉ gồm tên đăng nhập + hash mật khẩu, không email, không lưu IP vào DB/log, che PII trước khi ghi, không lưu lời kể tự do của tình huống | Unit test `privacy`; rà schema DB |
| G6 | Nhánh tình huống chạy ổn định và **luôn có đường lui**: LLM tắt / lỗi / đầu ra không qua kiểm tra ⇒ khung dự phòng, không bao giờ trả 500 | Test integration (mục 12.1) |

### 1.2 Không phải mục tiêu
- Không cải thiện độ chính xác, không train lại, không đổi tham số truy hồi, prompt, model của chế độ tra cứu.
- Không **đánh giá chất lượng** nhánh tình huống trong repo này (chỉ kiểm chạy không lỗi và đúng schema).
- Không viết frontend.
- Không triển khai cloud; đích chạy là **máy demo** (mục 11.4).

### 1.3 Use case
| UC | Mô tả |
|---|---|
| UC1 | Đăng ký (tên đăng nhập + mật khẩu) / đăng nhập (có "ghi nhớ") → nhận JWT |
| UC2 | Gửi câu hỏi tra cứu → nhận tiến trình qua SSE (kể cả vị trí và thời gian chờ) → nhận câu trả lời **đã qua kiểm tra trích dẫn** + căn cứ |
| UC3 | Bật chế độ phân tích tình huống, kể vụ việc → nhận phân tích IRAC có cấu trúc + nhãn kết luận + câu hỏi cần làm rõ |
| UC4 | Bấm căn cứ → xem nguyên văn Điều/Khoản/Điểm; duyệt mục lục từng văn bản |
| UC5 | Đặt / bỏ 👍👎 kèm ghi chú |
| UC6 | Xem lại, đổi tên, xoá hội thoại của mình; lấy lại câu trả lời khi rớt mạng |
| UC7 | Chọn bộ sinh `llm` hoặc `extractive` (không cần GPU) |
| UC8 | Bật chế độ gỡ lỗi: ngữ cảnh, lý do GraphRAG, kết quả kiểm tra, bản nháp đầu, token, thời gian |
| UC9 | Admin đăng nhập → xem phản hồi và thống kê vận hành |

---

## 2. Phạm vi

### 2.1 Trong phạm vi
- Endpoint theo contract v2.2.0: hệ thống (`/health`, `/meta`), xác thực (`/auth/register`, `/auth/login`, `/auth/me`), văn bản (`/documents`, `/documents/{doc_id}/outline`, `/units/{id}`), hội thoại, tin nhắn (SSE + JSON, lấy lại một tin nhắn, tham số `mode`), phản hồi, admin chỉ đọc.
- Engine tra cứu: port 12 module đã đóng băng (mục 8.1–8.6).
- Engine tình huống: port 4 module của Ch.20B **bản đã tích hợp** ở repo nghiên cứu (mục 8.7).
- Hạ tầng: PostgreSQL + pgvector, Neo4j, Redis (cache + rate limit), Ollama native.
- Script: kiểm đầu vào, chuyển vector vào pgvector, nạp đồ thị, parity, hash mật khẩu admin, xoá nhật ký hết hạn.
- Test: unit, api, hợp đồng, integration, parity, smoke tình huống, load.
- (2.5.0) Tệp đính kèm (JPEG, PNG, PDF) chỉ cho chế độ Kiểm tra văn bản: đọc chữ, kho chữ 24 giờ, chế độ `doc_check` (phụ lục E).

### 2.2 Ngoài phạm vi
| Hạng mục | Lý do |
|---|---|
| OCR corpus; tệp người dùng ở chế độ tra cứu và (tạm thời) tình huống; DOCX, TXT, HEIC, .eml, âm thanh, video, Excel, ZIP, URL; mọi phần ngoài phụ lục E | Corpus cố định; phụ lục E (D34, D37) |
| Hội thoại nhiều lượt (viết lại câu hỏi theo ngữ cảnh) | Cả hai nhánh là single-turn; lịch sử chỉ để lưu và hiển thị |
| Email, quên mật khẩu, đăng nhập mạng xã hội, đổi mật khẩu, xoá tài khoản | Tài khoản tối giản |
| Semantic cache | Câu gần nghĩa có thể khác mức phạt → chỉ exact cache |
| Cập nhật corpus | Corpus cố định |
| Lọc mã trích dẫn thừa, reranker, mọi "cải tiến" engine tra cứu | Làm câu trả lời khác engine đã đóng băng (D20) |
| **Định tuyến tự động** tra cứu / tình huống (`mode = auto`) | Router regex nhầm 24% trên qa_dev; người dùng tự chọn (D23) |
| **Công tắc LLM pilot** (đổi model khi chạy) | Chỉ để thử nghiệm ở bản Streamlit; 6 GB VRAM; đổi model phải nạp lại (D26) |
| Thống kê admin tách theo chế độ, khối `debug.case` | Cắt vì thời gian (mục 13) |
| Đánh giá chất lượng nhánh tình huống | Chưa có bộ đánh giá cho corpus 12 văn bản; làm ở repo nghiên cứu nếu có |
| Độ tin cậy câu trả lời (`confidence`) | Chờ quyết định |

---

## 3. Đầu vào có sẵn (nhóm cung cấp, không phải việc của Claude Code)

| Đầu vào | Vị trí trong repo | Cần từ | Trong git? | Cách kiểm |
|---|---|---|---|---|
| API contract | `contract/` | S0 | Có | `python contract/validate_examples.py .` |
| PRD frontend (để đọc phụ lục A — contract v2.0.0) | `docs/PRD_FRONTEND.md` | SA | Có | có phụ lục A |
| Corpus | `data/corpus/units.jsonl`, `documents.json` | S1 | Có | `data/CHECKSUMS.sha256` |
| Đồ thị | `data/graph/nodes.csv`, `edges.csv` (giữ nguyên CRLF) | S1 | Có | `data/CHECKSUMS.sha256` |
| Tham số truy hồi đóng băng | `data/config/retrieval.json` | S1 | Có | `data/CHECKSUMS.sha256` |
| Danh sách checksum dữ liệu | `data/CHECKSUMS.sha256` | S1 | Có | nhóm tạo từ bản đóng băng |
| Mã nguồn engine tra cứu đóng băng | 12 file + `load_neo4j.py` → `backend/app/engine/`, **một commit riêng** `chore(engine): vendor frozen engine source` | S1 | Có | so diff với commit đó |
| Trọng số PhoBERT F1-D2-s42 (Kaggle notebook2 **Version 1**) | `artifacts/models/F1-D2-s42/` | S1 | Không | `artifacts/manifest.json` |
| Chỉ mục FAISS + metadata | `artifacts/index/F1-D2-s42/faiss.index`, `meta.json` | S1 (chỉ để chuyển vào pgvector) | Không | `artifacts/manifest.json` |
| Bộ câu hỏi parity | `backend/tests/parity/qa_dev.jsonl` (50 câu) | S1 | Có | 50 dòng |
| Kết quả tham chiếu parity | `backend/tests/parity/reference_dev50.jsonl` (12.2) | S1 | Có | 50 dòng, đủ trường |
| **Mã nguồn nhánh tình huống** (repo nghiên cứu commit **`a09a0c2`**, gồm sửa S6 ngày 12/11, D33; **không** dùng bản gốc trong `Chuong20B.zip`) | `src/case_facts.py`, `case_query.py`, `irac.py`, `case_pipeline.py` + `tests/test_case.py`, `tests/test_s6.py` → `backend/app/engine/case/` (test → `backend/tests/unit/case/`), **một commit riêng** `chore(engine): vendor case-reasoning source (Ch.20B)`. Phần "Ch.20B - ADAPTER" của `llm_backends.py` **đã có** trong `app/engine/llm_backends.py` (vendor S1 cùng commit, trùng từng byte) | C2 | Có | so byte với `a09a0c2` |
| **Bộ tình huống mẫu** (chỉ smoke test) | `data/cases/cases_mau.jsonl` (16 câu C01–C16), `mock_llm.jsonl` (10 dòng) của `a09a0c2` → `backend/tests/case/` | C2 | Có | 16 dòng / 10 dòng |
| ~~Kết quả chạy thật S5 ở repo nghiên cứu~~ — **thay bằng lần chạy thật trên máy demo ở C3** (D33) | `runs/cases_mau.json` (16 tình huống, Ollama thật) ⇒ `contract/examples/assistant_message_case_answered.json`, `sse_case_answered.txt`, số đo thời gian / token / độ dài prompt | C3 (ví dụ, ETA) | Ví dụ: có; `runs/`: không | C3.7 |
| Ollama + model | Ollama native, `qwen3.5:4b` digest **d8b0f5e9760c** | S2 | — | `ollama --version`, `ollama list` (Q5) |
| Thiết kế tính năng đính kèm (nguồn của phụ lục E): `PRD_TINH_NANG_DINH_KEM.docx` v0.1 và `TONG_HOP_TINH_NANG_DINH_KEM.docx` v0.4 (14/12) | `docs/` (bản Word của nhóm) | Bước 0 | Không (nội dung đã chép vào phụ lục E) | **Đã nhận** 2026-12-14 |
| Số đo OCR của nhóm + `ocr_benchmark.py` (hàm `preprocess_page()` là mã tham chiếu cho E.3.2) | `docs/B2_ocr_tesseract.zip` (README, `summary.md`, `per_image.csv`, `ocr_benchmark.py`) | DK1 | Quyết định ở DK1 | **Đã nhận** 2026-12-14 |
| **Bộ ảnh mẫu thử** `test_images_mau_thu_v2.zip`: 12 mẫu, 13 trang × 3 biến thể = 39 ảnh, `gt_text/`, `manifest.csv`, `expected.jsonl` (tên giả, dấu "MẪU THỬ"; chỉ kiểm thử nội bộ) | `backend/tests/attachments/` (vị trí chốt ở DK1) | DK1 (ảnh), DK2 (mẫu kiểm tra văn bản) | Quyết định ở DK1 theo dung lượng | **Chưa có** |
| **Bộ đọc cụm tham chiếu Ch.10** (biểu thức dựng cạnh `THAM_CHIEU*` của đồ thị) ở repo nghiên cứu, **cần số commit** | → `backend/app/engine/doc_check/refs.py`, **một commit riêng** `chore(engine): vendor reference extractor (Ch.10)` | DK2 | Có | so byte với commit nguồn; **chưa có** |
| Tesseract 5 + gói `vie` | Máy demo (Windows: bộ cài UB-Mannheim, đường dẫn qua `TESSERACT_CMD`); image Docker backend (`tesseract-ocr`, `tesseract-ocr-vie`) | DK1 | — | `tesseract --version`, `tesseract --list-langs` có `vie`; **chưa cài** |

Thiếu đầu vào nào ⇒ Claude Code **dừng và báo**, không tự tạo thay thế, không lấy dữ liệu từ nơi khác.
**Cấm tuyệt đối:** đọc, tạo, chép bất kỳ file `qa_test*` nào.

---

## 4. Các quyết định đã chốt

| ID | Quyết định | Lý do |
|---|---|---|
| D1 | Repo app độc lập; engine được chép vào (vendored), không import từ ngoài | Repo sạch, tự chạy được |
| D2 | **PostgreSQL + pgvector** thay FAISS; tìm **exact** (không tạo index HNSW/IVFFlat) | FAISS gốc là `IndexFlatIP` (exact); giữ đúng kết quả |
| D3 | **Neo4j** cho đồ thị; `networkx` là cấu hình dự phòng (`GRAPH_BACKEND`) | Truy vấn nhiều bước; dự phòng khi Neo4j chậm/lệch |
| D4 | **Single-turn**; lịch sử chỉ để lưu và hiển thị | Đúng hành vi engine |
| D5 | Không OCR corpus. (2.5.0) OCR chỉ cho tệp người dùng đính kèm, theo D34 | Mục 2.2 |
| D6 | **Ollama native trên Windows**; Docker chỉ cho postgres / neo4j / redis (api tuỳ chọn) | Giữ đúng phiên bản + digest; tránh GPU passthrough WSL2 |
| D7 | Port engine **không đổi logic**, kiểm bằng parity | G3 |
| D8 | Monorepo `backend/` + `frontend/`, chung `docker-compose.yml` | Demo một lệnh |
| D9 | Code + JSON API tiếng Anh; nội dung cho người đọc tiếng Việt | Contract |
| D10 | Artifacts nặng không vào git; `artifacts/manifest.json` + sha256 | Repo nhẹ, tái lập được |
| D11 | Tooling: uv, ruff, pre-commit, pytest, GitHub Actions | Chuẩn hoá môi trường |
| D12 | Phần hiệu lực văn bản còn sót trong engine (`valid_at`, `effective_note`, lỗi E3) **giữ nguyên khi port**; quyết định sau parity lần 1 (Q2) | Không trộn port với đổi hành vi |
| D13 | **Không stream token thô** của LLM; câu trả lời gửi một lần **sau** kiểm tra | Không lộ bản nháp chưa kiểm chứng |
| D14 | Contract-first: `contract/openapi.yaml` là nguồn chuẩn; S0 hiện thực + mock | Frontend làm song song |
| D15 | SSE: `POST` trả stream trực tiếp; rớt mạng thì `GET /conversations/{id}/messages/{mid}` | Không phải giữ job phía server |
| D16 | Admin chỉ đọc: tài khoản trong `.env` (`ADMIN_ACCOUNTS`, hash argon2), JWT riêng 8 giờ | Tách hẳn khỏi tài khoản người dùng |
| D17 | Enum API tiếng Anh; `check` có `refused` / `partial_refusal` / `self_written_refusal`; cảnh báo hệ thống tên `system_warnings` | Contract |
| D18 | Tin nhắn trả lời có `state` `pending` / `completed` / `failed`, tạo ngay khi bắt đầu xử lý | Khôi phục khi rớt mạng |
| D19 | Frontend sinh type từ `openapi.yaml` | Lệch contract lộ ra lúc build |
| D20 | Không tự lọc mã trích dẫn thừa hay sửa câu trả lời tra cứu của engine | G3 |
| **D21** | **Tài khoản người dùng tối giản**: tên đăng nhập (`^[a-z0-9._]{3,32}$`, trim + lowercase) + mật khẩu (8–128 ký tự, argon2); JWT HS256 ký bằng `USER_JWT_SECRET` (**khác** `ADMIN_JWT_SECRET`); hạn 12 giờ, "ghi nhớ" 30 ngày; không endpoint đăng xuất (client xoá token) | PRD frontend FD4; contract v2.0.0 |
| **D22** | Nhánh tình huống là **phần thêm bên cạnh** engine tra cứu: không sửa file engine tra cứu nào ngoài **thêm** vào `llm_client` (json_mode, max_tokens theo lần gọi, usage theo lần gọi, `LLMError`). Request tra cứu gửi tới Ollama **giữ nguyên từng byte** | G3 |
| **D23** | `mode` trong API chỉ có `lookup` (mặc định) và `case_analysis`; **không có `auto`** | Router nhầm 24%; người dùng tự chọn |
| **D24** | Kiểm tra IRAC theo **phương án A**: `check()` của engine (không sửa) chạy trên từng dòng QUY ĐỊNH, **chỉ phần "Điều kiện + mã"** của dòng ÁP DỤNG, và KẾT LUẬN; dòng ÁP DỤNG sai dạng ⇒ F4 và kiểm cả dòng; khung dự phòng chỉ giữ E1/E2/E3; cảnh báo **KL1** | Phần "Tình tiết" là lời kể, kiểm cả dòng báo nhầm E6/E7 |
| **D25** | **Không lưu, không trả qua API** các trường chữ tự do của tình tiết (`su_kien`, `cau_hoi_phap_ly`, `thong_tin_con_thieu`) và đầu ra thô của LLM; chỉ giữ các trường có tập giá trị đóng | Thu thập tối thiểu (Luật 91/2025) |
| **D26** | Không công tắc LLM pilot ở backend | Mục 2.2 |
| **D27** | `content` của câu tình huống là **văn bản thuần** do lớp service dựng từ kết quả IRAC đã parse (mục 8.7.6); **không** dùng `render_irac()` (markdown) | Frontend không render HTML/markdown |
| **D28** | Hàng đợi **chặn theo thời gian chờ ước lượng**: `eta_seconds` > `QA_MAX_WAIT_SECONDS` (150) hoặc đã đủ `QA_MAX_QUEUE` (8) ⇒ 503 `BUSY`; ETA tính **riêng theo chế độ** | Câu tình huống chậm gấp 2–3 lần; frontend chỉ chờ khôi phục có giới hạn |
| **D29** | Rate limit theo `user_id`: tra cứu 10 câu/phút, tình huống 3 câu/phút; `/auth/login` theo username, `/auth/register` theo IP (chỉ bộ đếm Redis TTL 60 giây, không ghi IP vào DB/log) | Một câu tình huống tốn GPU gấp 2–3 lần |
| **D30** | Nhánh tình huống bật/tắt bằng `CASE_ANALYSIS_ENABLED`; `/meta.case_analysis.enabled` báo cho frontend; tắt ⇒ `mode = case_analysis` trả 409 `MODE_UNAVAILABLE` | Tắt nhanh tính năng thử nghiệm khi demo có sự cố |
| **D31** | **Câu xã giao** trả lời bằng câu soạn sẵn ở lớp service, **trước** cache / hàng đợi / engine; trạng thái mới `chitchat` (contract v2.1.0). Chỉ khớp **cả câu** với danh sách cố định | Engine không có cổng độ liên quan: "xin chào" vẫn truy hồi 6 đoạn và LLM tóm tắt chúng, kiểm tra trích dẫn vẫn đạt. Không sửa engine (D20), không gọi thêm LLM (GPU 6 GB). Duyệt 2026-11-18, phụ lục D |
| **D32** | **Xem kết quả trả lời bằng file JSON** (công cụ dev, không phải tính năng cho người dùng): mọi câu hỏi và câu trả lời đã lưu ở bảng `messages` (9.1); `scripts/export_answers.py` đọc DB, xuất **một** file `runs/<tên>.json` (lọc theo ngày, tiền tố tài khoản, chế độ, trạng thái); `scripts/batch_ask.py` gửi một file câu hỏi qua API bằng tài khoản riêng rồi gọi export ⇒ mỗi lần chạy một file. Không đổi contract, không đổi engine, không ghi file mỗi khi có người hỏi | DB đã là nơi lưu; file ghi mỗi câu sẽ trùng dữ liệu và lọt khỏi `purge_logs.py` (11.1) |
| **D33** | Nhánh tình huống lấy nguồn ở repo nghiên cứu **`a09a0c2`** (có S6): thêm cảnh báo hiệu lực (→ `effective_note`), từ chối ngoài phạm vi bằng quy tắc trước bước IRAC (→ `case_analysis.refused_by_rule`), đính kèm `ND330_2026.D7.K1` (→ `source = attached`), `hanh_vi` = quy tắc ∪ LLM có dấu hiệu (→ `source.actions = rule_and_llm`), prompt IRAC sha `df4fa4223d7a`. **Kết quả chạy thật S5 thay bằng lần chạy thật 16 tình huống trên máy demo ở C3** | S5 chưa từng được gửi; commit `166e5ee` không còn sau khi repo nghiên cứu gộp lịch sử |
| **D34** | (2.5.0) Thay D5 cho **riêng tệp đính kèm**: đọc chữ bằng Tesseract (`vie`) + tiền xử lý ảnh (E.3.2). Corpus luật vẫn cố định, không OCR corpus. Không dùng mô hình đọc ảnh (VLM) | Số đo OCR của nhóm (E.3.3); VLM có thể bịa chữ, tốn VRAM |
| **D35** | (2.5.0) **Không sửa engine** tra cứu và tình huống. Request không có tệp gửi tới Ollama giữ nguyên từng byte (như D22); parity 12.2 chạy lại sau DK2 | G3 |
| **D36** | (2.5.0) Thêm `mode = doc_check` (**Kiểm tra văn bản**), người dùng tự chọn (như D23). Không gọi LLM: đọc cụm tham chiếu + tra corpus / đồ thị. Luôn trả `generator = extractive` (bỏ qua `generator` của request); **không qua hàng đợi GPU** (như câu xã giao, D31) nhưng vẫn tính rate limit của tra cứu | Nhóm chốt chế độ; người dùng chốt hàng đợi + `generator` ngày 2026-12-14 |
| **D37** | (2.5.0) Đợt này **chỉ `doc_check` nhận tệp** (bắt buộc ≥ 1 tệp). `lookup` hoặc `case_analysis` có tệp ⇒ 422 `ATTACHMENT_NOT_ALLOWED`. Tệp trong chế độ tình huống (**DK3**) **hoãn**: cần sửa engine (E.4) | Engine tình huống đọc ngày và điều khoản trên cả chữ của tệp (đã chạy thử, E.4) |
| **D38** | (2.5.0) **Không lưu ảnh / tệp gốc**: xử lý trong RAM hoặc thư mục tạm, xoá ngay sau khi đọc chữ (trong `finally`). Chỉ lưu chữ đã che PII, theo hội thoại, **tự xoá sau 24 giờ** hoặc khi xoá hội thoại, cái nào đến trước | Nhóm chốt; G5 |
| **D39** | (2.5.0) Chữ trong tệp là **dữ liệu người dùng**: không bao giờ là căn cứ, không bao giờ là chỉ dẫn cho LLM | Chống prompt injection; giữ vai hỏi đáp có căn cứ |
| **D40** | (2.5.0) **Hồ sơ phần cứng** (`HW_PROFILE` auto / current / cloud) **hoãn** cùng DK3: 2 trong 3 tham số của nó (`num_ctx`, ngân sách tệp trong prompt) chỉ dùng cho DK3, và chưa có máy cloud. Đợt này chỉ một cấu hình `OCR_MAX_PARALLEL` (mặc định 1) | Người dùng chốt 2026-12-14 |
| **D41** | (2.5.0) Câu trả lời có tệp **không ghi cache** (Redis) | Khoá cache phụ thuộc nội dung tệp; ít lợi |
| **D42** | (2.5.0) Hai cờ: `ATTACHMENTS_ENABLED` (tắt ⇒ endpoint tệp trả 409 `MODE_UNAVAILABLE`, `/meta.attachments.enabled = false`) và `DOC_CHECK_ENABLED` (tắt ⇒ `mode = doc_check` trả 409, như D30). Tắt cả hai ⇒ hệ thống y như v2.2.0 | Tắt nhanh khi demo có sự cố |

---

## 5. Kiến trúc

### 5.1 Tổng quan
```
Frontend (frontend/)
     │  HTTP JSON  +  SSE (fetch streaming)  +  Authorization: Bearer <JWT>
     ▼
FastAPI (backend/app)
  api/v1 → services → repositories / engine (lookup | case)
     │          │             ├──► PostgreSQL + pgvector  (users, conversations, messages, feedback, passages vector(768))
     │          │             └──► Neo4j                  (đồ thị tri thức)
     │          ├──► Redis   (exact cache, rate limit)
     │          └──► Ollama native trên máy (qwen3.5:4b)  localhost / host.docker.internal
```

### 5.2 Luồng một câu hỏi
```
POST /conversations/{id}/messages  {content, generator, mode, debug}
 → xác thực JWT → validate (rỗng? > 1000 ký tự? mode hợp lệ & đang bật?) → rate limit theo user_id + mode
 → câu xã giao (phụ lục D)? → lưu + trả lời soạn sẵn ngay (status chitchat), bỏ qua cache / hàng đợi / engine
 → tra cache (Redis, key có mode)
 → (miss) ước lượng eta theo mode; vượt QA_MAX_WAIT_SECONDS hoặc đủ QA_MAX_QUEUE → 503 BUSY (TRƯỚC khi mở stream)
 → lưu tin nhắn user (đã che PII) + tạo tin nhắn assistant state=pending, mode → SSE message.created
     ├─ cache hit : điền kết quả cache (cache_hit = true)
     └─ cache miss: vào hàng đợi (semaphore chung cho cả hai chế độ)
              ├─ khi chờ: SSE status queued {queue_position, eta_seconds}, heartbeat ": ping" 15 s
              └─ worker thread:
                   lookup        → engine.answer(question, generator, today, on_stage)
                   case_analysis → case_engine.answer_case(question, llm, today, on_stage)
                 on_stage → SSE status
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
| Engine | `app/engine` (tra cứu), `app/engine/case` (tình huống) | services | biết về HTTP, FastAPI, Redis, DB phiên làm việc, người dùng |
| Core | `app/core` | mọi lớp | import ngược các lớp trên |

---

## 6. Tech stack

**Chính sách version**
- Nhóm *engine* (ảnh hưởng kết quả): **pin đúng** như bảng dưới.
- Nhóm *serving / tooling*: `uv add` lấy bản ổn định mới nhất **tại lúc thêm**; `uv.lock` cố định lại.
- **Không tự bịa version.** Tag Docker image và version GitHub Action phải kiểm trên Docker Hub / GitHub trước khi ghi.

| Lớp | Công nghệ | Version |
|---|---|---|
| Ngôn ngữ | Python | 3.13 |
| Engine | torch 2.9.1 · transformers 5.16.1 · sentence-transformers 5.7.0 · numpy 2.5.3 · rank-bm25 0.2.2 · pyvi 0.1.1 · networkx 3.7 · neo4j 6.4.1 | **pin cứng** |
| Web | FastAPI, Uvicorn, sse-starlette | uv chọn |
| Config / validation | Pydantic v2, pydantic-settings | uv chọn |
| DB | SQLAlchemy 2.x (async) + asyncpg; psycopg 3 (đồng bộ, cho tìm vector từ luồng chạy engine); Alembic, pgvector (gói Python) | uv chọn |
| Cache / rate limit | redis (`redis.asyncio`), slowapi | uv chọn |
| Xác thực | argon2-cffi, PyJWT | uv chọn |
| HTTP client (Ollama) | httpx | uv chọn |
| Test | pytest, pytest-asyncio, httpx, jsonschema, pyyaml, rfc3339-validator; Locust (nhóm `loadtest`) | uv chọn |
| Lint / format | ruff, pre-commit | uv chọn |
| Chỉ cho script chuyển vector | faiss-cpu 1.15.1 (nhóm `migrate`, không vào runtime) | pin cứng |
| Hạ tầng | PostgreSQL + pgvector (image `pgvector/pgvector`), Neo4j Community, Redis | tag kiểm ở S1 |
| LLM | Ollama (phiên bản: Q5), `qwen3.5:4b`, digest d8b0f5e9760c | cố định |

Nhánh tình huống **không thêm thư viện** ngoài bảng trên.

---

## 7. Cấu trúc repo

```
graphrag-phobert-legalqa-app/
├── CLAUDE.md
├── README.md
├── contract/                     # API contract — nguồn chuẩn (openapi.yaml, API_CONTRACT.md, examples/, validate_examples.py)
├── docs/
│   ├── PRD.md                    # tài liệu này
│   ├── PRD_FRONTEND.md
│   ├── SESSION_LOG.md
│   ├── parity/  loadtest/  ops/
├── backend/
│   ├── pyproject.toml, uv.lock
│   ├── alembic.ini, alembic/versions/
│   ├── app/
│   │   ├── main.py               # create_app(), lifespan: nạp engine một lần, kiểm toàn vẹn
│   │   ├── core/                 # config.py, errors.py, logging.py, privacy.py, integrity.py, security.py (JWT, argon2)
│   │   ├── api/v1/               # router.py, system.py, auth.py, documents.py, conversations.py, messages.py, feedback.py, admin.py
│   │   ├── schemas/              # khớp contract: system, auth, document, conversation, message, case, feedback, admin, events, error
│   │   ├── db/                   # base.py, session.py, models.py   (ORM — không phải model ML)
│   │   ├── repositories/         # user_repo, conversation_repo, message_repo, feedback_repo, vector_store
│   │   ├── services/             # auth_service, qa_service, queue, cache_service, rate_limit, mock_engine, admin_auth, stats_service, case_mapper
│   │   └── engine/               # engine tra cứu đã port (mục 8.1–8.6)
│   │       └── case/             # nhánh tình huống đã port (mục 8.7)
│   ├── scripts/                  # verify_inputs, migrate_vectors, load_graph, parity_check, hash_password, purge_logs, export_answers, batch_ask
│   ├── tests/
│   │   ├── unit/  api/  contract/  integration/
│   │   ├── parity/               # qa_dev.jsonl, reference_dev50.jsonl
│   │   └── case/                 # cases_mau.jsonl, mock_llm.jsonl (test port từ test_case.py, test_s6.py ở unit/case/)
│   └── loadtest/locustfile.py
├── data/  artifacts/  frontend/
├── runs/                         # file JSON của export_answers / batch_ask (D32), không vào git
├── docker-compose.yml
├── .env.example  .gitignore  .gitattributes  .editorconfig  .pre-commit-config.yaml
└── .github/workflows/ci.yml
```

---

## 8. Engine

### 8.1–8.6 Engine tra cứu (không đổi so với 2.0)

**8.1 Module**
| File gốc (đã đóng băng) | Sau Pha B (`app/engine/`) | Ghi chú |
|---|---|---|
| `pipeline.py` | `pipeline.py` (`LegalQA`) | bỏ ghi log ra file, bỏ `sys.path` hack |
| `retrievers.py` | `retrieval.py` | chỉ giữ `BM25Retriever`, `DenseRetriever`, `rrf` |
| `build_index.py` | thay bằng `repositories/vector_store.py` (`PgVectorIndex`) | cùng chữ ký `.search(qvec, k)` |
| `graph_api.py` | `graph_store.py` (`NxGraph`, `Neo4jGraph`) | |
| `graph_retrieval.py` | `graph_retrieval.py` | |
| `query_preprocess.py` | `query_analysis.py` | |
| `ner_rules.py` | `ner_rules.py` | bỏ `__main__` |
| `text_norm.py` | `text_norm.py` | chỉ giữ nhánh pyvi |
| `passages.py` | `passages.py` | |
| `answer_gen.py` | `generation.py` | `PROMPT_VERSION = "v2"`, prompt nguyên văn |
| `citation_check.py` | `citation_check.py` | |
| `llm_backends.py` | `llm_client.py` | chỉ Ollama, `httpx.Client` đồng bộ; phần thêm cho nhánh tình huống: 8.7.3 |
| `load_neo4j.py` | `scripts/load_graph.py` | |

**8.2 Port hai pha** — Pha A (verbatim + đường dẫn qua `Settings`, import tương đối, `PgVectorIndex`, giao diện 8.3) → parity lần 1; Pha B (tên tiếng Anh, xoá code chết, type hint; không đổi thuật toán/hằng số/prompt/regex) → parity lần 2. Thiếu thời gian: dừng ở Pha A, ánh xạ tên ở `schemas`.

**8.3 Thay đổi giao diện được phép**
1. `answer(question, *, generator, today=None, on_stage=None)`; `generator` là tham số theo request; `on_stage` gọi tại `analyzing`, `retrieving`, `expanding_graph`, `generating`, `verifying`, `regenerating`, `fallback`.
2. `LegalQA` **chỉ đọc** sau khởi tạo; cache dùng chung an toàn đa luồng.
3. Đường dẫn, URL đọc từ `Settings`.
4. Trả thêm dữ liệu cho contract (ngữ cảnh kèm `ly_do`, bản nháp đầu, token theo lần gọi) không đổi kết quả.

**8.4 Bị cấm** — đổi tham số truy hồi, prompt, regex, ngưỡng, thứ tự, logic kiểm tra / sinh lại / dự phòng; thêm reranker hay bước lọc; đổi model.

**8.5 Cấu hình đóng băng**
| Tham số | Giá trị |
|---|---|
| Tầng 1 | RRF(BM25, PhoBERT F1-D2-s42): `rrf_k=10`, `rrf_n=50`, `rrf_w=2.0` |
| BM25 | `k1=0.9`, `b=0.3` |
| Dense | F1-D2-s42, dim 768, `max_seq_length=256`, tách từ pyvi, chuẩn hoá L2, **CPU** |
| Ngữ cảnh | `m=5` + tối đa `e=3` đoạn đồ thị, `n_seed=3` |
| Lọc hiệu lực | `only_valid=True` |
| Sinh lại | tối đa 2 lần gọi LLM, sau đó trích nguyên văn |
| LLM | `qwen3.5:4b`, `temperature=0`, `seed=42`, `num_ctx=8192`, `think=false`, `presence_penalty=0`, `frequency_penalty=0`, `repeat_penalty=1.0`, `num_predict=600`, prompt v2 |
| `prompt_sha` / `config_version` | `b1907aa72cee` / `b4c24a0975c8` (contract 8.6) |
| `keep_alive` | `30m` khi phục vụ; `0` khi chạy parity nhánh LLM |
| Corpus | 4.487 đơn vị → 4.056 đoạn; 16 văn bản = 12 đang hiệu lực + 4 lịch sử |

**8.6 Artifacts** — `scripts/verify_inputs.py` kiểm `data/` theo `CHECKSUMS.sha256`, `artifacts/` theo `manifest.json` (`--write` lần đầu), file parity và (từ C2) file nhánh tình huống. Khởi động app chạy bản kiểm nhanh; thiếu ⇒ dừng, nêu rõ file.

### 8.7 Engine tình huống (Ch.20B)

#### 8.7.1 Luồng
```
câu hỏi
 ▼ analyze() của engine (không đổi)            → text_truy_hoi, refs, as_of           [on_stage: analyzing]
 ▼ B1 trích tình tiết  case_facts.extract       → quy tắc regex + LLM json_mode (500)   [extracting_facts]
      hợp nhất theo TỪNG TRƯỜNG: LLM trả giá trị hợp lệ thì dùng LLM, không thì quy tắc; ghi nguồn từng trường
      riêng hanh_vi (S6): quy tắc ∪ hành vi LLM có dấu hiệu trong câu hỏi (BANG_CHUNG); nguồn quy_tac | llm | quy_tac+llm
 ▼ B2 truy hồi theo vấn đề  case_query          → build_queries + case_context          [retrieving, expanding_graph]
      truy vấn đầu luôn là câu gốc (text_truy_hoi); mỗi hành vi / lĩnh vực / sự đồng ý / chế tài thêm 1 truy vấn;
      tầng 1 + expand đồ thị của engine; lọc hiệu lực status_at(as_of)
      ngữ cảnh có đơn vị Chương II NĐ330 ⇒ đính kèm ND330_2026.D7.K1 (nguon dinh_kem) (S6)
 ▼ ngoai_pham_vi(câu hỏi, quy tắc) ⇒ từ chối bằng quy tắc, KHÔNG gọi LLM IRAC, ly_do_tu_choi (S6)
 ▼ B3 IRAC  irac.build_prompt_irac → llm (1200) → parse_irac → validate_irac (D24)    [generating, verifying]
      không đạt → sinh lại đúng 1 lần (thêm chuỗi STRICT nêu mã lỗi)                    [regenerating, verifying]
      vẫn không đạt / LLM tắt / lỗi → irac_khung (khung dự phòng, nhãn no_conclusion)   [fallback]
      ngữ cảnh rỗng → nhãn out_of_scope, câu từ chối chuẩn REFUSAL_CASE
 ▼ luu_y_hieu_luc(info) của LegalQA: câu hỏi nhắc văn bản hết hiệu lực ⇒ câu cảnh báo (S6, như tra cứu)
```

#### 8.7.2 Module (`app/engine/case/`)
| File nguồn (bản tích hợp) | Sau Pha B | Ghi chú |
|---|---|---|
| `case_facts.py` | `facts.py` | `SCHEMA`, `NHAN_VN`, `extract_rules`, `extract_llm`, `extract`, `facts_text`, `ngoai_pham_vi`, `is_case` (giữ, chỉ dùng cho test/thống kê, **không** định tuyến) |
| `case_query.py` | `issue_retrieval.py` | `build_queries`, `case_context`, `children_map`, `expand_ids`, `dinh_kem_muc_phat`; bỏ `context_recall` (chỉ dùng đánh giá) |
| `irac.py` | `irac.py` | `SYSTEM_IRAC`, `build_prompt_irac`, `parse_irac`, `validate_irac` (phương án A), `irac_khung`; **không dùng** `render_irac` ở runtime (D27) |
| `case_pipeline.py` | `case_engine.py` (`CaseEngine`) | xem 8.7.4 |
| `llm_backends.py` phần "Ch.20B - ADAPTER" | **đã có** trong `app/engine/llm_backends.py` (D33) | xem 8.7.3 |

Không vendor: `eval_cases.py`, `data/cases/make_*.py`, notebook, `chatbot.py`, `app.py`.

#### 8.7.3 `llm_client` — chỉ THÊM (D22)
Từ 2.4.0: `call(..., json_mode)` và adapter đã nằm trong `app/engine/llm_backends.py` vendor ở S1 (trùng `a09a0c2`), Pha B đã bỏ ⇒ **không thêm code**; C2.2 chỉ kiểm các yêu cầu dưới đây bằng test (nhất là body tra cứu không có khoá `format`). Bộ đếm `usage` nằm trên đối tượng LLM ⇒ **mỗi request một đối tượng LLM**.
- `generate(system, user, *, json_mode=False, max_tokens=None) -> LLMResult{text, prompt_tokens, completion_tokens, ms, json_mode}`.
- `json_mode=True` ⇒ body thêm `"format": "json"`. `json_mode=False` (mặc định) ⇒ **không** gửi khoá `format`; request tra cứu giống hệt trước (test so body).
- `max_tokens` ⇒ `num_predict` cho lần gọi đó (trích tình tiết 500, IRAC 1200); không truyền ⇒ 600 như đã chốt.
- Mất kết nối, timeout, HTTP lỗi ⇒ ném `LLMError` (nhánh tình huống bắt để rơi về khung dự phòng).
- Giữ nguyên: `think=false`, `temperature 0`, `seed 42`, `num_ctx 8192`, `presence_penalty 0`, `frequency_penalty 0`, `repeat_penalty 1.0`, model `qwen3.5:4b`.
- Có `strip_think`, `parse_json` như bản tích hợp. `MockLLM` chỉ nằm trong `tests/`.

#### 8.7.4 `CaseEngine` — đa luồng (sửa vi phạm của bản Streamlit)
- **Không kế thừa để ghi đè** `LegalQA`: `CaseEngine` **nhận** một thể hiện `LegalQA` đã nạp và dùng các thành phần chỉ đọc của nó: `first_stage(q, k)`, `g`, `ids`, `status` / `status_at(as_of)`, `vt` (văn bản đối chiếu), `raw`, `text`, `docs`, `short`, `valid_at`, `cfg["only_valid"]`, `luu_y_hieu_luc(info)`; hàm `analyze`, `expand`, `rrf`, `check`, `CITE`, `unit_texts`, `load_units`, `vi_tri`, `DISCLAIMER`.
- Chữ ký: `answer_case(question, *, llm: LLMClient | None, today: date | None = None, on_stage: Callable[[str], None] | None = None) -> dict`. `llm = None` ⇒ khung dự phòng (bộ sinh `extractive`).
- Không có `set_llm`, không đọc/ghi `cfg["che_do"]`, không ghi log ra file. `kids` (children_map) và `cha` (id → parent_id, S6) dựng **một lần** lúc khởi tạo, chỉ đọc.
- Không có `route()` ở runtime (D23).

#### 8.7.5 Cấu hình đóng băng nhánh tình huống
| Tham số | Giá trị |
|---|---|
| Ngữ cảnh | `m_case=5`, `e_case=3`, `n_seed_case=4`, `k=30`, `per_query=2`, `only_valid=True` |
| LLM | trích tình tiết `json_mode=True`, `max_tokens=500`; IRAC `max_tokens=1200`; tối đa 2 lần sinh IRAC ⇒ **tối đa 3 lần gọi LLM** mỗi câu |
| Prompt | `SYSTEM_FACTS` sha1[:12] = `c5671abff418`; `SYSTEM_IRAC` sha1[:12] = **`df4fa4223d7a`** (S6; bản trước S6 là `232b4aa72927`) — đã tính lại từ `a09a0c2` |
| `case_config_version` | 12 hex đầu của `sha256(config_version + "\n" + sha_facts + "\n" + sha_irac)` — tính lúc khởi động, kiểm cùng `core/integrity.py` |
| Kiểm tra | D24; `validate_irac` gọi `check()` **không** truyền `hieu_luc`, `cau_hoi` (hành vi đã test ở repo nghiên cứu, đổi phải hỏi nhóm) |

#### 8.7.6 Ánh xạ sang contract (`services/case_mapper.py`)
- Enum tiếng Việt → tiếng Anh: **phụ lục B.3** (đầy đủ). Giá trị lạ ⇒ lỗi lập trình (test bắt), không đoán.
- `status`: nhãn `out_of_scope` ⇒ `refused`; khung dự phòng (`p["khung"] = True`) ⇒ `fallback`; còn lại ⇒ `answered`. `partial_refusal = false`; `effective_note` = `luu_y_hieu_luc` (S6, như tra cứu; rỗng ⇒ `""`).
- `case_analysis.refused_by_rule` = `ly_do_tu_choi == "ngoai_pham_vi_quy_tac"` (S6). `context[].nguon`: `tang1` → `first_stage`, `do_thi` → `graph`, `dinh_kem` → `attached`. `facts.nguon`: `quy_tac` → `rule`, `llm` → `llm`, `quy_tac+llm` → `rule_and_llm`. `facts.loi_llm` **không** đưa ra API.
- `generator`: `llm` khi LLM IRAC đã trả lời; `extractive` khi không có LLM, khi bị từ chối bằng quy tắc, **và khi gọi LLM lỗi** (khung dự phòng từ quy tắc + `LLM_UNAVAILABLE` / `LLM_FAILED`, như tra cứu; chốt ở C3).
- Khung dự phòng: `follow_up_questions` (và dòng "Cần hỏi thêm") chỉ giữ khi `thong_tin_con_thieu` do **quy tắc** soạn; do LLM viết thì bỏ (D25, chốt ở C3).
- `citations`: cùng schema `Citation` với tra cứu (source / reason như tra cứu).
- `content` (D27) — văn bản thuần, giữ mã `[...]` để frontend dựng chip:
  ```
  {effective_note}                 ← chỉ khi khác rỗng, rồi một dòng trống (như tra cứu)
  Vấn đề: {issue}

  Quy định:
  - {rule 1}
  - ...

  Áp dụng:
  - {line 1}
  - ...

  Kết luận: {conclusion}
  Cần hỏi thêm: {q1}; {q2}        ← chỉ khi có follow_up_questions

  {DISCLAIMER}                     ← không có khi refused
  ```
- `usage.llm_calls` = số lần gọi LLM thật (0–3); token cộng dồn mọi lần gọi.
- `debug` (khi yêu cầu): `analysis`, `context` (ContextItem như tra cứu), `check = null`, `first_draft = null`, `tries` (số lần sinh IRAC 0–2), `fallback`. Kết quả kiểm tra IRAC nằm ở `case_analysis.check`.

---

## 9. Mô hình dữ liệu

### 9.1 PostgreSQL
```
users
  id             uuid PK default gen_random_uuid()
  username       text NOT NULL UNIQUE      -- đã trim + lowercase
  password_hash  text NOT NULL             -- argon2
  created_at     timestamptz default now()

conversations
  id            uuid PK default gen_random_uuid()
  user_id       uuid NOT NULL FK → users ON DELETE CASCADE, INDEX
  title         text NULL
  created_at, updated_at  timestamptz default now()
  deleted_at    timestamptz NULL

messages
  id                uuid PK
  conversation_id   uuid FK → conversations ON DELETE CASCADE, INDEX
  role              text CHECK (role IN ('user','assistant'))
  content           text NULL     -- đã che PII; NULL khi assistant chưa completed
  reply_to          uuid FK → messages NULL
  -- chỉ assistant:
  mode              text NULL CHECK (mode IN ('lookup','case_analysis'))
  state             text CHECK (state IN ('pending','completed','failed'))
  status            text NULL CHECK (status IN ('answered','fallback','refused'))
  generator         text NULL CHECK (generator IN ('llm','extractive'))
  citations         jsonb
  check_result      jsonb NULL    -- CitationCheck (tra cứu)
  case_analysis     jsonb NULL    -- CaseAnalysis (tình huống) — KHÔNG có trường chữ tự do (D25)
  context           jsonb NULL
  analysis          jsonb NULL
  first_draft       jsonb NULL
  system_warnings   jsonb
  effective_note    text
  partial_refusal   boolean
  as_of             date NULL
  error             jsonb NULL
  tries             smallint NULL
  fallback          boolean NULL
  cache_hit         boolean
  usage_model       text NULL
  prompt_tokens     integer NULL
  completion_tokens integer NULL
  llm_calls         smallint NULL
  ms_queue_wait, ms_retrieval, ms_total   real NULL
  ms_facts          real NULL     -- chỉ tình huống: thời gian trích tình tiết
  config_version    text          -- tra cứu: config_version; tình huống: case_config_version
  created_at        timestamptz default now()
  completed_at      timestamptz NULL

feedback          (như 2.0)
passages          (như 2.0 — exact search, cột ordinal; điểm bằng nhau ⇒ ORDER BY ordinal DESC, khớp FAISS, đo ở S1)
```
- Nếu S0/S2 đã tạo bảng theo 2.0 (`client_id`): **migration mới**, không sửa migration cũ. Dữ liệu `client_id` cũ là dữ liệu thử ⇒ xoá (`DELETE`) trong migration, ghi rõ trong SESSION_LOG.
- Không lưu: IP, email, tên thật, user agent, đầu ra thô của LLM, trường chữ tự do của tình tiết.

### 9.2 Neo4j — như 2.0.

### 9.3 Redis
| Key | Giá trị | TTL |
|---|---|---|
| `qa:{mode}:{version}:{generator}:{sha256(normalized_question)}` (`version` = `config_version` hoặc `case_config_version`) | JSON phần nội dung câu trả lời | 7 ngày |
| rate limit câu hỏi | bộ đếm theo `user_id` + `mode` | 60 giây |
| rate limit `/auth/login` | bộ đếm theo username | 60 giây |
| rate limit `/auth/register` | bộ đếm theo IP (chỉ trong Redis) | 60 giây |
| rate limit `/admin/login` | bộ đếm theo username | 60 giây |
| lịch sử thời gian | 20 giá trị `ms_total` gần nhất theo mode (cho ETA) | — |

Không cache khi: `state = failed`; có `system_warnings`; tình huống rơi về khung dự phòng **do lỗi LLM** (khung dự phòng do trượt kiểm tra thì được cache). Redis tắt ⇒ chạy không cache, ETA dùng giá trị mặc định, `/health` báo `degraded`.

---

## 10. API

**Nguồn chuẩn: `contract/openapi.yaml` v2.2.0.** Hướng dẫn: `contract/API_CONTRACT.md`. **Khi khác nhau, contract thắng.**

| Nhóm | Endpoint | Xác thực |
|---|---|---|
| Hệ thống | `GET /health`, `GET /meta` | — |
| Xác thực | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` | — / — / User |
| Văn bản | `GET /documents`, `GET /documents/{doc_id}/outline`, `GET /units/{unit_id}` | User |
| Hội thoại | `POST /conversations`, `GET /conversations`, `GET` / `PATCH` / `DELETE /conversations/{id}` | User |
| Tin nhắn | `GET` / `POST /conversations/{id}/messages` (`mode`), `GET /conversations/{id}/messages/{mid}` | User |
| Phản hồi | `PUT` / `DELETE /messages/{mid}/feedback` | User |
| Admin | `POST /admin/login`, `GET /admin/me`, `GET /admin/feedback`, `GET /admin/stats` | — / Admin |

Quy tắc hành vi của tài khoản (contract v2.0.0, `docs/PRD_FRONTEND.md` A.5): tài nguyên thuộc `user_id` trong token, của người khác ⇒ 404; token người dùng gọi `/admin/*` ⇒ 401 (và ngược lại); mật khẩu không bao giờ trả về; `USERNAME_TAKEN` 409; `INVALID_CREDENTIALS` 401 không nói rõ sai tên hay sai mật khẩu.

`/documents/{doc_id}/outline`: cây Chương → Mục → Điều (dừng ở Điều), dựng một lần lúc khởi động từ `units.jsonl`; văn bản `has_full_text = false` ⇒ 404.

### 10.1 Chế độ mock
`QA_MODE=mock` ⇒ không nạp model, không cần Postgres/Neo4j/Redis/Ollama; **tài khoản thật nhưng lưu in-memory**; câu trả lời từ `contract/examples/assistant_message_*.json`, SSE như `contract/examples/sse_*.txt`.

**Chọn kịch bản (chỉ khi `APP_ENV=dev` và `QA_MODE=mock`)**: header `X-Mock-Scenario` hoặc biến `MOCK_SCENARIO` ∈ `answered` · `fallback` · `refused` · `partial_refusal` · `llm_unavailable` · `failed` · `busy` · `queued` · `case_answered` · `case_fallback` · `case_out_of_scope` · `attachment_ready` · `attachment_warning` · `attachment_failed` · `random`. Kịch bản `attachment_*` (DK1.6) chỉ dùng khi tải tệp: kết quả đọc lấy từ ví dụ chạy thật `attachment_ready.json` / `attachment_warning.json` (`ID_DOCUMENT`) / `attachment_failed.json` + chữ `attachment_text.json`, không cần Tesseract; tải tệp không chỉ định kịch bản ⇒ `attachment_ready`; với câu hỏi, các kịch bản này như `random`. `mode = doc_check` (DK2) không có kịch bản riêng: mock và thật cùng chạy bộ kiểm tra thật (không LLM) trên `data/corpus` với chữ của tệp (ở mock là chữ của `attachment_text.json`). Kịch bản `case_*` chỉ áp dụng khi request có `mode = case_analysis`; request `case_analysis` không chỉ định kịch bản ⇒ `case_answered` (chưa có ví dụ thật ⇒ `case_fallback`). Header **không có trong contract**: đọc bằng middleware, không khai báo tham số endpoint; `APP_ENV=dev` thì thêm vào CORS allow-headers; `APP_ENV=demo` ⇒ bỏ qua.

### 10.2 Admin
Như 2.0: `ADMIN_ACCOUNTS` (`username:argon2_hash`), `scripts/hash_password.py`, JWT `ADMIN_JWT_SECRET` 8 giờ, `/admin/login` 5 lần/phút, chỉ đọc, không trả `user_id` hay `username` của người dùng trong `/admin/feedback`. `/admin/stats` **không** tách theo chế độ (cắt), nhưng đếm cả hai chế độ.

---

## 11. Yêu cầu phi chức năng

### 11.1 Quyền riêng tư
- Che email, số điện thoại, số CCCD/CMND **trước khi ghi** (không che số hiệu văn bản và số tiền); unit test hai chiều.
- D25: tình tiết chỉ lưu và trả các trường giá trị đóng; không lưu đầu ra thô của LLM; câu tình huống đi vào LLM **local** (không gửi ra ngoài).
- Không lưu IP vào DB hay log (bộ đếm rate limit đăng ký chỉ ở Redis, TTL 60 giây). Log ứng dụng không in câu hỏi, mật khẩu, token.
- `LOG_RETENTION_UNTIL=2026-12-31`; `purge_logs.py` xoá cứng hội thoại/tin nhắn/phản hồi sau mốc và bản ghi đã xoá mềm. Tài khoản người dùng không tự xoá.
- D32: file trong `runs/` chứa câu hỏi (đã che) và tên tài khoản ⇒ không commit; **xoá tay** cùng mốc `LOG_RETENTION_UNTIL` (`purge_logs.py` không xoá file). Xuất câu của người dùng thật phải ghi rõ `--all`; mặc định chỉ xuất theo tiền tố tài khoản.

### 11.2 Đồng thời và hiệu năng
- Máy demo: Windows 11, RTX 4050 Laptop 6 GB ⇒ LLM xử lý **một lần gọi tại một thời điểm** (`OLLAMA_NUM_PARALLEL=1`); hai chế độ dùng **chung** semaphore.
- D28: nhận vào hàng đợi khi `eta_seconds ≤ QA_MAX_WAIT_SECONDS` (150) **và** số câu đang chờ < `QA_MAX_QUEUE` (8); ngược lại 503 `BUSY` + `Retry-After` + `details {queue_size, eta_seconds}`.
- ETA (contract 8.9, mở rộng): `eta_seconds = ceil(Σ thời gian ước lượng của các câu đứng trước / 1000)`, mỗi câu ước lượng bằng trung bình `ms_total` 20 câu không cache gần nhất **của chế độ đó**; chưa có lịch sử ⇒ 15 giây (tra cứu), `CASE_DEFAULT_ETA_SECONDS` (mặc định **24** = trung vị 15 câu chạy thật ở C3.6; trước đó giả định 45).
- D29: rate limit theo `user_id`: `RATE_LIMIT_LOOKUP=10/minute`, `RATE_LIMIT_CASE=3/minute`.
- PhoBERT chạy CPU; engine (cả `CaseEngine`) nạp một lần trong lifespan; `/health` báo `engine: loading` tới khi xong (gửi câu hỏi lúc đó ⇒ 503 `ENGINE_NOT_READY`).
- `OLLAMA_TIMEOUT` (600 s) đủ cho `num_predict` 1200; kiểm ở C3.
- Tham khảo đo trước đây (tra cứu, GPU T4, `keep_alive=0`): TB 14,2 s, p95 29,7 s, ~1.617 token/câu. Tình huống (C3.6, máy demo, Qwen3.5-4B): trung vị 23,8 s, p95 53,7 s, TB 28,6 s; tối đa 3 lần gọi LLM, tổng token vào ≤ 7.062 cho 3 lần gọi.

### 11.3 Tính tái lập
- `keep_alive=30m` khi phục vụ; parity nhánh LLM luôn `0`.
- Kiểm `prompt_sha`, `config_version`, `case_config_version` lúc khởi động (`core/integrity.py`); lệch ⇒ WARNING nêu rõ.

### 11.4 Môi trường chạy
Như 2.0 (Docker Desktop WSL2 cho postgres/neo4j/redis; `uv run uvicorn …`; `OLLAMA_BASE_URL`; `pathlib`; LF trừ `data/**`).

### 11.5 Quan sát
Log JSON có `request_id`; không log `user_id` kèm nội dung. Token, thời gian, số lần gọi LLM, chế độ lưu theo từng câu trả lời; truy vấn mẫu `docs/ops/queries.sql` (có tách theo `mode`).

---

## 12. Kiểm thử

### 12.1 Mức test
| Loại | Phạm vi | CI? |
|---|---|---|
| unit | privacy; JWT (hai secret, hết hạn, sai chữ ký); argon2; quy tắc username; ánh xạ schema; **case_mapper** (mọi enum phụ lục B.3, `content` 8.7.6, `status`); cache key (có mode); rate limit; ETA (theo mode, chặn 150 s); `rrf`; `PgVectorIndex`; `llm_client` (`json_mode=False` không có khoá `format`, `LLMError`); test port từ `test_case.py` và `test_s6.py` (router chỉ test hàm, trích tình tiết, `build_queries`, `case_context`, parse/validate IRAC, 8 test phương án A, KL1, khung dự phòng không bị giả mạo cờ `khung`, giới hạn E5) | Có |
| api | mọi endpoint ở `QA_MODE=mock`, mọi kịch bản mock (kể cả `case_*`), mã lỗi (`UNAUTHORIZED`, `USERNAME_TAKEN`, `INVALID_CREDENTIALS`, `MODE_UNAVAILABLE`, `BUSY` có `eta_seconds`) | Có |
| contract | `/openapi.json` khớp `contract/openapi.yaml` v2.2.0; `validate_examples.py`; mọi response trong test api được validate | Có |
| hồi quy tra cứu | request không có `mode` và `mode = lookup` ⇒ kết quả **giống hệt** khi chưa có nhánh tình huống (tương đương `test_tra_cuu_giong_het_legalqa`) | Có (với engine mock) / `-m parity` |
| integration (`-m integration`) | Postgres / Neo4j / Redis thật; Ollama tắt ⇒ tình huống ra khung dự phòng + `LLM_UNAVAILABLE`, không 500; LLM timeout giữa chừng ⇒ `LLM_FAILED`; 2 request đồng thời (1 tra cứu `llm`, 1 tình huống `extractive`) không ảnh hưởng nhau | Không |
| parity (`-m parity`) | 12.2 | Không |
| smoke tình huống (`-m case_smoke`) | 16 câu `cases_mau.jsonl` với Ollama thật: chỉ kiểm không lỗi + đúng schema; **không** dùng làm số liệu chất lượng | Không |
| load | 12.4 | Không |

### 12.2 Parity (cổng bắt buộc của S1 **và** C2)
Như 2.0: tham chiếu `reference_dev50.jsonl` (engine gốc, máy demo, CPU, `today = 2026-11-03`, `extractive`); cổng P1–P4 50/50; phụ: nhánh LLM `keep_alive=0`, latency NxGraph vs Neo4j; chạy với cả hai `GRAPH_BACKEND`. **Chạy lại sau C2** (đã thêm nhánh tình huống + mở rộng `llm_client`). Fail ⇒ không sang session sau.

### 12.3 Dữ liệu test
Chỉ `qa_dev.jsonl`, `cases_mau.jsonl`, `mock_llm.jsonl` và fixture tự tạo. **Không bao giờ dùng `qa_test`.** `mock_llm.jsonl` là câu trả lời viết tay (10 dòng), chỉ dùng cho unit test; với RRF + PhoBERT ngữ cảnh có thể khác bản BM25 ⇒ kiểm lại kỳ vọng khi port.

### 12.4 Load test (S4)
Locust trên máy demo, Ollama thật; mỗi user ảo **đăng ký một tài khoản** trước khi hỏi. 1 / 3 / 5 / 10 user; bộ (a) câu DEV không trùng, (b) 50% câu lặp, (c) 80% tra cứu + 20% tình huống. Đo: p50/p95 theo chế độ, throughput, tỉ lệ 429/503, cache hit, VRAM đỉnh, độ lệch `eta_seconds`. Kết quả: `docs/loadtest/REPORT.md`.

---

## 13. Kế hoạch session

**Quy tắc chung**: đầu session liệt kê việc và chờ xác nhận; cuối session chạy `ruff check`, `ruff format --check`, `pytest` → ghi `docs/SESSION_LOG.md` → liệt kê DoD đạt/chưa → **dừng, chờ sign-off**.

**Thứ tự**: `S0 → SA → S1 → S2 → C1 → C2 → C3 → S3 → S4`.
**Tính năng đính kèm (phụ lục E, 2.5.0)**: `Bước 0 → DK0 → DK1 → DK2 → DK4`; FDK1, FDK2 ở chat frontend sau DK0 (dùng mock) và DK1/DK2 (máy thật); **DK3 hoãn** (D37).
Session đã sign-off theo PRD 2.0 không làm lại, **trừ** phần tài khoản (SA). S0 chưa làm ⇒ làm S0 rồi SA liền nhau (hoặc gộp, ghi rõ trong SESSION_LOG).

### S0 — Nền móng + contract (mock) — như 2.0 (0.1–0.7)
Nếu contract lúc đó đã là v2.0.0 trở lên thì làm theo contract đó luôn và **bỏ qua SA**.

### SA — Tài khoản người dùng (contract v2.0.0)
| # | Việc |
|---|---|
| A.1 | Kiểm `contract/openapi.yaml`: `info.version` < 2.0.0 ⇒ **dừng, báo nhóm** (contract v2.0.0 do nhánh frontend làm ở FS0; không tự sửa contract trong session này) |
| A.2 | `core/security.py`: argon2, JWT người dùng (`USER_JWT_SECRET`, `USER_TOKEN_TTL_HOURS`, `USER_TOKEN_TTL_REMEMBER_DAYS`), tách hẳn JWT admin |
| A.3 | Bỏ `X-Client-Id` khỏi middleware, CORS, schema, test; dependency `current_user` |
| A.4 | `/auth/register`, `/auth/login`, `/auth/me`; rate limit login/register (in-memory ở mock) |
| A.5 | Mock: user in-memory; mọi tài nguyên lọc theo `user_id`; `/documents/{doc_id}/outline` (dựng từ `data/corpus/units.jsonl`, không có ⇒ dùng ví dụ contract) |
| A.6 | Nếu đã có migration theo 2.0: migration mới (9.1), xoá dữ liệu `client_id` thử |
| A.7 | Test unit + api + contract cho toàn bộ trên |

**DoD**: test contract pass với v2.0.0; đăng ký → đăng nhập → hỏi → xem lịch sử chạy ở mock; token người dùng gọi `/admin/*` ⇒ 401; tài nguyên của user khác ⇒ 404; `X-Client-Id` không còn trong code.

### S1 — Hạ tầng + engine tra cứu + parity — như 2.0 (1.1–1.8), bảng `users` có trong migration đầu (hoặc migration A.6).

### S2 — Dịch vụ hỏi đáp thật (tra cứu) — như 2.0 (2.1–2.7), thêm:
- 2.3: hàng đợi theo **D28** (chặn theo ETA) và ETA theo chế độ (lúc này mới có tra cứu).
- 2.5: tài nguyên lọc theo `user_id`; repository `user_repo`.

### X1 — Câu xã giao, contract v2.1.0 (phụ lục D) — làm 2026-11-18, sau S4
| # | Việc |
|---|---|
| X1.1 | PRD 2.2.0: D31, phụ lục D; nhánh tình huống dời sang contract v2.2.0 |
| X1.2 | Contract v2.1.0: `AnswerStatus.chitchat`, `AdminStats.questions.chitchat`, ví dụ, `API_CONTRACT.md` mục 4.2, 5.1, 6, 8, 12 |
| X1.3 | `app/services/small_talk.py` + test (50 câu `qa_dev` không khớp) |
| X1.4 | Gắn vào `QaService`; migration 0004 (ràng buộc `status`); bỏ câu xã giao khỏi ETA |
| X1.5 | `/admin/stats`: đếm riêng `questions.chitchat`, loại khỏi mọi số khác |
| X1.6 | Kiểm tra (CI, integration, parity), chạy thử Docker, SESSION_LOG |

DoD: đủ 5 nhóm ở D.1; câu có nội dung khác ("xin chào, cho hỏi…") vẫn vào engine; parity 50/50; frontend: việc của chat frontend (D.5).

### R1 — Xuất kết quả trả lời ra JSON (D32) — làm 2026-11-19, sau X1
| # | Việc |
|---|---|
| R1.1 | PRD 2.3.0: D32, R1; `.gitignore` thêm `runs/` |
| R1.2 | `scripts/export_answers.py` + test integration |
| R1.3 | `scripts/batch_ask.py` + test (app mock) |
| R1.4 | Chạy thật 40 câu `cau_hoi_so_sanh_LLM_40` × 2 chế độ ⇒ một file JSON; kiểm tra; SESSION_LOG |

File JSON: `export` (thời điểm, bộ lọc, commit git), `backend` (`app_version`, `api_version`, `qa_mode`, LLM + digest, `prompt_sha`, `config_version` hiện tại, `dense_encoder`, `graph_backend`), `summary` theo chế độ (đếm `status`, thời gian p50/p95/TB, token, 👍/👎, các `config_version` gặp), `results` (mỗi câu: `qid` nếu có, câu hỏi, các trường của `AssistantMessage` (`status`, `content`, `citations`, `usage`, `timings_ms`…), `debug` đủ `analysis`/`context`/`check`/`first_draft`/`tries`/`fallback`, `feedback`, `config_version`, tên tài khoản). `batch_ask` từ chối file câu hỏi có tên chứa `qa_test`, `qa_bo_227`, `phieu_duyet`, `test_dieu`; xoá cache câu trả lời trước khi chạy (tắt bằng `--keep-cache`); chạy tiếp được khi bị ngắt; 429 ⇒ chờ `Retry-After`, 401 ⇒ đăng nhập lại.

DoD: một lệnh ra một file JSON đủ các phần trên; xuất lại cùng bộ lọc ra cùng `results`; test pass; không đổi `contract/`, `app/engine/`.

### C1 — Contract v2.2.0 (nhánh tình huống)
| # | Việc |
|---|---|
| C1.1 | Áp dụng **phụ lục B** vào `contract/openapi.yaml` |
| C1.2 | Ví dụ tình huống **chưa làm ở C1** (cần engine thật, D33): `assistant_message_case_fallback.json`, `assistant_message_case_out_of_scope.json` ở **C2.7** (khung dự phòng, `llm = None`), `assistant_message_case_answered.json` + `sse_case_answered.txt` ở **C3.7** (lần chạy thật); **không** viết tay. C1 chỉ thêm ví dụ request `send_message_request_case.json` |
| C1.3 | `API_CONTRACT.md`: mục 4.4 (stage `extracting_facts`, nhãn), 4.7 (`MODE_UNAVAILABLE`), 5.5 (hiển thị tình huống), 6 (enum mới), 8 (quy tắc 18–21 theo B.6), 12 (dòng v2.2.0) |
| C1.4 | `openapi-spec-validator` + `validate_examples.py` |
| C1.5 | Backend khớp contract ngay (không đánh dấu test "chờ C3"): `app/schemas/case.py` + trường mới; tra cứu trả `mode = lookup`, `case_analysis = null`; `/meta.case_analysis = null`; `mode = case_analysis` ⇒ 409 `MODE_UNAVAILABLE` tới khi xong C3 |

**DoD**: spec hợp lệ; mọi ví dụ khớp schema; **không xoá, không đổi tên** trường nào của v2.0.0/v2.1.0; mục 12 ghi rõ thay đổi `Usage.llm_calls` (max 3) và `DebugInfo.check` (nullable) và ghi "ví dụ tình huống bổ sung ở C2.7, C3.7". Frontend chỉ dùng chế độ tình huống sau C3.

### C2 — Vendor + port engine tình huống
| # | Việc |
|---|---|
| C2.1 | Commit vendor từ `a09a0c2` (mục 3): 4 file `src/case_*.py`, `irac.py` → `app/engine/case/`; `test_case.py`, `test_s6.py`; `cases_mau.jsonl`, `mock_llm.jsonl` |
| C2.2 | `llm_backends` (8.7.3, đã có): **không sửa**, chỉ thêm test (body tra cứu không có `format`, `json_mode`, `max_tokens`, `LLMError`) |
| C2.3 | Pha A: đường dẫn qua `Settings`, import tương đối, `CaseEngine` theo 8.7.4 (nhận `LegalQA`, chữ ký theo request, `on_stage`), `case_config_version` |
| C2.4 | Port test `test_case.py`, `test_s6.py` → `tests/unit/case/`; chỉnh kỳ vọng cho ngữ cảnh RRF + PhoBERT (12.3) |
| C2.5 | **Chạy lại parity 12.2** (hai `GRAPH_BACKEND`) |
| ~~C2.6~~ | Pha B nhánh tình huống — **bỏ** (như Pha B tra cứu, 2026-11-16) |
| ~~C2.7~~ | Dời vào **C3.7** (2026-11-19): ví dụ khung dự phòng / ngoài phạm vi cần `case_mapper` (C3.2); lấy qua API thật + `export_answers.py` như ví dụ `case_answered`, không viết script riêng |

**DoD**: parity P1–P4 50/50; test tình huống pass; diff `app/engine/` ngoài `case/` **rỗng**; file vendor trùng byte với `a09a0c2`.

### C3 — Service + API + DB cho tình huống
| # | Việc |
|---|---|
| C3.1 | Migration: cột `mode`, `case_analysis`, `ms_facts` (9.1); tin nhắn assistant đã có đặt `mode = 'lookup'` |
| C3.2 | `qa_service` rẽ nhánh theo `mode`; `case_mapper` (8.7.6, phụ lục B.3); `CASE_ANALYSIS_ENABLED` + 409 `MODE_UNAVAILABLE`; `/meta.case_analysis` |
| C3.3 | SSE stage `extracting_facts`; ETA theo chế độ (`CASE_DEFAULT_ETA_SECONDS`); rate limit `RATE_LIMIT_CASE`; cache key có `mode` (9.3) |
| C3.4 | Privacy D25; fallback `LLM_UNAVAILABLE` / `LLM_FAILED` cho nhánh tình huống |
| C3.5 | Mock: kịch bản `case_*` |
| C3.6 | Test api + contract + integration (12.1); smoke 16 tình huống: `batch_ask.py` thêm `--mode` ⇒ `runs/cases_mau.json` (Ollama thật, D33) |
| C3.7 | Từ lần chạy C3.6: ví dụ `assistant_message_case_answered.json` + `sse_case_answered.txt`, và (từ C2.7) `assistant_message_case_fallback.json` (`generator = extractive`), `assistant_message_case_out_of_scope.json`; đặt `CASE_DEFAULT_ETA_SECONDS` theo trung vị đo được; kiểm `prompt_tokens + 1200 < 8192`; mock `case_*` dùng các ví dụ này |

**DoD**: hỏi end-to-end `mode = case_analysis` với Ollama thật; request không `mode` ⇒ giống v2.0.0; 2 request đồng thời khác chế độ không ảnh hưởng nhau; Ollama tắt ⇒ khung dự phòng, không 500; DB không có trường chữ tự do của tình tiết; smoke 16/16 không lỗi; có đủ 3 ví dụ tình huống thật.

### S3 — Cache, rate limit, admin, vận hành — như 2.0 (3.1–3.4); cache và rate limit theo 9.3 / D29 (đã có `mode`).

### S4 — Load test + tài liệu — như 2.0, kịch bản 12.4 (có tài khoản, có tỉ lệ tình huống).

**Thứ tự cắt nếu thiếu thời gian**: S4 rút gọn (bỏ bộ c) → C2.6 → Pha B tra cứu → `/admin/stats` nâng cao → **toàn bộ C1–C3** (khi đó `CASE_ANALYSIS_ENABLED=false`, nhánh tình huống chỉ demo trên Streamlit). **Không cắt**: SA, parity S1 và C2 (nếu làm C2), S2.

### Bước 0 — Đưa tính năng đính kèm vào PRD (2026-12-14, chỉ tài liệu)
PRD 2.5.0: D5 sửa, D34–D42, mục 2, 3, 13, phụ lục E (đã chỉnh so với bản Word của nhóm, xem E.12); `CLAUDE.md` bỏ "OCR" khỏi danh sách cấm, trỏ về phụ lục E. Không đổi code, contract.

### DK0 — Contract v2.3.0 (tệp đính kèm + Kiểm tra văn bản)
| # | Việc |
|---|---|
| DK0.1 | Áp dụng **E.7** vào `contract/openapi.yaml` (chỉ thêm; không có phần của DK3) |
| DK0.2 | Ví dụ: request `send_message_request_doc_check.json`, lỗi mới (E.7.3). Ví dụ **không viết tay** khi cần chạy thật: `attachment_ready.json`, `attachment_failed.json`, `attachment_text.json` ở **DK1** (tải ảnh mẫu thử thật, ghi "minh hoạ" ở mục 10 contract, Q-DK5); `assistant_message_doc_check.json` ở **DK2** (chạy thật, không LLM) |
| DK0.3 | `API_CONTRACT.md`: 3 (endpoint), 4.4 (stage `checking_references`), 4.7 (lỗi tệp), 5.x (hiển thị `doc_check`), 6 (enum), 8 (quy tắc 22–26 theo E.7.5), 10, 12 (dòng v2.3.0) |
| DK0.4 | `openapi-spec-validator` + `validate_examples.py` |
| DK0.5 | Backend khớp contract ngay (như C1.5): schema + trường mới; `attachment_ids = []`, `doc_check = null` ở mọi câu trả lời; `/meta.attachments = null`, `/meta.doc_check = null`; endpoint tệp và `mode = doc_check` ⇒ 409 `MODE_UNAVAILABLE` tới khi xong DK1 / DK2 |

**DoD**: spec hợp lệ; mọi ví dụ khớp schema; **không xoá, không đổi tên** trường nào của v2.2.0; request không có `attachment_ids` ⇒ hành vi giống hệt v2.2.0 (toàn bộ test cũ không đổi kỳ vọng).

### DK1 — Đọc tệp + kho chữ
| # | Việc |
|---|---|
| DK1.1 | Cài Tesseract + `vie` (máy demo, image Docker); `uv add` thư viện (E.2.2); cấu hình qua `Settings` (`TESSERACT_CMD`, `ATTACH_*`, `OCR_MAX_PARALLEL`, `OCR_WARN_CONF`, `RATE_LIMIT_UPLOAD`, `ATTACHMENTS_ENABLED`) |
| DK1.2 | `app/attachments/`: `extract.py` (E.3.1–E.3.2, mã tham chiếu `preprocess_page()`), `chunking.py` (E.3.4), `detectors.py` (E.3.5) |
| DK1.3 | Migration 0006: bảng `attachments`, `attachment_chunks`; `messages.attachment_ids`, `messages.doc_check`, ràng buộc `mode` thêm `doc_check` (E.8) |
| DK1.4 | Repository (theo mẫu `repositories/` hiện có: Postgres + bản in-memory cho mock); `services/attachment_service.py`; 6 endpoint (E.7.1); quyền sở hữu (404), hết hạn (410) |
| DK1.5 | Tác vụ nền xoá tệp hết hạn (10 phút); `purge_logs.py` xoá tệp còn sót; rate limit tải lên; `/meta.attachments` |
| DK1.6 | Mock: kịch bản tệp (ready / failed / cảnh báo) |
| DK1.7 | Test (E.10) + ví dụ `attachment_*.json` từ ảnh mẫu thử thật |

**DoD**: tải ảnh / PDF mẫu thử ⇒ `ready` với đoạn đúng trang; mẫu S2 không báo `ID_DOCUMENT`; không còn tệp gốc trên đĩa sau khi xử lý (kể cả khi lỗi); request không tệp giữ nguyên body gửi Ollama; `ATTACHMENTS_ENABLED=false` ⇒ hệ thống như v2.2.0.

### DK2 — Kiểm tra văn bản (`doc_check`)
| # | Việc |
|---|---|
| DK2.1 | Commit vendor bộ đọc cụm tham chiếu Ch.10 (mục 3) → `app/engine/doc_check/refs.py`; thêm khoảng "Điều a đến Điều b", "các Điều a, b và c" ở file riêng (không sửa file vendor) |
| DK2.2 | `app/engine/doc_check/doc_check.py` (E.5): xác định văn bản theo **từng cụm**, tra corpus + đồ thị, đối chiếu con số |
| DK2.3 | `qa_service`: `mode = doc_check` (D36, D37), mapper, nội dung văn bản thuần (E.5.3), `DOC_CHECK_ENABLED`, `/meta.doc_check`, stage `checking_references`; mock |
| DK2.4 | Test (E.10); ví dụ `assistant_message_doc_check.json` chạy thật; **chạy lại parity 12.2** |

**DoD**: mẫu kiểm tra văn bản ra đúng 6 dòng của E.5.2; `usage.llm_calls = 0`; parity 50/50; diff `app/engine/` ngoài `doc_check/` **rỗng**.

### DK4 — Đo + video dự phòng
Đo trên laptop demo: thời gian OCR mỗi trang theo biến thể ảnh, thời gian một câu `doc_check`, ảnh hưởng tới câu tra cứu / tình huống chạy cùng lúc; quay video dự phòng. Kết quả: `docs/loadtest/ATTACHMENTS.md`. (Đo trên máy cloud hoãn cùng D40.)

### DK3 — Tệp trong Phân tích tình huống — **HOÃN** (D37, E.4)

**Thứ tự cắt (đính kèm)**: PDF scan → sửa đoạn trong trình xem (frontend) → DK4 rút gọn. **Không cắt**: cờ tắt (D42), hồi quy request không tệp, không lưu tệp gốc, xoá sau 24 giờ.

---

## 14. Rủi ro

| Rủi ro | Ảnh hưởng | Giảm thiểu |
|---|---|---|
| Đầu vào (mục 3) thiếu hoặc lệch | Không chạy được | `verify_inputs.py`; thiếu thì dừng |
| Contract v2.0.0 chưa có khi đến SA | Chặn SA | A.1 dừng và báo; nhánh frontend làm FS0 |
| Thêm nhánh tình huống làm lệch tra cứu | Mất G3 | D22; test body `llm_client`; hồi quy; parity lại ở C2 |
| Bản Streamlit dùng trạng thái chung (`set_llm`, `cfg`) | Request lẫn nhau | 8.7.4; test đồng thời |
| Câu tình huống chậm (30–60 s, chưa đo) | Chờ lâu, frontend bỏ khôi phục | D28 chặn theo ETA 150 s; ETA theo chế độ; rate limit 3/phút |
| Prompt IRAC + 8 đoạn + 1200 token ra vượt `num_ctx` 8192 | Cắt ngữ cảnh, sai | Đo ở C3.6; C3 kiểm `prompt_tokens + 1200 < 8192`, vượt ⇒ log WARNING |
| E5 báo nhầm khi LLM diễn đạt lại điều kiện | Dự phòng nhiều hơn cần | Chấp nhận; quyết định sau số đo C3.6 (Q7) |
| Nhánh tình huống chưa đánh giá | Bị hỏi khi bảo vệ | `/meta.case_analysis.experimental = true`; UI ghi "thử nghiệm"; không đưa số liệu |
| Lời kể tình huống chứa dữ liệu cá nhân | Vi phạm G5 | D25; che PII câu hỏi; LLM local |
| Thời gian ít | Trễ | Thứ tự cắt mục 13 |

---

## 15. Câu hỏi mở (không chặn S0–S2)
| ID | Câu hỏi | Mặc định |
|---|---|---|
| Q2 | Sau parity lần 1: giữ hay xoá phần hiệu lực còn sót? | Giữ |
| Q3 | Tên repo GitHub, public hay private? | `graphrag-phobert-legalqa-app`, private |
| Q4 | Nơi lưu artifacts? | Drive nhóm |
| Q5 | Phiên bản Ollama trên máy demo (Kaggle 0.40.6; tài liệu Ch.20 ghi máy demo 0.40.9)? | Ghi đúng `ollama --version` vào SESSION_LOG ở S2; không ảnh hưởng parity (extractive) |
| Q6 | ~~S5 xong khi nào?~~ Đã chốt (D33): thay bằng lần chạy thật trên máy demo ở C3.6 | — |
| Q7 | Xử lý E5 báo nhầm trong nhánh tình huống? | Giữ hành vi hiện tại |
| Q8 | Giới hạn 1.000 ký tự có đủ cho lời kể tình huống? | Giữ 1.000 |

---

## Phụ lục A — Contract v2.0.0 (tài khoản)
Nguồn: `docs/PRD_FRONTEND.md` **phụ lục A** (A.1–A.6). Backend hiện thực đúng phần đó ở session SA. Tóm tắt: bỏ `X-Client-Id` / `CLIENT_ID_REQUIRED`; thêm `UserBearer`; thêm `/auth/register`, `/auth/login`, `/auth/me`, `/documents/{doc_id}/outline`; schema `User`, `RegisterRequest`, `LoginRequest` (`remember`), `AuthToken`, `DocumentOutline`, `OutlineNode`; mã lỗi `USERNAME_TAKEN` (409); `/documents*`, `/units/*` cần đăng nhập; `/meta`, `/health` công khai.

## Phụ lục B — Contract v2.2.0 (nhánh tình huống) — chỉ THÊM, tương thích ngược

### B.1 Request
`SendMessageRequest` thêm `mode: AnswerMode` (mặc định `lookup`). `AnswerMode` = `lookup | case_analysis`.

### B.2 Schema
```yaml
AssistantMessage:            # thêm 2 trường (required, có thể null như các trường khác)
  mode:          { $ref: AnswerMode }                     # chế độ đã xử lý; có ngay từ lúc pending
  case_analysis: { anyOf: [ { $ref: CaseAnalysis }, { type: "null" } ] }   # null khi mode = lookup hoặc chưa completed

CaseAnalysis:
  required: [label, facts, issue, rules, application, conclusion, follow_up_questions, is_fallback_frame, refused_by_rule, check]
  properties:
    label:               { $ref: CaseLabel }
    facts:               { $ref: CaseFacts }
    issue:               { type: string }
    rules:               { type: array, items: { type: string } }        # giữ mã [..] trong chuỗi
    application:         { type: array, items: { $ref: ApplicationItem } }
    conclusion:          { type: string }                                # đã tách phần "Cần hỏi thêm"
    follow_up_questions: { type: array, items: { type: string } }
    is_fallback_frame:   { type: boolean }
    refused_by_rule:     { type: boolean }                               # S6: ngoài phạm vi theo quy tắc, không gọi LLM IRAC
    check:               { $ref: CaseCheck }

ApplicationItem:
  required: [line, fact, condition, verdict, citation_ids]
  properties:
    line:         { type: string }                                   # nguyên dòng ÁP DỤNG
    fact:         { type: [string, "null"] }
    condition:    { type: [string, "null"] }
    verdict:      { anyOf: [ { $ref: ApplicationVerdict }, { type: "null" } ] }   # null khi dòng sai dạng (F4)
    citation_ids: { type: array, items: { $ref: UnitIdString } }

CaseFacts:                    # CHỈ trường giá trị đóng (D25)
  required: [role, domain, data_type, actions, consent, paid, source]
  properties:
    role:      { $ref: CaseRole }
    domain:    { $ref: CaseDomain }
    data_type: { $ref: CaseDataType }
    actions:   { type: array, items: { $ref: CaseAction } }
    consent:   { $ref: CaseConsent }
    paid:      { type: [boolean, "null"] }
    source:                    # trường nào lấy từ LLM, trường nào từ quy tắc
      type: object
      propertyNames: { enum: [role, domain, data_type, actions, consent, paid] }
      additionalProperties: { type: string, enum: [llm, rule, rule_and_llm] }   # rule_and_llm chỉ cho actions (S6)

CaseCheck:
  required: [passed, refused, format_issues, errors, warnings, cited_ids, last_llm_attempt]
  properties:
    passed:           { type: boolean }
    refused:          { type: boolean }
    format_issues:    { type: array, items: { $ref: FormatIssue } }
    errors:           { type: array, items: { $ref: CaseCheckIssue } }
    warnings:         { type: array, items: { $ref: CaseCheckIssue } }
    cited_ids:        { type: array, items: { $ref: UnitIdString } }
    last_llm_attempt: { anyOf: [ { $ref: CaseCheck }, { type: "null" } ] }   # kiểm tra lần sinh LLM cuối khi rơi về khung dự phòng

FormatIssue:    { required: [code, section, message], properties: { code: FormatIssueCode, section: CaseSection|null, message: string } }
CaseCheckIssue: { required: [code, section, sentence_index, target, score, message] }   # = CheckIssue + section
```

### B.3 Enum (đầy đủ, kèm ánh xạ từ engine)
| Enum | Giá trị contract ← engine |
|---|---|
| `AnswerMode` | `lookup`, `case_analysis` |
| `CaseLabel` | `violation` ← vi_pham · `no_violation` ← khong_vi_pham · `obligation_required` ← phai_thuc_hien · `needs_more_info` ← can_them_thong_tin · `out_of_scope` ← ngoai_pham_vi · `no_conclusion` ← khong_ket_luan (chỉ khung dự phòng) |
| `ApplicationVerdict` | `met` ← ĐÁP ỨNG · `not_met` ← KHÔNG ĐÁP ỨNG · `unclear` ← CHƯA RÕ |
| `CaseRole` | `controller` ← ben_kiem_soat · `processor` ← ben_xu_ly · `third_party` ← ben_thu_ba · `state_agency` ← co_quan_nha_nuoc · `data_subject` ← chu_the_du_lieu · `unknown` ← khong_ro |
| `CaseDomain` | `general` ← chung · `advertising` ← quang_cao · `employment` ← lao_dong · `recruitment` ← tuyen_dung · `health_insurance` ← suc_khoe_bao_hiem · `banking_finance` ← tai_chinh_ngan_hang · `social_media` ← mang_xa_hoi · `cloud_computing` ← dien_toan_dam_may · `children` ← tre_em · `other` ← khac |
| `CaseDataType` | `basic` ← co_ban · `sensitive` ← nhay_cam · `children` ← tre_em · `biometric` ← sinh_trac_hoc · `location` ← vi_tri · `unknown` ← khong_ro |
| `CaseAction` | `collection` ← thu_thap · `sharing_disclosure` ← chia_se_cung_cap · `trading` ← mua_ban · `cross_border_transfer` ← chuyen_xuyen_bien_gioi · `breach` ← lo_lot · `advertising` ← quang_cao · `deletion` ← xoa_huy · `request_refusal` ← tu_choi_yeu_cau · `monitoring` ← giam_sat · `storage` ← luu_tru · `consent_withdrawal` ← rut_lai_dong_y · `credit_scoring` ← cham_diem_tin_dung · `document_verification` ← xac_thuc_giay_to · `public_disclosure` ← cong_khai |
| `CaseConsent` | `given` ← co · `not_given` ← khong · `silence` ← im_lang · `withdrawn` ← rut_lai · `unknown` ← khong_ro |
| `FormatIssueCode` | `F1` thiếu mục · `F2` nhãn không hợp lệ · `F3` dòng QUY ĐỊNH không có mã · `F4` dòng ÁP DỤNG sai dạng / thiếu đánh giá · `LLM` lỗi gọi LLM |
| `CaseSection` | `rules`, `application`, `conclusion` |
| `CheckIssueCode` | thêm `KL1` (cảnh báo: kết luận chắc chắn trong khi mọi dòng áp dụng đều chưa rõ) |
| `Stage` | thêm `extracting_facts` |
| `CitationSource` | thêm `attached` ← dinh_kem (S6: đính kèm `ND330_2026.D7.K1` theo quy tắc mức phạt); dùng cho cả `citations` và `debug.context` |
| `ErrorCode` | thêm `MODE_UNAVAILABLE` (409) |

### B.4 Sửa nhỏ (không phá vỡ với client tra cứu)
- `Usage.llm_calls`: `maximum` 2 → **3**.
- `DebugInfo.check`: `CitationCheck` → `CitationCheck | null` (null ở chế độ tình huống; kiểm tra nằm ở `case_analysis.check`).
- `BUSY` `details`: thêm `eta_seconds`.
- `effective_note` của câu tình huống = cảnh báo hiệu lực của engine (S6), như tra cứu.

### B.5 `/meta`
Thêm `case_analysis` (bắt buộc, **có thể `null`** khi server chưa có nhánh tình huống): `{ enabled: boolean, experimental: true, prompt_sha_facts: "c5671abff418", prompt_sha_irac: "df4fa4223d7a", config_version: string, default_eta_seconds: integer, refusal: string }`. Câu từ chối chuẩn (REFUSAL_CASE) nằm ở `case_analysis.refusal`, **không** thêm vào `texts` (chốt ở C1, 2026-11-19: backend chưa có engine tình huống thì không có câu này, không chép tay).

### B.6 Quy tắc thêm vào `API_CONTRACT.md` mục 8 (đánh số 18–21 vì v2.1.0 đã dùng tới 17)
12. `mode` không gửi ⇒ `lookup`; hành vi giống hệt v2.0.0.
13. Ánh xạ `status` của tình huống theo 8.7.6 PRD backend; `content` là văn bản thuần theo khuôn 8.7.6.
14. `case_analysis` không bao giờ chứa lời kể tự do của người dùng.
15. Hàng đợi chặn theo ETA (D28); ETA theo chế độ.

## Phụ lục D — Câu xã giao (contract v2.1.0) — chỉ THÊM
Người dùng duyệt qua chat ngày 2026-11-18 (cách "A + G", hiển thị bằng trạng thái riêng). Ngoài phạm vi PRD 2.1 ban đầu.

### D.1 Nhận diện (`app/services/small_talk.py`)
- Chuẩn hoá: chữ thường, bỏ dấu tiếng Việt (`đ` → `d`), chỉ giữ chữ và số, bỏ từ đệm ở hai đầu (`ơi`, `ạ`, `vậy`, `nhé`…).
- **Khớp cả câu** với danh sách cách nói cố định của từng nhóm. Câu còn nội dung khác ("xin chào, cho hỏi mức phạt…", "chào bán dữ liệu…") **không khớp** ⇒ đi vào engine như cũ.
- Test bắt buộc: 50 câu `qa_dev` không câu nào khớp.

| Nhóm | Ví dụ cách nói | Câu trả lời |
|---|---|---|
| `greeting` | xin chào, chào bạn, hello, hi, alo | Chào, giới thiệu một câu, gợi ý 2 câu hỏi mẫu |
| `about` | bạn là ai, bạn làm được gì, LegalQA là gì, bạn có phải luật sư không, bạn là người thật à | Hệ thống máy, không phải luật sư; phạm vi; số văn bản có toàn văn (lấy từ `/documents`); câu ngoài phạm vi ⇒ "Không tìm thấy căn cứ"; câu miễn trừ |
| `thanks` | cảm ơn, cám ơn, thanks, ok | Cảm ơn, mời hỏi tiếp |
| `goodbye` | tạm biệt, bye, hẹn gặp lại | Chào tạm biệt |
| `empty` | không có chữ/số nào: "?", "...", "👍" | Chưa hiểu câu hỏi, gợi ý 1 câu hỏi mẫu |

Câu trả lời là hằng số tiếng Việt trong code (không gọi LLM). Câu hỏi mẫu do nhóm tự đặt, không lấy từ `qa_test`.

### D.2 Xử lý
- Sau xác thực, validate, kiểm engine sẵn sàng và **rate limit** (vẫn tính như một câu hỏi). Bỏ qua: cache, kiểm tra `BUSY`, hàng đợi, engine, LLM.
- Lưu như câu hỏi thường (che PII, đặt tiêu đề hội thoại). Tin nhắn trả lời: `state = completed`, `status = chitchat`, `generator = null`, `citations = []`, `as_of = null`, `usage = null`, `cache_hit = false`, `timings_ms` có (`queue_wait = retrieval = 0`), `debug = null` kể cả khi xin debug. Phản hồi 👍/👎 vẫn được.
- SSE: `message.created` → `answer` → `done` (không có `status`).
- Không ghi cache; không tính vào ETA hàng đợi. Chế độ mock xử lý giống hệt.

### D.3 Contract v2.1.0 (tương thích ngược về request; client phải hiểu giá trị enum mới)
- `AnswerStatus` thêm `chitchat`; `AdminStats.questions` thêm `chitchat` (bắt buộc).
- Ví dụ `assistant_message_chitchat.json`, `sse_chitchat.txt`; `admin_stats.json` thêm trường.
- `API_CONTRACT.md`: 4.2 (luồng ngắn), 5.1 (hiển thị), 6 (enum), 8 (quy tắc 17), 12 (lịch sử).
- DB: migration 0004 mở rộng ràng buộc `ck_messages_status`.

### D.4 Thống kê admin
`questions.chitchat` đếm riêng. Câu xã giao **không** tính vào `questions.total` và mọi số khác (generator, phản hồi, đồ thị, token, thời gian, `llm_calls_avg`, `check_issues`).

### D.5 Frontend (việc của chat frontend, `docs/PRD_FRONTEND.md`)
- Hiển thị `chitchat` như tin nhắn thường: không nhãn trạng thái, không chip/thẻ căn cứ, không thêm câu miễn trừ, không panel kỹ thuật; vẫn có 👍/👎.
- (G) Gợi ý trong ô nhập và câu hỏi mẫu bấm được ở hội thoại trống.

### D.6 Không làm
- Câu vu vơ ngoài danh sách ("hôm nay ăn gì") và câu hỏi luật ngoài phạm vi vẫn qua engine; có thể nhận câu trả lời gượng ⇒ ghi là hạn chế trong luận văn.
- Không sửa engine, prompt, ngưỡng (D20); không dùng LLM để phân loại; so khớp theo embedding để làm hướng phát triển.

## Phụ lục E — Tệp đính kèm và chế độ Kiểm tra văn bản (contract v2.3.0) — chỉ THÊM
Nguồn: bản Word của nhóm `PRD_TINH_NANG_DINH_KEM.docx` v0.1 và `TONG_HOP_TINH_NANG_DINH_KEM.docx` v0.4 (2026-12-14, mục 3), đã chỉnh theo rà soát cùng ngày (E.12). **Tính năng demo**: không đưa vào quyển, không gắn RQ, có cờ tắt (D42).

Mục tiêu: người dùng đính kèm ảnh / PDF như một thẻ trong ô chat; hệ thống đọc chữ (OCR) và, ở chế độ **Kiểm tra văn bản**, kiểm tra các căn cứ pháp luật được viện dẫn trong tệp. Mọi kết quả dẫn về được đơn vị trong corpus.

Lộ trình của nhóm dùng mã B1–B6 (B1 mẫu thử, B2 số đo OCR, B3 bản thiết kế…). Để không nhầm với các bước B1–B3 của engine tình huống (8.7), phụ lục này gọi là "mẫu thử" và "số đo OCR".

### E.1 Phạm vi
Trong phạm vi: JPEG, PNG, PDF có lớp chữ; PDF scan (OCR từng trang) nếu DK1 còn thời gian (Q-DK4); kho chữ theo hội thoại 24 giờ (D38); 6 cảnh báo (E.3.5); chế độ `doc_check` (E.5).

| Ngoài phạm vi / hoãn | Lý do |
|---|---|
| Tệp ở `lookup` | D37 |
| Tệp ở `case_analysis` (DK3) | **Hoãn**, D37, E.4 |
| Hồ sơ phần cứng, máy cloud | **Hoãn**, D40, E.6 |
| DOCX, TXT, HEIC, .eml | Giai đoạn 2 |
| Âm thanh, video, Excel/CSV, ZIP, URL, tệp có macro | Rủi ro / ngoài bài toán |
| Mô hình đọc ảnh (VLM) | D34 |
| "Rà soát toàn bộ hợp đồng", "có nên ký không", kết luận văn bản hợp pháp hay không | Thẩm định / tư vấn |
| Tô sáng vùng chữ trên ảnh khi bấm vào kết quả (AT12) | Giai đoạn 2 (cần lưu ảnh hoặc toạ độ + ảnh phía client) |
| Đánh giá chất lượng tính năng | Tính năng demo; chỉ kiểm chạy đúng và test theo `expected.jsonl` |

### E.2 Kiến trúc
#### E.2.1 Luồng
```
Frontend ──(multipart)──► POST /conversations/{id}/attachments ──► 202 Attachment (status = processing)
   │                                     │
   │                                     ▼ worker đọc chữ (semaphore riêng, OCR_MAX_PARALLEL, CPU)
   │                       ảnh → tiền xử lý → Tesseract (vie);  PDF có chữ → đọc lớp chữ;  PDF scan → OCR từng trang
   │                       → chuẩn hoá NFC → cảnh báo (trên chữ chưa che) → che PII → cắt đoạn
   │                       → lưu attachments + attachment_chunks (Postgres) → xoá tệp gốc (finally)
   │◄── GET /attachments/{aid} (poll 1 s) ── status: ready | failed, pages, confidence, warnings
   │
   └──► POST /conversations/{id}/messages {content, mode: doc_check, attachment_ids[]}
            → kiểm tra văn bản (E.5): không LLM, không hàng đợi GPU
        mode = lookup | case_analysis + có tệp ⇒ 422 ATTACHMENT_NOT_ALLOWED (D37)
```

#### E.2.2 Module mới
| File | Vai trò | Không được |
|---|---|---|
| `app/attachments/extract.py` | Kiểm tệp, tiền xử lý ảnh, Tesseract, PDF | Gọi DB, LLM |
| `app/attachments/chunking.py` | Cắt đoạn, mã `F{n}.P{p}.C{c}` | — |
| `app/attachments/detectors.py` | 6 cảnh báo (E.3.5) | — |
| `app/engine/doc_check/refs.py` | Bộ đọc cụm tham chiếu Ch.10, **vendor nguyên văn** (mục 3) | Sửa file vendor |
| `app/engine/doc_check/` (file khác) | Khoảng "Điều a đến Điều b", "các Điều a, b và c"; `doc_check.py` | Sửa file engine đã có; gọi LLM |
| `app/services/attachment_service.py` | Tải lên, poll, sửa chữ, xoá, hết hạn | Logic OCR |
| `app/repositories/` | Bảng `attachments`, `attachment_chunks` (Postgres + bản in-memory cho mock, theo mẫu hiện có) | Logic nghiệp vụ |

`app/attachments/` là thư viện thuần như `engine/` (không FastAPI, DB, Redis); phân lớp giữ 5.3. Thư viện mới (nhóm `attachments`, thêm bằng `uv add`, không tự ghi version): `pytesseract`, `opencv-python-headless`, `pypdf` (hoặc `pdfplumber`), `Pillow`, `python-multipart` (nếu chưa có).

### E.3 Đọc chữ (OCR)
#### E.3.1 Luồng
1. Kiểm tệp: magic bytes (không tin đuôi), ≤ `ATTACH_MAX_MB` (10); PDF > `ATTACH_MAX_PAGES` (20) ⇒ chỉ đọc 20 trang đầu + `TRUNCATED_PAGES` (Q-DK6); ảnh có cạnh dài > 4.000 px ⇒ thu nhỏ.
2. PDF: trang có lớp chữ (≥ 50 ký tự) ⇒ lấy thẳng; trang không có ⇒ render 200 dpi rồi OCR như ảnh.
3. Ảnh: tiền xử lý (E.3.2) → Tesseract `lang=vie`, `--oem 1 --psm 3`, `image_to_data` (chữ + độ tin cậy từng từ + toạ độ dòng).
4. Ghép dòng theo block / par / line; chuẩn hoá NFC; chạy cảnh báo (E.3.5) **trên chữ chưa che**; che PII bằng `mask_pii` của `core/privacy.py` (cùng hàm che câu hỏi: email, SĐT, số CCCD/CMND). Đã thử 2026-12-14: giữ nguyên số hiệu văn bản và số tiền; dãy 10 chữ số (vd mã số thuế) bị che thành `[SĐT]`.
5. Cắt đoạn (E.3.4); lưu; xoá tệp gốc trong `finally`.

#### E.3.2 Tiền xử lý ảnh (bắt buộc, theo số đo E.3.3)
Xám → làm mờ Gauss + Otsu → contour lớn nhất ≥ 30% diện tích có 4 góc ⇒ nắn phối cảnh; CLAHE (clip 2.0, ô 8×8); chiều rộng < 1.400 px ⇒ phóng to (cubic). Không tìm được khung ⇒ chỉ xám + CLAHE. Mã tham chiếu: `preprocess_page()` trong `ocr_benchmark.py` (mục 3).

#### E.3.3 Số đo OCR của nhóm (CPU, Tesseract 5.3.4 + `vie`, 13 trang × 3 biến thể; `summary.md`)
| Biến thể ảnh | CER không tiền xử lý | CER có tiền xử lý | Bắt cụm "khoản… Điều…" (có tiền xử lý) | Giây/trang (trung vị) |
|---|---|---|---|---|
| Sạch (ảnh chụp màn hình) | 0,038 | 0,038 | 16/16 | 0,31 |
| Chất lượng thấp (gửi qua app chat) | 0,039 | 0,038 | 16/16 | 0,34 |
| Chụp lại bằng điện thoại | 0,639 | 0,161 | 16/16 (trước: 3/16) | 0,30 |

Hai trang còn CER cao là mẫu thẻ căn cước giả và danh sách khách hàng giả (độ tin cậy 0,56–0,69 ⇒ cảnh báo ⚠). Nhóm đo lại trên laptop demo: `ocr_benchmark.py --engines tesseract,tesseract_pre`.

#### E.3.4 Cắt đoạn
- Đơn vị: đoạn văn theo `par_num` của Tesseract (PDF có chữ: theo dòng trống); đoạn > 120 từ ⇒ tách theo câu; đoạn < 8 từ ⇒ gộp với đoạn sau.
- Mã đoạn: `F{thứ tự tệp trong hội thoại}.P{trang}.C{đoạn}`, ví dụ `F1.P2.C3`; hiển thị "Tệp 1 · trang 2 · đoạn 3".
- Mỗi đoạn lưu: mã, văn bản (đã che PII), độ tin cậy trung bình, hộp bao (bbox) theo pixel của trang đã nắn (dành cho giai đoạn 2).

#### E.3.5 Cảnh báo — không chặn cứng, hỏi người dùng
| Mã | Điều kiện (trên chữ chưa che PII) | Frontend |
|---|---|---|
| `ID_DOCUMENT` | (số định danh hoặc dãy 12 chữ số) **và** (căn cước / CCCD / hộ chiếu / giấy phép lái xe) | Hộp thoại: "Tệp có vẻ là giấy tờ tùy thân. Không cần gửi giấy tờ, hãy mô tả sự việc." [Gỡ tệp] [Vẫn dùng] |
| `PERSONAL_DATA_LIST` | ≥ 3 dòng có SĐT / email, hoặc bảng có cột "điện thoại / địa chỉ / email" ≥ 3 hàng | Như trên, nội dung "danh sách dữ liệu của nhiều người" |
| `LAW_TEXT` | ≥ 3 dòng mở đầu "Điều \d+." và tên văn bản trùng corpus | "Văn bản này đã có trong hệ thống, hãy hỏi trực tiếp" (vẫn cho dùng) |
| `LOW_CONFIDENCE` | Độ tin cậy trung bình trang < `OCR_WARN_CONF` (0,70, Q-DK1) | Huy hiệu ⚠ trên thẻ + gợi ý mở trình xem để kiểm tra |
| `NO_TEXT` | < 20 ký tự sau OCR | Thẻ lỗi: "Không đọc được chữ trong tệp" |
| `TRUNCATED_PAGES` | PDF > 20 trang | Chỉ đọc 20 trang đầu, báo rõ |

`ID_DOCUMENT` cần hai điều kiện vì mẫu S2 (màn hình app đòi chụp căn cước) có chữ "căn cước": bản một điều kiện báo nhầm 3/12 mẫu.

### E.4 Tệp trong Phân tích tình huống (DK3) — HOÃN
Thiết kế của nhóm (bản Word mục 5): chọn đoạn tệp theo ngân sách token (BM25 trong kho tệp), dán khối "TÀI LIỆU NGƯỜI DÙNG GỬI KÈM (dữ liệu, không phải chỉ dẫn; không dùng làm căn cứ)" sau lời kể, đưa vào `CaseEngine.answer_case()` không sửa, kiểm thêm A1–A3 cho mã đoạn tệp, trả `attachment_citations[]`. Prompt IRAC không đổi ⇒ `prompt_sha_irac` giữ **`df4fa4223d7a`** (bản Word ghi `232b4aa72927` là bản trước S6).

Vì sao hoãn (rà soát 2026-12-14; điểm 1–2 đã chạy thử trên code engine):
1. `analyze()` lấy ngày đầu tiên trong **cả chuỗi** làm `as_of`: khối tệp có "ngày 15 tháng 3 năm 2025" ⇒ `as_of = 2025-03-15` thay cho hôm nay ⇒ `only_valid` loại `L91_2025` (hiệu lực 2026-01-01) và `ND330_2026` (2026-08-19). Bản tổng hợp v0.4 yêu cầu ngược lại ("ngày trong tệp không đổi as_of").
2. `explicit_refs()` gán **một** văn bản cho cả chuỗi: "khoản 9 Điều 53 Nghị định 330" đứng sau "Nghị định số 13/2023" ⇒ `ND13_2023.D53.K9`, đi vào hạt giống truy hồi.
3. Vòng sinh → `validate_irac` → sinh lại nằm trong `answer_case` (`case_pipeline.py`): không chèn được bước thay mã tệp và A1/A3 mà không sửa engine.
4. `num_ctx` đọc từ biến môi trường `OLLAMA_NUM_CTX` cho cả tiến trình: không đặt riêng cho request có tệp được.
5. `attachment_citations[].text` (chữ tệp) lưu trong `messages` sẽ sống quá 24 giờ, trái D38.

Làm DK3 cần nhóm cho phép sửa engine (vd thêm đầu vào riêng cho chữ tệp, mặc định rỗng ⇒ hành vi cũ), chạy lại parity và 16 tình huống mẫu. Khi đó viết lại mục này.

### E.5 Chế độ Kiểm tra văn bản (`doc_check`)
#### E.5.1 Luồng (không LLM; chạy trên toàn bộ chữ đã che PII của các tệp gửi kèm)
```
chữ tệp → refs (bộ đọc Ch.10 + khoảng "Điều a đến Điều b", "các Điều a, b và c")
  → mỗi cụm: xác định văn bản đích THEO TỪNG CỤM (số hiệu → documents.json `number`; tên văn bản;
            "Luật này" / "Nghị định này" ⇒ văn bản trong tệp, không tra được ⇒ unresolved)
  → mã đơn vị (điểm: hậu tố .P<chữ>, đ ⇒ .Pdd; vd ND330_2026.D53.K3.Pa) → tra corpus + đồ thị, theo thứ tự:
       văn bản lớp `lich_su` / status `het_hieu_luc`  → expired (+ văn bản thay thế: `replaced_by` / cạnh THAY_THE)
                                                         (xét trước not_found: lớp lịch sử chỉ có metadata)
       văn bản có trong corpus, có mã đơn vị        → ok
       văn bản có trong corpus, không có mã đơn vị  → not_found (vd khoản 9 Điều 53 NĐ 330: Điều 53 chỉ có K1–K5)
       văn bản không có trong corpus                → out_of_corpus (không kết luận)
  → đối chiếu con số: số tiền / thời hạn trong CÙNG câu hoặc đoạn với cụm tham chiếu
       đơn vị đích có khung "từ X đồng đến Y đồng" → match nếu X ≤ giá trị ≤ Y, ngược lại mismatch
       đơn vị đích có con số đơn lẻ                → match nếu trùng, ngược lại mismatch
       không có con số / không ghép được            → not_checkable
  → content văn bản thuần (E.5.3) + doc_check (E.7.2); generator = extractive; status = answered
     (không có cụm tham chiếu nào ⇒ status = refused, câu "Không tìm thấy căn cứ được viện dẫn trong tệp")
```
Không dùng `explicit_refs()` của engine (E.4 điểm 2).

#### E.5.2 Kết quả mong đợi trên mẫu thử (có trong `expected.jsonl`; đã đối chiếu với corpus 2026-12-14)
| Cụm trong tệp | Kết quả | Đơn vị / bằng chứng |
|---|---|---|
| Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 | ok | `L91_2025` (còn hiệu lực từ 2026-01-01) |
| Nghị định số 13/2023/NĐ-CP | expired | `ND13_2023` (lớp `lich_su`, hết hiệu lực 2026-01-01), thay bằng `ND356_2025`; bằng chứng `ND356_2025.D42.K2` |
| điểm a khoản 3 Điều 53 Nghị định số 330/2026/NĐ-CP | ok | `ND330_2026.D53.K3.Pa` |
| khoản 9 Điều 53 Nghị định số 330/2026/NĐ-CP | not_found | Điều 53 chỉ có K1–K5 |
| khoản 6 Điều 7 Luật Bảo vệ dữ liệu cá nhân | ok | `L91_2025.D7.K6` |
| 150.000.000 đồng ↔ điểm a khoản 3 Điều 53 | mismatch | khung 70.000.000–100.000.000 đồng |

#### E.5.3 Nội dung trả về (văn bản thuần)
```
Đã kiểm tra {n} căn cứ được viện dẫn trong tệp: {ok} hợp lệ, {exp} hết hiệu lực, {nf} không tồn tại, {oc} ngoài phạm vi dữ liệu.
- {cụm} → {kết quả} [{mã đơn vị nếu có}]
...
Đối chiếu con số: {m} khớp, {mm} không khớp.
- {giá trị} ↔ {cụm}: {kết quả} [{mã}]
{texts.doc_check_disclaimer}   ("Hệ thống chỉ kiểm tra căn cứ được viện dẫn, không đánh giá tính hợp pháp của văn bản.")
{texts.disclaimer}
```

### E.6 Hồ sơ phần cứng — HOÃN (D40)
Thiết kế của nhóm (bản Word mục 7, tổng hợp mục 10) giữ để làm cùng DK3: chọn một lần lúc khởi động (`HW_PROFILE=auto|current|cloud`; `nvidia-smi`, VRAM ≥ 20 GB, Ollama nạp thử `num_ctx` 16.384 nằm trọn GPU), chỉ ảnh hưởng request có tệp, 9 test giả lập. Ghi chú khi làm lại: backend chạy trong Docker (image python slim, Ollama native) không có `nvidia-smi` ⇒ luôn `current`; cần kiểm qua Ollama `/api/ps` hoặc chạy backend native trên máy cloud.

### E.7 Contract v2.3.0 (chỉ thêm so với v2.2.0)
#### E.7.1 Endpoint mới
| # | Method | Path | Xác thực | Response |
|---|---|---|---|---|
| 1 | POST | `/conversations/{id}/attachments` (multipart, trường `file`) | User | 202 `Attachment` (`status = processing`) |
| 2 | GET | `/conversations/{id}/attachments` | User | `AttachmentList` (còn hạn) |
| 3 | GET | `/attachments/{aid}` | User | `Attachment` |
| 4 | GET | `/attachments/{aid}/text` | User | `AttachmentText` (theo trang, theo đoạn) |
| 5 | PATCH | `/attachments/{aid}/text` | User | `AttachmentText` — sửa chữ một đoạn `{chunk_id, text}` (che PII lại khi lưu) |
| 6 | DELETE | `/attachments/{aid}` | User | 204 |

Tệp của người khác ⇒ 404 `NOT_FOUND`. Hết hạn ⇒ 410 `ATTACHMENT_EXPIRED`. `ATTACHMENTS_ENABLED=false` ⇒ 409 `MODE_UNAVAILABLE`.

#### E.7.2 Schema
```yaml
SendMessageRequest:      # thêm
  attachment_ids: { type: array, items: { type: string, format: uuid }, maxItems: 5, default: [] }
AnswerMode:              # thêm giá trị
  enum: [lookup, case_analysis, doc_check]
Attachment:
  required: [id, conversation_id, index, filename, media_type, size_bytes, pages, status, confidence, warnings, error, created_at, expires_at]
  properties:
    index:      { type: integer, minimum: 1 }            # "Tệp n" trong hội thoại
    filename:   { type: string }                          # đã cắt 120 ký tự, không đường dẫn
    media_type: { enum: [image/jpeg, image/png, application/pdf] }
    pages:      { type: [integer, "null"] }
    status:     { enum: [processing, ready, failed] }
    confidence: { type: [number, "null"] }               # TB độ tin cậy OCR; null với PDF có chữ
    warnings:   { type: array, items: { $ref: AttachmentWarning } }   # {code, page|null, message}
    error:      { anyOf: [ { $ref: ErrorBody }, { type: "null" } ] }
    expires_at: { type: string, format: date-time }
AttachmentList:          # theo mẫu danh sách hiện có của contract
AttachmentText:
  required: [attachment_id, pages]
  properties:
    pages: { type: array, items: { required: [page, confidence, chunks],
             properties: { chunks: { type: array, items: { required: [chunk_id, text, edited] } } } } }
AssistantMessage:        # thêm (bắt buộc)
  attachment_ids: { type: array, items: uuid }          # [] khi không có tệp
  doc_check:      { anyOf: [ { $ref: DocCheckResult }, { type: "null" } ] }
DocCheckResult:
  required: [references, numbers, summary]
  properties:
    references: { type: array, items: { required: [phrase, chunk_id, unit_id, document_id, result, evidence_unit_id, replaced_by, message] } }
      # result: ok | expired | not_found | out_of_corpus | unresolved
    numbers:    { type: array, items: { required: [value, chunk_id, reference_phrase, unit_id, expected, result, message] } }
      # result: match | mismatch | not_checkable
    summary:    { required: [total, ok, expired, not_found, out_of_corpus, unresolved, numbers_match, numbers_mismatch] }
```
**Không có trong v2.3.0** (hoãn cùng DK3 / D40): `AttachmentCitation`, `AssistantMessage.attachment_citations`, `CheckIssueCode` A1–A3, stage `searching_attachments`, `/meta.hardware`.

#### E.7.3 Enum / mã mới
| Enum | Giá trị |
|---|---|
| `AttachmentWarningCode` | `ID_DOCUMENT`, `PERSONAL_DATA_LIST`, `LAW_TEXT`, `LOW_CONFIDENCE`, `NO_TEXT`, `TRUNCATED_PAGES` |
| `Stage` | thêm `checking_references` (chỉ `doc_check`). Không có `reading_attachments` của bản Word: tệp phải `ready` trước khi gửi (quy tắc 23) |
| `ErrorCode` | `ATTACHMENT_NOT_ALLOWED` 422 (tệp ở `lookup` / `case_analysis`), `ATTACHMENT_REQUIRED` 422 (`doc_check` không có tệp), `ATTACHMENT_LIMIT` 422 (`details {limit, kind}`: số tệp/tin, số tệp/hội thoại, MB; không có loại "trang", Q-DK6), `ATTACHMENT_TYPE` 415, `ATTACHMENT_NOT_READY` 409, `ATTACHMENT_EXPIRED` 410, `ATTACHMENT_FAILED` 422 |

#### E.7.4 `/meta` (bắt buộc, có thể `null` khi server chưa có tính năng — như `case_analysis`)
```
attachments: { enabled, experimental: true, max_per_message: 5, max_per_conversation: 20, max_mb: 10, max_pages: 20,
               media_types: [...], ttl_hours: 24, warn_confidence: 0.70 } | null
doc_check:   { enabled, experimental: true } | null        # enabled = DOC_CHECK_ENABLED và ATTACHMENTS_ENABLED
texts:       thêm attachment_privacy_notice, doc_check_disclaimer
```
Giới hạn tệp nằm ở `/meta.attachments`, `/meta.limits` không đổi (người dùng chốt 2026-12-14).

#### E.7.5 Quy tắc thêm vào `API_CONTRACT.md` mục 8 (đánh số 22–26 vì v2.2.0 đã dùng tới 21)
22. `attachment_ids` rỗng hoặc không gửi ⇒ hành vi giống hệt v2.2.0 (byte-identical tới Ollama).
23. Tệp phải `ready`, còn hạn, cùng hội thoại, cùng người dùng; sai ⇒ mã lỗi E.7.3 trước khi mở stream.
24. Không trả, không lưu ảnh / tệp gốc; `AttachmentText` đã che PII.
25. `doc_check` không gọi LLM, không qua hàng đợi GPU; `generator = extractive`; `usage.llm_calls = 0`.
26. Rate limit tải tệp `RATE_LIMIT_UPLOAD` = 10/phút theo `user_id`; `doc_check` dùng bộ đếm của `lookup`.

### E.8 Dữ liệu (PostgreSQL, migration 0006)
```
attachments
  id uuid PK · conversation_id uuid FK ON DELETE CASCADE · user_id uuid FK ON DELETE CASCADE, INDEX
  idx smallint (Tệp n) · filename text · media_type text · size_bytes int · pages smallint NULL
  status text CHECK (processing|ready|failed) · confidence real NULL · warnings jsonb · error jsonb NULL
  sha256 text            -- của tệp gốc, để nhận tải trùng; tệp gốc KHÔNG lưu
  created_at timestamptz · expires_at timestamptz INDEX
attachment_chunks
  attachment_id uuid FK ON DELETE CASCADE · chunk_id text · page smallint · ord smallint
  text text (đã che PII) · edited boolean · confidence real NULL · bbox jsonb NULL
  PRIMARY KEY (attachment_id, chunk_id)
messages: thêm attachment_ids uuid[] · doc_check jsonb NULL · ràng buộc mode thêm 'doc_check'
```
- Xoá hết hạn: tác vụ nền trong lifespan mỗi 10 phút `DELETE … WHERE expires_at < now()`; truy cập tệp quá `expires_at` ⇒ 410 kể cả khi tác vụ chưa chạy. `purge_logs.py` xoá luôn tệp còn sót. Xoá hội thoại ⇒ CASCADE xoá tệp.
- `messages.doc_check` chỉ chứa cụm tham chiếu, mã đơn vị, con số và kết quả, không chứa đoạn chữ của tệp.
- Log: chỉ `attachment_id`, số trang, số ký tự, thời gian OCR, cảnh báo; không in chữ.

### E.9 Frontend (việc của chat frontend; cập nhật `docs/PRD_FRONTEND.md` ở chat đó)
| Thành phần | Mô tả |
|---|---|
| `ModeToggle` | 3 lựa chọn: Tra cứu · Phân tích tình huống · Kiểm tra văn bản; ẩn lựa chọn theo `/meta.*.enabled`; không persist (như E22) |
| `AttachButton` 📎 | Chọn tệp; kéo-thả và dán ảnh (AT9, Should); ẩn khi `/meta.attachments` là `null` hoặc `enabled = false`; ở Tra cứu / Phân tích tình huống: bấm ⇒ gợi ý "Tệp dùng ở chế độ Kiểm tra văn bản" + nút chuyển |
| `AttachmentTray` + `AttachmentChip` | Dải thẻ trên ô nhập: ảnh thu nhỏ (object URL từ tệp trên máy người dùng, không tải lại từ server) hoặc biểu tượng PDF, tên, ✕; trạng thái ⏳ / ⚠ / lỗi; đếm "n/20 tệp" |
| `AttachmentWarningDialog` | Cho `ID_DOCUMENT`, `PERSONAL_DATA_LIST`: [Gỡ tệp] [Vẫn dùng] |
| `AttachmentViewer` | Bảng bên: ảnh (nếu còn object URL) \| chữ theo trang / đoạn; sửa một đoạn (PATCH); nhãn ⚠ trang tin cậy thấp; sau khi tải lại trang chỉ còn phần chữ ("Ảnh gốc không được lưu") |
| `DocCheckCard` | Bảng căn cứ: cụm · kết quả (✓ / ⚠ hết hiệu lực / ✗ không tồn tại / ngoài phạm vi) · mã đơn vị (mở `/units/{id}`) · ghi chú; bảng con số; dòng miễn trừ; nhãn "Thử nghiệm" |
| `PrivacyNotice` | Hiện lần đầu đính kèm: `/meta.texts.attachment_privacy_notice` |

Hành vi: tải lên ngay khi chọn tệp; poll `GET /attachments/{aid}` mỗi 1 s tới `ready` / `failed` (tối đa 120 s); nút Gửi khoá khi còn tệp `processing` hoặc `doc_check` chưa có tệp `ready`; kiểm trước ở client theo `/meta.attachments` (server vẫn kiểm lại); `StageProgress` của `doc_check`: "Kiểm tra căn cứ"; lịch sử: tin nhắn có tệp hiện dải chip tên tệp, tệp hết hạn ⇒ chip xám "Đã hết hạn".

E2E mới (MSW + backend mock): E23 đính kèm ảnh → ⏳ → ready → gửi Kiểm tra văn bản · E24 tệp sai loại / quá lớn bị chặn ở client · E25 `ID_DOCUMENT` → hộp thoại → Gỡ tệp · E26 `doc_check` → `DocCheckCard` đủ 6 dòng E.5.2 · E27 `doc_check` không tệp ⇒ nút Gửi khoá · E28 chọn tệp ở Tra cứu / Tình huống ⇒ gợi ý chuyển chế độ · E29 tệp hết hạn ⇒ 410 ⇒ chip xám · E30 `/meta.attachments` tắt ⇒ không có 📎, E3–E22 vẫn pass.
FDK1: `ModeToggle`, `AttachButton`, Tray / Chip, poll, `AttachmentWarningDialog`, `PrivacyNotice`, giới hạn ⇒ E23–E25, E27–E30. FDK2: `DocCheckCard`, `AttachmentViewer` (xem + sửa đoạn) ⇒ E26; axe 0 lỗi nghiêm trọng. `AttachmentCitationChip` hoãn cùng DK3.

### E.10 Kiểm thử backend
| Loại | Nội dung |
|---|---|
| unit | magic bytes; giới hạn; tiền xử lý (ảnh giả có khung 4 góc); ghép dòng Tesseract (dữ liệu `image_to_data` giả); che PII trên chữ OCR; cắt đoạn + mã; 6 cảnh báo (gồm mẫu S2 không báo `ID_DOCUMENT`); bộ đọc tham chiếu (test vendor Ch.10 + "Điều 11 đến Điều 16" ra 6 đích); xác định văn bản theo từng cụm (cụm NĐ 330 đứng sau NĐ 13 không bị gán NĐ 13); `doc_check` 6 dòng E.5.2; đối chiếu khung tiền |
| hồi quy | request không tệp: body gửi Ollama giống hệt (lookup và case); parity 12.2 chạy lại ở DK2 |
| api / contract | 6 endpoint, mã lỗi E.7.3, quyền sở hữu (404), hết hạn (410), cờ tắt (409); `openapi.yaml` v2.3.0 + ví dụ mới validate |
| integration (cần Tesseract; CI không chạy) | Tesseract thật trên ảnh mẫu thử: CER theo biến thể ≤ ngưỡng chốt theo số đo của nhóm; đầu ra đúng `expected.jsonl` cho các trường kiểm tự động được (cảnh báo, `doc_check`); không còn tệp gốc trên đĩa |

### E.11 Rủi ro
| Rủi ro | Ảnh hưởng | Giảm thiểu |
|---|---|---|
| Lấn thời gian việc chính (RQ1, đánh giá A/B/C, RQ4) | Mất điểm phần được chấm | Bản tổng hợp v0.4: làm sau việc chính; thứ tự cắt mục 13 |
| Thêm tính năng làm lệch engine đóng băng | Mất G3 | D35; test body Ollama; parity lại ở DK2 |
| OCR sai trên ảnh chụp kém | Bắt sai cụm tham chiếu / con số | Tiền xử lý (E.3.2); cảnh báo ⚠; trình xem cho sửa đoạn |
| Dữ liệu cá nhân trong chữ tệp | Vi phạm G5 | Che PII; 24 giờ; không lưu ảnh; log không in chữ |
| `doc_check` bị hiểu là thẩm định | Hiểu sai, rủi ro khi bảo vệ | Câu miễn trừ cố định; nhãn "Thử nghiệm"; không có nhãn hợp pháp / không hợp pháp |
| Image Docker backend to thêm (Tesseract + `vie`) | Build lâu hơn | Đo ở DK1 |

### E.12 Khác với bản Word của nhóm (rà soát 2026-12-14, người dùng duyệt)
| Bản Word | Phụ lục E | Lý do |
|---|---|---|
| Contract đích v2.2.0, tương thích v2.1.0 | v2.3.0 | v2.2.0 đã dùng cho nhánh tình huống |
| D31–D39 | D34–D42 | D31–D33 đã dùng |
| Quy tắc `API_CONTRACT.md` 16–20 | 22–26 | mục 8 đã có tới 21 |
| `prompt_sha_irac` `232b4aa72927` | `df4fa4223d7a` | `232b…` là bản trước S6 |
| `PRD_Backend_App.md` v2.1, `PRD_Frontend_App.md` | `docs/PRD.md` 2.5.0, `docs/PRD_FRONTEND.md` | tên thật trong repo |
| Mã B1 / B2 / B3 cho mẫu thử / số đo / bản thiết kế | "mẫu thử", "số đo OCR" | trùng tên bước B1–B3 của engine tình huống |
| `case_analysis` nhận tệp (DK3) | hoãn | E.4 |
| Hồ sơ phần cứng, `/meta.hardware`, `hw_profile` | hoãn | D40 |
| Stage `reading_attachments` | bỏ | mâu thuẫn quy tắc 23 (tệp phải `ready` trước khi gửi) |
| Giới hạn ở `/meta.limits.attachments` (mục 7.3, 10.2) | `/meta.attachments` | bản Word tự mâu thuẫn với mục 8.4 |
| `doc_check`: hàng đợi, `generator` chưa nói | D36 | thiếu |
| Cảnh báo chạy sau khi che PII (mục 4.1) | trước khi che PII | mục 4.5 cần SĐT / số định danh gốc |
| `attachment_citations` lưu trong `messages` | không có (hoãn cùng DK3) | sống quá 24 giờ, trái D38 |

### E.13 Câu hỏi mở (không chặn DK0)
| ID | Câu hỏi | Mặc định |
|---|---|---|
| Q-DK1 | Ngưỡng ⚠ `OCR_WARN_CONF` | 0,90 (số đo: 0,90 ⇒ bắt 25% trang xấu, không báo nhầm; 0,95 ⇒ bắt 69% nhưng 48% cảnh báo là nhầm). Chốt lại sau khi nhóm đo trên laptop demo. **Chốt 0,70** (người dùng, 2026-12-21, sau số đo DK4 `docs/loadtest/ATTACHMENTS.md`: trên 39 ảnh mẫu, 0,70 bắt 1/4 tệp đọc kém, 0 cảnh báo nhầm) |
| Q-DK4 | PDF scan ở đợt này? | Có nếu DK1 còn thời gian, tối đa 5 trang scan |
| Q-DK5 | `attachment_text.json` dựng từ mẫu thử có được làm ví dụ contract? | Có, ghi rõ "minh hoạ" ở mục 10 contract |
| ~~Q-DK6~~ | PDF > 20 trang: từ chối hay đọc 20 trang đầu? | **Đã chốt 2026-12-14**: đọc 20 trang đầu + cảnh báo `TRUNCATED_PAGES`; `ATTACHMENT_LIMIT` không có loại "trang" |
| Q-DK2, Q-DK3 | Hệ số token/ký tự; tách tiến trình Ollama trên cloud | Hoãn cùng DK3 / D40 |

## Phụ lục C — Lịch sử thay đổi PRD
| Version | Ngày | Thay đổi |
|---|---|---|
| 2.5.0 | 2026-12-14 | Tệp đính kèm + chế độ Kiểm tra văn bản (phụ lục E, D34–D42, sửa D5; mục 1, 2, 3, 13) từ bản Word của nhóm (v0.1 + tổng hợp v0.4), đã chỉnh theo rà soát (E.12); contract đích v2.3.0; DK3 (tệp trong tình huống) và hồ sơ phần cứng hoãn; session DK0–DK2, DK4 |
| 2.4.0 | 2026-11-19 | Nhánh tình huống theo repo nghiên cứu `a09a0c2` (S6) và thay S5 bằng lần chạy thật trên máy demo (D33): mục 3, 8.7, phụ lục B (`refused_by_rule`, `rule_and_llm`, `CitationSource.attached`, `effective_note`, sha IRAC `df4fa4223d7a`); ví dụ tình huống dời sang C2.7 / C3.7; C2.2 không sửa `llm_backends`; bỏ C2.6 |
| 2.3.0 | 2026-11-19 | Xuất kết quả trả lời ra JSON (D32, session R1): `export_answers.py`, `batch_ask.py`, thư mục `runs/`; quy định riêng tư cho file xuất (11.1). Không đổi contract |
| 2.2.0 | 2026-11-18 | Câu xã giao (D31, phụ lục D, session X1) → contract v2.1.0; nhánh tình huống dời sang contract **v2.2.0** (phụ lục B, C1–C3) |
| 2.1.1 | 2026-11-16 | Sửa cho khớp code đã qua parity: hoà điểm tìm vector xếp `ordinal DESC` (bản 2.0 ghi ASC, sai so với FAISS); thêm psycopg vào tech stack |
| 2.1 | 2026-11-11 | Tài khoản người dùng (D21, session SA, bảng `users`, phụ lục A); nhánh phân tích tình huống Ch.20B (D22–D30, mục 8.7, session C1–C3, phụ lục B) theo báo cáo bàn giao ngày 11/11 kèm 7 điểm sửa: contract v2.1.0 thay v1.2.0; `content` văn bản thuần; `llm_calls` max 3; hàng đợi chặn theo ETA 150 s; rate limit riêng 3/phút; bỏ `auto` / `mode_requested`; không lưu đầu ra thô và trường chữ tự do; bỏ pilot, `debug.case`, thống kê theo chế độ |
| 2.0 | 2026-11-06 | Viết lại chỉ cho repo app; mục 3 đầu vào |
| 1.x | 2026-11-03 → 05 | Bản đầu, contract v1.0.0 → v1.1.0 |
