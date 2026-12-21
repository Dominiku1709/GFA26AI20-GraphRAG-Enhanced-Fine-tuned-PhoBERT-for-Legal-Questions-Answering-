# FT1 — Font và màu chữ — XONG, chờ sign-off

Nhánh `style/font`, tách từ `feat/attachments` ở `9414a13`, chưa push. Đặc tả: `PRD_FRONTEND.md` v1.8 (FD11, FD33, FD34, 8.1, 8.2, mục 13 FT1).

## Quyết định của người dùng (2026-12-21)
1. "dùng Be Vietnam Pro, giữ Cormorant cho tiêu đề. Đổi lại màu chữ cho chữ đậm hơn". EB Garamond nhiều chân, khó đọc.
2. "ok theo khuyến nghị, tạo nhánh style/font, chỉ đổi màu": làm trên nhánh mới; "đậm hơn" nghĩa là màu tối hơn, độ dày nét giữ nguyên.
3. Sau khi xem thử: "tôi muốn các điều trong căn cứ pháp lý này nhảy ra từ từ từng cái". Duyệt đề xuất FT1.8: "ok theo khuyến nghị, làm trên style/font, giữ Cormorant". Tên căn cứ vẫn dùng Cormorant.
4. Việc chỉnh giao diện này được mở riêng, ngoài giai đoạn đóng băng tính năng.

## Đã làm
| Việc | Commit | Nội dung |
|---|---|---|
| FT1.1–1.3 | `053367a` | Cài `@fontsource/be-vietnam-pro` 5.3.1, gỡ `eb-garamond`. `--font-sans` = Be Vietnam Pro, bỏ `--font-serif`; nút và `ThemeToggle` dùng `font-sans`. Cỡ chữ nội dung: câu trả lời 20 → 18, bong bóng câu hỏi và nút lớn 19 → 17, ô nhập 18 → 17, các đoạn 18–21 px khác hạ 1–2 px (17 chỗ, bỏ qua chữ `font-display`) |
| FT1.4 | `dde2527` | `--fg` / `--fg-2` / `--fg-muted`: nền sáng `#1A100C` / `#2A1A14` / `#4A3A30`, nền tối `#F8F0E4` / `#E8DCCB` / `#CDBBA9` |
| FT1.5 | — | Ảnh xem trước 390 và 1440 px, sáng và tối (script tạm, không commit); người dùng xem trực tiếp trên server mock |
| FT1.8 | `5811768`, `362b03f` | Thẻ căn cứ của câu trả lời vừa gõ xong mờ dần lên lần lượt (200 ms giữa hai thẻ, 300 ms mỗi thẻ). Lịch sử, `prefers-reduced-motion`, thẻ tình huống và thẻ kiểm tra văn bản ⇒ hiện ngay. Test FD27 kiểm thêm độ trễ (0, 200 ms) và lịch sử không có hiệu ứng. `362b03f` sửa mã quyết định FD43 → FD34 |
| FT1.6 | `9c616dd`, (commit này) | `PRD_FRONTEND.md` v1.8; log này |

## Kết quả kiểm tra
- `tsc -b`, eslint, prettier: sạch.
- Vitest: 15 tệp, 79 test qua. Một lần lỗi đồng loạt cả 15 tệp ("Vitest failed to find the current suite") khi server dev đang chạy song song; chạy lại 3 lần đều qua, chưa rõ nguyên nhân.
- Build + `check:no-msw`: qua.
- E2E MSW toàn bộ: (điền sau)
- E2E backend mock toàn bộ (2 workers): (điền sau)

## Lệch PRD / ghi chú
- Tỉ lệ tương phản ở 8.1 tính trên `--bg` (`#FBF7EE` / `#1C1114`), cùng cách các dòng cũ.
- Bộ E2E mặc định bật `reducedMotion: reduce` (fixtures), nên axe không đo lúc thẻ đang mờ; chỉ test FD27 tắt chế độ này.
- Thẻ căn cứ cũng mờ dần khi người dùng bấm để hiện hết câu trả lời ngay (bỏ qua hiệu ứng gõ chữ).
- Số kiểu cổ của Cormorant ở tên căn cứ ("NĐ 332/2026") giữ nguyên theo quyết định 3.

## Sign-off
Người duyệt: | Ngày: | Ghi chú:
