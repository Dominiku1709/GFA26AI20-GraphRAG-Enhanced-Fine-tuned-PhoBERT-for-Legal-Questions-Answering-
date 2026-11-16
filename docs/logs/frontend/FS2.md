# FS2 — Lớp API, xác thực, khung route (2026-11-16) — XONG, đã sign-off

Đặc tả: `docs/PRD_FRONTEND.md` (v1.3) mục 13 (FS2), 9.1, 9.3, 10.2, 10.3, 10.6. Mọi code nằm trong `frontend/`, không chạm `backend/`.

## Quyết định của người dùng (2026-11-16)
Người dùng: "hãy làm tất cả những gì liên quan đến Frontend và đừng để ảnh hưởng đến Backend". Áp dụng các đề xuất đã đưa:
- Toast dùng **`sonner`** theo PRD mục 7 và 8.4 (không dùng Radix Toast).
- **Không cài** TanStack Query Devtools (PRD chỉ ghi "+ devtools ở dev").
- **Có** bước E2E trong CI.

## Đã làm
- **2.0** Cài `@tanstack/react-query` 5.107, `openapi-fetch` 0.17, `react-hook-form` 7.92, `zod` 4.6, `@hookform/resolvers` 7.0, `sonner` 2.0 (version do npm chọn).
- **2.1** Lớp API:
  - `api/client.ts`: `openapi-fetch`, base `VITE_API_BASE_URL ?? "/api/v1"`. Mỗi request có `Authorization: Bearer` (nếu có) và `X-Request-Id`. Response lỗi ⇒ ném `ApiError { status, code, message, details, requestId, retryAfter }`; body sai định dạng ⇒ `INTERNAL`. 401 ngoài `/auth/login`, `/auth/register` ⇒ đăng xuất kèm toast "Phiên đăng nhập đã hết hạn."
  - `api/errors.ts`: `ApiError`, `toApiError` (dùng lại cho SSE ở FS4) và `mapErrorToUi` theo bảng 10.6. `BUSY` có `details.eta_seconds` thì thêm ước tính; không có thì bỏ, vì contract v2.0.0 chưa có trường này. Chưa có `MODE_UNAVAILABLE`: mã này thuộc contract v2.1.0 (FS6b).
  - `api/queryClient.ts`: không retry lỗi < 500. `api/queryKeys.ts` mới có `['me']`; các key khác thêm khi màn hình dùng tới.
  - `providers.tsx`: `QueryClientProvider`, `Toaster` (màu lấy từ token, nên đổi theo Sáng/Tối), `SessionExpiryTimer`.
- **2.2** `stores/auth.ts`:
  - Tick "Ghi nhớ" ⇒ `localStorage["lqa.auth"]`, không tick ⇒ `sessionStorage`. Lúc tải trang đọc lần lượt localStorage → sessionStorage; phiên đã hết hạn thì bỏ.
  - Đăng xuất: xoá storage và `queryClient.clear()`. Phần huỷ phiên SSE sẽ thêm ở FS4.
  - `features/auth/guards.tsx`:
    - `RequireAuth`: không có token ⇒ `/login?next=…`; có token ⇒ gọi `GET /auth/me` một lần.
    - `GuestOnly`: đã đăng nhập mà vào `/login`, `/register` ⇒ chuyển tới `?next=` hoặc `/chat`.
    - `safeNext` chỉ nhận đường dẫn cùng site, chặn `//evil.com`.
    - `SessionExpiryTimer` tự đăng xuất đúng lúc `expiresAt`.
  - Bấm "Đăng xuất" thì về `/login`, không kèm `?next=`. Hết hạn hoặc gặp 401 thì giữ `?next=` để đăng nhập xong quay lại đúng trang.
- **2.3** Router: `/chat/*` và `/documents/*` nằm sau `RequireAuth`; `/login` và `/register` nằm sau `GuestOnly`.
  - "Thoát" trong `LeftNav` và "Đăng xuất" trong menu avatar đăng xuất thật. `TopBar` hiện tên người dùng thật; đã xoá `currentUser` khỏi `src/dummy/`.
  - Trang chủ khi đã đăng nhập: header hiện "Vào hỏi đáp" và avatar (dưới 640 px ẩn avatar vì không đủ chỗ); link "Tra cứu văn bản" đi thẳng `/documents`. Trang chủ không gọi API, chỉ đọc token trong storage.
