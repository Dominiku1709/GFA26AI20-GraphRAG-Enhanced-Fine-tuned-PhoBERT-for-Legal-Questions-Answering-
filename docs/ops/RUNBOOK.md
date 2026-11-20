# Vận hành máy demo

Máy demo: Windows 11, RTX 4050 Laptop 6 GB. Ollama chạy native; PostgreSQL, Neo4j, Redis chạy trong Docker Desktop.
Lệnh viết cho Git Bash, chạy ở thư mục gốc repo trừ khi ghi `cd backend`. Sự cố thường gặp: README mục "Xử lý sự cố".

## 1. Khởi động
```bash
docker compose up -d --wait postgres neo4j redis      # mở Docker Desktop trước
ollama serve                                          # bỏ qua nếu Ollama đã chạy nền (khay hệ thống)
cd backend
QA_MODE=real APP_ENV=demo uv run uvicorn app.main:app # cổng 8000; engine nạp ~30–40 s
```
Frontend (cửa sổ khác): `cd frontend && npm run dev` → http://localhost:5173.

`APP_ENV=demo` tắt header `X-Mock-Scenario` và trang `/docs`. Chỉ dùng `dev` khi phát triển.

Buổi demo bật chế độ phân tích tình huống (thử nghiệm): `.env` có `CASE_ANALYSIS_ENABLED=true` (quyết định 2026-11-20).

## 2. Kiểm tra trước buổi demo (khoảng 5 phút)
| Kiểm | Lệnh / cách | Đạt khi |
|---|---|---|
| Sức khoẻ | `curl -s http://127.0.0.1:8000/api/v1/health` | `status: ok`, mọi thành phần `up` |
| Đúng bản đã đánh giá | `curl -s http://127.0.0.1:8000/api/v1/meta` | `prompt_sha = b1907aa72cee`, `config_version = b4c24a0975c8` |
| Chế độ tình huống | Cùng lệnh `/meta` | `case_analysis.enabled = true`, `case_analysis.config_version = c8aac2245fe4` |
| Model | `ollama list` | `qwen3.5:4b` digest `d8b0f5e9760c` |
| Nạp sẵn model vào GPU | Hỏi một câu bất kỳ trên giao diện | Có câu trả lời; các câu sau nhanh hơn (model đã nằm trong VRAM 30 phút) |
| Admin (frontend chưa có trang admin) | `curl -s -X POST http://127.0.0.1:8000/api/v1/admin/login -H "Content-Type: application/json" -d '{"username": "...", "password": "..."}'` rồi `GET /api/v1/admin/stats` với `Authorization: Bearer <token>` | Có token; thống kê có số câu hôm nay |
| Phương án dự phòng | Tắt Ollama, hỏi một câu | Vẫn có câu trả lời trích nguyên văn, kèm cảnh báo |
| Dọn tài khoản thử | Mục 4, "Xoá tài khoản thử" | Không còn tài khoản `lt.*`, `dod.*`, `e2e.*`; thống kê admin chỉ còn số liệu thật |

Đóng các ứng dụng khác dùng GPU (game, trình duyệt bật tăng tốc video nặng) vì Qwen3.5-4B chiếm khoảng 5 GB / 6 GB VRAM.

## 3. Khi có sự cố giữa buổi
| Sự cố | Làm ngay |
|---|---|
| Ollama treo / chậm bất thường | Khởi động lại Ollama (không cần khởi động lại API). Ollama tắt hoặc báo lỗi thì câu hỏi tự rơi về trích nguyên văn; còn treo thì phải chờ tới `OLLAMA_TIMEOUT` (600 s) mới rơi, nên đừng chờ |
| Neo4j lỗi | Dừng API, chạy lại với `GRAPH_BACKEND=networkx` (cùng kết quả, chậm hơn ~0,5 s/câu) |
| Redis lỗi | Không cần làm gì: chạy không cache, rate limit đếm trong tiến trình |
| API dừng giữa chừng | Chạy lại lệnh uvicorn. Tin nhắn đang trả lời dở được đánh dấu `failed`, người dùng gửi lại |
| Nhiều người hỏi cùng lúc, nhận "Hệ thống đang bận" | Đúng thiết kế (một câu một lúc trên GPU). Số liệu chịu tải: `docs/loadtest/REPORT.md` |

## 4. Dữ liệu và quyền riêng tư
- Câu hỏi, tiêu đề, ghi chú phản hồi và câu trả lời đã được che email / số điện thoại / số giấy tờ **trước khi ghi DB**. Không lưu IP; log không có nội dung câu hỏi.
- Xoá dữ liệu: `cd backend && uv run python scripts/purge_logs.py` (chạy thử) → `--yes` để xoá thật. Luôn xoá hội thoại người dùng đã xoá; sau `LOG_RETENTION_UNTIL` (2026-12-31) xoá toàn bộ hội thoại. Tài khoản giữ nguyên.
- Truy vấn thống kê thủ công: `docs/ops/queries.sql`.
- **Xoá tài khoản thử** (load test `lt.*`, kiểm DoD `dod.*`, test `e2e.*`) trước buổi demo hoặc trước khi host, để `/admin/stats` không tính câu hỏi thử. Xoá tài khoản thì hội thoại, tin nhắn và phản hồi của tài khoản đó bị xoá theo (khoá ngoại `CASCADE`).
  ```bash
  # đếm trước
  docker compose exec -T postgres psql -U legalqa legalqa -c "SELECT count(*) FROM users WHERE username ~ '^(lt|dod|e2e)\.'"
  # xoá thật
  docker compose exec -T postgres psql -U legalqa legalqa -c "DELETE FROM users WHERE username ~ '^(lt|dod|e2e)\.'"
  ```
- Sao lưu trước khi xoá (tuỳ chọn): `docker compose exec -T postgres pg_dump -U legalqa legalqa > backup.sql`. File này chứa dữ liệu người dùng: **không commit**, xoá khi xong.

## 5. Tắt máy
```bash
docker compose down        # giữ dữ liệu (volume). `down -v` xoá cả dữ liệu — chỉ khi chắc chắn
```
Dừng uvicorn và `npm run dev` bằng Ctrl+C.
