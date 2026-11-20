# FX1 — Hiệu ứng gõ từng chữ cho câu trả lời (2026-11-21) — XONG, đã sign-off (2026-11-21, CI xanh)

Việc thêm ngoài các phiên FS, theo yêu cầu người dùng ngày 2026-11-21 ("gõ từng chữ như ChatGPT, làm bây giờ luôn").
PRD_FRONTEND lên 1.4, quyết định **FD27**.

## Đã làm
| Việc | File |
|---|---|
| Câu trả lời mới hiện dần từng chữ: 70 ms/chữ (khoảng 14 chữ/giây), tối đa 12 giây cả câu (lúc đầu 30 ms / 5 giây, người dùng chỉnh chậm lại cùng ngày); chip trích dẫn hiện như một chữ; bấm vào câu trả lời ⇒ hiện hết ngay; đang gõ thì `aria-busy="true"`, chưa hiện câu miễn trừ | `src/features/chat/AnswerContent.tsx` |
| Chỉ gõ câu trả lời mới (lúc hiện ra còn `pending`, hoặc vừa về qua SSE: `liveAnswers`); lịch sử mở lại và "giảm chuyển động" ⇒ hiện ngay; thẻ căn cứ và thanh 👍/👎 hiện sau khi gõ xong | `AssistantMessage.tsx`, `api.ts` |
| Trang hội thoại tự cuộn theo khi câu trả lời dài ra (ResizeObserver), chỉ khi người đọc đang ở cuối | `ConversationPage.tsx` |
| E2E mặc định bật "giảm chuyển động" để các test cũ không phải chờ hiệu ứng; test mới bật lại | `e2e/fixtures.ts`, `e2e/answer.e2e.ts` (FD27) |
| PRD_FRONTEND 1.4: FD27, mục 2.2 dẫn sang FD27, phụ lục D | `docs/PRD_FRONTEND.md` |

## Lệch PRD / ghi chú
- Không phải stream token (D13 vẫn giữ): câu trả lời đã qua kiểm tra trích dẫn rồi mới gõ ra, nên người dùng vẫn chờ hết thời gian xử lý như trước, cộng thêm tối đa 12 giây hiệu ứng (bấm vào để bỏ qua).
- Test FD27 kiểm "đang gõ, chưa có thẻ căn cứ" trong cùng một khung hình (`waitForFunction`): lần đầu viết bằng 2 `expect` liên tiếp thì chập chờn khi máy tải nặng (6/18 lần đỏ), vì việc gõ chỉ kéo dài khoảng 2 giây.
- Bấm để bỏ qua chỉ dùng chuột/chạm; người dùng bàn phím và trình đọc màn hình không cần vì nội dung có `aria-busy` và hiện đủ sau tối đa 12 giây.

## Kiểm tra
- 2026-11-21: lint, typecheck, prettier, build, `check:no-msw` qua; unit 56/56; test FD27 lặp 6 lần × 3 viewport: 18/18. E2E MSW cả bộ: 91 qua, 2 axe ở 390 px quá 120 s khi máy tải nặng (chạy riêng: qua, 52 s, bằng bản trước khi sửa). E2E backend mock (`answer`, `chat`, 2 worker như CI): 42 qua, 12 bỏ qua như cũ; với 4 worker thì câu hỏi xếp hàng ở backend mock quá 10 s (không liên quan FX1).
