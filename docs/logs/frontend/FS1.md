# FS1 — Khung dự án, token, theme (2026-11-06 → …) — XONG (giai đoạn A, A', B), đã sign-off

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

## Giai đoạn A' — làm lại giao diện theo PRD 1.2 (2026-11-07)
PRD frontend lên **1.2**: giao diện "Thư viện luật" tông đỏ đô (FD19), trang chủ công khai `/` (FD20), chat chuyển sang `/chat` và `/chat/:id`.

Quyết định của người dùng:
- Làm lại giao diện trước giai đoạn B.
- **Kéo việc 3.5 (trang chủ) của FS3 lên làm bản dummy** ngay đợt này (lệch thứ tự PRD).
- Bộ thiết kế tham chiếu được chép vào `docs/design/LegalQA-ThuVienLuat/` và commit (khoảng 12 MB).

Đã làm:
- `docs/PRD_FRONTEND.md` thay bằng bản 1.2. Giữ quy tắc log ở `docs/logs/frontend/`; sửa các chỗ trỏ tới `LegalQA-ThuVienLuat.zip` thành `docs/design/LegalQA-ThuVienLuat/`.
- **1.3 làm lại**:
  - `tokens.css` chép đúng bảng 8.1 mới (sáng + tối, nhóm "da bọc sách", gáy sách).
  - `index.css`: font `display` / `serif` / `mono`, bo góc 0–3 px, tiện ích `frame-inner` / `frame-outer` / `frame-outer-gold` / `rule-double` / `group-label`.
  - Font: gỡ `@fontsource/be-vietnam-pro` và `@fontsource/jetbrains-mono`; cài `@fontsource/cormorant-garamond`, `@fontsource/eb-garamond`, `@fontsource/ibm-plex-mono` (5.3.0, đã kiểm có bộ ký tự tiếng Việt và đủ độ đậm PRD cần).
  - Logo mới (8.5), `Ornament` (8.2), tagline mới.
  - Component shadcn chỉnh lại theo PRD: button 6 biến thể (thêm `outline` cho nút "Điều trước/sau"), input cao 48 px chữ 18 px, checkbox, dropdown.
- **Khung app (9.2)**:
  - `LeftNav` nền da 272 px, viền đôi; mục "Trang chủ / Hỏi đáp / Tra cứu / Hướng dẫn sử dụng / Thoát". Ở trang Tra cứu và khi mở panel kỹ thuật thì rút gọn. Không làm mục "Cài đặt".
  - `TopBar` có tiêu đề Cormorant 20, `HealthPill`, `ThemeToggle` dạng pill, avatar có menu Đăng xuất.
  - Cột phải 300 px nền `--surface-2`. `ThemeToggle` có 3 kiểu: pill, tròn, và kiểu da (trong ngăn kéo mobile).
- **Các màn** theo ảnh chụp mockup: Đăng nhập / Đăng ký (form khung kép), `/chat`, hội thoại, `StageProgress` (hình thoi, khung kép −7 px), `CitationCard` (viền trên 3 px, teal cho đồ thị), `DebugPanel`, Tra cứu (trang giấy khung kép −10 px, khoản được trích tô `--accent-soft` / `--graph-soft`), 404.
- **Trang chủ** `src/features/home/`: `content.ts` (12 văn bản, hằng số theo 9.11), `BookShelf` (co giãn theo chiều rộng), `HomePage` (header dính có ngăn kéo khi < 1024 px, hero, 3 thẻ, 5 Chương, phạm vi, footer). Cảnh báo `console.warn` ở chế độ dev nếu số văn bản khác `/meta`. Bấm "Hướng dẫn sử dụng" từ trang khác sẽ cuộn tới `#cach-hoat-dong`.

Kiểm tra:
- typecheck, lint, prettier, build đều pass. Bundle ban đầu **173,9 KB gzip** (≤ 250 KB).
- Chụp Playwright 11 route × 2 theme × 2 viewport: không có lỗi console, không cuộn ngang. Đã so bằng mắt với `docs/design/LegalQA-ThuVienLuat/*/anh-chup/`.
- Chưa chạy axe (thuộc FS3/FS7), nên các tỉ lệ tương phản mới chỉ dựa vào số PRD đã tính.

Chỗ lệch giữa mockup và PRD, và cách đã xử lý:
- **PRD thắng ở chữ và dữ liệu**:
  - `TopBar` hiện tiêu đề hội thoại + "Áp dụng pháp luật tại ngày …", không phải ngày hôm nay như mockup. Trang Tra cứu (không có hội thoại) hiện ngày hôm nay như mockup.
  - Nhãn nhóm ở danh sách văn bản theo `layer` ("VĂN BẢN CHÍNH"…), không theo mockup ("Luật"…).
  - Dòng phụ là "Qwen3.5-4B · 10,7 giây".
  - Nút "‹ Điều trước / Điều sau ›" thay cho "‹ Điều 8".
  - Câu chữ form đăng nhập dùng đúng PRD.
