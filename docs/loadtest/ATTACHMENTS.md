# Số đo tệp đính kèm và kiểm tra văn bản (DK4, PRD phụ lục E)

Một lần đo ngày 2026-12-20 trên laptop demo. Lệnh đo: `cd backend && uv run --group loadtest python loadtest/attachments.py`. Kết quả thô nằm ở `backend/loadtest/results/dk4_20261220T174613Z/` (gitignore).
Đây là số đo **vận hành**: thời gian và tải. Nó **không** đo chất lượng câu trả lời. CER (tỉ lệ ký tự đọc sai) ở đây chỉ dùng để xét ngưỡng cảnh báo.

## Điều kiện đo
| Mục | Giá trị |
|---|---|
| Máy | Windows 11, Intel i7-13620H, 32 GB RAM, RTX 4050 Laptop 6 GB. Ollama 0.40.9 chạy native, `qwen3.5:4b` (`d8b0f5e9760c`). PhoBERT chạy trên CPU |
| OCR | Tesseract 5.5.3 trên Windows (`TESSERACT_CMD`), gói `vie`, `OCR_MAX_PARALLEL=1` |
| API | Chạy native (uvicorn, không dùng Docker), `QA_MODE=real`, bật `ATTACHMENTS_ENABLED`, `DOC_CHECK_ENABLED`, `CASE_ANALYSIS_ENABLED`. Giới hạn số lượt được nâng lên 1000/phút, vì một tài khoản gửi hết các câu. Các cấu hình khác lấy từ `.env`. `LOG_LEVEL=INFO` để lấy thời gian OCR server tự ghi; dòng log này chỉ có id và con số |
| Hạ tầng | PostgreSQL, Neo4j (`GRAPH_BACKEND=neo4j`), Redis chạy trên Docker Desktop cùng máy |
| Bộ mẫu | `docs/test_images` (bộ `test_images_mau_thu_v2.zip`): 13 văn bản × 3 biến thể (`sach`, `chat_luong_thap`, `chup_dien_thoai`). Mỗi tệp là 1 ảnh 1 trang |
| Máy lúc đo | Đã tắt game và GPU đã trống trước khi đo. Vẫn còn chạy nền: Riot Client services, Level Up |

## 1. OCR mỗi trang
Mỗi ảnh được tải lên qua API, 3 lượt cho mỗi ảnh, tổng cộng 117 lượt. Kết quả: 117 `ready`, không lượt nào `failed`.
- **OCR server**: thời gian `AttachmentService._read` (gồm chờ hàng OCR, đọc và lưu).
- **Chờ phía client**: từ lúc gửi tệp tới khi hỏi lại thấy `ready`. Client hỏi lại mỗi 0,1 s.

| Biến thể | Lượt đọc | OCR server p50 / p95 / max (s/trang) | Chờ phía client p50 / p95 (s) | Độ tin cậy TB (min) | CER TB (max) | `LOW_CONFIDENCE` |
|---|---|---|---|---|---|---|
| sach | 39 | 0.3 / 0.5 / 1.2 | 0.4 / 0.6 | 0.944 (0.898) | 0.043 (0.081) | 1 / 13 tệp |
| chat_luong_thap | 39 | 0.3 / 0.5 / 0.5 | 0.4 / 0.6 | 0.936 (0.788) | 0.042 (0.167) | 1 / 13 tệp |
| chup_dien_thoai | 39 | 0.3 / 0.5 / 0.5 | 0.4 / 0.6 | 0.901 (0.597) | 0.157 (0.878) | 2 / 13 tệp |

CER tính trên chữ đã che thông tin cá nhân, nên tệp giấy tờ giả (`CHAN_giay_to_01`) bị tính sai nhiều hơn một chút. Lượt 1,2 s là lượt đọc đầu tiên, lúc Tesseract chưa nạp sẵn.

