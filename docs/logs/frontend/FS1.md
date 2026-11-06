# FS1 — Khung dự án, token, theme (2026-11-06 → …) — ĐANG LÀM, xong giai đoạn A

Đặc tả: `docs/PRD_FRONTEND.md` mục 13 (FS1). Mọi code nằm trong `frontend/`.

## Quyết định của người dùng (lệch PRD, đã duyệt)
- Muốn có trang dummy càng sớm càng tốt, nên FS1 chia làm hai giai đoạn:
  - **Giai đoạn A** = 1.1–1.5 + việc **D**. D là trang tĩnh giống mockup cho 7 màn, việc thêm ngoài PRD.
  - **Giai đoạn B** = 1.2b, 1.6–1.10 theo PRD.
- Dữ liệu cứng nằm ở `src/dummy/`, tức ngoài `src/mocks/`. PRD mục 13 cấm điều này; người dùng chọn chấp nhận.
  - Hướng xử lý: ở FS2–FS6, mỗi màn thay `src/dummy/` bằng hook dữ liệu thật, rồi xoá hẳn thư mục.
  - Ở 1.10, `check:no-msw` sẽ kiểm thêm để bản build không còn dấu vết `src/dummy`.

## Giai đoạn A — đã làm
- **1.1** Vite (template `react-ts` của `create-vite` mới nhất) dựng ở thư mục tạm rồi chép vào `frontend/`, giữ `README.md`. TS strict + `noUncheckedIndexedAccess`; alias `@` → `src`. `vite.config.ts` có proxy `/api` → `VITE_PROXY_TARGET` và `server.fs.allow: [".."]`.
- **1.2a** Chỉ cài phần cần cho giao diện: React 19.3, React Router 8.5, Tailwind 4.3 + `@tailwindcss/vite`, shadcn/ui (Radix gói `radix-ui` 1.8 + `class-variance-authority`), `lucide-react`, `clsx`, `tailwind-merge`, `zustand` 5, `@fontsource/be-vietnam-pro`, `@fontsource/jetbrains-mono`; ESLint flat config (`typescript-eslint`, `react-hooks`, `jsx-a11y`, rule `react/no-danger`), Prettier + `prettier-plugin-tailwindcss`, `openapi-typescript`, `@playwright/test`. Version do npm chọn, khoá trong `package-lock.json`.
- **1.3** `src/styles/tokens.css` chép đúng bảng 8.1 (sáng + `.dark`). `index.css` gồm `@custom-variant dark`, `@theme inline` (tên token PRD + tên shadcn ánh xạ về token PRD), focus ring 2 px `--accent`, `prefers-reduced-motion`, class `theme-switching`. Font tự host. shadcn: button (viết lại cho đủ 5 biến thể 8.4), input, label, checkbox, textarea, dropdown-menu, sheet, tooltip, toggle-group, skeleton; class màu đổi sang token PRD; nút đóng Sheet ghi tiếng Việt và rộng 44 px.
- **1.4** Script chặn trong `index.html` đọc `localStorage["lqa.theme"]` (định dạng persist của zustand) trước CSS. `stores/theme.ts`, `ThemeProvider` (nghe `matchMedia` khi ở chế độ hệ thống, tắt transition 1 frame khi đổi), `ThemeToggle` (3 lựa chọn, `aria-label` theo PRD).
- **1.5** `npm run gen:api` → `src/api/schema.d.ts` (đã commit); `src/api/types.ts` export lại các schema dùng tới.
- **D — trang dummy**:
  - Route theo 9.1, chưa có `RequireAuth`.
  - `AppShell` 3 cột ≥ 1280 px; Sheet cho menu, lịch sử, panel kỹ thuật ở màn nhỏ hơn.
  - Đủ các màn: `LeftNav`, `TopBar`, `HistorySidebar` (nhóm theo ngày giờ VN), `HealthPill`; Đăng nhập, Đăng ký; Cuộc trò chuyện mới; Hội thoại (`AssistantMessage` mọi trạng thái, `StageProgress` chạy vòng theo thứ tự `sse_answered.txt`, `AnswerContent` + chip, `CitationCard` có lý do GraphRAG, `FeedbackBar`, `Composer`); `DebugPanel` (tải lười); Tra cứu (danh sách lọc không dấu, mục lục, đọc Điều có tô `?hl=`, Điều trước/sau, "Quay lại câu trả lời"); 404.
  - Dữ liệu dummy:
    - Phần lớn import thẳng từ `contract/examples/*.json`.
    - Điều 9 NĐ 332/2026 (15 đơn vị) xuất từ `data/corpus/units.jsonl` bằng script ngoài repo, ra `src/dummy/nd332_d9_units.json`. Đã kiểm khớp schema `Unit`; khoản 5 trùng từng trường với `contract/examples/unit.json`.
    - Hội thoại "[Dummy] Các trạng thái câu trả lời" dùng câu hỏi giữ chỗ có ghi rõ "[Dummy]", vì các ví dụ đó không kèm câu hỏi.
  - Làm sớm phần logic thuần (vốn thuộc FS4–FS6) vì trang cần: `lib/citations.ts` (`parseCitations` theo 10.5), `lib/reason.ts`, `lib/format.ts`, `lib/labels.ts`, `stores/prefs.ts`. **Unit test của các phần này vẫn để đúng phiên trong PRD.**

