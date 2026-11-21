# Bảng màu và phong cách "Thư viện luật" — dùng cho slide thuyết trình

Lấy đúng từ giao diện app: `frontend/src/styles/tokens.css` (PRD_FRONTEND mục 8.1–8.2).
Phong cách: sách luật đóng bìa da, giấy ngà, chữ nâu mực, nhấn đỏ đô, viền vàng đồng; màu teal dành riêng cho phần đồ thị tri thức (GraphRAG).

## 1. Bộ màu chính cho slide (nền sáng)
Đủ dùng cho hầu hết slide nội dung.

| Vai trò trên slide | Màu | Mã |
|---|---|---|
| Nền slide | Giấy ngà | `#FBF7EE` |
| Nền khung / hộp nội dung | Giấy trắng ngà | `#FFFDF8` |
| Nền khối phụ (bảng, ghi chú) | Giấy đậm | `#F1E8D8` |
| Chữ chính, tiêu đề | Nâu mực | `#2A1A14` |
| Chữ phụ, chú thích | Nâu nhạt | `#5E4A3E` |
| Màu nhấn chính (từ khoá, số liệu nổi bật, nút) | **Đỏ đô** | `#7A1F2B` |
| Nền nhẹ của màu nhấn | Hồng phấn | `#F3E4E2` |
| Đường kẻ, khung viền, hoạ tiết | **Vàng đồng** | `#B08A3E` |
| Viền mảnh, đường phân cách nhạt | Be | `#D9C9A8` |
| Phần GraphRAG / đồ thị tri thức | **Teal** | `#0F766E` |
| Nền nhẹ của teal | Teal nhạt | `#E3F1EC` |

## 2. Slide tiêu đề / chuyển chương (nền da bọc sách)
Dùng cho slide mở đầu, slide "Chương I–V", slide cảm ơn. Giống thanh menu bên trái của app.

| Vai trò | Mã |
|---|---|
| Nền da | `#2B1216` |
| Chữ tiêu đề | `#F6EBD9` |
| Chữ thường | `#E6D5C3` |
| Chữ phụ | `#BFA996` |
| Vàng nhấn (đường kẻ, số chương, logo) | `#D9B86A` |
| Viền vàng tối | `#8C6B2E` |

## 3. Màu trạng thái
Dùng khi slide nói về kết quả: đạt / lỗi / cảnh báo.

| Ý nghĩa | Chữ / viền đậm | Nền nhẹ | Viền |
|---|---|---|---|
| Đạt, đúng ("Đã kiểm tra trích dẫn") | `#2E6B3F` | `#E6F0E1` | `#A9C7A3` |
| Lỗi, sai | `#9B2C1F` | `#F8E3DE` | `#E0B0A6` |
| Cảnh báo | `#5C3F00` | `#F6EACB` | `#DEC88A` |

## 4. Màu cho biểu đồ
App không có biểu đồ, nên đây là gợi ý ghép từ các màu sẵn có. Dùng theo thứ tự, mỗi biểu đồ nhiều nhất 4–5 màu.

| Thứ tự | Màu | Mã | Gợi ý |
|---|---|---|---|
| 1 | Đỏ đô | `#7A1F2B` | Hệ thống của nhóm / kết quả chính |
| 2 | Teal | `#0F766E` | Biến thể có GraphRAG |
| 3 | Vàng đồng | `#B08A3E` | Baseline / so sánh |
| 4 | Xanh lá | `#2E6B3F` | |
| 5 | Xanh đêm | `#24324A` | |
| — | Be | `#D9C9A8` | Lưới, trục |

## 5. Bản nền tối (nếu muốn slide nền tối)

| Vai trò | Mã |
|---|---|
| Nền slide | `#1C1114` |
| Nền khung | `#251719` |
| Chữ chính | `#EFE4D3` |
| Chữ phụ | `#BCA898` |
| Màu nhấn (đỏ đô sáng) | `#E8A6AE` |
| Vàng đồng | `#C2A15A` |
| Teal | `#5CC2B3` |
| Viền nhạt | `#45322B` |

## 6. Phông chữ
Cả ba đều miễn phí trên Google Fonts và có đủ dấu tiếng Việt.

| Dùng cho | Phông | Gợi ý cỡ trên slide |
|---|---|---|
| Tiêu đề, số chương | **Cormorant Garamond** đậm 600–700 | 40–54 pt |
| Nội dung | **EB Garamond** 400–500 | 20–28 pt (không nhỏ hơn 18 pt vì phông này trông nhỏ) |
| Mã, số liệu kỹ thuật (`ND332_2026.D9.K5`) | **IBM Plex Mono** | 16–20 pt |

Nếu máy chiếu không có phông này, PowerPoint sẽ thay bằng phông khác. Hãy nhúng phông vào file (File → Options → Save → Embed fonts) hoặc dùng Georgia làm phông dự phòng.

## 7. Hoạ tiết để slide giống app
- **Góc gần như vuông**: hộp, nút, thẻ không bo tròn (bo tối đa 2–3 px).
- **Khung viền kép**: hộp nội dung có viền 1 px màu `#B08A3E`, bên trong cách khoảng 9 px là thêm một viền 1 px cùng màu.
- **Đường kẻ đôi dưới tiêu đề**: đường đôi 4 px màu `#B08A3E`.
- **Hoạ tiết giữa tiêu đề**: hai đoạn kẻ ngang vàng đồng, ở giữa có hình thoi viền vàng đồng, bên trong là chấm đỏ đô `#7A1F2B`.
- **Thẻ căn cứ**: hộp nền `#FFFDF8`, viền 1 px `#D9C9A8`, **viền trên dày 3 px** màu đỏ đô (hoặc teal nếu là căn cứ từ đồ thị). Dùng viền trên, không dùng viền trái.
- **Nhãn nhóm**: chữ hoa nhỏ 13 pt, đậm, giãn chữ rộng.

## 8. Lưu ý độ tương phản
- Chữ trên nền sáng chỉ dùng `#2A1A14`, `#5E4A3E`, `#7A1F2B`, `#0F766E`. App đã kiểm các cặp này đạt chuẩn WCAG AA, tỉ lệ ≥ 4,5:1.
- **Không** dùng vàng đồng `#B08A3E` cho chữ nhỏ trên nền ngà vì quá nhạt. Vàng đồng chỉ dùng cho đường kẻ và khung. Cần chữ màu vàng thì dùng `#74561F`.
- Máy chiếu thường làm màu nhạt đi. Nên chiếu thử trước, nhất là màu teal nhạt và be.

## 9. Mẫu tham khảo
Mockup gốc của phong cách nằm ở `docs/design/LegalQA-ThuVienLuat/` (mở `index.html`; thư mục `sang/` là nền sáng, `toi/` là nền tối).