## 2. Ngưỡng `LOW_CONFIDENCE` (Q-DK1)
Cảnh báo hiện ra khi độ tin cậy của trang thấp hơn `OCR_WARN_CONF`, hiện đặt 0,90. Bảng dưới đếm trên 39 tệp: mỗi tệp lấy lượt đọc đầu, vì OCR cho cùng kết quả ở mọi lượt. "Đọc kém" nghĩa là CER > 0,10.

| Ngưỡng | Tệp bị cảnh báo | Trong đó đọc kém | Đọc kém mà không bị cảnh báo |
|---|---|---|---|
| **0.70** (chốt 2026-12-21) | 1 | 1 | 3 |
| 0.85 | 3 | 3 | 1 |
| 0.88 | 3 | 3 | 1 |
| 0.90 (trước 2026-12-21) | 4 | 3 | 1 |
| 0.92 | 6 | 3 | 1 |

| Tệp (độ tin cậy thấp nhất) | Độ tin cậy | CER |
|---|---|---|
| CHAN_giay_to_01__chup_dien_thoai.jpg | 0.5973 | 0.878 |
| CHAN_ds_khach_hang_01__chup_dien_thoai.jpg | 0.7595 | 0.677 |
| CHAN_ds_khach_hang_01__chat_luong_thap.jpg | 0.7883 | 0.167 |
| L6_bai_dang_01__sach.png | 0.8982 | 0.029 |
| CHAN_ds_khach_hang_01__sach.png | 0.9115 | 0.058 |
| L6_bai_dang_01__chup_dien_thoai.jpg | 0.9146 | 0.046 |

- Ở ngưỡng 0,90 chỉ có 1 cảnh báo thừa: `L6_bai_dang_01__sach` (0,8982), giống số đo DK1 (bước OCR). Hạ ngưỡng xuống 0,88 thì hết cảnh báo thừa này, mà vẫn bắt đủ 3 tệp đọc kém.
- **Người dùng chốt 0,70** (2026-12-21): chỉ cảnh báo ảnh rất kém, không có cảnh báo thừa. Đổi lại, 2 tệp đọc kém có độ tin cậy 0,76 và 0,79 không còn bị cảnh báo. Dòng 0,70 tính tay từ bảng dưới; script chưa có ngưỡng này.
- Có 1 tệp đọc kém mà không ngưỡng nào bắt được: `B1_qd_xu_phat_01__chup_dien_thoai` (độ tin cậy 0,947, CER 0,110). Tesseract tự tin dù đọc sai, ví dụ "số" thành "sö". Đổi ngưỡng không sửa được trường hợp này; người dùng sửa bằng trình xem chữ (FDK2).

## 3. Một câu kiểm tra văn bản (`doc_check`)
Hỏi 20 lần trên ảnh B1 bản sạch.

| Lượt | Trả lời | Lỗi | Số lần gọi LLM | Server p50 / p95 (ms) | Chờ+trả lời p50 / p95 (ms) |
|---|---|---|---|---|---|
| 20 | 20 | 0 | 0 | 1.6 / 2.1 | 46 / 61 |

Câu kiểm tra văn bản không gọi LLM và không vào hàng GPU. Gần hết thời gian người dùng chờ là thời gian mở SSE và ghi DB.

## 4. Tra cứu / tình huống khi có OCR chạy cùng lúc
Có 20 câu `qa_dev` (tra cứu) và 5 câu đầu của `tests/case/cases_mau.jsonl` (tình huống). Các câu được hỏi lần lượt bằng 1 tài khoản, và cache được xoá trước mỗi điều kiện.
- (a) Không có OCR.
- (b) Cùng các câu đó, trong khi một tài khoản khác tải ảnh chụp điện thoại lên liên tục, không nghỉ. Trong lúc đo (b) đã OCR 245 tệp.

