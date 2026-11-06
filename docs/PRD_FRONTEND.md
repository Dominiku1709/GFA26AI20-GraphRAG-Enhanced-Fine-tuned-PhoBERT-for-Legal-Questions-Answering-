# PRD — GraphRAG-PhoBERT-LegalQA App · Frontend

| Mục | Giá trị |
|---|---|
| Phiên bản | 1.1 (UI trước, mock bằng MSW — xem phụ lục D) |
| Ngày | 2026-11-06 |
| Trạng thái | Sẵn sàng FS0. FS1–FS6 chạy hoàn toàn bằng MSW, **không cần backend**. FS7 ghép nối với backend |
| Phạm vi tài liệu | Phần `frontend/` của repo `graphrag-phobert-legalqa-app`. Backend có đặc tả riêng (`docs/PRD.md`) |
| Đặt file tại | `docs/PRD_FRONTEND.md` · log phiên frontend: `docs/logs/frontend/` |
| Thứ tự ưu tiên khi mâu thuẫn | `contract/openapi.yaml` (API) → tài liệu này → `CLAUDE.md` (quy trình làm việc) |
| Nguồn thiết kế | Canvas "LegalQA Mockup" (2 trang Sáng / Tối, 7 màn). Mọi giá trị cần cho code đã chép vào mục 8 và 9, Claude Code **không cần mở canvas** |
| Người đọc | Claude Code + nhóm phát triển |

> Mọi phiên phải đọc `CLAUDE.md`, mục 4, mục 13 và `contract/API_CONTRACT.md` trước khi viết code. Frontend **không gọi API ngoài contract**, không tự thêm endpoint, không tự đổi tên trường.

---

## 1. Sản phẩm

Ứng dụng web một trang (SPA) để người dùng đăng nhập, hỏi đáp về **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15**, **Luật An ninh mạng 116/2025/QH15** và các văn bản hướng dẫn (corpus cố định, mốc 13/09/2026), xem căn cứ pháp lý của từng câu trả lời và tra cứu nguyên văn văn bản. Bố cục tham khảo trang AI Luật (sidebar điều hướng trái, khung chat giữa, lịch sử bên phải) nhưng **dùng thương hiệu riêng**, không dùng tên, logo, màu của AI Luật / LuatVietnam.

Điểm khác biệt phải nổi bật khi demo trước hội đồng:
- Mỗi câu trả lời có **thẻ căn cứ**; đoạn do **GraphRAG** kéo vào được tô **màu cam** kèm lý do ("Được khoản 4 Điều 12 NĐ 332/2026 dẫn chiếu tới") → minh hoạ RQ2.
- **Panel chi tiết kỹ thuật**: ngữ cảnh đưa cho LLM, bản nháp đầu bị loại vì lỗi kiểm tra trích dẫn (E/W), token, thời gian → minh hoạ RQ3 và trả lời câu hỏi "làm sao biết hệ thống không bịa".

### 1.1 Mục tiêu
| ID | Mục tiêu | Đo bằng |
|---|---|---|
| FG1 | Gọi API đúng `contract/openapi.yaml` v2.0.0; type sinh tự động | `npm run gen:api` không tạo diff; `tsc --noEmit` pass |
| FG2 | Đủ 7 màn theo mockup; chạy với MSW (FS1–FS6), sau đó với backend `QA_MODE=mock` và backend thật (FS7) **không sửa code ngoài cấu hình** | E2E Playwright pass mọi kịch bản ở cả MSW và backend mock |
| FG3 | Luồng SSE đúng contract mục 4: hiện từng bước, xếp hàng có ETA, khôi phục khi rớt mạng, **không bao giờ gửi lại POST** | E2E + unit test reducer |
| FG4 | Chuyển **Sáng / Tối / Theo hệ thống**, không chớp sai màu khi tải trang | E2E; kiểm tay khi reload |
| FG5 | Truy cập được: tương phản WCAG AA, dùng được bằng bàn phím, đọc được bằng trình đọc màn hình | axe (Playwright) 0 lỗi mức serious/critical |
| FG6 | Chạy tốt từ 360 px đến 1920 px chiều ngang | E2E ở 3 viewport |

### 1.2 Không phải mục tiêu
- Không thay đổi API, không gọi trực tiếp engine, Ollama, Neo4j, Postgres.
- Không đa ngôn ngữ: giao diện **chỉ tiếng Việt**.
- Không PWA, không offline, không app mobile.
- Không giao diện admin trong FS0–FS7 (FS8 tuỳ chọn, cắt đầu tiên).

### 1.3 Use case
| UC | Mô tả |
|---|---|
| FUC1 | Đăng ký bằng tên đăng nhập + mật khẩu; đăng nhập, có "Ghi nhớ đăng nhập"; đăng xuất |
| FUC2 | Mở cuộc trò chuyện mới, chọn câu hỏi mẫu hoặc tự nhập, gửi |
| FUC3 | Thấy tiến trình: xếp hàng (vị trí + ETA) → phân tích → tìm điều luật → mở rộng đồ thị → soạn → kiểm tra trích dẫn (→ soạn lại → trích nguyên văn) |
| FUC4 | Đọc câu trả lời; bấm chip trích dẫn để tới thẻ căn cứ; mở toàn văn Điều trong trang tra cứu |
| FUC5 | Đánh giá 👍 / 👎 (kèm ghi chú tuỳ chọn), bỏ đánh giá; sao chép câu trả lời |
| FUC6 | Xem, đổi tên, xoá hội thoại; cuộn lên để tải tin nhắn cũ |
| FUC7 | Chọn bộ sinh "Mô hình ngôn ngữ" / "Trích nguyên văn" |
| FUC8 | Mở panel chi tiết kỹ thuật cho một câu trả lời bất kỳ |
| FUC9 | Duyệt 16 văn bản, đọc mục lục và nguyên văn từng Điều |
| FUC10 | Chuyển Sáng / Tối / Theo hệ thống ở mọi màn, kể cả trang đăng nhập |

---

## 2. Phạm vi

### 2.1 Trong phạm vi
- 7 màn: Đăng nhập, Đăng ký, Cuộc trò chuyện mới, Hội thoại (gồm mọi trạng thái câu trả lời), Panel chi tiết kỹ thuật, Tra cứu văn bản, trang 404.
- Theme Sáng / Tối / Hệ thống.
- Lớp API có type, xử lý lỗi thống nhất, SSE, xác thực Bearer.
- Test unit, component, E2E, a11y; Docker image phục vụ bản build.

### 2.2 Ngoài phạm vi
| Hạng mục | Lý do |
|---|---|
| Đăng nhập Google/Facebook, quên mật khẩu, email | Không có email trong hệ thống; backend không gửi thư |
| Nhập bằng giọng nói (nút micro) | Không có endpoint |
| Tải tài liệu / ảnh lên để hỏi | Ngoài phạm vi backend (OCR = future work) |
| Gói dịch vụ, nâng cấp, tích hợp API, "AI rà soát" | Tính năng thương mại của AI Luật, không liên quan đồ án |
| Hội thoại nhiều lượt có ngữ cảnh | Engine single-turn; lịch sử chỉ để hiển thị |
| Stream từng token câu trả lời | Contract D13: chỉ gửi câu trả lời sau khi kiểm tra trích dẫn |
| Huỷ câu hỏi đang xử lý | Contract không có endpoint huỷ; server luôn chạy xong |
| Xoá tài khoản, đổi mật khẩu | Không có trong contract v2.0.0 |

---

## 3. Đầu vào và phụ thuộc

| Đầu vào | Vị trí | Cần từ | Cách kiểm |
|---|---|---|---|
| API contract **v2.0.0** | `contract/openapi.yaml`, `contract/API_CONTRACT.md`, `contract/examples/` | FS1 | `info.version == 2.0.0`; `python contract/validate_examples.py .` pass |
| Corpus (để mock trang tra cứu) | `data/corpus/units.jsonl`, `data/corpus/documents.json` | FS6 | file tồn tại; thiếu ⇒ mock chỉ dùng `unit.json`, `documents.json` trong `contract/examples/` (10.9.5) |
| Backend chạy `QA_MODE=mock` có auth (contract v2.0.0) | `uv run uvicorn app.main:app` ở `backend/` | **FS7** | `GET /api/v1/health` trả 200; đăng ký + đăng nhập được |
| Backend thật (Postgres, Neo4j, Redis, Ollama) | máy demo | FS7 (chạy tay) | `/health` → `ok` |
| Bảng màu, kích thước, nội dung màn hình | mục 8, 9 của tài liệu này | FS1 | — |

- Contract còn ở v1.1.0 ⇒ làm **FS0** trước (phụ lục A). FS0 đã có người làm ⇒ bỏ qua, chỉ kiểm version.
- FS1–FS6 **không phụ thuộc backend**: mọi request đi qua lớp mock MSW (10.9). Không chờ backend, không sửa code backend.
- FS7 cần backend S0 (mock có auth). Chưa có ⇒ làm các việc FS7 không cần backend (a11y, Docker, README), **dừng và báo** phần ghép nối.

---

## 4. Các quyết định đã chốt

| ID | Quyết định | Lý do |
|---|---|---|
| FD1 | React + Vite + TypeScript (strict), SPA, không SSR | Backend là Python; không cần SEO |
| FD2 | Tailwind CSS + shadcn/ui; **mọi màu đi qua CSS variable** (mục 8.1) | Đổi theme chỉ là đổi biến |
| FD3 | Theme 3 trạng thái `light` / `dark` / `system`, mặc định `system`, lưu `localStorage["lqa.theme"]`; gắn class `dark` lên `<html>` bằng script chặn trong `index.html` **trước khi React chạy** | Không chớp sai màu (FOUC) |
| FD4 | **Tài khoản người dùng tối giản**: tên đăng nhập + mật khẩu; JWT Bearer | Hướng B, đã chốt |
| FD5 | Token: tick "Ghi nhớ" ⇒ `localStorage["lqa.auth"]`; không tick ⇒ `sessionStorage["lqa.auth"]`. Đăng xuất = xoá token phía client | Đơn giản; hợp với SSE vì gửi được header |
| FD6 | Chống XSS: **không** dùng `dangerouslySetInnerHTML` ở bất kỳ đâu; câu trả lời render thành text + chip (mục 10.5) | Token nằm trong storage nên XSS là rủi ro chính |
| FD7 | Type sinh từ contract bằng `openapi-typescript`; client `openapi-fetch` | FG1 |
| FD8 | Server state: TanStack Query. Client state: Zustand (theme, auth, tuỳ chọn, phiên SSE). URL state: React Router | Mỗi loại state một chỗ |
| FD9 | SSE bằng `@microsoft/fetch-event-source`, **tắt tự gửi lại**; rớt mạng ⇒ poll `GET …/messages/{mid}` | Contract 4.5–4.6; tránh hỏi trùng |
| FD10 | Tạo hội thoại **lười**: chỉ `POST /conversations` khi gửi câu hỏi đầu tiên | Không sinh hội thoại rỗng |
| FD11 | Font tự host bằng `@fontsource` (Be Vietnam Pro, JetBrains Mono), không gọi Google Fonts lúc chạy | Máy demo có thể offline |
| FD12 | Dev: Vite proxy `/api` → `http://localhost:8000`. Demo: nginx phục vụ bản build và proxy `/api` (tắt buffering cho SSE) | Không vướng CORS; SSE không bị giữ |
| FD13 | Chỉ tiếng Việt; ngày `dd/MM/yyyy`, số kiểu Việt (`2.459`, `10,7`), múi giờ `Asia/Ho_Chi_Minh` | Người dùng Việt |
| FD14 | Rẽ nhánh theo `error.code`, **không** theo `message` | Contract 4.7 |
| FD15 | Thương hiệu tạm **"LegalQA"**, logo 3 nút đồ thị (mục 8.5); đổi tên chỉ sửa một hằng số | Chưa chốt tên |
| FD16 | npm làm package manager; Node LTS hiện hành (≥ 22) | Có sẵn trên Windows |
| FD17 | **Mock bằng MSW** (Mock Service Worker) trong trình duyệt, bật bằng `VITE_API_MOCK=msw`; dữ liệu lấy từ `contract/examples/` và corpus; SSE mock bằng `ReadableStream` | Làm giao diện trước khi có backend; app gọi `/api/v1` như thật nên không phải sửa code khi ghép |
| FD18 | Mã MSW nạp bằng `import()` động **chỉ khi** `VITE_API_MOCK === "msw"`; bản build demo không chứa MSW (CI kiểm) | Không lẫn mock vào sản phẩm |

