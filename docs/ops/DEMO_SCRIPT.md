# Kịch bản demo buổi bảo vệ đồ án

Dùng cùng `docs/ops/RUNBOOK.md`: RUNBOOK lo phần máy chạy được, file này lo phần **trình bày gì, theo thứ tự nào**.
Thời lượng phần demo khoảng 12–15 phút, cộng thời gian để hội đồng tự hỏi.

Mọi câu hỏi dưới đây lấy từ bộ 40 câu so sánh (`N…`, file `data/qa/cau_hoi_so_sanh_LLM_40.xlsx`) và 16 tình
huống mẫu (`C…`, `backend/tests/case/cases_mau.jsonl`). **Không dùng câu nào của tập test luận văn.**
Thời gian ghi trong bảng đo từ lần chạy thật trên máy demo (19–20/11/2026). Riêng câu đánh dấu *chưa chạy thử*
thì chạy một lần khi tập để chắc chắn.

## 1. Chuẩn bị

**Ngày hôm trước**
- Làm hết bảng kiểm tra ở RUNBOOK mục 2, kể cả xoá tài khoản thử.
- Tạo **2 tài khoản demo** trên giao diện (ví dụ `demo.1`, `demo.2`; đừng đặt tên bắt đầu bằng `lt.`, `dod.`,
  `e2e.` vì các tên đó bị xoá khi dọn). Mỗi tài khoản chỉ được hỏi 10 câu tra cứu/phút và **3 câu tình
  huống/phút**: nếu hội đồng hỏi dồn, đổi sang tài khoản thứ hai thay vì chờ.
- **Tập chạy toàn bộ kịch bản một lần**, bấm giờ, ghi vào cột "Lần tập" ở mục 3.