- **Mockup thắng ở bố cục khi PRD không nói rõ**:
  - Bộ sinh và "Chế độ kỹ thuật" nằm trong menu của nút "Tuỳ chọn câu trả lời" của composer (PRD 9.6 có nhắc nút này nhưng vẫn liệt kê như hàng công cụ). Khi đang chọn trích nguyên văn, dưới ô nhập hiện "Chế độ: Trích nguyên văn".
  - Trang Tra cứu không có cột lịch sử inline ở ≥ 1280 px (mockup 08 không có, để trang Điều đủ rộng); mở lịch sử bằng nút trên `TopBar`.
- Câu miễn trừ dưới câu trả lời dùng **15 px** nghiêng (mockup) thay vì 13 px (PRD 9.5.2), vì 8.2 cấm chữ nội dung < 14 px.
- Màu trong mockup không có trong token 8.1 (`#EADFCB`, `#C9B48A`, `#4A3830`, `#EDE3D0`): dùng token gần nhất mà PRD chỉ định (`--surface-2`, `--border`, `--fg-2`).

## Giai đoạn B — lớp mock MSW (2026-11-11, theo PRD 1.3)
Hướng đi: người dùng chọn **cách A** (làm MSW đúng PRD, frontend không phụ thuộc backend). Hai PRD v2.1 / 1.3 đã chép vào `docs/` (commit `101d8eb`).

Người dùng duyệt các điểm cắt / dời (ponytail):
- **Bỏ 1.6 `/_styleguide`**: các trang dummy đã hiện đủ token, khung kép, `Ornament`, vùng da. DoD "dev:mock mở được styleguide" vì vậy không áp dụng.
- **Dời sang FS2** các thư viện chưa dùng: TanStack Query, `openapi-fetch`, `@microsoft/fetch-event-source`, `react-hook-form` + `zod`, Testing Library, `jsdom`. Cài ở phiên dùng tới chúng.
- **Chưa làm kịch bản `case_*`**: contract còn v2.0.0, phần này thuộc FS6b (6b.8).

Tự quyết thêm (lệch nhỏ so với PRD 10.9, cùng mục đích):
- **Không dùng `tsx`**: Node 24 chạy thẳng file `.ts` (`node scripts/gen-mock-corpus.ts`). Bớt một thư viện.
- **Không dùng `ajv`**: thay cho "kiểm 5 đơn vị mẫu bằng JSON Schema", hàm ánh xạ trả về đúng type contract (`tsc` kiểm từng trường, kể cả trường thừa) + unit test; đã so bằng tay: `unit.json` và `document_outline.json` của contract trùng 100 % với bản sinh ra, 15 đơn vị Điều 9 NĐ 332 trùng với dữ liệu dummy.
- **Không `npx msw init public/`**: msw 3 có plugin Vite `msw({ mode: "worker-only" })` phục vụ `/mockServiceWorker.js` khi dev. Plugin chỉ bật ở `--mode mock`, vì ở chế độ này plugin cũng chép file worker vào `dist/` khi build. Không có file sinh ra nào phải giữ cho khớp version msw.
- `.env.mock` bị luật `.env.*` ở `.gitignore` gốc chặn; thêm `!.env.mock` vào `frontend/.gitignore` (file chỉ có `VITE_API_MOCK=msw`).

Đã làm:
- **1.2b** `msw` 3.0.5, `vitest` 5.1.0 (npm resolve). Scripts: `dev:mock`, `test`, `gen:mock-corpus`, `check:no-msw`. `tsconfig.scripts.json` cho `scripts/`.
- **1.7** `src/mocks/`:
  - `handlers.ts`: đủ **22 endpoint**, base `*/api/v1`, mọi lỗi theo `ErrorResponse` + `X-Request-Id`, 429/503 có `Retry-After`; câu chữ lỗi lấy từ `contract/examples/error_*.json` và từ backend mock (cùng chữ). Route lạ dưới `/api/v1` → 404 `NOT_FOUND`.
  - Auth: token `mock.<uuid>`, 12 giờ / 30 ngày theo `remember` (đăng ký = 30 ngày); token người dùng và token admin không dùng thay nhau. Admin mock: `admin` / `admin`.
  - `db.ts`: lưu `localStorage["lqa.mockdb"]`; xoá mềm hội thoại; tiêu đề = 60 ký tự đầu câu hỏi đầu tiên; che PII giả (`[EMAIL]`, `[SĐT]`, `[SỐ GIẤY TỜ]`). Phân trang giống backend: hội thoại mới cập nhật trước; tin nhắn trang đầu là mới nhất, trong trang cũ trước.
  - `scenarios.ts`: 12 kịch bản tra cứu của 10.9.4; `?scenario=` → localStorage → `answered`. `not_ready` chỉ chặn câu đầu tiên sau khi chọn.
  - `sse.ts`: tách khung của `sse_*.txt`, phát qua `ReadableStream` 300–900 ms (sau `generating` 2–4 s, chèn `: ping` khi chờ > 3 s; `lqa.mockNoDelay` = 50 ms). Tin assistant lưu `pending` trước `message.created`, chuyển `completed`/`failed` khi tới khung `answer`/`error` kể cả khi client đã ngắt.
  - `ScenarioPanel` (nút nổi góc trái dưới, `aria-label="Kịch bản mock"`) chọn kịch bản + "Xoá dữ liệu mock". `main.tsx` chỉ import MSW và panel khi `VITE_API_MOCK === "msw"`.
