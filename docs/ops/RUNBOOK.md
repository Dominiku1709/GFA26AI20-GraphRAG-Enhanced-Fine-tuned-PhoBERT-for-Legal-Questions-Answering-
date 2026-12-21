# Vận hành máy demo

Máy demo: Windows 11, RTX 4050 Laptop 6 GB. Ollama chạy native; còn lại (PostgreSQL, Neo4j, Redis, API, web + nginx)
chạy trong Docker Desktop. Lệnh viết cho Git Bash, chạy ở thư mục gốc repo trừ khi ghi `cd backend`.
Sự cố thường gặp: README mục "Xử lý sự cố".

## 1. Khởi động
`.env` của máy demo phải có `QA_MODE=real`, `APP_ENV=demo`, `WEB_PORT=8090` (cổng 8080 bị chương trình khác chiếm).
```bash
wsl --shutdown                                        # PowerShell; chỉ khi đồng hồ container lệch (mục 2), rồi mở lại Docker Desktop
ollama serve                                          # bỏ qua nếu Ollama đã chạy nền (khay hệ thống)
docker compose --profile app up -d --build --wait     # mở Docker Desktop trước; lần đầu build vài phút
docker compose exec -T api alembic upgrade head       # chỉ cần sau khi kéo code mới; đúng khi in ra 0006 (head) (bản có tệp đính kèm)
```
Mở http://localhost:8090. Engine nạp khoảng 30–40 giây sau khi container lên: chờ `/health` báo `engine: up`.
API cũng mở thẳng ở `127.0.0.1:8000` (chỉ máy này truy cập được), dùng cho các lệnh `curl` dưới đây.

**Sau khi sửa code** (ví dụ frontend làm xong việc mới) phải chạy lại lệnh `up` có `--build`, nếu không container vẫn chạy bản cũ.

