# frontend/

SPA React + Vite + TypeScript của LegalQA. Đặc tả: `docs/PRD_FRONTEND.md`. API: `contract/openapi.yaml` (v2.0.0, nguồn chuẩn). Nhật ký các phiên: `docs/logs/frontend/`.

> **Trạng thái: FS7.** Mọi màn đọc API thật (đăng nhập, hỏi đáp qua SSE, căn cứ, đánh giá, panel kỹ thuật, tra cứu văn bản). Chạy được với mock trong trình duyệt (MSW), với backend chế độ mock, hoặc với backend thật. Chưa có: chế độ phân tích tình huống (FS6b), giao diện admin (FS8).

## Cài đặt

Cần Node ≥ 22 (đã thử với 24.11 và 24.22). Lần đầu:

```bash
cd frontend
npm install
npx playwright install chromium   # chỉ khi chạy E2E
```

## Ba cách chạy

| Muốn                                                      | Lệnh                                                        | Mở                    |
| --------------------------------------------------------- | ----------------------------------------------------------- | --------------------- |
| Không cần backend (mock trong trình duyệt)                | `npm run gen:mock-corpus` (một lần) rồi `npm run dev:mock`  | http://localhost:5173 |
| Với backend đang chạy ở `localhost:8000` (mock hoặc thật) | `npm run dev`                                               | http://localhost:5173 |
| Demo trong Docker (web + API)                             | ở thư mục gốc: `docker compose --profile app up -d --build` | http://localhost:8080 |

- `npm run dev` chuyển `/api` sang `VITE_PROXY_TARGET` (mặc định `http://localhost:8000`; muốn đổi thì chép `frontend/.env.example` thành `frontend/.env` rồi sửa). Cách bật backend: `README.md` ở thư mục gốc.
- Bản Docker: `frontend/Dockerfile` build app rồi chép sang nginx. `frontend/nginx.conf` phục vụ app và chuyển `/api/` sang service `api`, tắt bộ đệm để các bước xử lý hiện đúng lúc. Đổi cổng bằng `WEB_PORT` trong `.env` ở thư mục gốc. Service `api` cần PostgreSQL, Neo4j, Redis trong cùng compose (mật khẩu đặt trong `.env`).

## Mock trong trình duyệt (MSW)

Mã mock nằm hết trong `src/mocks/` (PRD_FRONTEND 10.9). Bản build (`npm run build`) không chứa mock; `npm run check:no-msw` kiểm điều này.

- Dữ liệu lưu ở `localStorage["lqa.mockdb"]`: tài khoản, hội thoại, tin nhắn, đánh giá. Tải lại trang vẫn còn. Muốn xoá thì bấm "Xoá dữ liệu mock" trong bảng kịch bản.
- **Chọn kịch bản trả lời**: bấm nút bình thí nghiệm ở góc trái dưới, hoặc thêm `?scenario=<tên>` vào URL. Có 12 kịch bản: `answered`, `fallback`, `refused`, `partial_refusal`, `llm_unavailable`, `failed`, `busy`, `rate_limited`, `not_ready`, `queued`, `drop`, `random`.
- `localStorage["lqa.mockNoDelay"] = "1"` bỏ độ trễ giả (E2E dùng cách này).
- Admin mock: tài khoản `admin` / `admin`.
- Không chạy `gen:mock-corpus` thì mock chỉ có 1 unit của contract: link "Xem toàn văn Điều" và trang đọc Điều sẽ thiếu.

Với backend chế độ mock, chọn kịch bản bằng header `X-Mock-Scenario` hoặc biến `MOCK_SCENARIO` (xem README gốc). Backend không có `rate_limited`, `not_ready`, `drop`.

## Đổi tên thương hiệu

Sửa 2 hằng số trong `src/components/brand/brand.ts` (`BRAND_NAME`, `BRAND_TAGLINE`) và thẻ `<title>` trong `index.html`.

## Lệnh

| Lệnh                                                    | Việc                                                                                                                       |
| ------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `npm run dev` / `npm run dev:mock`                      | Dev server (xem trên)                                                                                                      |
| `npm run build`                                         | Typecheck + build vào `dist/`                                                                                              |
| `npm run lint` / `npm run format` / `npm run typecheck` | ESLint / Prettier / `tsc -b`                                                                                               |
| `npm run test`                                          | Unit test (Vitest)                                                                                                         |
| `npm run test:e2e`                                      | E2E (Playwright) với MSW, 3 khổ 390 / 1024 / 1440; tự bật server ở cổng 5174                                               |
| `npm run test:e2e:backend`                              | Cùng bộ E2E với backend chế độ mock: tự bật backend (cổng 8010, cần `uv`) và `npm run dev`. Kịch bản chỉ MSW có thì bỏ qua |
| `npm run gen:api`                                       | Sinh `src/api/schema.d.ts` từ `../contract/openapi.yaml` (không sửa tay file sinh ra)                                      |
| `npm run gen:mock-corpus`                               | Dựng `src/mocks/fixtures/corpus.json` từ `../data/corpus` (không commit)                                                   |
| `npm run check:no-msw`                                  | Sau `build`: báo lỗi nếu `dist/` lẫn MSW                                                                                   |
| `npm run check:csp`                                     | Sau `build`: báo lỗi nếu CSP trong `nginx.conf` không khớp script theme trong `index.html`                                 |

Thêm tham số cho Playwright sau `--`, ví dụ `npm run test:e2e -- --project=1440 -g E3`.

## Xử lý sự cố

| Hiện tượng                                                           | Cách xử lý                                                                                                           |
| -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `npm run dev` báo lỗi proxy, trang không tải được dữ liệu            | Backend chưa chạy hoặc khác cổng: bật backend, hoặc sửa `VITE_PROXY_TARGET`                                          |
| Muốn thử mà không có backend                                         | Dùng `npm run dev:mock`                                                                                              |
| Trong mock, link "Xem toàn văn Điều" không hiện                      | Chạy `npm run gen:mock-corpus` rồi tải lại trang                                                                     |
| Dữ liệu mock lộn xộn sau nhiều lần thử                               | Bảng kịch bản ⇒ "Xoá dữ liệu mock", hoặc xoá `localStorage["lqa.mockdb"]`                                            |
| E2E báo "port 5174 is already used"                                  | Tắt dev server cũ đang dùng cổng 5174                                                                                |
| `test:e2e:backend` không bật được backend                            | Cài `uv`, chạy `uv sync` trong `backend/` một lần; cổng 8010 phải trống                                              |
| Bản Docker: các bước xử lý không hiện, câu trả lời về một lần ở cuối | Có proxy khác đứng trước đang dồn bộ đệm: tắt buffering ở proxy đó (`nginx.conf` đã tắt)                             |
| Bản Docker: theme không đổi, console báo lỗi CSP                     | `index.html` đã đổi script theme: chạy `npm run build && npm run check:csp`, chép mã `sha256-…` mới vào `nginx.conf` |
| "Phiên đăng nhập đã hết hạn"                                         | Token hết hạn hoặc backend đã khởi động lại (backend mock giữ dữ liệu trong bộ nhớ): đăng nhập lại                   |
