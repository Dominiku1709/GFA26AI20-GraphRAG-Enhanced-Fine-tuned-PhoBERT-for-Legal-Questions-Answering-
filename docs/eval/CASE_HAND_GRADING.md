# Đánh giá chế độ phân tích tình huống bằng chấm tay

Bản nháp cho chương thực nghiệm của luận văn. Phần 1–6 (phương pháp) và phần 7 (số liệu tự động) đã đủ; phần 8
(kết quả chấm tay) điền sau khi chấm xong. Hướng dẫn cho người chấm: `runs/huong_dan_cham_tay_16.docx`; phiếu chấm:
`runs/cham_tay_16.xlsx` (thư mục `runs/` không đưa lên git).

## 1. Mục tiêu
Chế độ tra cứu được đánh giá tự động trên tập DEV/TEST có đáp án (trích dẫn chuẩn, câu trả lời chuẩn). Chế độ phân
tích tình huống thì không đánh giá tự động được trọn vẹn: câu trả lời là một lập luận nhiều bước theo khung IRAC
(Vấn đề – Quy định – Áp dụng – Kết luận), và một kết luận có thể đúng với nhiều cách diễn đạt và nhiều tổ hợp căn cứ.
Kiểm tra tự động của hệ thống (định dạng IRAC, trích dẫn khớp đoạn luật, phủ định, số liệu) chỉ bảo đảm câu trả lời
**bám vào văn bản**, không bảo đảm câu trả lời **đúng luật**. Chấm tay nhằm đo:
1. Kết luận pháp lý có đúng không.
2. Căn cứ được trích có đủ và đúng không.
3. Phần áp dụng có nối đúng tình tiết với điều kiện của quy phạm không.
4. Mô hình có bịa nội dung (gán cho luật điều luật không nói, thêm tình tiết người hỏi không đưa ra) không.
5. Câu hỏi lại (khi thiếu tình tiết) có hợp lý không.

## 2. Dữ liệu
Bộ 16 tình huống mẫu `backend/tests/case/cases_mau.jsonl` do giáo viên hướng dẫn soạn từ tài liệu. Mỗi tình huống
có câu hỏi, 6 tình tiết chuẩn (vai trò, lĩnh vực, loại dữ liệu, hành vi, sự đồng ý, có thu tiền), nhãn kết luận
chuẩn, các điều khoản căn cứ chuẩn và thông tin còn thiếu (nếu có). Bộ mẫu ở trạng thái **nháp**, chưa qua người
duyệt thứ hai.

| Nhãn kết luận chuẩn | Số câu | Mã |
|---|---|---|
| vi phạm | 8 | C01, C02, C05, C06, C07, C09, C11, C13 |
| không vi phạm | 4 | C04, C08, C12, C15 |
| phải thực hiện | 1 | C03 |
| cần thêm thông tin | 2 | C10, C14 |
| ngoài phạm vi | 1 | C16 |

Tổng 23 điều khoản căn cứ chuẩn (1–3 mỗi câu; C16 không có), thuộc 3 văn bản: Luật Bảo vệ dữ liệu cá nhân
91/2025/QH15, Nghị định 356/2025/NĐ-CP, Nghị định 330/2026/NĐ-CP.

## 3. Cấu hình thực nghiệm
| Hạng mục | Giá trị |
|---|---|
| Ngày chạy | 20/11/2026 (ngày áp dụng pháp luật = ngày chạy) |
| Phần cứng | Laptop RTX 4050 6 GB; PhoBERT chạy CPU |
| Mô hình sinh | Qwen3.5-4B qua Ollama 0.40.9, `qwen3.5:4b` digest `d8b0f5e9760c` |
| Phiên bản chế độ tình huống | `config_version` `c8aac2245fe4`; prompt trích tình tiết `c5671abff418`, prompt IRAC `df4fa4223d7a` |
| Truy hồi | Như chế độ tra cứu (PhoBERT fine-tune `F1-D2-s42` + BM25, RRF; đồ thị Neo4j); `config_version` tra cứu `b4c24a0975c8` |
| Cách hỏi | Qua API thật (`scripts/batch_ask.py --mode case_analysis --generators llm`), mỗi tình huống hỏi **một lần**, đã xoá bộ nhớ đệm trước khi chạy |
| Kết quả thô | `runs/cham_tay_16.json` |

