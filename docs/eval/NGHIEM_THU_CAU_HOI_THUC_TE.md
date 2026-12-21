# Nghiệm thu với câu hỏi thực tế

Ghi lại 3 lần cho app trả lời câu hỏi **ngoài bộ đánh giá** để biết app yếu ở đâu khi người thật tự gõ, và dặn gì
trước buổi demo. Đây **không phải** số liệu của luận văn: không dùng tập test, không đưa các con số dưới đây vào báo
cáo như kết quả đánh giá. Dữ liệu từng câu nằm ở `runs/` (gitignore, có câu hỏi và câu trả lời).

## 1. Ba lần chạy
| Lần | Ngày | Câu hỏi | Cách chạy | File |
|---|---|---|---|---|
| R | 2026-11-21 | 9 câu người dùng lấy trên mạng (R01–R09), phần lớn là câu kiến thức chung về an ninh mạng | `scripts/batch_ask.py`, chế độ tra cứu, LLM | `runs/real_test_qa.*` |
| L | 2026-11-21 | 12 câu hỏi đúng kiểu hỏi luật (L01–L12), Claude viết để đối chứng với R | như trên | `runs/real_test_luat.*` |
| K | 2026-12-21 | 5 câu của kịch bản demo và lần L, **gõ không dấu** | script tạm qua nginx (Docker, cổng 8090) | `runs/khong_dau_21-12.json` |

Cột "Claude chấm" trong hai file `.xlsx` là chấm của Claude theo nội dung điều luật; cột "Bạn chấm" **còn trống**
(người dùng chưa duyệt).

## 2. Kết quả
**Lần R (câu kiến thức chung, 9 câu)**: 1 đúng, 4 một phần, 4 sai hoặc có bịa.

| Kiểu lỗi | Câu | Ví dụ |
|---|---|---|
| Hỏi nhiều khái niệm một lúc | R01 | Hỏi 11 khái niệm trong một câu: app chỉ trả 2, còn nói sai là luật "không định nghĩa" các khái niệm còn lại (Điều 2 Luật ANM 2025 định nghĩa đủ) |
| Lấy nhầm đoạn luật làm định nghĩa | R02 | Định nghĩa "an ninh mạng" lấy từ một điều về nội dung nghiên cứu, không phải khoản 1 Điều 2 |
| Câu hỏi kiến thức chung, luật không nói tới | R05, R08 | "Tấn công DDoS được hiểu là…": luật không có từ DDoS, app ghép luật vào như thể luật định nghĩa (**bịa**) |
| Trả lời đúng luật nhưng lệch ý hỏi | R03, R07 | Hỏi cá nhân tự bảo vệ thế nào, app trả lời chính sách của Nhà nước |
| Chuyển sang trích nguyên văn | R04, R09 | An toàn (không bịa) nhưng ít ý |
| Đúng | R06 | Nói rõ luật không định nghĩa Hacker / Cracker / Ethical Hacker |

**Lần L (câu hỏi luật, 12 câu)**: 11 đúng (2 trong số đó qua trích nguyên văn), 1 một phần (L09 thiếu 5/8 khoản
của Điều 7), **0 bịa**. Cùng ý với R02 nhưng hỏi riêng một khái niệm (L01) thì trả đúng nguyên văn khoản 1 Điều 2.

**Lần K (gõ không dấu, 5 câu)**: **0/5 đúng**. Cả 5 câu đều trả đúng khi gõ có dấu (kịch bản demo B, E, G và lần L).

| Câu (gõ không dấu) | Có dấu (lần trước) | Không dấu (2026-12-21) |
|---|---|---|
| N010 phạt thu thập dữ liệu không có đồng ý | 30–50 triệu, `ND330_2026.D48.K1` | Nói "không có quy định cụ thể", trích các điều khác, 21 s |
| N060 thời hạn thông báo lộ dữ liệu | "không quá 72 giờ" | Từ chối "không tìm thấy căn cứ" |
| N023 phát tán mã độc | Có căn cứ từ đồ thị | Trích nguyên văn điều về xoá dữ liệu, sai chủ đề |
| L11 không gian mạng quốc gia | Nguyên văn khoản 6 Điều 2 | Từ chối |
| L07 phạt không triển khai phòng chống mã độc | 30–50 triệu, `ND330_2026.D22.K2.Pc` | Từ chối |

## 3. Vì sao
- **Gõ không dấu**: corpus, BM25 và PhoBERT đều làm việc trên chữ có dấu; engine chỉ chuẩn hoá vị trí dấu thanh
  (`normalize_tone`), không khôi phục dấu. Câu không dấu gần như không khớp từ nào nên truy hồi ra đoạn sai, rồi
  bước kiểm tra trích dẫn chặn hoặc LLM nói "không có quy định". (Suy luận từ code và kết quả, chưa đo riêng từng
  tầng.)
- **Nhiều khái niệm một lúc**: ngữ cảnh đưa cho LLM chỉ có 5 đoạn (m = 5) và truy hồi xếp hạng theo cả câu; với
  R01, 4 trong 11 định nghĩa không nằm trong top 50. Bộ DEV không có câu nhiều khái niệm nên chưa từng đo.
- **Câu kiến thức chung**: app được thiết kế để trả lời theo điều luật; khi luật không nói tới, LLM 4B đôi khi vẫn
  ghép đoạn luật gần nhất vào. Bước kiểm tra trích dẫn chỉ kiểm câu có khớp đoạn được trích hay không, không kiểm
  được một từ ngoài luật (DDoS) được "định nghĩa" bằng đoạn đó.

## 4. Dặn trước buổi demo (đã thêm vào `docs/ops/DEMO_SCRIPT.md` mục 5)
1. **Gõ có dấu.** Nếu hội đồng gõ không dấu, nói trước là app cần tiếng Việt có dấu.
2. **Hỏi một khái niệm mỗi lần**: "An ninh mạng là gì?" rồi mới tới khái niệm khác.
3. **Hỏi về quy định pháp luật**, không hỏi kiến thức kỹ thuật chung ("DDoS là gì", "vì sao cần tường lửa").

## 5. Hướng sửa (đề xuất, chưa làm; sau buổi bảo vệ)
| Mức | Việc | Đổi contract |
|---|---|---|
| 1 | Frontend: dòng gợi ý dưới ô nhập (gõ có dấu, một khái niệm mỗi lần); cảnh báo khi câu không có dấu | Không |
| 2 | Frontend: phát hiện câu nhiều khái niệm, gợi ý nút "Hỏi từng khái niệm" | Không |
| 3 | Backend: tách câu nhiều khái niệm thành nhiều lượt truy hồi | Có (`llm_calls`, `status`) và phải chạy lại parity |
| 4 | Backend: khôi phục dấu trước khi truy hồi | Có thể không, nhưng đổi đầu vào engine ⇒ chạy lại parity |
