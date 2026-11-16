# Báo cáo load test (S4, PRD 12.4)

Lần chạy: 2026-11-16, máy demo. Lệnh: `cd backend && uv run --group loadtest python loadtest/run.py` (mặc định).
Đây là số đo **vận hành** (thời gian chờ, tải, hàng đợi). Nó **không** đo chất lượng câu trả lời; số liệu chất lượng của luận văn lấy từ repo nghiên cứu.

## Điều kiện đo
| Mục | Giá trị |
|---|---|
| Máy | Windows 11, RTX 4050 Laptop 6 GB; Ollama 0.40.9 native, `qwen3.5:4b` (`d8b0f5e9760c`), `keep_alive` 30 phút; PhoBERT trên CPU |
| Hạ tầng | PostgreSQL + pgvector, Neo4j (`GRAPH_BACKEND=neo4j`), Redis: Docker Desktop trên cùng máy |
| API | `QA_MODE=real`, `.env` mặc định: 1 câu xử lý một lúc, tối đa 8 câu chờ, chặn khi ETA > 150 s, 10 câu/phút/tài khoản. Riêng giới hạn đăng ký được nâng lên 1000/phút, vì mọi user ảo đăng ký từ cùng `127.0.0.1` |
| User ảo (Locust) | Mỗi user đăng ký tài khoản riêng, mở một hội thoại, hỏi qua SSE như frontend (`generator: llm`), đọc 5–15 giây rồi hỏi tiếp. Gặp 429/503 thì chờ `Retry-After` |
| Bộ câu | `backend/tests/parity/qa_dev.jsonl` (50 câu DEV). (a): mọi câu đều mới, cache được xoá trước mỗi lượt. (b): 50% hỏi lại một câu đã được trả lời trong lượt |
| Thời lượng | Mỗi lượt 240 giây, rồi chờ các câu đang dở trả lời xong. Câu/phút tính trên khoảng từ câu đầu tiên được gửi tới câu cuối cùng xong |
| Đã khởi động trước | Một câu hỏi trước lượt đầu để model nằm sẵn trong VRAM (không tính) |

## Kết quả
| Bộ | User | Câu gửi (mới) | Trả lời | Câu/phút | 429 | 503 | Lỗi khác | Cache hit | Chờ+trả lời p50 / p95 (s) | Xử lý server p50 / p95 (s) | Chờ hàng đợi p95 (s) | Cache hit p50 (ms) | ETA lệch TB / tuyệt đối (s, n) | VRAM đỉnh (MiB) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| (a) câu không trùng | 1 | 18 (18) | 18 | 4.4 | 0 | 0 | 0 | 0% | 2.4 / 8.6 | 2.3 / 8.6 | 0.0 | — | — | 5236 |
| (a) câu không trùng | 3 | 47 (47) | 47 | 11.5 | 0 | 0 | 0 | 0% | 5.0 / 11.8 | 2.7 / 7.7 | 8.2 | — | +1.4 / 2.3 (n=24) | 5235 |
| (a) câu không trùng | 5 | 50 (50, hết bộ câu) | 50 | 15.0 | 0 | 0 | 0 | 0% | 9.4 / 18.6 | 3.0 / 8.0 | 15.1 | — | +1.3 / 3.5 (n=44) | 5220 |
| (a) câu không trùng | 10 | 50 (50, hết bộ câu) | 48 | 16.0 | 0 | 2 | 0 | 0% | 26.1 / 33.7 | 2.9 / 7.7 | 30.9 | — | +2.6 / 5.9 (n=47) | 5217 |
| (b) 50% câu lặp | 1 | 22 (14) | 22 | 5.6 | 0 | 0 | 0 | 36% | 2.3 / 9.4 | 2.2 / 9.4 | 0.0 | 47 | — | 5226 |
| (b) 50% câu lặp | 3 | 61 (29) | 61 | 15.5 | 0 | 0 | 0 | 52% | 3.5 / 8.3 | 2.5 / 7.6 | 3.8 | 50 | +1.5 / 3.2 (n=5) | 5225 |
| (b) 50% câu lặp | 5 | 85 (50, hết bộ câu) | 85 | 20.5 | 0 | 0 | 0 | 41% | 6.0 / 16.6 | 2.9 / 7.7 | 11.3 | 46 | +1.4 / 2.9 (n=34) | 5220 |
| (b) 50% câu lặp | 10 | 95 (50, hết bộ câu) | 94 | 28.2 | 0 | 1 | 0 | 48% | 17.4 / 33.6 | 3.0 / 7.9 | 27.3 | 42 | +2.7 / 5.3 (n=48) | 5216 |