`APP_ENV=demo` tắt header `X-Mock-Scenario` và trang `/docs`. Chỉ dùng `dev` khi phát triển.
Chạy không qua Docker (khi phát triển): `cd backend && uv run uvicorn app.main:app` và `cd frontend && npm run dev`
(http://localhost:5173), xem README.

Buổi demo bật chế độ phân tích tình huống (thử nghiệm): `.env` có `CASE_ANALYSIS_ENABLED=true` (quyết định 2026-11-20).

Tệp đính kèm + chế độ **Kiểm tra văn bản** (thử nghiệm, PRD phụ lục E): `.env` có `ATTACHMENTS_ENABLED=true` và
`DOC_CHECK_ENABLED=true` (cần cả hai, thiếu một thì giao diện ẩn nút 📎). `TESSERACT_CMD` trong `.env` chỉ dùng khi
chạy API native; trong Docker, compose đặt lại thành rỗng để dùng Tesseract có sẵn trong image. Kịch bản: DEMO_SCRIPT mục 3b.

## 2. Kiểm tra trước buổi demo (khoảng 5 phút)
| Kiểm | Lệnh / cách | Đạt khi |
|---|---|---|
| Đồng hồ container | `date -u; docker compose exec -T api date -u` | Hai giờ lệch nhau dưới 30 giây. Lệch hơn (đã gặp +2 phút) thì đăng nhập dễ bị 401: `wsl --shutdown` rồi khởi động lại (mục 1) |
| Sức khoẻ | `curl -s http://127.0.0.1:8090/api/v1/health` (qua nginx, đúng đường người xem dùng) | `status: ok`, mọi thành phần `up` |
| Container | `docker compose --profile app ps` | 5 container `postgres`, `neo4j`, `redis`, `api`, `web` đều `healthy` / `running` |
| Đúng bản đã đánh giá | `curl -s http://127.0.0.1:8000/api/v1/meta` | `prompt_sha = b1907aa72cee`, `config_version = b4c24a0975c8` |
| Chế độ tình huống | Cùng lệnh `/meta` | `case_analysis.enabled = true`, `case_analysis.config_version = c8aac2245fe4` |
| Tệp đính kèm | Cùng lệnh `/meta` | `attachments.enabled = true`, `doc_check.enabled = true` |
| OCR trong container | `docker compose exec -T api tesseract --list-langs` | Có dòng `vie` |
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
| Neo4j lỗi | Đặt `GRAPH_BACKEND=networkx` trong `.env` rồi `docker compose --profile app up -d api` (tạo lại container API; cùng kết quả, chậm hơn ~0,5 s/câu, engine nạp lại ~30–40 s) |
| Redis lỗi | Không cần làm gì: chạy không cache, rate limit đếm trong tiến trình |
| API dừng giữa chừng | Container tự khởi động lại (`restart: unless-stopped`); nếu không: `docker compose restart api`. Tin nhắn đang trả lời dở được đánh dấu `failed`, người dùng gửi lại |
| Trang web trắng / lỗi 502 | `docker compose --profile app ps`; API còn đang nạp engine thì chờ; `web` tắt thì `docker compose --profile app up -d web` |
| Tệp đính kèm / Kiểm tra văn bản lỗi (thẻ tệp "Không đọc được chữ", treo "Đang đọc…" quá 30 s) | Chiếu video dự phòng (DEMO_SCRIPT mục 7), demo tiếp phần khác. Sau buổi (hoặc nếu cần tắt hẳn): đặt `ATTACHMENTS_ENABLED=false` trong `.env` rồi `docker compose --profile app up -d api` (cờ tắt D42; giao diện ẩn 📎 và "Kiểm tra văn bản"; tra cứu, tình huống không đổi) |
| Cần xem log | `docker compose logs --tail 50 api` (log không có nội dung câu hỏi) |
| Nhiều người hỏi cùng lúc, nhận "Hệ thống đang bận" | Đúng thiết kế (một câu một lúc trên GPU). Số liệu chịu tải: `docs/loadtest/REPORT.md` |

## 4. Dữ liệu và quyền riêng tư
- Câu hỏi, tiêu đề, ghi chú phản hồi và câu trả lời đã được che email / số điện thoại / số giấy tờ **trước khi ghi DB**. Không lưu IP; log không có nội dung câu hỏi.
- Xoá dữ liệu: `cd backend && uv run python scripts/purge_logs.py` (chạy thử) → `--yes` để xoá thật. Luôn xoá hội thoại người dùng đã xoá; sau `LOG_RETENTION_UNTIL` (2026-12-31) xoá toàn bộ hội thoại. Tài khoản giữ nguyên.
- Truy vấn thống kê thủ công: `docs/ops/queries.sql`.
- Tệp đính kèm: tệp gốc (ảnh, PDF) **không được lưu**, xoá ngay sau khi đọc chữ. Chữ đọc được (đã che thông tin cá nhân) tự xoá sau `ATTACH_TTL_HOURS` (24 giờ) hoặc khi xoá hội thoại. Log chỉ ghi mã tệp, số trang, số ký tự, thời gian.
- **Xoá tài khoản thử** (load test `lt.*`, kiểm DoD `dod.*`, test `e2e.*` và `e2e_docker_*`) trước buổi demo hoặc trước khi host, để `/admin/stats` không tính câu hỏi thử. Xoá tài khoản thì hội thoại, tin nhắn và phản hồi của tài khoản đó bị xoá theo (khoá ngoại `CASCADE`).
  ```bash
  # đếm trước
  docker compose exec -T postgres psql -U legalqa legalqa -c "SELECT count(*) FROM users WHERE username ~ '^(lt|dod|e2e)[._]'"
  # xoá thật
  docker compose exec -T postgres psql -U legalqa legalqa -c "DELETE FROM users WHERE username ~ '^(lt|dod|e2e)[._]'"
  ```
- Sao lưu trước khi xoá (tuỳ chọn): `docker compose exec -T postgres pg_dump -U legalqa legalqa > backup.sql`. File này chứa dữ liệu người dùng: **không commit**, xoá khi xong.

## 5. Tắt máy
```bash
docker compose --profile app down   # giữ dữ liệu (volume). `down -v` xoá cả dữ liệu — chỉ khi chắc chắn
```
Luôn kèm `--profile app` để chắc chắn dừng cả `api` và `web`. Tắt Ollama ở khay hệ thống nếu muốn trả lại GPU.