---

## 5. Kiến trúc

### 5.1 Tổng quan
```
Trình duyệt
 └─ React SPA (frontend/)
     ├─ Router ─ RequireAuth ─ AppShell(LeftNav | <Outlet> | RightPanel)
     ├─ TanStack Query  ── openapi-fetch ──┐
     ├─ SSE client (fetch-event-source) ───┤  Authorization: Bearer <token>
     └─ Zustand: theme · auth · prefs · stream sessions
                                            ▼
                         /api/v1 ─┬─ VITE_API_MOCK=msw : Service Worker MSW (src/mocks) — FS1–FS6
                                  └─ không bật mock    : Vite proxy (dev) / nginx (demo)
                                                           ▼
                                                 FastAPI backend (QA_MODE=mock | real) — FS7
```

### 5.2 Luồng gửi câu hỏi (chi tiết ở 10.4)
```
Composer.submit
 → (chưa có hội thoại) POST /conversations → navigate /c/:id (replace)
 → thêm tin nhắn user tạm (id tạm) + bong bóng assistant "pending"
 → POST /conversations/:id/messages  Accept: text/event-stream
     4xx/503 trước khi mở stream → xoá tin tạm, hiện lỗi theo error.code (10.6)
     message.created → thay tin tạm bằng user_message (đã che PII), lưu assistant_message_id
     status*         → cập nhật stage / queue_position / eta_seconds
     answer          → ghi AssistantMessage vào cache TanStack Query
     done            → kết thúc phiên; invalidate danh sách hội thoại (tiêu đề, thứ tự)
     error           → bong bóng "failed" + nút Thử lại
     rớt mạng        → có assistant_message_id ? poll 2 s/lần, tối đa 3 phút : tải lại lịch sử
```

### 5.3 Phân lớp
| Lớp | Thư mục | Được gọi bởi | Không được |
|---|---|---|---|
| Pages / routes | `src/features/*/pages` | router | gọi `fetch` trực tiếp |
| Feature components | `src/features/*/components` | pages | biết URL API |
| Hooks dữ liệu | `src/features/*/api.ts` | components | chứa JSX |
| API core | `src/api` | hooks | import React component |
| UI dùng chung | `src/components/ui` (shadcn), `src/components/layout` | mọi nơi | gọi API |
| Thuần logic | `src/lib` | mọi nơi | import React |

---

## 6. Tech stack

**Chính sách version**
- `npm install` lấy bản ổn định mới nhất **tại FS1**; `package-lock.json` khoá lại; commit lockfile.
- **Không tự bịa version.** Phiên bản Node, GitHub Action, Docker image (`node`, `nginx`) phải kiểm trên trang chính thức / Docker Hub trước khi ghi.
- Không thêm thư viện ngoài bảng dưới mà không hỏi.

| Lớp | Công nghệ |
|---|---|
| Ngôn ngữ / build | TypeScript (strict, `noUncheckedIndexedAccess`), Vite, `@vitejs/plugin-react` |
| UI | React, Tailwind CSS, shadcn/ui (Radix), `lucide-react` (icon), `clsx` + `tailwind-merge` |
| Routing | React Router (chế độ thư viện, `createBrowserRouter`) |
| Server state | `@tanstack/react-query` (+ devtools ở dev) |
| Client state | `zustand` (+ middleware `persist` cho theme/prefs) |
| API | `openapi-typescript` (dev), `openapi-fetch`, `@microsoft/fetch-event-source` |
| Form | `react-hook-form` + `zod` + `@hookform/resolvers` |
| Font | `@fontsource/be-vietnam-pro` (400, 500, 600, 700), `@fontsource/jetbrains-mono` (500) |
| Test | Vitest, `@testing-library/react`, `@testing-library/user-event`, `jsdom`, Playwright, `@axe-core/playwright` |
| Lint / format | ESLint (flat config, `typescript-eslint`, `eslint-plugin-react-hooks`, `eslint-plugin-jsx-a11y`), Prettier (+ `prettier-plugin-tailwindcss`) |
| Mock API (dev, test) | `msw` (devDependency), `tsx` (chạy script dựng dữ liệu mock) |
| Phục vụ bản build | nginx (Docker) |

`package.json` scripts bắt buộc: `dev` (gọi backend qua proxy), `dev:mock` (`vite --mode mock`, bật MSW), `build`, `preview`, `lint`, `format`, `typecheck`, `test`, `test:e2e` (với MSW), `test:e2e:backend` (với backend, FS7), `gen:api`, `gen:mock-corpus` (10.9.5), `check:no-msw` (kiểm `dist/` không chứa chuỗi `msw` / `mockServiceWorker`).

---

## 7. Cấu trúc thư mục

```
frontend/
├── index.html                    # script chặn đặt theme (8.3) + <meta name="color-scheme">
├── package.json, package-lock.json
├── vite.config.ts                # alias @ → src, proxy /api → VITE_PROXY_TARGET, server.fs.allow [".."] (đọc ../contract, ../data)
├── tsconfig.json, tsconfig.node.json
├── eslint.config.js, .prettierrc
├── playwright.config.ts          # 3 project viewport: 390×844, 1024×768, 1440×900
├── components.json               # cấu hình shadcn
├── .env.example                  # VITE_API_BASE_URL=/api/v1, VITE_PROXY_TARGET=http://localhost:8000
├── .env.mock                     # VITE_API_MOCK=msw
├── public/mockServiceWorker.js   # sinh bằng `npx msw init public/` — chỉ được nạp ở mode mock
├── scripts/build-mock-corpus.ts  # 10.9.5
├── Dockerfile, nginx.conf
├── e2e/                          # *.spec.ts + fixtures (đăng ký user ngẫu nhiên, chọn kịch bản)
└── src/
    ├── main.tsx
    ├── app/
    │   ├── router.tsx            # mục 9.1
    │   ├── providers.tsx         # QueryClientProvider, ThemeProvider, Toaster
    │   └── RequireAuth.tsx
    ├── api/
    │   ├── schema.d.ts           # SINH TỰ ĐỘNG — không sửa tay
    │   ├── client.ts             # openapi-fetch + middleware auth, X-Request-Id, chuẩn hoá lỗi
    │   ├── errors.ts             # ApiError, mapErrorToUi (10.6)
    │   ├── sse.ts                # streamAnswer() — bọc fetch-event-source (10.4)
    │   └── queryKeys.ts
    ├── stores/
    │   ├── theme.ts              # light|dark|system
    │   ├── auth.ts               # token, user, remember
    │   ├── prefs.ts              # generator, debugMode (persist localStorage["lqa.prefs"])
    │   └── streams.ts            # phiên SSE theo conversationId
    ├── styles/
    │   ├── tokens.css            # :root + .dark (8.1)
    │   └── index.css             # @import tailwind, @custom-variant dark, @theme inline
    ├── components/
    │   ├── ui/                   # shadcn: button, input, label, dialog, dropdown-menu, sheet, tooltip, textarea, checkbox, toggle-group, skeleton, sonner
    │   ├── layout/               # AppShell, LeftNav, RightPanel, TopBar, MobileNav
    │   ├── brand/                # Logo, BRAND_NAME
    │   └── theme/                # ThemeToggle, ThemeMenu
    ├── features/
    │   ├── auth/                 # LoginPage, RegisterPage, api.ts, schemas.ts
    │   ├── conversations/        # HistorySidebar, ConversationItem, RenameDialog, DeleteDialog, api.ts
    │   ├── chat/                 # NewChatPage, ConversationPage, MessageList, UserBubble, AssistantMessage,
    │   │                         # StageProgress, Composer, GeneratorToggle, CitationChip, CitationCard,
    │   │                         # AnswerContent, StatusBadge, SystemWarningBanner, FeedbackBar, api.ts
    │   ├── debug/                # DebugPanel, ContextList, IssueList, StatTiles, api.ts
    │   ├── documents/            # DocumentsPage, DocumentList, OutlineTree, UnitReader, api.ts
    │   └── system/               # HealthPill, useMeta, NotFoundPage
    ├── lib/
    │   ├── citations.ts          # parseCitations (10.5)
    │   ├── format.ts             # ngày, số, thời gian
    │   ├── labels.ts             # nhãn tiếng Việt cho enum (phụ lục B)
    │   └── reason.ts             # câu lý do GraphRAG (contract 5.3)
    ├── mocks/                    # CHỈ nạp khi VITE_API_MOCK=msw (10.9)
    │   ├── browser.ts            # setupWorker(...handlers)
    │   ├── node.ts               # setupServer cho Vitest
    │   ├── db.ts                 # kho dữ liệu giả (users, conversations, messages, feedback)
    │   ├── scenarios.ts          # danh sách kịch bản + đọc kịch bản hiện tại
    │   ├── sse.ts                # dựng ReadableStream phát sự kiện SSE
    │   ├── fixtures.ts           # import JSON từ ../../contract/examples
    │   ├── fixtures/corpus.json  # sinh bởi gen:mock-corpus (gitignore)
    │   ├── handlers/             # system.ts, auth.ts, documents.ts, conversations.ts, messages.ts, feedback.ts
    │   └── ScenarioPanel.tsx     # bảng chọn kịch bản nổi, chỉ hiện ở mode mock
    └── test/                     # setup Vitest, fixtures đọc từ ../contract/examples
```

---

## 8. Hệ thống thiết kế

### 8.1 Token màu (`src/styles/tokens.css`)
Chép **đúng** giá trị dưới đây. Component chỉ dùng tên token (class Tailwind sinh từ `@theme inline`), **không** viết mã hex trong component.

| Token | Vai trò | Sáng | Tối |
|---|---|---|---|
| `--bg` | nền trang | `#F5F6F8` | `#0E1117` |
| `--surface` | sidebar, thẻ, bong bóng trả lời | `#FFFFFF` | `#161B24` |
| `--surface-2` | mục đang chọn, segmented, ô thống kê | `#F0F2F5` | `#1F2531` |
| `--border` | viền thường | `#E3E6EB` | `#262D3A` |
| `--border-strong` | viền composer, nút phụ | `#D5DAE1` | `#2E3646` |
| `--input-border` | viền ô nhập | `#C9CFD8` | `#3A4354` |
| `--fg` | chữ chính | `#141A24` | `#E8ECF2` |
| `--fg-2` | chữ phụ | `#3A4352` | `#B7C0CE` |
| `--fg-muted` | nhãn, chú thích | `#5F6878` | `#8D97A8` |
| `--placeholder` | placeholder | `#6B7383` | `#7D8799` |
| `--accent` | link, chữ nhấn, chip tìm trực tiếp | `#1F4FD1` | `#8EAEFF` |
| `--accent-solid` | nút chính, bong bóng người dùng, logo | `#1F4FD1` | `#2F5FE0` |
| `--accent-solid-fg` | chữ trên `--accent-solid` | `#FFFFFF` | `#FFFFFF` |
| `--accent-soft` | nền chip, mục nav đang chọn | `#EAF0FD` | `#1A2A4D` |
| `--graph` | **chỉ dành cho GraphRAG**: chữ, icon | `#A84B0C` | `#F2A65A` |
| `--graph-soft` | nền chip / đoạn đồ thị | `#FDF1E7` | `#3A2414` |
| `--graph-border` | viền thẻ căn cứ đồ thị | `#F1D3BC` | `#5A3A22` |
| `--success` / `--success-soft` | Đã kiểm tra, Còn hiệu lực, Đạt | `#13794B` / `#E7F5EE` | `#5BD39A` / `#12301F` |
| `--danger` / `--danger-soft` / `--danger-fg` | lỗi, xoá, Không đạt, mã E | `#B42318` / `#FDECEA` / `#7A1A12` | `#FF8A80` / `#3B1715` / `#FFB4AB` |
| `--warn-soft` / `--warn-fg` | cảnh báo hệ thống, mã W | `#FFF6DB` / `#5C3F00` | `#3A2E0F` / `#F5D27A` |
| `--neutral-chip` | nhãn "Tìm trực tiếp", "Trích nguyên văn" | `#EEF0F3` | `#232A36` |
| `--disabled` / `--disabled-fg` | nút gửi bị khoá | `#C9D3E6` / `#FFFFFF` | `#2A3550` / `#7D8799` |
| `--shadow-composer` | đổ bóng composer | `0 6px 24px rgb(20 26 36 / .06)` | `0 8px 28px rgb(0 0 0 / .35)` |
| `--logo-node-accent` | nút cam của logo | `#F2A65A` | `#F2A65A` |

