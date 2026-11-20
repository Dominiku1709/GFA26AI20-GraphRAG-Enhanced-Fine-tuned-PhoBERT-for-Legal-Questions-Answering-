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
| Treo quá 60 giây | RUNBOOK mục 3. Trong lúc đó chuyển sang chế độ Trích nguyên văn (F) để demo tiếp |

## 6. Câu hỏi dự phòng (hội đồng muốn xem thêm)
| Câu | Chủ đề | Thời gian |
|---|---|---|
| N087: *Xử lý dữ liệu cá nhân của trẻ em cần điều kiện gì?* | Có căn cứ từ đồ thị | ~8 s |
| N082: *Những trường hợp nào không phải đánh giá tác động chuyển dữ liệu xuyên biên giới?* | Liệt kê nhiều trường hợp | ~5 s |
| N041: *Khi xảy ra tấn công mạng, chủ quản hệ thống phải làm gì?* | Luật An ninh mạng | ~8 s |
| N102: *Gọi điện quảng cáo khi khách hàng chưa đồng ý bị phạt bao nhiêu?* | Mức phạt | ~5 s |
| N055: *Khi có yêu cầu gỡ bỏ thông tin vi phạm thì phải gỡ trong bao lâu?* | Thời hạn | ~7 s |