- **1.8** `scripts/gen-mock-corpus.ts` → `src/mocks/fixtures/corpus.json` (4.487 đơn vị, 12 mục lục, 4,9 MB, gitignore; chỉ tải lười khi gọi API văn bản). Không có file ⇒ mock dùng `unit.json` + `document_outline.json` của contract.
- **1.9** Vitest, 10 test: đăng ký / trùng tên không phân biệt hoa thường / đăng nhập / token người dùng gọi admin → 401; phân trang hội thoại + cursor sai → 422 + hội thoại người khác → 404 + xoá; SSE `answered`, `fallback`, `failed` phát **đúng thứ tự khung** của file ví dụ và lưu đúng trạng thái; `drop` (pending 2 lần, lần 3 completed); lỗi trước stream (`INPUT_EMPTY`, 429 + `Retry-After`); phân trang tin nhắn + đánh giá; `maskPii`; ánh xạ corpus.
- **1.10** Job `frontend` trong `.github/workflows/ci.yml`: `npm ci`, lint, prettier, typecheck, `gen:api` + `git diff --exit-code`, test, build, `check:no-msw`. `actions/setup-node@v7` (đã kiểm tag trên GitHub: v7.1.0 là bản mới nhất), Node 24 như máy dev.

## Kiểm tra cuối FS1 (2026-11-11)
- lint, prettier, typecheck, test (10/10), build, `check:no-msw` đều pass; `gen:api` không tạo diff. Bundle ban đầu vẫn **173,9 KB gzip** (không đổi ⇒ MSW không lọt vào build).
- `check:no-msw` đã thử ngược: đặt `mockServiceWorker.js` giả vào `dist/` ⇒ exit 1.
- Trình duyệt thật (`npm run dev:mock`, Playwright): `fetch("/api/v1/meta")` → 200, `qa_mode = mock`; `fetch("/api/v1/auth/register")` → 201, token `mock.…`; một câu hỏi SSE đủ khung tới `done`; `/units/ND330_2026.D5` và mục lục `L91_2025` lấy từ corpus; gọi không token → 401. Không có lỗi console nào khác ngoài 401 cố ý đó.

## DoD FS1 (PRD 1.3 mục 13)
- [x] Đổi Sáng / Tối / Hệ thống đúng, reload không chớp (giai đoạn A)
- [x] `fetch("/api/v1/meta")` và `fetch("/api/v1/auth/register", …)` từ console trả dữ liệu mock đúng schema
- [x] `gen:api` không diff; bản build không chứa MSW
- [ ] ~~`dev:mock` mở được styleguide~~ — bỏ `/_styleguide` (người dùng duyệt)
- [x] CI xanh — người dùng push và xem tab Actions ngày 2026-11-16: job `frontend` xanh (lần chạy gồm cả FS2).

## Vấn đề tồn đọng (thêm)
- `npm audit`: 7 lỗ hổng mức moderate trong `typescript-eslint` 8.72.x (chỉ là công cụ lint, có từ trước, không do msw/vitest). Chưa nâng version vì có thể kéo theo đổi lớn; xử lý ở phiên sau nếu nhóm muốn.
- Kế hoạch cũ "CI kiểm `src/dummy` không lọt vào build" chưa làm được: các trang dummy vẫn đang dùng `src/dummy/`. Kiểm khi xoá thư mục này (FS2–FS6).
- Nút `ScenarioPanel` đè lên chân `LeftNav` ở góc trái dưới; chỉ có ở `dev:mock`, chấp nhận.
- Backend mock (`QA_MODE=mock`) và MSW là hai bộ giả lập của cùng contract; lệch nhau sẽ lộ ra ở FS7 (7.1) và sửa phía sai so với contract.

## Sign-off
- Người duyệt: người dùng (PhucTH) | Ngày: 2026-11-16 | Ghi chú: Duyệt cùng FS2 sau khi CI xanh