Quy tắc màu:
- Cam (`--graph*`) **chỉ** dùng cho nội dung có `source = graph`. Không dùng cam cho cảnh báo hay trang trí.
- Mọi cặp chữ/nền phải đạt **4,5:1** (chữ < 24 px). Đổi token ⇒ kiểm lại bằng axe.
- Màu không phải kênh duy nhất: thẻ đồ thị có thêm nhãn chữ "Từ đồ thị tri thức" và icon.

### 8.2 Kiểu chữ, khoảng cách, bo góc
| Thành phần | Giá trị |
|---|---|
| Font chữ | `Be Vietnam Pro` (400/500/600/700), fallback `system-ui, sans-serif` |
| Font mã | `JetBrains Mono` 500 — chỉ cho mã đơn vị (`ND332_2026.D9.K5`), số thứ tự ngữ cảnh, mã E/W |
| Cỡ chữ | tiêu đề trang trống 30/700; tiêu đề trang 24–26/700; tiêu đề hội thoại 16/600; thân 15 (line-height 1,75 trong câu trả lời, 1,55 trong bong bóng người dùng); phụ 13–14; nhãn 12/600 chữ hoa, `letter-spacing .06em` |
| Khoảng cách | thang 4 px; padding khung chính 32 px (16 px khi < 768 px) |
| Bo góc | nút / ô nhập 10–12 px; thẻ 14 px; composer 20 px; bong bóng người dùng `18 18 4 18`; bong bóng trả lời `4 18 18 18`; pill 999 px |
| Vùng bấm | tối thiểu **44 × 44 px** cho mọi nút icon |
| Độ rộng nội dung | danh sách tin nhắn tối đa 820 px; composer tối đa 860 px; khung đọc văn bản 820 px |

### 8.3 Theme Sáng / Tối
- Store `theme`: `mode: 'light' | 'dark' | 'system'`, mặc định `'system'`, lưu `localStorage["lqa.theme"]`.
- **Script chặn** (inline, đặt trong `<head>` của `index.html`, trước CSS): đọc `lqa.theme`; tính `dark = mode === 'dark' || (mode !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches)`; gắn/bỏ class `dark` trên `<html>`; đặt `document.documentElement.style.colorScheme`. Bọc `try/catch` (storage có thể bị chặn ⇒ coi như `system`).
- `ThemeProvider`: khi `mode = 'system'` thì lắng nghe `matchMedia(...).addEventListener('change', …)`. Khi đổi theme, thêm class tạm `theme-switching` (tắt `transition` toàn trang) trong 1 frame để không bị nhấp nháy chuyển màu.
- Tailwind: `@custom-variant dark (&:where(.dark, .dark *));` trong `index.css`; token map bằng `@theme inline { --color-bg: var(--bg); … }`.
- **`ThemeToggle`** (dropdown 3 lựa chọn, icon `Sun` / `Moon` / `Monitor`, nhãn "Sáng" / "Tối" / "Theo hệ thống"; `aria-label="Chế độ hiển thị: <hiện tại>"`):
  - Trong `LeftNav`: ở hàng người dùng cuối sidebar, giữa tên người dùng và nút đăng xuất.
  - Trong trang Đăng nhập / Đăng ký: góc trên phải của header.
  - Trong `MobileNav` (< 1024 px): trong menu ngăn kéo, cạnh nút đăng xuất.

### 8.4 Component cơ sở (shadcn)
Cài qua CLI shadcn, sau đó **sửa màu sang token mục 8.1**: `button` (biến thể `primary`, `secondary`, `ghost`, `icon`, `danger-ghost`), `input`, `textarea`, `label`, `checkbox`, `toggle-group` (bộ sinh), `dropdown-menu` (theme, thao tác hội thoại), `dialog` (đổi tên, xác nhận xoá), `sheet` (ngăn kéo trên mobile), `tooltip`, `skeleton`, `sonner` (toast).

### 8.5 Logo
SVG inline 32×32: hình chữ nhật bo 8 px màu `--accent-solid`; tam giác viền trắng nối 3 nút tròn bán kính 3 tại (16,10), (10,21), (22,21); hai nút trắng, nút (22,21) màu `--logo-node-accent`.
```svg
<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="var(--accent-solid)"/><path d="M10 21 L16 10 L22 21 Z" stroke="#fff" stroke-width="1.6" fill="none" stroke-linejoin="round"/><circle cx="16" cy="10" r="3" fill="#fff"/><circle cx="10" cy="21" r="3" fill="#fff"/><circle cx="22" cy="21" r="3" fill="var(--logo-node-accent)"/></svg>
```
Tên thương hiệu và tagline nằm trong `src/components/brand/brand.ts`: `BRAND_NAME = "LegalQA"`, `BRAND_TAGLINE = "Hỏi đáp BVDLCN & An ninh mạng"`.

---

## 9. Màn hình

### 9.1 Route
| Path | Màn | Bảo vệ | Ghi chú |
|---|---|---|---|
| `/login` | Đăng nhập | đã đăng nhập ⇒ chuyển `/` | nhận `?next=` |
| `/register` | Đăng ký | đã đăng nhập ⇒ chuyển `/` | |
| `/` | Cuộc trò chuyện mới | `RequireAuth` | |
| `/c/:conversationId` | Hội thoại | `RequireAuth` | `?debug=<messageId>` mở panel kỹ thuật |
| `/documents` | Tra cứu — danh sách | `RequireAuth` | |
| `/documents/:docId` | Tra cứu — mục lục văn bản | `RequireAuth` | |
| `/documents/:docId/:unitId` | Tra cứu — đọc một Điều | `RequireAuth` | `?hl=<id1>,<id2>` tô các khoản được trích |
| `*` | 404 | — | |

`/documents/*` và panel kỹ thuật **tải lười** (`React.lazy`).

### 9.2 Khung ứng dụng (`AppShell`)
| Bề rộng | Bố cục |
|---|---|
| ≥ 1280 px | 3 cột: `LeftNav` 240 px · nội dung (co giãn) · `RightPanel` 280 px (lịch sử) hoặc 440 px (panel kỹ thuật) |
| 1024–1279 px | `LeftNav` + nội dung; lịch sử mở bằng nút trên `TopBar` dạng `Sheet` bên phải |
| < 1024 px | `TopBar` (logo, nút menu, nút lịch sử); `LeftNav` và lịch sử là `Sheet`; panel kỹ thuật là `Sheet` toàn màn hình |

**`LeftNav`**: logo + tên + tagline (bấm ⇒ `/`) · nhãn "CHỨC NĂNG" · "Hỏi đáp" (`/` hoặc hội thoại đang mở; active khi path là `/` hoặc `/c/*`) · "Tra cứu văn bản" (`/documents*`) · khoảng trống · hộp "Dữ liệu gồm **{in_force_document_count} văn bản** còn hiệu lực, chốt ngày **{cutoff_date}**." (từ `/meta`) · hàng người dùng: avatar chữ cái đầu username (nền `--fg`, chữ `--bg`), username, "Người dùng", `ThemeToggle`, nút đăng xuất (`aria-label="Đăng xuất"`).

**`TopBar` của trang chat**: trái là tiêu đề hội thoại (16/600, cắt bằng `…`) và dòng phụ "Áp dụng pháp luật tại ngày {as_of} · Dữ liệu đến {cutoff_date}". `as_of` lấy từ câu trả lời mới nhất của hội thoại; chưa có thì lấy ngày hôm nay. Phải là `HealthPill`.

**`HealthPill`** (`GET /health` mỗi 30 s, chỉ khi tab đang hiện):
| Điều kiện | Nhãn | Màu |
|---|---|---|
| `status = ok` | Hệ thống sẵn sàng | success |
| `components.engine.state = loading` | Hệ thống đang khởi động | warn |
| `status = degraded` | Hoạt động hạn chế (tooltip: thành phần nào `down`) | warn |
| `status = down` hoặc lỗi mạng | Hệ thống gián đoạn | danger |

### 9.3 Đăng nhập / Đăng ký
Thẻ giữa trang rộng tối đa 440 px, header có logo (trái) và `ThemeToggle` (phải), footer "Đồ án tốt nghiệp · GraphRAG-PhoBERT-LegalQA · Thông tin chỉ nhằm tra cứu, không thay thế tư vấn pháp lý."

**Đăng nhập**: tiêu đề "Đăng nhập"; mô tả "Hỏi đáp Luật Bảo vệ dữ liệu cá nhân và Luật An ninh mạng. Lịch sử trò chuyện được lưu theo tài khoản."; ô "Tên đăng nhập" (`autocomplete=username`); ô "Mật khẩu" có nút hiện/ẩn (`aria-label` đổi theo trạng thái); checkbox "Ghi nhớ đăng nhập trên thiết bị này" (mặc định bật); nút "Đăng nhập"; dòng "Chưa có tài khoản? **Đăng ký**".
- Gọi `POST /auth/login` `{username, password, remember}` → lưu token theo FD5 → chuyển `next` hoặc `/`.
- `INVALID_CREDENTIALS` ⇒ báo lỗi chung dưới form: "Tên đăng nhập hoặc mật khẩu không đúng." (không nói rõ sai cái nào).
- `RATE_LIMITED` ⇒ khoá nút, đếm ngược theo `Retry-After`.

**Đăng ký**: tiêu đề "Tạo tài khoản"; mô tả "Không cần email. Chỉ cần tên đăng nhập và mật khẩu."; "Tên đăng nhập" (gợi ý: "3–32 ký tự: chữ thường không dấu, số, dấu chấm, gạch dưới."); "Mật khẩu" (gợi ý "Tối thiểu 8 ký tự."); "Nhập lại mật khẩu"; nút "Đăng ký"; "Đã có tài khoản? **Đăng nhập**".
- Kiểm phía client bằng zod, khớp ràng buộc contract (phụ lục A). Tên đăng nhập tự `trim().toLowerCase()` trước khi gửi.
- `USERNAME_TAKEN` ⇒ lỗi dưới ô tên: "Tên đăng nhập đã được sử dụng." (viền `--danger`, `aria-invalid`, `aria-describedby`).
- Thành công ⇒ coi như đăng nhập (`remember = true`), chuyển `/`.

### 9.4 Cuộc trò chuyện mới (`/`)
- Logo 56 px; H1 "Hỏi về bảo vệ dữ liệu cá nhân và an ninh mạng"; mô tả "Mỗi câu trả lời đều dẫn tới điều, khoản cụ thể và được kiểm tra trích dẫn trước khi hiển thị."
- 3 pill: "Luật BVDLCN 91/2025 · Luật ANM 116/2025", "{in_force_document_count − 2} nghị định, thông tư hướng dẫn", link "Xem danh sách văn bản" (→ `/documents`).
- Lưới 2 cột (1 cột < 640 px) gồm 4 thẻ câu hỏi mẫu; bấm thẻ ⇒ **gửi ngay** câu đó:

