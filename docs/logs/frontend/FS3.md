# FS3 — Khung ứng dụng + lịch sử + trang mới (2026-11-16) — XONG, đã sign-off

Đặc tả: `docs/PRD_FRONTEND.md` (v1.3) mục 13 (FS3), 9.2, 9.4, 9.7, 9.10, 9.11, 11.1, 12.2. Mọi code nằm trong `frontend/`, không chạm `backend/`.

## Quyết định của người dùng (2026-11-16)
- Duyệt FS1 và FS2 (CI xanh trên GitHub).
- Xác nhận danh sách việc FS3.
- Nút ở giữa trang chủ ("Đăng ký sử dụng / Đăng nhập") khi đã đăng nhập: **tạm để nguyên**.

## Đã làm
- **3.0** Cài `@axe-core/playwright` 4.14. Thêm `components/ui/dialog.tsx`: viết tay trên Radix Dialog, cùng primitive với `sheet.tsx`, không dùng CLI shadcn vì lần trước CLI tự cài thư viện lạ. Dialog có bẫy focus, đóng bằng `Esc`, đóng xong trả focus về nút đã mở nó (11.1).
- **3.1** Khung app đọc dữ liệu thật:
  - `features/system/useMeta.ts` (`/meta`, `staleTime: Infinity`).
  - `LeftNav` hiện ô "LegalQA trả lời dựa trên {n} văn bản… đến ngày {cutoff}" sau khi `/meta` trả về.
  - Trang `/chat`: TopBar có dòng phụ "Áp dụng pháp luật tại ngày {hôm nay} · Dữ liệu đến {cutoff}".
  - `Composer` lấy giới hạn ký tự và câu miễn trừ từ `/meta`; khi `/meta` chưa về thì giới hạn tạm là 1000, đúng `maxLength` trong contract.
  - Banner "Mất kết nối mạng." hiện ở mọi trang (`OfflineBanner`, đọc `navigator.onLine`).
  - Khối "Không tải được dữ liệu." + "Thử lại" (`LoadError`).
- **3.2** `HealthPill` gọi `GET /health` mỗi 30 giây; react-query tự dừng khi tab bị ẩn. Lỗi mạng ⇒ "Hệ thống gián đoạn". Chưa có kết quả lần đầu thì chưa hiện pill.
- **3.3** `HistorySidebar` thật (`features/conversations/`):
  - `useInfiniteQuery` gọi `GET /conversations?limit=20`, nút "Tải thêm".
  - Nhóm "Hôm nay / Hôm qua / 7 ngày trước / Cũ hơn" theo ngày giờ Việt Nam (`groups.ts`, có unit test cho mốc nửa đêm UTC+7).
  - Đổi tên qua `Dialog` (1–120 ký tự, `PATCH`). Xoá qua `Dialog` xác nhận "Xoá cuộc trò chuyện này? Không thể hoàn tác." (`DELETE`); nếu đang mở hội thoại đó thì chuyển `/chat`.
  - Trạng thái đang tải (5 dòng skeleton), trống, lỗi (`LoadError`). Lỗi khi đổi tên / xoá ⇒ toast theo `mapErrorToUi`.
  - Sửa lỗi có từ FS1: ở màn < 1280 px, nút "Đóng" của sheet lịch sử đè lên nút "Cuộc trò chuyện mới" ⇒ thêm khoảng trống phía trên.
- **3.4** Trang "Cuộc trò chuyện mới": số văn bản lấy từ `/meta`. Bấm thẻ câu hỏi mẫu ⇒ câu hỏi được điền vào ô nhập. Theo PRD, bấm thẻ là "gửi ngay", nhưng gửi thật thuộc FS4, khi đó sẽ đổi lại. Hai thẻ "Tình huống" không hiện vì `/meta` (contract v2.0.0) chưa có `case_analysis` (FD24).
- **3.5** Trang chủ lấy số văn bản và ngày dữ liệu từ `/meta`. Lúc chờ `/meta` thì dùng 12 văn bản của `content.ts` và hiện "…" ở chỗ ngày.
- **3.6** E2E:
  - `playwright.config.ts` chạy 3 project 390 / 1024 / 1440 px (PRD mục 7). Giới hạn 4 worker: chạy 16 worker song song làm dev server Vite quá tải và mọi test hết giờ.
  - Viết mới:
    - **E0**: trang chủ khi chưa đăng nhập hiện đủ các khối, chỉ gọi `/meta`; "Đăng ký sử dụng" → `/register`; "Tra cứu văn bản" → `/login?next=%2Fdocuments`.
    - **E12**: 21 hội thoại tạo sẵn qua API ⇒ hiện 20, bấm "Tải thêm" ⇒ 21; đổi tên; xoá; thêm trường hợp lịch sử trống.
    - **E17**: không cuộn ngang ở `/`, `/chat`, `/documents`, mục lục, 404; sheet menu (< 1024 px) và sheet lịch sử (< 1280 px) mở được và đóng bằng `Esc`.
    - **axe**: mọi màn (4 trang công khai và 5 trang trong app) ở cả 2 theme, không có lỗi mức serious/critical (`wcag2a`, `wcag2aa`, `wcag21aa`).
  - Đã thử ngược để chắc axe thật sự chạy: trang chủ có 24 luật đạt; chèn một `<img>` không có `alt` thì axe báo `image-alt: critical`.