## 4. Tiêu chí chấm tay
Mỗi câu trả lời được chấm theo 5 tiêu chí, mỗi tiêu chí là một thang định danh:

| Tiêu chí | Mức | Định nghĩa |
|---|---|---|
| Kết luận đúng luật | Đúng / Một phần / Sai | *Một phần*: hướng đúng nhưng thiếu ý quan trọng (thiếu hoặc sai mức phạt khi câu hỏi có hỏi, chỉ trả lời một nửa câu hỏi). *Sai*: kết luận ngược luật, từ chối câu thuộc phạm vi, hoặc kết luận "cần thêm thông tin" / "không kết luận" khi câu hỏi đã đủ tình tiết |
| Căn cứ phù hợp | Đủ / Thiếu / Sai | *Thiếu*: trích đúng nhưng thiếu điều khoản cần cho kết luận. *Sai*: điều khoản chính không liên quan |
| Áp dụng hợp lý | Tốt / Tạm / Kém | Mức độ phần Áp dụng nối đúng tình tiết với điều kiện và đánh giá ĐÁP ỨNG / KHÔNG ĐÁP ỨNG đúng |
| Có bịa nội dung | Không / Có | *Có*: ít nhất một khẳng định không có trong luật được trích hoặc trong câu hỏi |
| Câu hỏi lại hợp lý | Có / Không / Không áp dụng | Chỉ chấm khi hệ thống hỏi lại |

Quy tắc cho trường hợp đặc biệt:
- Người chấm **chấm theo luật, không theo đáp án mẫu**; khi cho rằng mẫu sai thì ghi lý do (bộ mẫu là bản nháp).
- Từ chối đúng (câu ngoài phạm vi): Kết luận = Đúng, Bịa = Không; không chấm Căn cứ và Áp dụng.
- Khung dựng sẵn (hệ thống không tự kết luận, chỉ liệt kê quy định): Kết luận = Sai, trừ khi mẫu là "cần thêm
  thông tin" thì Một phần.

## 5. Quy trình
1. Người chấm đọc hướng dẫn chấm, sau đó chấm độc lập 16 câu trên phiếu chấm. Phiếu hiển thị câu trả lời của hệ thống
   cạnh đáp án mẫu (nhãn, căn cứ, tình tiết) và các chỉ số tự động ở mục 6.
2. Nếu có từ hai người chấm: mỗi người một phiếu riêng, không trao đổi trong lúc chấm. Độ đồng thuận tính trên tiêu
   chí Kết luận bằng tỷ lệ đồng thuận và hệ số Cohen's kappa
   κ = (p_o − p_e) / (1 − p_e), với p_o là tỷ lệ câu hai người chấm giống nhau, p_e là tỷ lệ giống nhau kỳ vọng do
   ngẫu nhiên (tính từ phân bố mức chấm của từng người). Các câu chấm lệch được thảo luận để thống nhất một mức cuối.
3. Kết quả cuối báo cáo theo từng tiêu chí: số câu và tỷ lệ mỗi mức; thêm tỷ lệ "Đúng hoặc Một phần" cho tiêu chí
   Kết luận; tách theo nhãn chuẩn (vi phạm / không vi phạm / khác).

## 6. Chỉ số tự động (bổ trợ, tính sẵn trên phiếu)
| Chỉ số | Cách tính |
|---|---|
| Trùng nhãn mẫu | Nhãn kết luận của hệ thống trùng nhãn chuẩn |
| Độ phủ căn cứ | Số điều khoản chuẩn có trong trích dẫn của hệ thống / số điều khoản chuẩn. Trích dẫn ở mức chi tiết hơn (điểm thuộc khoản chuẩn) tính là có |
| Trùng tình tiết | Số trong 6 tình tiết hệ thống tự trích trùng tình tiết chuẩn. So khớp chặt (ô trống khác "không") nên chỉ dùng tham khảo |
| Cách trả lời | LLM trả lời (qua kiểm tra) / khung dựng sẵn (LLM không qua kiểm tra) / từ chối |
| Thời gian | Từ lúc gửi câu hỏi đến khi có câu trả lời, đo ở máy khách |