| Nhãn | Câu hỏi |
|---|---|
| ĐỊNH NGHĨA | Dữ liệu cá nhân nhạy cảm gồm những loại nào? |
| MỨC PHẠT | Mua bán dữ liệu cá nhân trái phép bị phạt bao nhiêu tiền? |
| THỜI HẠN | Bị lộ dữ liệu khách hàng thì phải báo cho ai trong bao lâu? |
| HƯỚNG DẪN THI HÀNH | Hồ sơ xin giấy phép kinh doanh sản phẩm an ninh mạng gồm những gì? |

- `Composer` ở đáy (9.6).

### 9.5 Hội thoại (`/c/:conversationId`)
**Danh sách tin nhắn**: `useInfiniteQuery` trên `GET …/messages?limit=20`; trang đầu là tin mới nhất; cuộn tới đỉnh ⇒ tải `next_cursor` (giữ nguyên vị trí cuộn). Mở hội thoại ⇒ cuộn xuống cuối. Tin mới đến khi người dùng đang ở gần cuối (≤ 120 px) ⇒ tự cuộn; không thì hiện nút "Tin nhắn mới ↓".

**`UserBubble`**: căn phải, rộng tối đa 560 px, nền `--accent-solid`, chữ `--accent-solid-fg`, giữ xuống dòng (`white-space: pre-wrap`).

**`AssistantMessage`** — hàng đầu: logo 32 px, "LegalQA", `StatusBadge`, dòng phụ "{model} · {timings_ms.total/1000} giây" (vd "Qwen3.5-4B · 10,7 giây"; `cache_hit` ⇒ thêm icon ⚡ với tooltip "Trả lời từ bộ nhớ đệm").

| `state` / `status` | Hiển thị |
|---|---|
| `pending` | `StageProgress` (9.5.1) |
| `failed` | khung `--danger-soft`: `error.message` + nút "Thử lại" (gửi lại nội dung của tin `reply_to`) |
| `completed` / `answered` | badge success "Đã kiểm tra trích dẫn" + `AnswerContent` + căn cứ + `FeedbackBar` |
| `completed` / `fallback` | badge trung tính "Trích nguyên văn" + hộp giải thích "Bản soạn bằng mô hình chưa vượt qua kiểm tra trích dẫn sau 2 lần, nên hệ thống trả về nguyên văn các điều khoản liên quan." (khi `generator = extractive` do người dùng chọn: "Bạn đã chọn chế độ trích nguyên văn."; khi có `system_warnings`: không hiện hộp này, hiện banner 9.5.3) |
| `completed` / `refused` | badge trung tính "Không tìm thấy căn cứ"; không có khối căn cứ |
| `partial_refusal = true` | thêm badge warn "Trả lời một phần" |

Thứ tự trong một câu trả lời: banner `system_warnings` → khung `effective_note` (nếu khác rỗng, nền `--warn-soft`) → `AnswerContent` → khối "CĂN CỨ PHÁP LÝ ({n})" → `FeedbackBar`.

#### 9.5.1 `StageProgress`
Khung rộng tối đa 520 px: spinner + nhãn stage hiện tại (đậm) + đồng hồ "{n} giây" tính từ lúc gửi; danh sách 5 bước cố định "Phân tích câu hỏi", "Tìm điều luật liên quan", "Mở rộng theo đồ thị tri thức", "Soạn câu trả lời", "Kiểm tra trích dẫn" — bước xong có dấu ✓ (`--success`), bước hiện tại chấm đặc `--accent`, bước sau vòng tròn rỗng; chân khung "Câu trả lời chỉ hiển thị sau khi đã kiểm tra trích dẫn. Thường mất 10–30 giây." Có `aria-live="polite"` và chỉ đọc thay đổi nhãn.
- `queued`: thay danh sách bằng "Đang xếp hàng — vị trí {queue_position}" + đếm ngược "còn khoảng {eta_seconds} giây" (về 0 thì hiện "sắp tới lượt…", **không** coi là lỗi).
- `regenerating`: thêm dòng warn "Trích dẫn chưa đạt, đang soạn lại…", quay lại bước "Soạn câu trả lời".
- `fallback`: dòng "Chuyển sang trích nguyên văn điều luật…".
- Nhãn đầy đủ: contract mục 4.4 (chép vào `lib/labels.ts`).

#### 9.5.2 `AnswerContent` và căn cứ
- Nội dung chia đoạn theo `\n\n`; trong đoạn giữ `\n` thành xuống dòng.
- Mã trích dẫn ⇒ `CitationChip` (thuật toán 10.5). Chip là `<button>` chữ mono 12,5 px: "{số thứ tự} · {nhãn ngắn}" — nhãn ngắn là `location` bỏ phần tên văn bản (vd "khoản 5 Điều 9"). Màu `--accent` / `--accent-soft`; nếu căn cứ có `source = graph` thì `--graph` / `--graph-soft`. Bấm ⇒ cuộn tới thẻ căn cứ và nháy viền 1 lần.
- Câu miễn trừ cuối `content` (= `/meta.texts.disclaimer`) tách ra thành dòng riêng 13 px `--fg-muted`. **Không** thêm câu miễn trừ lần nữa.
- **`CitationCard`** (thứ tự theo `citations[]`): ô số thứ tự · `location` (14/600) · nhãn nguồn ("Tìm trực tiếp" nền `--neutral-chip`, hoặc icon đồ thị + "Từ đồ thị tri thức" nền `--graph-soft`) · hiệu lực ("Còn hiệu lực · từ dd/MM/yyyy" màu success, hoặc "Hết hiệu lực" màu danger). Thẻ đồ thị: viền `--graph-border` và dòng lý do màu `--graph` (`lib/reason.ts`, contract 5.3; `{seed}` hiển thị bằng `location` lấy từ `GET /units/{seed}`, có cache; chưa tải xong thì hiện mã). Đoạn `text` cắt 3 dòng; nút "Xem thêm" mở rộng tại chỗ; link "Xem toàn văn {Điều n} →" tới `/documents/{document_id}/{articleId}?hl={citation.id}` (articleId: 10.7).

#### 9.5.3 Banner và hộp phụ
- `system_warnings` không rỗng ⇒ banner `--warn-soft` / `--warn-fg`, mỗi cảnh báo một dòng `message`.
- `effective_note` khác rỗng ⇒ khung lưu ý phía trên câu trả lời.

#### 9.5.4 `FeedbackBar`
Nút 👍 (`aria-label="Câu trả lời hữu ích"`, `aria-pressed`), 👎 (`aria-label="Câu trả lời chưa tốt"`), "Sao chép" (copy `content` với mã đã thay bằng `(location)`; toast "Đã sao chép"), nút viền "Chi tiết kỹ thuật" (mở `?debug={messageId}`).
- Bấm nút đang chọn ⇒ `DELETE /messages/{mid}/feedback`; bấm nút khác ⇒ `PUT {score}`. Cập nhật lạc quan, lỗi thì hoàn tác + toast.
- Chọn 👎 ⇒ mở popover tuỳ chọn "Góp ý thêm (không bắt buộc)" textarea ≤ 500 ký tự, nút "Gửi" ⇒ `PUT {score: -1, note}`.
- Chỉ hiện khi `state = completed` (contract trả 409 `INVALID_STATE` nếu chưa xong).

### 9.6 `Composer`
- Khung bo 20 px, nền `--surface`, viền `--border-strong`, bóng `--shadow-composer`.
- `textarea` tự cao 2–8 dòng, `aria-label="Câu hỏi"`; placeholder "Nhập câu hỏi về Luật BVDLCN hoặc Luật An ninh mạng…" (trang mới) / "Hỏi tiếp về Luật BVDLCN hoặc Luật An ninh mạng…" (đang trong hội thoại).
- Enter = gửi; Shift+Enter = xuống dòng; không gửi khi đang gõ IME (`isComposing`).
- Hàng công cụ: `GeneratorToggle` ("Mô hình ngôn ngữ" / "Trích nguyên văn", lưu `prefs.generator`) · checkbox "Chế độ kỹ thuật" (`prefs.debugMode`: gửi `debug: true` và tự mở panel cho câu trả lời mới) · bộ đếm "{n} / {max_question_chars} ký tự" (từ `/meta.limits`, đếm sau `trim()`, đổi màu danger khi vượt) · nút gửi (icon mũi tên, `aria-label="Gửi câu hỏi"`).
- Khoá gửi khi: rỗng sau trim; vượt giới hạn; hội thoại này đang có phiên SSE; đang đếm ngược `Retry-After`. Khi khoá vì đang xử lý: placeholder "Đang xử lý câu hỏi trước, vui lòng chờ…", composer mờ 70 %.
- Dòng dưới composer: `/meta.texts.disclaimer`.

### 9.7 Lịch sử hội thoại (`HistorySidebar`)
- Nút "＋ Cuộc trò chuyện mới" (→ `/`).
- `useInfiniteQuery` `GET /conversations?limit=20`; nút "Tải thêm" khi còn `next_cursor`.
- Nhóm theo `updated_at` (giờ VN): "HÔM NAY", "HÔM QUA", "7 NGÀY TRƯỚC", "CŨ HƠN".
- Mục: tiêu đề (cắt `…`; `null` ⇒ "Cuộc trò chuyện mới"); mục đang mở nền `--surface-2` + `aria-current="page"`, kèm 2 nút icon "Đổi tên" và "Xoá". Mục khác hiện 2 nút này khi hover/focus.
- Đổi tên: `Dialog` ô nhập 1–120 ký tự ⇒ `PATCH`. Xoá: `Dialog` xác nhận "Xoá cuộc trò chuyện này? Không thể hoàn tác." ⇒ `DELETE`; nếu đang mở thì chuyển `/`.
- Trạng thái trống: "Chưa có cuộc trò chuyện nào."; đang tải: 5 dòng `Skeleton`.

### 9.8 Panel chi tiết kỹ thuật (`DebugPanel`)
- Mở khi URL có `?debug={messageId}`; chiếm vị trí `RightPanel` (440 px) ở ≥ 1280 px, `Sheet` ở màn nhỏ hơn. Nút đóng (`aria-label="Đóng chi tiết kỹ thuật"`) xoá query param.
- Dữ liệu: `GET /conversations/{id}/messages/{mid}?include_debug=true` (luôn gọi, kể cả khi câu hỏi được gửi không bật debug).
- Nội dung theo thứ tự:
  1. **Ô thống kê** lưới 3 cột: Số lần sinh (`debug.tries`), Tổng thời gian (`timings_ms.total` → "31,1 s"), Truy hồi (`timings_ms.retrieval` → "20,8 ms"), Token vào, Token ra (`usage`), Dự phòng (Có/Không). Có `queue_wait > 0` thì thêm ô "Chờ hàng đợi".
  2. **PHÂN TÍCH CÂU HỎI**: Loại câu hỏi (nhãn `QuestionType`), Ngày áp dụng, Gõ không dấu (Có/Không), Câu đã chuẩn hoá, Thực thể (danh sách `label: text → canonical`).
  3. **NGỮ CẢNH ĐƯA VÀO MÔ HÌNH ({n})**: danh sách đánh số, mỗi dòng `location` + nhãn "Trực tiếp" / "Đồ thị" (dòng đồ thị nền `--graph-soft`, kèm câu lý do); bấm dòng ⇒ mở rộng xem `text`.
  4. **BẢN NHÁP ĐẦU** (khi `first_draft ≠ null`): badge Đạt/Không đạt; `content` nguyên văn (chữ 13 px, giữ mã thô); danh sách lỗi E (nền `--danger-soft`) và cảnh báo W (nền `--warn-soft`): mã mono + "Câu {sentence_index}: {message}" + `score` (định dạng "0,18") khi có. `sentence_index = 0` ⇒ "Toàn câu trả lời".
  5. **KIỂM TRA CÂU TRẢ LỜI CUỐI**: badge Đạt/Không đạt; số lỗi E, số cảnh báo W (liệt kê như trên); "Mã được trích" (`cited_ids`, mono).
  6. Chân: "Mô hình {usage.model} · cấu hình {/meta.config_version}".