## Kiểm tra cuối phiên (2026-11-16)
- `lint`, `typecheck`, `prettier --check`, `test` (33/33), `test:e2e` (30/30 = 10 kịch bản × 3 khổ), `build`, `check:no-msw` đều pass; `gen:api` không tạo diff.
- Bundle ban đầu **183,8 KB gzip**, cộng chunk icon 13,3 KB, tổng khoảng 197 KB (≤ 250 KB).
- Đã chụp và xem lại: `/chat` 1440 px có lịch sử thật; hộp đổi tên ở 390 px theme tối; sheet lịch sử ở 390 px.

## DoD FS3 (PRD 1.3 mục 13)
- [x] Bố cục đúng ở 3 khổ, cả 2 theme. Đã có từ FS1 (so với ảnh mockup); FS3 kiểm thêm bằng E17 và ảnh chụp.
- [x] CRUD hội thoại chạy với MSW, reload vẫn giữ (mock db lưu `localStorage`). Phần "tạo" hiện làm qua API trong E2E vì tạo hội thoại lười khi gửi câu hỏi thuộc FS4.
- [x] Trang chủ mở được khi chưa đăng nhập (E0)
- [x] axe 0 lỗi serious
- [x] CI xanh trên GitHub (người dùng xác nhận 2026-11-16, sau bản sửa thời gian chờ axe). Bước E2E trong CI giờ chạy 30 test (gấp 3 FS2).
  - Lần push đầu: **đỏ**. Chạy lại đúng các bước với `CI=1` trên máy thì vẫn qua hết. Nguyên nhân nghi nhiều nhất: mỗi test axe đi qua 9 trang, mất 18–24 s trên máy dev (16 nhân), trong khi giới hạn là 30 s/test; trên máy CI chậm hơn nhiều sẽ quá giờ. Đã sửa: giới hạn 120 s cho test axe và 2 worker khi chạy CI (commit `fix(web)`). Push lại: **xanh**.

## Lệch PRD (nhỏ, tự quyết)
- **Lưới thẻ mẫu vẫn 2 cột** (PRD 9.4 ghi 3 cột ≥ 1024 px). Lưới 3 cột được tính cho 6 thẻ; hiện chỉ có 4 thẻ vì tính năng tình huống chưa có, nên 3 cột sẽ để lại 1 thẻ lẻ. Đổi sang 3 cột ở FS6b khi đủ 6 thẻ.
- Bấm thẻ mẫu chỉ điền câu hỏi vào ô nhập, chưa gửi ngay (gửi thật là FS4).
- Không tách `ConversationItem`, `RenameDialog`, `DeleteDialog` thành file riêng như cây thư mục PRD mục 7 gợi ý; cả ba nằm trong `HistorySidebar.tsx` vì đều nhỏ.

## Vấn đề tồn đọng
- Bấm một hội thoại thật trong lịch sử thì bị đưa về `/chat`, vì trang hội thoại vẫn đọc `src/dummy/` và không thấy id này. Sẽ đúng khi làm FS4–FS5.
- Composer: nút gửi vẫn mở hội thoại ví dụ (dummy) cho tới FS4.
- `npm audit`: còn các lỗi mức moderate trong `typescript-eslint` (có từ FS1).
- Không chạy backend trong phiên này nên không có mục "Vấn đề cho backend".

## Sign-off
- Người duyệt: người dùng (PhucTH) | Ngày: 2026-11-16 | Ghi chú: Duyệt sau khi CI xanh