- **2.4** Trang Đăng nhập và Đăng ký (9.3):
  - zod khớp `RegisterRequest` / `LoginRequest`; tên đăng nhập được `trim().toLowerCase()` trước khi kiểm.
  - `INVALID_CREDENTIALS` ⇒ báo lỗi chung dưới form (`role="alert"`). `USERNAME_TAKEN` ⇒ lỗi dưới ô tên, có `aria-invalid` và `aria-describedby`. `RATE_LIMITED` ⇒ khoá nút và đếm ngược theo `Retry-After` (`hooks/useCountdown.ts`, FS4 dùng lại).
  - Ô nhập có `autoCapitalize="none"`; nút hiện/ẩn mật khẩu có sẵn từ FS1. Đăng ký thành công coi như đăng nhập với `remember = true`.
  - Hai trang này **tải lười**: chỉ chúng dùng zod và react-hook-form. Nếu để trong chunk đầu, bundle ban đầu lên 234,9 KB gzip, sát giới hạn 250 KB của PRD 11.2.
- **2.5** Test:
  - Vitest có 32 test, thêm mới: `mapErrorToUi` và `toApiError` (12), zod (10), store `auth` (3; giả lập localStorage/sessionStorage trong Node, chưa cần `jsdom`).
  - Playwright (`playwright.config.ts`): tự chạy `dev:mock` ở cổng 5174; file `*.e2e.ts` để Vitest không nhặt nhầm. `e2e/fixtures.ts` có `useScenario`, tắt độ trễ mock, và các helper đăng ký / đăng nhập / đăng xuất. Selector dùng role và tên đọc được.
  - 4 kịch bản E2E:
    - **E1**: đăng ký → đăng xuất → đăng nhập có / không "Ghi nhớ"; kiểm token nằm đúng storage, reload vẫn giữ phiên, tab mới mất phiên khi không ghi nhớ.
    - **E1 (lỗi)**: sai mật khẩu; trùng tên (viết hoa vẫn bị coi là trùng).
    - **E2**: `/chat` khi chưa đăng nhập ⇒ `/login?next=%2Fchat` ⇒ đăng nhập xong quay về `/chat`.
    - **Token hết hạn**: sửa `expires_at` trong `lqa.mockdb` ⇒ 401 ⇒ tự đăng xuất, có toast, giữ `?next=`.
  - CI: thêm bước `npx playwright install --with-deps chromium && npm run test:e2e`.
- Phụ:
  - MSW chạy với `onUnhandledFrame: "bypass"`. Mọi đường dẫn `/api/v1/*` đều đã có handler (đường dẫn lạ trả 404 theo contract), nên cảnh báo "unhandled" chỉ còn là tiếng ồn khi tải trang.
  - README cập nhật trạng thái và lệnh `test:e2e`.

## Kiểm tra cuối phiên (2026-11-16)
- `npm run lint`, `typecheck`, `prettier --check`, `test` (32/32), `test:e2e` (4/4), `build`, `check:no-msw` đều pass; `gen:api` không tạo diff.
- Bundle ban đầu **181,1 KB gzip**, cộng chunk icon tải kèm 13,3 KB, tổng khoảng 194 KB (≤ 250 KB). FS1 là 173,9 KB.
- Đã chụp và xem lại: lỗi form đăng ký (1440 px), lỗi đăng nhập (390 px, tối), header trang chủ khi đã đăng nhập (390 px). Từ đó sửa 2 chỗ: lỗi tên đăng nhập lặp nguyên câu gợi ý; header 390 px bị chồng chữ.
- Không chạy backend trong phiên này nên không có mục "Vấn đề cho backend".

## DoD FS2 (PRD 1.3 mục 13)
- [x] Đăng ký / đăng nhập / đăng xuất với MSW
- [x] Token hết hạn (sửa `expires_at` trong `lqa.mockdb`) ⇒ 401 tự đăng xuất (có E2E)
- [x] E1–E2 pass
- [x] CI xanh trên GitHub — người dùng push và xem tab Actions ngày 2026-11-16: job `frontend` xanh (gồm bước E2E).

## Vấn đề tồn đọng
- Chưa chạy axe trên trang đăng nhập / đăng ký (axe thuộc FS3/FS7; `@axe-core/playwright` chưa cài).
- Trên trang chủ, hero vẫn có nút "Đăng ký sử dụng" / "Đăng nhập" khi đã đăng nhập (PRD chỉ yêu cầu đổi header). Bấm "Đăng nhập" lúc đó sẽ chuyển thẳng `/chat`.
- `npm audit`: còn các lỗi mức moderate trong `typescript-eslint` (có từ FS1).

## Sign-off
- Người duyệt: người dùng (PhucTH) | Ngày: 2026-11-16 | Ghi chú: Duyệt; nút hero trang chủ khi đã đăng nhập tạm để nguyên