- Đang tải ⇒ skeleton; `debug = null` (câu `failed` hoặc `pending`) ⇒ "Chưa có dữ liệu kỹ thuật cho câu trả lời này."

### 9.9 Tra cứu văn bản
- **Cột danh sách** (320 px; < 1024 px là màn riêng): H1 "Văn bản pháp luật"; ô tìm (lọc phía client theo `short_title`, `number`, `title`, không phân biệt dấu); 3 nhóm theo `layer`: "VĂN BẢN CHÍNH" (`core`), "VĂN BẢN HƯỚNG DẪN" (`supplementary`), "HẾT HIỆU LỰC · CHỈ THÔNG TIN" (`historical`). Mục: `short_title` (600) + dòng phụ (`number` · "hiệu lực dd/MM/yyyy"). Văn bản `has_full_text = false`: không phải link, nhãn "Hết hiệu lực" màu danger.
- **`/documents/:docId`**: thẻ thông tin (`title`, `number`, `issuer`, "Ban hành …", "Hiệu lực từ …", badge hiệu lực, link `source_url` nếu có, mở tab mới) + **mục lục** từ `GET /documents/{doc_id}/outline` (phụ lục A): cây Chương → Mục → Điều, mặc định mở hết, mỗi Điều là link.
- **`/documents/:docId/:unitId`**: breadcrumb (`Unit.path` + số Điều) · thẻ thông tin văn bản rút gọn · H2 "Điều {number}. {heading}" · nội dung: mỗi Khoản một khối "**{n}.** {lead/text}", các Điểm thụt 24 px "{a})". Lấy Khoản/Điểm qua `children_ids` (gọi song song `GET /units/{id}`, cache vô hạn vì corpus cố định). Khoản có id trong `?hl=` được tô: nền `--accent-soft` + nhãn "Được trích dẫn · tìm trực tiếp", hoặc nền `--graph-soft` + viền `--graph-border` + nhãn "Được trích dẫn · từ đồ thị tri thức" (nguồn lấy từ state điều hướng; không có thì dùng màu accent). Tự cuộn tới khoản tô đầu tiên.
- Chân trang: "← Điều trước" / "Điều sau →" (tính từ `children_ids` của cha trong mục lục) và nút chính "Quay lại câu trả lời" khi đến từ một câu trả lời (`location.state.from`).

### 9.10 Trạng thái chung
| Tình huống | Hiển thị |
|---|---|
| Đang tải trang | Skeleton đúng hình bố cục, không spinner toàn trang |
| Lỗi tải dữ liệu | Khối "Không tải được dữ liệu." + nút "Thử lại" (`refetch`) |
| Hội thoại không tồn tại (`NOT_FOUND`) | toast "Cuộc trò chuyện không còn tồn tại." ⇒ chuyển `/` |
| Mất mạng (`navigator.onLine = false`) | banner trên cùng "Mất kết nối mạng." |
| 404 route | "Không tìm thấy trang." + link về `/` |

---

## 10. Dữ liệu và API

### 10.1 Sinh type
```bash
npm run gen:api   # = openapi-typescript ../contract/openapi.yaml -o src/api/schema.d.ts
```
CI chạy `gen:api` rồi `git diff --exit-code src/api/schema.d.ts`. Type cho từng schema lấy bằng `components["schemas"]["AssistantMessage"]`, export lại trong `src/api/types.ts`. **Không tự khai báo lại** type đã có trong contract.

### 10.2 Client
- `createClient<paths>({ baseUrl: import.meta.env.VITE_API_BASE_URL ?? "/api/v1" })`.
- Middleware `onRequest`: gắn `Authorization: Bearer <token>` (nếu có) và `X-Request-Id: crypto.randomUUID()`.
- Middleware `onResponse`: `!res.ok` ⇒ đọc body `ErrorResponse`, ném `ApiError { status, code, message, details, requestId, retryAfter }` (`retryAfter` từ header `Retry-After`). Body không đúng định dạng ⇒ `code = "INTERNAL"`.
- `401` trên mọi endpoint trừ `/auth/login`, `/auth/register` ⇒ `auth.logout()` + chuyển `/login?next=<path hiện tại>` + toast "Phiên đăng nhập đã hết hạn."
- Query key tập trung trong `queryKeys.ts`: `['meta']`, `['health']`, `['me']`, `['conversations']`, `['conversation', id]`, `['messages', convId]`, `['message', convId, mid, {debug}]`, `['documents']`, `['outline', docId]`, `['unit', unitId]`.
- `staleTime`: `meta`, `documents`, `outline`, `unit` = `Infinity`; còn lại mặc định. `retry`: không retry khi `ApiError.status < 500`.

### 10.3 Xác thực
- Store `auth`: `{ token, expiresAt, user, remember }`; khởi tạo từ `localStorage["lqa.auth"]` rồi `sessionStorage["lqa.auth"]`; `expiresAt` đã qua ⇒ bỏ.
- `RequireAuth`: không có token ⇒ `/login?next=…`. Có token ⇒ gọi `GET /auth/me` một lần lúc vào app (lỗi 401 ⇒ đăng xuất).
- Đăng xuất: xoá storage, `queryClient.clear()`, huỷ mọi phiên SSE (client), chuyển `/login`.
- Hẹn giờ đăng xuất tự động tại `expiresAt`.

### 10.4 Phiên SSE (`api/sse.ts` + `stores/streams.ts`)
`streamAnswer({ conversationId, content, generator, debug, signal, handlers })` dùng `fetchEventSource`:
- Header: `Content-Type: application/json`, `Accept: text/event-stream`, `Authorization`, `X-Request-Id`.
- `openWhenHidden: true`.
- `onopen(res)`: `res.ok` và `content-type` bắt đầu bằng `text/event-stream` ⇒ tiếp tục; ngược lại đọc JSON ⇒ ném `ApiError` (**không** mở stream).
- `onmessage(ev)`: `JSON.parse(ev.data)` rồi chuyển cho reducer theo `ev.event`; sự kiện lạ ⇒ bỏ qua + `console.warn`.
- `onerror(err)`: **luôn `throw`** (chặn thư viện tự gửi lại POST).
- `onclose`: nếu chưa nhận `done` hoặc `error` ⇒ coi như rớt mạng.

Reducer thuần (`streamReducer`, unit test đầy đủ), trạng thái theo `conversationId`:
```
idle → sending → (message.created) streaming{assistantId, stage, queuePosition, eta, startedAt}
     → (answer) answered → (done) idle
     → (error) failed → idle
     → (rớt mạng) recovering{assistantId?} → idle
```
Tác dụng phụ:
- `message.created`: thay tin user tạm trong cache `['messages', convId]` bằng `user_message`; chèn `AssistantMessage` tạm `state = pending` với id `assistant_message_id`.
- `answer`: thay assistant tạm bằng dữ liệu nhận được (`setQueryData`, không refetch).
- `done`: `invalidateQueries(['conversations'])` và `['conversation', convId]` (tiêu đề tự đặt ở câu hỏi đầu).
- `error`: đặt assistant `state = failed`, `error = {code, message}`.
- **Khôi phục**: có `assistantId` ⇒ poll `GET …/messages/{assistantId}` mỗi 2 s khi `state = pending`, dừng khi `completed` / `failed`, tối đa 3 phút (hết giờ ⇒ "Chưa nhận được câu trả lời. Hãy tải lại sau." + nút "Tải lại"); chưa có ⇒ `refetch(['messages', convId])`, câu hỏi chưa có trong lịch sử thì trả nội dung về composer để gửi lại.
- Rời trang khi đang stream ⇒ `abort()` phía client (server vẫn chạy). Khi mở lại hội thoại, mọi tin assistant `state = pending` trong lịch sử ⇒ tự poll như trên.
- Mỗi hội thoại tối đa **1** phiên đang chạy; các hội thoại khác vẫn gửi được (server tự xếp hàng).

### 10.5 Tách mã trích dẫn (`lib/citations.ts`)
Theo contract 5.2:
1. Tìm mọi khớp `/\[([^\[\]]+)\]/g` trong `content`.
2. Tách nội dung theo `;` hoặc `,`, `trim()` từng token.
3. Token có trong `citations[].id` ⇒ thành phần chip; token không khớp ⇒ giữ nguyên chữ (kể cả ngoặc).
4. Ngoặc có cả token khớp lẫn không khớp ⇒ chip cho token khớp, chữ thường cho phần còn lại.
5. Trả về mảng `Segment = {type:'text', value} | {type:'cite', id, index}`; `index` = vị trí trong `citations[]` (đánh số từ 1).

Unit test tối thiểu: một mã; nhiều mã `[A; B]`; `[A, B]`; mã không tồn tại; ngoặc không phải mã (`[1]`, `[EMAIL]`); mã lặp lại nhiều lần; nội dung không có mã; dữ liệu từ `contract/examples/assistant_message_*.json`.

### 10.6 Bảng lỗi → giao diện (`api/errors.ts`)
| `error.code` | HTTP | Ở đâu | Frontend làm gì |
|---|---|---|---|
| `INPUT_EMPTY`, `INPUT_TOO_LONG` | 422 | gửi câu hỏi | lỗi dưới composer (lẽ ra đã chặn ở client) |
| `VALIDATION_ERROR` | 422 | mọi nơi | toast "Dữ liệu gửi lên không hợp lệ."; `console.error(details.fields)` |
| `RATE_LIMITED` | 429 | gửi câu hỏi, đăng nhập, đăng ký | khoá nút, đếm ngược `Retry-After` giây |
| `BUSY` | 503 | gửi câu hỏi | toast "Hệ thống đang bận, vui lòng thử lại sau {n} giây."; khoá gửi trong `Retry-After` |
| `ENGINE_NOT_READY` | 503 | gửi câu hỏi | "Hệ thống đang khởi động…", tự gửi lại **một lần** sau `Retry-After` (an toàn vì stream chưa mở) |
| `NOT_FOUND` | 404 | hội thoại | 9.10 |
| `INVALID_STATE` | 409 | feedback | toast "Câu trả lời chưa hoàn tất." |
| `UNAUTHORIZED` | 401 | mọi endpoint cần đăng nhập | 10.3 |
| `INVALID_CREDENTIALS` | 401 | đăng nhập | 9.3 |
| `USERNAME_TAKEN` | 409 | đăng ký | 9.3 |
| `INTERNAL` / lỗi mạng | 500 / — | mọi nơi | toast "Đã có lỗi xảy ra. Vui lòng thử lại." + mã `request_id` để báo lỗi |

### 10.7 Tìm Điều chứa một căn cứ
`articleIdOf(unitId)`: gọi `GET /units/{unitId}`; `level = article` ⇒ chính nó; `clause` ⇒ `parent_id`; `point` ⇒ `parent_id` của cha (gọi thêm 1 lần). Kết quả cache theo `['unit', id]`.

### 10.8 Định dạng
`lib/format.ts`: `formatDate("2026-08-19") → "19/08/2026"`; `formatSeconds(10703.5) → "10,7 giây"`; `formatMs(20.8) → "20,8 ms"`; `formatInt(2459) → "2.459"`; `formatScore(0.18) → "0,18"`. Dùng `Intl` với `vi-VN` và `timeZone: "Asia/Ho_Chi_Minh"`; có unit test.

### 10.9 Lớp mock MSW (FS1–FS6)
Mục tiêu: app chạy đầy đủ mọi màn và mọi trạng thái **mà không có backend**, và khi tắt mock thì **không phải sửa dòng code nào** ngoài `src/mocks/`.