| Chế độ | Điều kiện | Trả lời | Chờ+trả lời p50 / p95 (s) | Server p50 / p95 (s) | Truy hồi p50 / p95 (s) | Số lần gọi LLM |
|---|---|---|---|---|---|---|
| lookup | (a) không OCR | 20 | 4.4 / 14.4 | 4.4 / 14.4 | 0.18 / 0.24 | 23 |
| lookup | (b) OCR liên tục | 20 | 3.9 / 13.9 | 3.8 / 13.8 | 0.21 / 0.29 | 23 |
| case_analysis | (a) không OCR | 5 | 24.2 / 50.8 | 24.1 / 50.7 | 0.68 / 0.90 | 12 |
| case_analysis | (b) OCR liên tục | 5 | 23.4 / 50.8 | 23.3 / 50.7 | 0.80 / 1.10 | 12 |

So từng cặp cùng câu, cùng số lần gọi LLM; số dưới đây là trung vị của (b) − (a):
- tra cứu: 20 cặp, server −0,21 s, truy hồi +0,03 s;
- tình huống: 5 cặp, server −0,81 s, truy hồi +0,07 s.

Trạng thái câu trả lời:
- tra cứu (a): 18 `answered`, 2 `fallback`;
- tra cứu (b): 17 `answered`, 2 `fallback`, 1 `refused`;
- tình huống: 5/5 `answered` ở cả hai điều kiện.

Câu `refused` ở (b) xuất phát từ LLM: cùng câu đó ở (a) thì được trả lời. OCR không đụng tới đường trả lời của câu tra cứu.

## Nhận xét
1. **OCR nhanh hơn dự kiến.** Mỗi trang ảnh mất khoảng 0,3 s (p95 0,5 s) ở cả 3 biến thể, và người dùng thấy `ready` sau khoảng 0,4–0,6 s. Ảnh mẫu là ảnh màn hình hoặc văn bản 1 trang. Ảnh chụp lớn hơn hay PDF scan nhiều trang sẽ lâu hơn, và lần đo này không có loại đó.
2. **Kiểm tra văn bản gần như tức thì**: server xử lý khoảng 2 ms, người dùng chờ khoảng 50 ms.
3. **OCR chạy cùng lúc không làm chậm câu tra cứu hay tình huống, ở mức đo được.**
   - Truy hồi (PhoBERT trên CPU) chậm thêm khoảng 0,03–0,07 s mỗi câu. Đây là mức nhỏ so với 4–24 s của cả câu.
   - Phần còn lại lệch theo thời gian LLM. (b) còn hơi nhanh hơn (a), tức là nằm trong mức dao động thường gặp.
   - Lý do: OCR chạy một tệp một lúc (`OCR_MAX_PARALLEL=1`) trên CPU, còn phần lâu nhất của câu hỏi là LLM trên GPU.
4. **Ngưỡng 0,90**: xem mục 2. Hạ xuống 0,88 thì bớt 1 cảnh báo thừa trên bộ mẫu. Nhưng bộ mẫu nhỏ (39 tệp), nên chênh lệch này chưa chắc.

## Dung lượng image Docker (API)
| Image | Trên ổ đĩa | Nội dung (nén) |
|---|---|---|
| `main` cũ, chưa có đính kèm (`legalqa-api:latest`, build 2026-11-26) | 3,69 GB | 778 MB |
| `feat/attachments` (build 2026-12-20, sau `727ffde`) | 4,50 GB | 1,00 GB |

Image mới nặng thêm khoảng 0,8 GB trên ổ đĩa, gồm:
- Thư viện Python của phần đọc tệp: khoảng +480 MB, lớn nhất là `opencv-python-headless`, khoảng 176 MB.
- Tesseract 5.5.0 và gói `vie` từ kho Debian: khoảng +105 MB.

Lần build đầu còn chép nhầm `data/raw` (143 MB, tài liệu gốc ở máy, không có trong git, app không dùng). Lỗi này đã sửa ở `.dockerignore` (`727ffde`).

## Chưa đo
- OCR bên trong Docker (Tesseract 5.5.0 trên Linux): lần đo này chạy API native.
- PDF scan nhiều trang và ảnh chụp độ phân giải cao.
- Nhiều người cùng tải tệp một lúc (hàng OCR dài).
- Máy cloud: hoãn cùng D40.