Commit: `32c8923` (1.1–1.3), `5207788` (1.4–1.5), `7078eb0` (D).

## Kiểm tra giai đoạn A
- `npm run typecheck`: pass | `npm run lint`: pass | `prettier --check`: pass | `npm run build`: pass.
- Bundle ban đầu 146,5 KB gzip (PRD: ≤ 250 KB). Tra cứu và panel kỹ thuật là chunk riêng.
- `gen:api` chạy lại không tạo diff.
- Chụp bằng Playwright 10 route × 2 theme × 2 viewport (1440, 390): không có lỗi console, không cuộn ngang. Đã xem ảnh từng màn chính.
- Chưa có test unit/E2E: Vitest và E2E thuộc giai đoạn B và các phiên sau.

## Vấn đề tồn đọng / quyết định phát sinh
- **Version lệch với template mới nhất**, vì ràng buộc peer của các gói PRD bắt buộc:
  - TypeScript **5.9.3** thay vì 7.0 (`openapi-typescript` cần `^5.x`; `typescript-eslint` cần `<6.1`).
  - ESLint **9.39.5** thay vì 10 (`eslint-plugin-react` và `eslint-plugin-jsx-a11y` chỉ hỗ trợ ≤ 9; npm báo ESLint 9 đã deprecated).
- **shadcn CLI 4.23** tự cài gói `cn` (của shadcn-ui) và import nó trong component. Đã gỡ và dùng `@/lib/utils` (`clsx` + `tailwind-merge`) đúng PRD 6. CLI cũng không thêm `class-variance-authority` vào `package.json` dù component có import, nên đã cài tay. Không dùng `tw-animate-css`, nên các class animate của Sheet/Dropdown không có hiệu ứng (ngoài PRD, không cần).
- **Tên `accent` bị trùng nghĩa**: shadcn dùng `accent` làm nền hover, PRD dùng `--accent` làm chữ link màu xanh. Đã thay `bg-accent` / `text-accent-foreground` trong component shadcn bằng `bg-surface-2` / `text-fg`.
- **Contract thiếu lời dẫn riêng của Khoản** (ảnh hưởng FS6): `Unit` chỉ có `text`, mà theo contract 8.7 `text` gồm cả nội dung các Điểm. Trang đọc Điều cần "{n}. {lời dẫn}" rồi mới liệt kê các Điểm (9.9). Dummy tạm lấy dòng đầu của `text`. Cần quyết ở FS6: thêm trường `lead` vào `Unit` (đổi contract), hoặc quy ước dòng đầu của `text` là lời dẫn.
- Vị trí `ND332_2026.D12.K4` (seed của căn cứ GraphRAG trong ví dụ) không có ở ví dụ nào dưới dạng Unit. Dummy ghi sẵn "khoản 4 Điều 12 NĐ 332/2026"; đơn vị này có trong corpus. Bản thật lấy qua `GET /units/{seed}` (9.5.2).
- Trong lúc làm có commit `2233c55 chore(parity): …` của một phiên khác; không đụng tới.

## Giai đoạn B — chưa làm
1.2b (TanStack Query, openapi-fetch, fetch-event-source, react-hook-form + zod, MSW, Vitest, Testing Library), 1.6 `/_styleguide`, 1.7 MSW đủ 22 endpoint + `ScenarioPanel`, 1.8 `gen:mock-corpus`, 1.9 test mock, 1.10 CI (+ kiểm `src/dummy` không lọt vào build).

## Sign-off
- Người duyệt: … | Ngày: … | Ghi chú: (sau giai đoạn B)