#### 10.9.1 Bật / tắt
- `src/main.tsx`:
  ```ts
  async function enableMocking() {
    if (import.meta.env.VITE_API_MOCK !== "msw") return;
    const { worker } = await import("./mocks/browser");
    await worker.start({ onUnhandledRequest: "warn", serviceWorker: { url: "/mockServiceWorker.js" } });
  }
  enableMocking().then(() => createRoot(...).render(...));
  ```
- `npm run dev:mock` = `vite --mode mock` (đọc `.env.mock`). `npm run dev` = gọi backend thật qua proxy.
- `ScenarioPanel` chỉ mount trong nhánh mock (import động cùng `browser.ts`).
- CI: `npm run build && npm run check:no-msw`.

#### 10.9.2 Quy tắc chung của handler
- Base path `*/api/v1/...`; trả **đúng schema contract**, dùng type `components["schemas"][...]` cho mọi object trả về (TypeScript bắt lệch).
- Mọi lỗi trả `ErrorResponse` đúng định dạng, có header `X-Request-Id`; 429/503 có `Retry-After`.
- Độ trễ giả: JSON 150–400 ms (`delay()` của MSW). `localStorage["lqa.mockNoDelay"] = "1"` ⇒ bỏ độ trễ JSON và rút khoảng cách SSE còn 50 ms (E2E dùng để chạy nhanh).
- Kiểm `Authorization: Bearer mock.<token>` cho mọi endpoint cần `UserBearer`; thiếu / sai / hết hạn ⇒ 401 `UNAUTHORIZED`.
- Hội thoại / tin nhắn của user khác ⇒ 404 `NOT_FOUND`.

#### 10.9.3 Kho dữ liệu giả (`db.ts`)
- Bộ nhớ trong trình duyệt, **lưu vào `localStorage["lqa.mockdb"]`** sau mỗi thay đổi (reload vẫn còn tài khoản, hội thoại — cần cho E1, E12).
- `users`: `{id, username, password, created_at}` (mật khẩu thô, chỉ là mock). Token: `mock.<uuid>`; `expires_at` = 12 giờ hoặc 30 ngày theo `remember`.
- `conversations`, `messages`, `feedback` theo schema contract; tiêu đề tự đặt = 60 ký tự đầu câu hỏi đầu tiên; xoá = xoá mềm; phân trang cursor đúng contract (trang đầu là mới nhất; cursor = base64 của `created_at|id`).
- Che PII giả: thay email bằng `[EMAIL]`, chuỗi 10–11 chữ số bắt đầu bằng 0 bằng `[SĐT]`, 9 hoặc 12 chữ số bằng `[SỐ GIẤY TỜ]` trước khi lưu tin user (để UI thấy được hành vi thay tin tạm).
- Nút "Xoá dữ liệu mock" trong `ScenarioPanel`.

#### 10.9.4 Kịch bản (`scenarios.ts`)
Kịch bản hiện tại đọc theo thứ tự: `?scenario=` trên URL → `localStorage["lqa.mockScenario"]` → `answered`. `ScenarioPanel` (nút nổi góc trái dưới, `aria-label="Kịch bản mock"`) cho chọn và lưu vào localStorage.

| Kịch bản | Hành vi khi `POST …/messages` |
|---|---|
| `answered` | phát đúng chuỗi trong `sse_answered.txt`, câu trả lời = `assistant_message_answered.json` |
| `fallback` | `sse_fallback.txt` + `assistant_message_fallback_debug.json` |
| `refused` | chuỗi stage rút gọn + `assistant_message_refused.json` |
| `partial_refusal` | + `assistant_message_partial_refusal.json` |
| `llm_unavailable` | + `assistant_message_llm_unavailable.json` |
| `failed` | `sse_error.txt` (tin assistant chuyển `failed`) |
| `busy` | 503 `BUSY`, `Retry-After: 10`, **không** mở stream |
| `rate_limited` | 429 `RATE_LIMITED`, `Retry-After: 15` |
| `not_ready` | 503 `ENGINE_NOT_READY`, `Retry-After: 5` lần đầu, lần sau chạy như `answered` |
| `queued` | 2 sự kiện `queued` (vị trí 2 rồi 1, `eta_seconds` 30 rồi 15, cách nhau 2 s) rồi như `answered` |
| `drop` | phát `message.created` + 2 `status` rồi **đóng stream không có `done`**; tin assistant ở `pending` trong 2 lần `GET` đầu, lần thứ 3 thành `completed` (= `answered`) |
| `random` | chọn ngẫu nhiên một trong `answered`, `fallback`, `refused`, `partial_refusal` |

Ghi chú: câu trả lời mock **không phụ thuộc câu hỏi** (luôn là ví dụ trong contract); id, `conversation_id`, `reply_to`, thời điểm được thay cho khớp hội thoại hiện tại. Tin assistant được lưu vào `db` với `state = pending` trước `message.created`, cập nhật khi xong — giống backend thật.

#### 10.9.5 SSE và dữ liệu văn bản
- `sse.ts`: đọc file `sse_*.txt` (import `?raw`), tách khung theo dòng trống, phát qua `ReadableStream` với khoảng cách 300–900 ms giữa các khung (khung `generating` giữ 2–4 s); thêm `: ping` khi một khoảng chờ > 3 s. Response header `Content-Type: text/event-stream`, `Cache-Control: no-cache`.
- `include_debug=true` ⇒ trả `debug` lấy từ ví dụ có debug; ví dụ không có debug ⇒ dùng `assistant_message_fallback_debug.json` phần `debug` (ghi chú trên UI mock là chấp nhận được).
- **Văn bản** (`/documents`, `/documents/{id}/outline`, `/units/{id}`): `npm run gen:mock-corpus` (script `tsx`) đọc `../data/corpus/documents.json` và `units.jsonl`, ánh xạ sang schema contract theo `contract/API_CONTRACT.md` mục 9 (cấp `chuong/muc/dieu/khoan/diem` → `chapter/section/article/clause/point`, `con_hieu_luc/het_hieu_luc` → `in_force/expired`, `layer` `chinh/tuy_chon/lich_su` → `core/supplementary/historical`), dựng `location` ("khoản 5 Điều 9 NĐ 332/2026", "điểm g khoản 2 Điều 7 Luật ANM 2025"), `Unit.text` theo contract 8.7, outline Chương → Mục → Điều; ghi `src/mocks/fixtures/corpus.json` (gitignore). Không có `data/corpus` ⇒ script in cảnh báo và mock chỉ phục vụ `documents.json` + `unit.json` trong `contract/examples/`.
- Mọi object mock được kiểm bằng type contract; `gen:mock-corpus` tự kiểm 5 đơn vị mẫu bằng JSON Schema rút từ `openapi.yaml` (dùng `ajv`) — thêm `ajv` vào devDependencies cho riêng việc này.

#### 10.9.6 Dùng lại trong test
- Vitest: `src/mocks/node.ts` (`setupServer(...handlers)`) cho component test cần gọi API.
- Playwright (FS1–FS6): `webServer` chạy `npm run dev:mock`; chọn kịch bản bằng `page.addInitScript(() => localStorage.setItem("lqa.mockScenario", "<kịch bản>"))` hoặc `?scenario=`.

---

## 11. Yêu cầu phi chức năng

### 11.1 Truy cập
- Mọi điều khiển là phần tử thật (`button`, `a`, `input`, `label`); không gắn `onClick` lên `div`/`span`.
- Thứ tự Tab hợp lý; focus ring rõ (2 px `--accent`, offset 2 px) ở cả hai theme.
- Mở dialog/sheet ⇒ focus vào phần tử đầu, `Esc` để đóng, đóng xong trả focus về nút mở.
- Icon trang trí `aria-hidden`; nút chỉ có icon có `aria-label`.
- `StageProgress` `aria-live="polite"`; toast `role="status"`.
- Tôn trọng `prefers-reduced-motion`: tắt spinner xoay (thay bằng chấm), tắt cuộn mượt.

### 11.2 Hiệu năng
- Bundle JS ban đầu (gzip) ≤ 250 KB; route Tra cứu và panel kỹ thuật tách chunk.
- Danh sách tin nhắn không cần ảo hoá (≤ vài trăm tin), nhưng `AssistantMessage` dùng `memo`.
- Không poll `/health` khi tab ẩn (`document.visibilityState`).