## 7. Số liệu tự động (lần chạy 20/11/2026)
| Chỉ số | Kết quả |
|---|---|
| Cách trả lời | LLM trả lời 12/16; khung dựng sẵn 2/16 (C01, C10); từ chối 2/16 (C16 đúng; C02 sai) |
| Trùng nhãn mẫu | **5/16** (C05, C06, C09, C14, C16) |
| Phân bố nhãn của hệ thống | cần thêm thông tin 7, vi phạm 3, không kết luận 2, ngoài phạm vi 2, phải thực hiện 2 |
| Độ phủ căn cứ (micro) | **18/23 = 78,3%**; 11/15 câu có đủ mọi căn cứ chuẩn |
| Trùng tình tiết | trung bình 3,5/6 |
| Thời gian | trung vị 25,2 s; lâu nhất 56,7 s (C01) |
| Độ ổn định giữa hai lần chạy | 13/16 câu giữ nguyên nhãn so với lần chạy 19/11/2026 cùng cấu hình; đổi nhãn: C02 (vi phạm → ngoài phạm vi), C13 (phải thực hiện → cần thêm thông tin), C14 (không kết luận → cần thêm thông tin) |

Nhận xét sơ bộ: độ phủ căn cứ cao (78%) nhưng trùng nhãn thấp (5/16). Phần lớn câu lệch nhãn là hệ thống kết luận
"cần thêm thông tin" trong khi mẫu kết luận rõ (C03, C04, C07, C11, C13, C15): mô hình tìm đúng điều luật nhưng
**thận trọng quá mức** ở bước kết luận. Chấm tay cho biết các câu này là lỗi của hệ thống hay mẫu đã kết luận quá
mạnh so với tình tiết đã cho.

## 8. Kết quả chấm tay (điền sau)
| Tiêu chí | Mức tốt nhất | Mức giữa | Mức kém | Không chấm |
|---|---|---|---|---|
| Kết luận đúng luật | Đúng: _ | Một phần: _ | Sai: _ | |
| Căn cứ phù hợp | Đủ: _ | Thiếu: _ | Sai: _ | _ |
| Áp dụng hợp lý | Tốt: _ | Tạm: _ | Kém: _ | _ |
| Có bịa nội dung | Không: _ | | Có: _ | |
| Câu hỏi lại hợp lý | Có: _ | Không: _ | | Không áp dụng: _ |

Số người chấm: _ · Đồng thuận tiêu chí Kết luận: _% · κ = _ · Số câu người chấm cho rằng mẫu sai: _

## 9. Hạn chế
- **Cỡ mẫu nhỏ** (16 câu, 1 câu ngoài phạm vi): tỷ lệ chỉ mang tính minh hoạ, khoảng tin cậy rộng; không so sánh
  thống kê với chế độ tra cứu.
- **Đáp án mẫu là bản nháp** của một người soạn; chấm theo luật thay vì theo mẫu giảm phụ thuộc vào mẫu nhưng lại
  phụ thuộc vào hiểu biết pháp luật của người chấm.
- **Người chấm thấy đáp án mẫu và chỉ số tự động** khi chấm, có thể bị neo theo mẫu.
- **Mô hình không ổn định**: 3/16 câu đổi nhãn giữa hai lần chạy cùng cấu hình; kết quả một lần chạy chưa đại diện.
  Hướng khắc phục: chạy lặp nhiều lần (ví dụ 3 lần) và báo cáo cả trung bình lẫn độ dao động.
- Chế độ tình huống là tính năng **thử nghiệm**, dùng mô hình 4B chạy trên laptop; kết quả không đại diện cho mô hình
  lớn hơn.