**30 phút trước**
- Khởi động theo RUNBOOK mục 1, chờ `/health` báo `ok`.
- Đăng nhập `demo.1`, hỏi **một câu không có trong kịch bản** (ví dụ "Dữ liệu sinh trắc học gồm những thông tin
  gì?") để nạp model vào GPU. Câu đầu tiên sau khi bật máy luôn chậm hơn.
- Không hỏi trước các câu trong kịch bản: câu đã hỏi sẽ được trả từ bộ nhớ đệm (gần như tức thì, có nhãn
  "Trả lời từ bộ nhớ đệm"). Hội đồng nên thấy thời gian thật.
- Đóng ứng dụng dùng GPU khác; bật chế độ không làm phiền; phóng chữ trình duyệt lên 125% cho máy chiếu.

## 2. Thông điệp chính (nói ở đầu, nhắc lại ở cuối)
1. Hỏi đáp pháp luật về bảo vệ dữ liệu cá nhân và an ninh mạng, **mọi câu khẳng định đều có trích dẫn điều luật**,
   bấm vào là xem nguyên văn.
2. Câu trả lời **được kiểm tra tự động**: trích dẫn không khớp đoạn luật thì sinh lại, vẫn không đạt thì trả
   nguyên văn điều luật thay vì đoán.
3. Chạy hoàn toàn trên một laptop (GPU 6 GB), dữ liệu người dùng không ra khỏi máy.

## 3. Trình tự

| # | Màn hình / thao tác | Câu hỏi | Muốn cho thấy | Thời gian | Lần tập |
|---|---|---|---|---|---|
| A | Trang chủ | — | Kệ sách 12 văn bản đang hiệu lực, nối với nhau bằng đồ thị dẫn chiếu | — | |
| B | Hỏi đáp, chế độ LLM | N010: *Công ty thu thập dữ liệu cá nhân mà không có sự đồng ý bị phạt bao nhiêu?* | Thanh tiến trình chạy từng bước; câu trả lời có mức phạt 30–50 triệu kèm chip `[ND330_2026.D48.K1]`; bấm chip xem nguyên văn | ~9 s | |
| C | Trên thẻ căn cứ, bấm "Xem toàn văn Điều …" | — | Mở đúng điều luật, đoạn được trích được tô sáng, thấy trạng thái hiệu lực | — | |
| D | Mở "Chi tiết kỹ thuật" của câu B | — | Phân tích câu hỏi → truy hồi (PhoBERT + BM25) → kiểm tra trích dẫn; số lần sinh, token, thời gian từng bước | — | |
| E | Hỏi đáp, chế độ LLM | N023: *Phát tán mã độc để làm gián đoạn hệ thống bị phạt thế nào?* | **Đồ thị tri thức**: trong Chi tiết kỹ thuật, một số căn cứ có nguồn "Đồ thị" (thẻ căn cứ ghi "Từ đồ thị tri thức") (từ điểm c khoản 4 Điều 22 sang khoản 1, 2 cùng điều) | ~14 s | |
| F | Đổi "Tuỳ chọn câu trả lời" sang **Trích nguyên văn**, hỏi lại N010 | (như B) | Không dùng LLM: trả ngay các điều luật liên quan. Đây cũng là phương án dự phòng khi LLM hỏng | <1 s | |
| G | Trở lại chế độ LLM | N060: *Nếu doanh nghiệp làm lộ dữ liệu cá nhân thì phải thông báo trong bao lâu?* | Câu hỏi thời hạn: "không quá 72 giờ" kèm căn cứ NĐ 356/2025 | ~11 s | |
| H | Hỏi đáp | *Thủ tục đăng ký kết hôn cần những giấy tờ gì?* (*chưa chạy thử*) | **Từ chối** câu ngoài phạm vi thay vì bịa | ~2 s | |
| I | Hỏi đáp | *Xin chào, bạn giúp được gì?* (*chưa chạy thử*) | Trả lời chào hỏi, gợi ý câu hỏi mẫu, không chạy cả pipeline | ~1 s | |
| J | Hỏi đáp | *Theo Nghị định 13/2023, khi nào phải thông báo vi phạm dữ liệu cá nhân?* (*chưa chạy thử*) | **Cảnh báo hiệu lực**: NĐ 13/2023 đã hết hiệu lực, câu trả lời theo văn bản đang hiệu lực | ~10 s | |
| K | Chế độ **phân tích tình huống** (cần FS6b xong) | C05: *Công ty tôi cài phần mềm theo dõi màn hình và ghi lại thao tác bàn phím trên máy tính của nhân viên, nhưng không thông báo cho nhân viên biết. Như vậy có vi phạm không?* | Khung IRAC: Vấn đề → Quy định → Áp dụng (từng tình tiết ĐÁP ỨNG / KHÔNG ĐÁP ỨNG) → Kết luận **vi phạm**, có bước "trích tình tiết" | ~15 s (có lúc 25–50 s) | |
| L | Phân tích tình huống | C16: *Hàng xóm xây tường lấn sang đất nhà tôi khoảng nửa mét. Tôi nên kiện ở đâu và có được đòi bồi thường không?* | Từ chối ngay bằng quy tắc, không tốn thời gian LLM | ~4 s | |
| M | Phân tích tình huống (nếu còn thời gian) | C14: *Công ty tôi chia sẻ dữ liệu khách hàng cho một đối tác. Như vậy có vi phạm luật không?* | Thiếu tình tiết → kết luận **cần thêm thông tin**, nêu rõ cần biết gì | ~47 s (dài) | |
| N | Thanh bên | — | Lịch sử hội thoại; nút 👍/👎 phản hồi (lưu cho admin xem) | — | |

Thứ tự ưu tiên khi thiếu giờ: B → D → F → K → H → E. Bỏ M đầu tiên (chậm nhất).

Chọn câu tình huống sau khi chấm tay xong (`runs/cham_tay_16.xlsx`): nếu C05 bị chấm sai, đổi sang C09 (*mạng xã hội
bắt tải ảnh hai mặt căn cước để xác thực*, ~26 s, kết luận vi phạm). LLM 4B **không trả lời giống nhau mỗi lần**
(C02 lần này bị từ chối nhầm), nên câu tình huống nào cũng có thể ra khác lần tập: xem mục 5.

### 3b. Tính năng thử nghiệm: Kiểm tra văn bản (tệp đính kèm)
Làm sau N nếu còn giờ. Cần cả `ATTACHMENTS_ENABLED=true` và `DOC_CHECK_ENABLED=true` (RUNBOOK mục 1). Không có
trong quyển luận văn: giới thiệu là **tính năng demo, đang thử nghiệm**. Ảnh lấy từ bộ mẫu tự tạo
`docs/test_images/images/` (ngoài git): mọi tên người, công ty, cơ quan trong ảnh là **giả**, có dấu "MẪU THỬ".
Nói rõ điều này khi đưa ảnh lên.

| # | Màn hình / thao tác | Tệp / câu hỏi | Muốn cho thấy | Thời gian | Lần tập |
|---|---|---|---|---|---|
| O | Chọn **"Kiểm tra văn bản"**, bấm 📎, chọn ảnh | `B1_qd_xu_phat_01__sach.png` (ảnh quyết định xử phạt mẫu); gõ: *Quyết định này trích các căn cứ có đúng không, mức phạt có khớp không?* | Thẻ tệp "Đang đọc…" → "Sẵn sàng": OCR (Tesseract) chạy trên CPU của laptop. Nút gửi khoá cho tới khi đọc xong | đọc ~0,6 s (lần đầu ~1,1 s) | |
| P | Gửi | (như O) | Thẻ "Kết quả kiểm tra văn bản": **6 căn cứ: 4 hợp lệ, 1 hết hiệu lực, 1 không tồn tại**. NĐ 13/2023 "Hết hiệu lực" (thay bằng NĐ 356/2025); khoản 9 Điều 53 NĐ 330 "Không tồn tại" (Điều 53 chỉ có 5 khoản); 150.000.000 đồng "Không khớp" khung 70–100 triệu. Không gọi LLM nên trả gần như ngay | <0,1 s | |
| Q | Trên thẻ kết quả, bấm "Tệp 1 · trang 1 · đoạn …" | — | (vd "đoạn 4" của dòng khoản 9 Điều 53) Trình xem chữ mở đúng đoạn đã đọc được; chữ đã **che thông tin cá nhân** ([SĐT], [EMAIL]); "Sửa" để sửa chữ OCR đọc sai | — | |
| R | Bấm mã `ND330_2026.D53.K3.Pa` trên thẻ | — | Mở trang Điều 53, điểm a khoản 3 được tô sáng: kết quả kiểm tra dẫn về đúng corpus | — | |
| S | Trang mới, "Kiểm tra văn bản", 📎 ảnh thẻ căn cước giả | `CHAN_giay_to_01__sach.png` | Hộp thoại "Tệp có vẻ là giấy tờ tùy thân…" → bấm **"Gỡ tệp"**: hệ thống nhắc không gửi giấy tờ, tệp bị xoá | đọc ~0,3 s | |

Nói khi làm O–S:
- "Tệp gốc **không được lưu**: đọc chữ xong là xoá; chỉ giữ phần chữ đã che thông tin cá nhân, tự xoá sau 24 giờ."
- "Chế độ này **không dùng LLM**: chữ trong tệp là dữ liệu của người dùng, không bao giờ là căn cứ hay chỉ dẫn cho
  mô hình. Hệ thống chỉ kiểm tra căn cứ được viện dẫn, không đánh giá văn bản đúng hay sai luật."
- Hỏi "họ vi phạm điều gì?" thì **không phải** việc của chế độ này: dùng "Phân tích tình huống" và kể lại sự việc
  bằng lời (tệp ở chế độ tình huống đang hoãn, PRD D37).

Khi lỗi: thẻ tệp báo "Không đọc được chữ" hoặc treo "Đang đọc…" quá 30 giây ⇒ mở **video dự phòng** (mục 7),
không sửa máy trước hội đồng. **Không dùng** bản `__chup_dien_thoai.jpg` cho O: chạy thử 21/12 trên Docker, OCR đọc sai cụm "khoản 9 Điều 53"
nên dòng đó ra "Ngoài phạm vi" thay vì "Không tồn tại" (5 dòng còn lại và con số vẫn đúng). Nếu hội đồng hỏi ảnh
chụp điện thoại: đưa bản đó lên, nói thẳng OCR đọc sai một cụm và chỉ cho thấy trình xem chữ + nút "Sửa" để sửa chữ.

## 4. Nói gì trong lúc chờ
Câu tra cứu mất 5–15 giây, câu tình huống 15–50 giây. Đừng im lặng; chỉ vào thanh tiến trình:
- "Đang phân tích câu hỏi": chuẩn hoá, mở rộng từ viết tắt, nhận diện thực thể pháp lý.
- "Đang tìm điều luật liên quan": PhoBERT đã fine-tune + BM25, gộp bằng RRF.
- "Đang mở rộng theo đồ thị tri thức": lấy thêm các điều khoản được dẫn chiếu (Neo4j).
- "Đang soạn câu trả lời": Qwen3.5-4B chạy trên GPU của laptop.
- "Đang kiểm tra trích dẫn": mỗi câu khẳng định phải khớp đoạn luật được trích; sai thì "đang soạn lại".
- Riêng tình huống: "Đang trích tình tiết" (vai trò, loại dữ liệu, hành vi, sự đồng ý…) rồi mới phân tích IRAC.
- Hệ thống chạy **một câu một lúc** trên GPU; nhiều người hỏi cùng lúc thì xếp hàng, có ước tính thời gian chờ.

## 5. Khi kết quả khác lần tập
| Hiện tượng | Nói / làm |
|---|---|
| Câu trả lời ra "Chuyển sang trích nguyên văn điều luật" | Đúng thiết kế: LLM viết chưa qua kiểm tra trích dẫn, hệ thống chọn đưa nguyên văn thay vì trả lời có thể sai. Đây là điểm mạnh, nói rõ |
| Tình huống ra "không kết luận" (khung dựng sẵn) | Như trên, cho chế độ tình huống: chỉ liệt kê quy định để người dùng tự đối chiếu |
| Tình huống kết luận khác lần tập | Thừa nhận: mô hình 4B chưa ổn định với suy luận nhiều bước, đó là lý do chế độ này gắn nhãn **thử nghiệm**; số liệu chấm tay ở luận văn |
| Báo "Hệ thống đang bận" / "hỏi quá nhanh" | Đúng thiết kế (một GPU; giới hạn 3 câu tình huống/phút mỗi tài khoản). Đổi sang tài khoản `demo.2` |
| Hội đồng tự gõ câu hỏi | Trước khi họ gõ, dặn 3 điều: **gõ có dấu** (chạy thử 21/12: 5/5 câu gõ không dấu bị sai hoặc từ chối, cùng câu có dấu thì đúng); **một khái niệm mỗi lần** (hỏi 11 khái niệm trong một câu chỉ ra 2); **hỏi về quy định pháp luật**, không hỏi kiến thức kỹ thuật chung như "DDoS là gì" (luật không có, LLM có thể ghép luật vào). Chi tiết: `docs/eval/NGHIEM_THU_CAU_HOI_THUC_TE.md` |
| Câu gõ không dấu bị từ chối / trả sai | Nói thẳng: app làm việc trên văn bản luật có dấu, chưa khôi phục dấu cho câu hỏi; gõ lại câu có dấu |
| Treo quá 60 giây | RUNBOOK mục 3. Trong lúc đó chuyển sang chế độ Trích nguyên văn (F) để demo tiếp |

## 6. Câu hỏi dự phòng (hội đồng muốn xem thêm)
| Câu | Chủ đề | Thời gian |
|---|---|---|
| N087: *Xử lý dữ liệu cá nhân của trẻ em cần điều kiện gì?* | Có căn cứ từ đồ thị | ~8 s |
| N082: *Những trường hợp nào không phải đánh giá tác động chuyển dữ liệu xuyên biên giới?* | Liệt kê nhiều trường hợp | ~5 s |
| N041: *Khi xảy ra tấn công mạng, chủ quản hệ thống phải làm gì?* | Luật An ninh mạng | ~8 s |
| N102: *Gọi điện quảng cáo khi khách hàng chưa đồng ý bị phạt bao nhiêu?* | Mức phạt | ~5 s |
| N055: *Khi có yêu cầu gỡ bỏ thông tin vi phạm thì phải gỡ trong bao lâu?* | Thời hạn | ~7 s |

## 7. Video dự phòng: Kiểm tra văn bản (DK4)
Quay một lần, khi bản chạy trên máy đã đúng như mục 3b. Dùng khi OCR hoặc chế độ Kiểm tra văn bản hỏng lúc bảo vệ.
Video chứa ảnh mẫu và câu hỏi: **lưu ngoài git** (ví dụ `runs/video/`, đã bị gitignore), không đưa lên mạng.

**Trước khi quay**
- App chạy Docker như RUNBOOK mục 1 (bản build có tính năng đính kèm); `/meta` có `attachments.enabled` và
  `doc_check.enabled` là `true`.
- Đăng nhập tài khoản `demo.1` (không dùng tài khoản thật). Hội thoại mới, thanh bên không lộ câu hỏi cũ.
- Trình xem ảnh/hộp chọn tệp mở sẵn ở `docs/test_images/images/` để khỏi lục thư mục trên video.
- Bật "Không làm phiền" (Windows: Focus), tắt thông báo Zalo/Teams/Mail; đóng tab khác; zoom trình duyệt 125%.
- Màn hình 1920×1080, chế độ sáng (dễ nhìn trên máy chiếu).

**Quay**: Windows `Win+Alt+R` (Xbox Game Bar, quay cửa sổ trình duyệt; `Win+G` để bật nếu tắt) hoặc OBS. Không cần
tiếng: lời thuyết minh nói trực tiếp khi chiếu.

| Cảnh | Nội dung | Độ dài gợi ý |
|---|---|---|
| 1 | Chọn "Kiểm tra văn bản", 📎 ảnh `B1_qd_xu_phat_01__sach.png`, dừng 2 giây ở thẻ "Đang đọc…" rồi "Sẵn sàng" | ~10 s |
| 2 | Gõ câu hỏi O, gửi; dừng **5 giây** trên thẻ kết quả, cuộn chậm qua 6 căn cứ và phần đối chiếu con số | ~20 s |
| 3 | Bấm "Tệp 1 · trang 1 · đoạn …" → trình xem chữ; dừng 3 giây; đóng | ~10 s |
| 4 | Bấm `ND330_2026.D53.K3.Pa` → trang Điều 53 tô sáng; quay lại | ~10 s |
| 5 | Trang mới, 📎 thẻ căn cước giả → hộp thoại cảnh báo → "Gỡ tệp" | ~10 s |

**Sau khi quay**: xem lại toàn bộ một lần (chữ đọc được, không lộ thông tin ngoài kịch bản); chép thêm một bản vào
USB; ghi tên tệp video và ngày quay vào cột "Lần tập" của O.