### 11.3 Bảo mật
- FD6: không `dangerouslySetInnerHTML`; ESLint chặn bằng rule `react/no-danger`.
- `nginx.conf`: header `Content-Security-Policy` (`default-src 'self'; script-src 'self' 'sha256-<hash của script theme>'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`.
- Không log token, mật khẩu, nội dung câu hỏi ra console ở bản build.
- Link ngoài (`source_url`) có `rel="noopener noreferrer"`.

### 11.4 Môi trường chạy
- Dev: `npm run dev` (cổng 5173), proxy `/api` → `VITE_PROXY_TARGET`.
- Demo: `Dockerfile` 2 tầng (build bằng image `node` LTS → copy `dist/` sang image `nginx`); `nginx.conf`: `try_files $uri /index.html`; `location /api/ { proxy_pass http://api:8000; proxy_http_version 1.1; proxy_buffering off; proxy_cache off; proxy_read_timeout 300s; }`; thêm service `web` vào `docker-compose.yml` profile `app`.
- Code chạy được trên Windows: script npm không dùng cú pháp chỉ có trên bash.

---

## 12. Kiểm thử

### 12.1 Mức test
| Loại | Công cụ | Phạm vi | CI? |
|---|---|---|---|
| unit | Vitest | `parseCitations`, `streamReducer`, `mapErrorToUi`, `lib/format`, `lib/reason`, store `theme` (tính `dark`), zod schema đăng ký | Có |
| component | Vitest + Testing Library | `AssistantMessage` với **mọi** file `contract/examples/assistant_message_*.json`; `CitationCard` (2 nguồn); `StageProgress` (mọi stage); `Composer` (bộ đếm, Enter/Shift+Enter, khoá gửi); `ThemeToggle` | Có |
| e2e (MSW) | Playwright + `npm run dev:mock` | 12.2 | Có |
| a11y | `@axe-core/playwright` | mọi màn, cả 2 theme | Có |
| e2e (backend mock) | Playwright + backend `QA_MODE=mock` (`npm run test:e2e:backend`) | 12.2, cùng file spec | Có từ FS7 (job riêng, khởi động backend) |
| e2e thật | Playwright + backend thật | 1 câu hỏi `llm` + 1 câu `extractive` | Không (chạy tay trên máy demo) |

### 12.2 Kịch bản E2E
Một bộ spec chạy được cả hai đích. Helper `useScenario(page, name)` trong `e2e/fixtures.ts`:
- Đích MSW (FS1–FS6): `page.addInitScript` đặt `localStorage["lqa.mockScenario"]`.
- Đích backend mock (FS7): `page.route('**/api/v1/conversations/*/messages', r => r.continue({ headers: { ...r.request().headers(), 'x-mock-scenario': name } }))`.
Đích chọn bằng biến môi trường `E2E_TARGET=msw|backend`. Kịch bản chỉ có ở MSW (`drop`, `rate_limited`, `not_ready`) được `test.skip` khi `E2E_TARGET=backend` nếu backend chưa hỗ trợ. **Không** thêm code test vào app.

| # | Kịch bản | Kiểm |
|---|---|---|
| E1 | Đăng ký → đăng xuất → đăng nhập (có/không Ghi nhớ) | token ở đúng storage; reload giữ/mất phiên đúng |
| E2 | Truy cập `/` khi chưa đăng nhập | về `/login?next=/`; đăng nhập xong quay lại `/` |
| E3 | `answered` | thấy đủ stage; badge "Đã kiểm tra trích dẫn"; chip bấm được; thẻ đồ thị có lý do |
| E4 | `fallback` | badge "Trích nguyên văn" + hộp giải thích |
| E5 | `refused` | badge "Không tìm thấy căn cứ", không khối căn cứ |
| E6 | `partial_refusal` | badge "Trả lời một phần" |
| E7 | `llm_unavailable` | banner cảnh báo hệ thống |
| E8 | `failed` | khung lỗi + "Thử lại" gửi lại đúng câu |
| E9 | `busy` | toast bận, nút gửi khoá theo `Retry-After` |
| E10 | `queued` | "Đang xếp hàng — vị trí …" + đếm ngược |
| E11 | Rớt mạng giữa stream: kịch bản `drop` (MSW) / `page.route` abort sau `message.created` (backend) | poll và hiện câu trả lời; **chỉ 1** POST được gửi |
| E11b | `rate_limited`, `not_ready` | đếm ngược đúng; `not_ready` tự gửi lại đúng 1 lần |
| E12 | Hội thoại: tạo lười, đổi tên, xoá, tải thêm | danh sách cập nhật đúng |
| E13 | Feedback: 👍 → bỏ 👍 → 👎 kèm ghi chú | gọi đúng PUT/DELETE |
| E14 | Panel kỹ thuật với `fallback` | thấy bản nháp đầu + lỗi E6 |
| E15 | Tra cứu: từ thẻ căn cứ → Điều 9, khoản được tô; mục lục; Điều trước/sau | |
| E16 | Theme: chọn Tối → reload → vẫn Tối, không có frame sáng (chụp màn hình ngay sau `load`); chọn Hệ thống + `emulateMedia({colorScheme})` | |
| E17 | 3 viewport: 390 / 1024 / 1440 | không cuộn ngang; sheet mở/đóng được |

### 12.3 Dữ liệu test
Fixture lấy **từ `contract/examples/`** (đọc file, không chép tay). Người dùng E2E tạo ngẫu nhiên mỗi lần chạy (`e2e_<timestamp>`). Không dùng dữ liệu `qa_test*`.

---

## 13. Kế hoạch phiên

**Quy tắc chung cho Claude Code**
- Đầu phiên: đọc tài liệu theo đầu file, liệt kê việc của phiên, **chờ xác nhận**.
- Chỉ làm việc của phiên hiện tại; không làm trước việc của phiên sau; không tự thêm thư viện, không tự sửa contract (trừ FS0).
- Cuối phiên chạy `npm run lint && npm run typecheck && npm run test && npm run build && npm run check:no-msw` (+ `npm run test:e2e` từ FS2) → ghi `docs/logs/frontend/FS<n>.md` → liệt kê DoD đạt/chưa đạt → **dừng, chờ sign-off**.
- Thiếu đầu vào (mục 3) ⇒ dừng và báo, không tự tạo thay thế.
- **Không** đưa logic mock ra ngoài `src/mocks/` (không `if (mock)` trong component, hook, `api/`). Cần hành vi khác nhau giữa mock và thật ⇒ sửa mock cho giống contract, không sửa app.
- FS1–FS6 **không** chạm vào `backend/`.
- Commit theo Conventional Commits, phạm vi `feat(web)`, `test(web)`, `chore(web)`, `docs(contract)`.

### FS0 — Contract v2.0.0 (bỏ qua nếu `info.version` đã là 2.0.0)
| # | Việc |
|---|---|
| 0.1 | Áp dụng **phụ lục A** vào `contract/openapi.yaml` |
| 0.2 | Thêm/sửa ví dụ trong `contract/examples/` (A.6); xoá ví dụ chỉ dùng cho `X-Client-Id` |
| 0.3 | Cập nhật `contract/API_CONTRACT.md`: mục 2 (xác thực), 3 (bảng endpoint), 4.5 (header), 4.7 (bảng lỗi), 7, mục 12 (dòng v2.0.0) |
| 0.4 | `openapi-spec-validator contract/openapi.yaml` + `python contract/validate_examples.py .` |

**DoD**: hai lệnh kiểm pass; `API_CONTRACT.md` mục 12 có dòng 2.0.0 ghi rõ breaking change; báo nhóm **phụ lục C** (backend phải đổi theo).

### FS1 — Khung dự án, token, theme
| # | Việc |
|---|---|
| 1.1 | `npm create vite@latest frontend -- --template react-ts`; TypeScript strict; alias `@` |
| 1.2 | Cài stack mục 6; ESLint + Prettier; scripts mục 6; `.env.example` |
| 1.3 | Tailwind + shadcn init; `tokens.css` (8.1) + `index.css` (`@custom-variant dark`, `@theme inline`); font `@fontsource` |
| 1.4 | Script theme chặn trong `index.html`, store `theme`, `ThemeProvider`, `ThemeToggle` (8.3) |
| 1.5 | `gen:api`, `src/api/schema.d.ts`, `types.ts` |
| 1.6 | Trang `/_styleguide` (chỉ khi `import.meta.env.DEV`): mọi token, nút, chip, badge ở cả 2 theme |
| 1.7 | **MSW**: `npx msw init public/`, `.env.mock`, `dev:mock`, bật/tắt theo 10.9.1, `db.ts`, `scenarios.ts`, `sse.ts`, `fixtures.ts`, handler cho **đủ 22 endpoint** (10.9.2–10.9.4); `ScenarioPanel` |
| 1.8 | `gen:mock-corpus` (10.9.5) |
| 1.9 | Unit test cho mock: mọi handler trả object qua được type contract; `sse.ts` phát đúng thứ tự khung của `sse_answered.txt`, `sse_fallback.txt`, `sse_error.txt`; phân trang cursor |
| 1.10 | Job CI `frontend`: `npm ci`, lint, typecheck, test, build, `check:no-msw`, kiểm diff `gen:api` |

**DoD**: `npm run dev:mock` mở được styleguide; đổi Sáng/Tối/Hệ thống đúng, reload không chớp; gọi `fetch("/api/v1/meta")` và `fetch("/api/v1/auth/register", …)` từ console trình duyệt trả dữ liệu mock đúng schema (MSW chỉ chặn request trong trình duyệt, `curl` sẽ không thấy); `gen:api` không diff; bản build không chứa MSW; CI xanh.

### FS2 — Lớp API, xác thực, khung route
| # | Việc |
|---|---|
| 2.1 | `api/client.ts`, `api/errors.ts` (10.2, 10.6), `queryKeys.ts`, `providers.tsx` |
| 2.2 | Store `auth`, `RequireAuth`, hẹn giờ hết hạn (10.3) |
| 2.3 | Router (9.1) với trang tạm cho route chưa làm; trang 404 |
| 2.4 | Trang Đăng nhập + Đăng ký (9.3) đủ trạng thái lỗi |
| 2.5 | Unit test `mapErrorToUi`, zod schema; E2E E1, E2 |

**DoD**: đăng ký/đăng nhập/đăng xuất với MSW; token hết hạn (sửa `expires_at` trong `lqa.mockdb`) ⇒ 401 tự đăng xuất; E1–E2 pass.

### FS3 — Khung ứng dụng + lịch sử + trang mới
| # | Việc |
|---|---|
| 3.1 | `AppShell`, `LeftNav`, `TopBar`, `MobileNav`, `RightPanel` responsive (9.2) |
| 3.2 | `HealthPill`, `useMeta` |
| 3.3 | `HistorySidebar` đủ chức năng (9.7) |
| 3.4 | `NewChatPage` (9.4) + `Composer` giao diện (9.6, chưa gửi thật) |
| 3.5 | E2E E12 (phần không cần gửi câu hỏi), E17 |

**DoD**: bố cục đúng ở 3 viewport cả 2 theme; CRUD hội thoại chạy với MSW, reload vẫn giữ; axe 0 lỗi serious.

### FS4 — Luồng hỏi đáp SSE
| # | Việc |
|---|---|
| 4.1 | `api/sse.ts`, `streamReducer` + unit test toàn bộ chuyển trạng thái |
| 4.2 | Gửi câu hỏi: tạo hội thoại lười, tin tạm, `StageProgress` (9.5.1) gồm `queued` / `regenerating` / `fallback` |
| 4.3 | Danh sách tin nhắn + tải tin cũ khi cuộn lên + tự cuộn (9.5) |
| 4.4 | Khôi phục khi rớt mạng, poll tin `pending` khi mở lại hội thoại (10.4) |
| 4.5 | Lỗi trước stream (10.6): `RATE_LIMITED`, `BUSY`, `ENGINE_NOT_READY` |
| 4.6 | E2E E3 (phần stage), E8–E11b |

**DoD**: mọi kịch bản MSW ở 10.9.4 chạy đúng trên UI; E11 chứng minh chỉ có 1 POST; không có cảnh báo React trong console.

### FS5 — Hiển thị câu trả lời
| # | Việc |
|---|---|
| 5.1 | `parseCitations` + unit test (10.5) |
| 5.2 | `AssistantMessage` mọi trạng thái, `StatusBadge`, banner, `effective_note` (9.5, 9.5.3) |
| 5.3 | `AnswerContent`, `CitationChip`, `CitationCard`, câu lý do GraphRAG (9.5.2) |
| 5.4 | `FeedbackBar` + popover ghi chú + sao chép (9.5.4) |
| 5.5 | Component test với mọi `assistant_message_*.json`; E2E E3–E7, E13 |

**DoD**: mọi file ví dụ render không lỗi ở cả 2 theme; thẻ đồ thị có màu cam + nhãn chữ + lý do.

### FS6 — Panel kỹ thuật + Tra cứu văn bản
| # | Việc |
|---|---|
| 6.1 | `DebugPanel` (9.8) |
| 6.2 | `DocumentsPage`, `OutlineTree`, `UnitReader`, tô `?hl=`, Điều trước/sau (9.9, 10.7) |
| 6.3 | E2E E14, E15 |

**DoD**: từ một câu trả lời mở được panel kỹ thuật và Điều gốc có khoản được tô; tải lười đúng chunk.

> **Mốc cứng sau FS6**: dừng làm giao diện, ghi "UI hoàn tất với MSW" vào `docs/logs/frontend/FS6.md`. Nhóm chuyển sang PRD backend v2.1 (phụ lục C) và backend S0–S2. **Không** làm thêm tính năng UI trong lúc chờ.

### FS7 — Ghép nối backend, hoàn thiện, đóng gói
Điều kiện: backend S0 (mock có auth, contract v2.0.0) đã xong. Chưa có ⇒ chỉ làm 7.3–7.6, báo phần còn lại.

| # | Việc |
|---|---|
| 7.1 | **Ghép nối**: `npm run dev` (không MSW) với backend `QA_MODE=mock`; chạy `npm run test:e2e:backend`; lệch giữa MSW và backend ⇒ sửa phía sai **so với contract** (sai ở backend thì ghi lại cho nhánh backend, không sửa app để chiều theo) và cập nhật mock cho khớp |
| 7.2 | E2E E16 + toàn bộ E1–E17 ở 3 viewport trên cả 2 đích |
| 7.3 | Rà a11y (11.1), `prefers-reduced-motion`, trạng thái chung (9.10) |
| 7.4 | `Dockerfile`, `nginx.conf` (11.3, 11.4), service `web` trong compose |
| 7.5 | Chạy tay với backend thật trên máy demo (1 câu `llm`, 1 câu `extractive`) |
| 7.6 | `frontend/README.md`: cài đặt, chạy `dev:mock` / `dev` / demo, chọn kịch bản mock, đổi tên thương hiệu, xử lý sự cố |

**DoD**: E2E pass trên cả MSW và backend mock **không sửa code app**; `docker compose --profile app up` mở được app; SSE qua nginx không bị dồn cục (thấy stage đổi theo thời gian thực); axe pass; bản build không chứa MSW.

### FS8 — Giao diện admin (tuỳ chọn)
Đăng nhập admin (`/admin/login`, token riêng `sessionStorage["lqa.admin"]`), danh sách phản hồi (lọc 👍/👎, cursor), trang thống kê (`/admin/stats`, gồm khối `graph`). Chỉ làm khi FS0–FS7 xong và còn thời gian.

**Thứ tự cắt nếu thiếu thời gian**: FS8 → mục lục + Điều trước/sau ở FS6 (giữ trang đọc Điều mở từ thẻ căn cứ) → E2E ở viewport 1024 → popover ghi chú 👎. **Không cắt**: theme Sáng/Tối, `StageProgress`, thẻ căn cứ đồ thị, panel kỹ thuật, khôi phục rớt mạng.

---

## 14. Rủi ro

| Rủi ro | Ảnh hưởng | Giảm thiểu |
|---|---|---|
| Contract v2.0.0 chưa xong | Type sai, phải viết lại lớp API | FS0 làm đầu tiên (0,5 ngày) |
| MSW lệch backend thật (thứ tự sự kiện, mã lỗi, phân trang) | Lỗi lộ ra muộn ở FS7 | Mock dùng chính `contract/examples/` + type contract; unit test mock; một bộ E2E chạy cả 2 đích |
| UI kéo dài, lấn thời gian backend | Không kịp parity / demo thật | Mốc cứng sau FS6; thứ tự cắt mục 13 |
| Logic mock lọt vào bản build | App demo gọi dữ liệu giả | FD18 + `check:no-msw` trong CI |
| nginx / proxy giữ buffer SSE | Stage hiện dồn cục, timeout | `proxy_buffering off`, `X-Accel-Buffering: no` (backend), heartbeat 15 s |
| Rớt mạng làm thư viện gửi lại POST | Hỏi trùng, tốn GPU | `onerror` luôn `throw`; E11 |
| Token trong storage bị XSS đọc | Lộ tài khoản | FD6, CSP, rule ESLint |
| Mã trích dẫn LLM viết sai định dạng | Chip không hiện | Token không khớp giữ nguyên chữ; test với dữ liệu thật |
| Màu tối không đạt tương phản | Fail a11y | Token đã kiểm; axe ở cả 2 theme |
| Thời gian ít (backend + frontend + báo cáo) | Trễ | Thứ tự cắt mục 13 |

---

## 15. Câu hỏi mở (không chặn FS0–FS1)
| ID | Câu hỏi | Mặc định |
|---|---|---|
| FQ1 | Tên thương hiệu chính thức? | "LegalQA" (sửa một hằng số) |
| FQ2 | Thời hạn token: không ghi nhớ / ghi nhớ? | 12 giờ / 30 ngày (backend cấu hình) |
| FQ3 | Có làm FS8 (admin UI) không? | Không, trừ khi thầy yêu cầu |
| FQ4 | Câu hỏi mẫu ở trang mới có cần đổi theo bộ DEV đã kiểm tra là trả lời tốt? | Dùng 4 câu ở 9.4; nhóm thay bằng câu đã chạy thử `answered` trước demo |

---

## Phụ lục A — Contract delta v2.0.0 (dùng cho FS0)

**Breaking change**: bỏ định danh ẩn danh `X-Client-Id`, thay bằng tài khoản người dùng + JWT Bearer. Endpoint admin **giữ nguyên**.

### A.1 Security
- Xoá security scheme `ClientId`. Thêm:
  ```yaml
  UserBearer: { type: http, scheme: bearer, bearerFormat: JWT }
  ```
- `security` mặc định ở gốc file: `[{ UserBearer: [] }]`.
- `security: []` cho: `/health`, `/meta`, `/auth/register`, `/auth/login`, `/admin/login`.
- `/documents`, `/documents/{doc_id}/outline`, `/units/{unit_id}`: **yêu cầu `UserBearer`** (toàn bộ app sau đăng nhập).
- `/admin/*` (trừ login): giữ `AdminBearer`.

### A.2 Endpoint mới
| Method | Path | Request | Response | Lỗi |
|---|---|---|---|---|
| POST | `/auth/register` | `RegisterRequest` | `201 AuthToken` | 409 `USERNAME_TAKEN`, 422, 429 |
| POST | `/auth/login` | `LoginRequest` | `200 AuthToken` | 401 `INVALID_CREDENTIALS`, 422, 429 |
| GET | `/auth/me` | — | `200 User` | 401 `UNAUTHORIZED` |
| GET | `/documents/{doc_id}/outline` | — | `200 DocumentOutline` | 404 `NOT_FOUND` (kể cả văn bản `has_full_text = false`) |

Không có endpoint đăng xuất (JWT không trạng thái; client xoá token).

### A.3 Schema mới
```yaml
User:
  type: object
  required: [id, username, created_at]
  additionalProperties: false
  properties:
    id: { type: string, format: uuid }
    username: { type: string }
    created_at: { type: string, format: date-time }

RegisterRequest:
  type: object
  required: [username, password]
  additionalProperties: false
  properties:
    username: { type: string, pattern: "^[a-z0-9._]{3,32}$", description: "Server trim + lowercase trước khi kiểm; duy nhất không phân biệt hoa thường." }
    password: { type: string, minLength: 8, maxLength: 128 }

LoginRequest:
  type: object
  required: [username, password]
  additionalProperties: false
  properties:
    username: { type: string, minLength: 1, maxLength: 64 }
    password: { type: string, minLength: 1, maxLength: 256 }
    remember: { type: boolean, default: false, description: "true ⇒ token sống lâu hơn (USER_TOKEN_TTL_REMEMBER)." }

AuthToken:
  type: object
  required: [access_token, token_type, expires_at, user]
  additionalProperties: false
  properties:
    access_token: { type: string }
    token_type: { type: string, const: bearer }
    expires_at: { type: string, format: date-time }
    user: { $ref: "#/components/schemas/User" }

DocumentOutline:
  type: object
  required: [doc_id, items]
  additionalProperties: false
  properties:
    doc_id: { type: string }
    items:
      type: array
      items: { $ref: "#/components/schemas/OutlineNode" }

OutlineNode:
  type: object
  required: [id, level, number, heading, children]
  additionalProperties: false
  description: Cây Chương → Mục → Điều; dừng ở Điều (không gồm Khoản/Điểm).
  properties:
    id: { $ref: "#/components/schemas/UnitIdString" }
    level: { $ref: "#/components/schemas/UnitLevel" }
    number: { type: string }
    heading: { type: string }
    children:
      type: array
      items: { $ref: "#/components/schemas/OutlineNode" }
```
Lý do có `outline`: corpus không có đơn vị gốc cho từng văn bản (gốc là các Chương, hoặc Điều với văn bản không chia chương), nên frontend không dựng được mục lục chỉ bằng `/units/{id}` mà không gọi hàng trăm lần.

### A.4 Thay đổi schema / mã lỗi
- `ErrorCode`: **xoá** `CLIENT_ID_REQUIRED`; **thêm** `USERNAME_TAKEN`.
- `responses`: xoá `ClientIdRequired`; thêm `UsernameTaken` (409). Mọi endpoint dùng `UserBearer` khai báo `"401": Unauthorized` thay cho `"400": ClientIdRequired`.
- Mô tả `NotFound`: "Resource does not exist or belongs to another user".
- `info.description`: thay đoạn về `X-Client-Id` bằng: người dùng đăng ký tên đăng nhập + mật khẩu, gửi `Authorization: Bearer`.
- `info.version: 2.0.0`.
- Các schema còn lại (Conversation, Message, AssistantMessage, Citation, Debug…, SSE, Admin*) **không đổi**.

### A.5 Quy tắc hành vi (ghi vào `API_CONTRACT.md` mục 2 và 8)
1. Hội thoại, tin nhắn, phản hồi thuộc về `user_id` trong token; của người khác ⇒ `404`.
2. Rate limit câu hỏi theo `user_id`. Rate limit `/auth/login` theo username, `/auth/register` theo IP (chỉ bộ đếm Redis TTL 60 s, không ghi IP vào DB/log).
3. Mật khẩu lưu argon2; không trả về ở bất kỳ đâu.
4. Token người dùng và token admin ký bằng **hai secret khác nhau**; token người dùng gọi `/admin/*` ⇒ `401`.
5. Thời hạn token: `USER_TOKEN_TTL_HOURS` (mặc định 12) và `USER_TOKEN_TTL_REMEMBER_DAYS` (mặc định 30).
6. Header SSE như cũ, thêm `Authorization`.

### A.6 Ví dụ cần có trong `contract/examples/`
`auth_register_request.json`, `auth_login_request.json`, `auth_token.json`, `user.json`, `document_outline.json` (NĐ 332/2026, lấy từ corpus thật), `error_username_taken.json`, `error_unauthorized.json`. Cập nhật `validate_examples.py` nếu có danh sách ánh xạ file → schema.

---

## Phụ lục B — Nhãn tiếng Việt (`lib/labels.ts`)
Chép từ `contract/API_CONTRACT.md`: mục 4.4 (stage), mục 6 (mọi enum), mục 5.3 (câu lý do GraphRAG). Bổ sung:
| Khoá | Nhãn |
|---|---|
| `status.answered` (badge) | Đã kiểm tra trích dẫn |
| `source.first_stage` (thẻ) | Tìm trực tiếp |
| `source.graph` (thẻ) | Từ đồ thị tri thức |
| `source.first_stage` (panel) | Trực tiếp |
| `source.graph` (panel) | Đồ thị |
| `check.passed` | Đạt |
| `check.failed` | Không đạt |
| `theme.light` / `theme.dark` / `theme.system` | Sáng / Tối / Theo hệ thống |

---

## Phụ lục C — Tác động lên PRD backend (`docs/PRD.md` v2.0) — cho nhóm, không phải việc của Claude Code ở nhánh frontend
Thời điểm: **hoãn tới sau FS6** (mốc cứng mục 13). Contract v2.0.0 (FS0) thì làm ngay.

| Mục PRD backend | Đổi thành |
|---|---|
| G1 | contract v2.0.0 |
| G5 | "Quyền riêng tư: tài khoản chỉ gồm tên đăng nhập + hash mật khẩu, không email, không lưu IP, che PII trước khi ghi" |
| 1.3 UC1 | Đăng ký / đăng nhập ⇒ tạo hội thoại |
| 2.2 | Bỏ dòng "Tài khoản người dùng cuối" khỏi ngoài phạm vi |
| 4 | Thêm D21: tài khoản người dùng tối giản + JWT; D16 giữ nguyên cho admin |
| 9.1 | Thêm bảng `users (id uuid PK, username text UNIQUE, password_hash text, created_at)`; `conversations.client_id` → `user_id uuid FK → users` |
| 9.3 | Rate limit câu hỏi theo `user_id`; thêm rate limit `/auth/register`, `/auth/login` |
| 10 | Thêm nhóm endpoint Auth + `/documents/{doc_id}/outline`; bảng endpoint dùng `Bearer` thay `X-Client-Id` |
| 10.1 | Chế độ mock: auth thật nhưng lưu user in-memory |
| 13 S0 | Thêm việc: `/auth/*`, `UserBearer`, outline (mock: dựng từ `data/corpus/units.jsonl`) |
| 12.4 | Locust: mỗi user ảo đăng ký một tài khoản trước khi hỏi |
| D12 / Q2 | Giữ nguyên: E3 và `effective_note` vẫn trong contract v2.0.0 cho tới quyết định sau parity |

---

## Phụ lục D — Lịch sử thay đổi
| Version | Ngày | Thay đổi |
|---|---|---|
| 1.1 | 2026-11-06 | **Làm giao diện trước**: FS1–FS6 không cần backend, mock bằng MSW (FD17, FD18, mục 10.9); bỏ Prism; thêm scripts `dev:mock`, `gen:mock-corpus`, `test:e2e:backend`, `check:no-msw`; kịch bản mock `drop`, `rate_limited`, `not_ready`; một bộ E2E chạy 2 đích (MSW / backend); FS7 thành phiên ghép nối; mốc cứng sau FS6; PRD backend v2.1 (phụ lục C) hoãn tới sau FS6. Contract v2.0.0 (FS0) vẫn làm đầu tiên |
| 1.0 | 2026-11-06 | Bản đầu |
