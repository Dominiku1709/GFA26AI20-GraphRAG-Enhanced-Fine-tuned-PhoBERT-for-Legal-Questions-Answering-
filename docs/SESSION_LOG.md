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