Cách đọc các cột:
- "Chờ+trả lời": thời gian người dùng thấy, từ lúc gửi tới khi nhận câu trả lời, chỉ tính câu không lấy từ cache.
- "Xử lý server": `timings_ms.total`, không gồm thời gian chờ.
- "ETA lệch": `eta_seconds` báo trong sự kiện `queued` đầu tiên trừ đi thời gian thật sự phải chờ. Dương nghĩa là báo dài hơn thực tế.
- "VRAM đỉnh": bộ nhớ dùng trên toàn GPU (`nvidia-smi`), gồm cả model đang nằm sẵn.

Trong 8 lượt có tổng cộng 425 câu được trả lời: không câu nào `failed`, không có cảnh báo hệ thống, log server không có WARNING/ERROR. Với câu không lấy từ cache: khoảng 90% câu chỉ gọi LLM 1 lần, phần còn lại sinh lại 1 lần (2 lần gọi).

## Nhận xét
1. **Sức chứa là một GPU.** Mỗi câu tốn khoảng 2–3 giây xử lý (p95 khoảng 8 giây khi phải sinh lại), không phụ thuộc số user. Khi đông người thì chỉ thời gian **chờ** tăng. Vì vậy với câu mới, sức chứa dừng ở **khoảng 15–16 câu/phút**: từ 5 lên 10 user, số câu/phút gần như không tăng, còn thời gian chờ p50 tăng từ 9 lên 26 giây.
2. **Cache giúp nhiều khi có câu lặp.** Câu lấy từ cache về trong khoảng 40–50 ms (cả vòng HTTP). Với 10 user và khoảng 48% câu lặp, số câu/phút tăng lên 28,2.
   - Ở 1 user, tỉ lệ cache hit (36%) thấp hơn 50%, vì đầu lượt chưa có câu nào để lặp lại.
3. **Báo bận đúng như thiết kế.** 503 `BUSY` chỉ xuất hiện ở 10 user (2 và 1 lần), lúc hàng đợi dài tới mức ETA vượt 150 giây hoặc đã đủ 8 câu chờ. Không có 429, vì nhịp đọc 5–15 giây giữ mỗi user dưới 10 câu/phút.
4. **ETA hơi dư nhưng sát.** Thời gian chờ báo trước dài hơn thực tế trung bình 1,3–2,7 giây; sai số tuyệt đối trung bình 2,3–5,9 giây.
   - Ở S2 từng thấy ETA báo *thấp* hơn thực tế, vì lịch sử khi đó trộn câu trích nguyên văn (khoảng 0,4 giây). Lần đo này mọi câu đều `llm` nên không gặp lại.
5. **VRAM ổn định** ở khoảng 5,2 GB / 6,1 GB, không tăng theo số user, vì chỉ có một lần gọi LLM tại một thời điểm.
6. **Với dự kiến khoảng 6 giảng viên dùng cùng lúc** (lúc host sau S4), dòng gần nhất là 5 user: chờ+trả lời p50 khoảng 6–9 giây, p95 khoảng 17–19 giây, không có 503.

## Giới hạn của lần đo
- **Bộ câu nhỏ:** chỉ có 50 câu DEV. Ở 5 và 10 user, bộ câu bị dùng hết trước khi hết 240 giây (ghi "hết bộ câu" trong bảng), nên các lượt đó ngắn hơn và mẫu ít hơn. Nhóm sẽ bổ sung bộ câu thật rồi chạy lại: `uv run --group loadtest python loadtest/run.py --questions <file>.jsonl`, mỗi dòng có trường `"question"`.
- Mỗi cấu hình chỉ chạy một lần, mỗi lần tối đa 240 giây. p95 tính trên vài chục câu nên chỉ để tham khảo.
- Locust, API, PhoBERT (CPU) và Docker chạy chung một máy, nên tranh CPU có thể làm số đo xấu hơn một chút so với khi người dùng ở máy khác.
- **Bộ (c)** (80% tra cứu + 20% phân tích tình huống) chưa đo, vì chưa có nhánh tình huống (C1–C3). PRD mục 13 cho phép rút gọn S4.
- Kết quả thô (mỗi câu một dòng JSON, kèm log Locust và server) nằm ở `backend/loadtest/results/20261116T030440Z/` trên máy demo, không commit.
