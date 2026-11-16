# frontend/

SPA React + Vite + TypeScript của LegalQA. Đặc tả: `docs/PRD_FRONTEND.md`. API: `contract/openapi.yaml` (v2.0.0, nguồn chuẩn). Nhật ký các phiên: `docs/logs/frontend/`.

> **Trạng thái: FS2 xong (đăng nhập thật).** Đăng ký / đăng nhập / đăng xuất gọi API (`src/api/client.ts`), `/chat` và `/documents` cần đăng nhập. Nội dung trang chat và tra cứu vẫn là dữ liệu tĩnh trong `src/dummy/`, sẽ được thay ở FS3–FS6 rồi xoá.

## Chạy

```bash
npm install
npm run dev        # http://localhost:5173
```

Cần Node ≥ 22 (đã thử với 24.11.1).

| Lệnh                      | Việc                                                                                                                          |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `npm run dev`             | Dev server (proxy `/api` → `VITE_PROXY_TARGET`, mặc định `http://localhost:8000`)                                             |
| `npm run build`           | Typecheck + build vào `dist/`                                                                                                 |
| `npm run lint`            | ESLint                                                                                                                        |
| `npm run format`          | Prettier                                                                                                                      |
| `npm run typecheck`       | `tsc -b`                                                                                                                      |
| `npm run gen:api`         | Sinh `src/api/schema.d.ts` từ `../contract/openapi.yaml` (không sửa tay file sinh ra)                                         |
| `npm run dev:mock`        | Dev server, mọi request `/api/v1` do MSW trả lời ngay trong trình duyệt (không cần backend)                                   |
| `npm run gen:mock-corpus` | Dựng `src/mocks/fixtures/corpus.json` từ `../data/corpus` (không commit). Không chạy thì mock chỉ có `unit.json` của contract |
| `npm run test`            | Vitest                                                                                                                        |
| `npm run test:e2e`        | Playwright trên `dev:mock` (cổng 5174, tự bật server); lần đầu trên máy mới: `npx playwright install chromium`                |
| `npm run check:no-msw`    | Sau `build`: báo lỗi nếu `dist/` lẫn MSW                                                                                      |

## Các trang dummy

Giao diện "Thư viện luật" (PRD_FRONTEND 1.2, mục 8). Mockup tham chiếu: `docs/design/LegalQA-ThuVienLuat/`.

| Đường dẫn                                                                    | Màn                                                                                    |
| ---------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| `/`                                                                          | Trang chủ công khai (kệ sách, 3 thẻ, 5 Chương, phạm vi văn bản)                        |
| `/login`, `/register`                                                        | Đăng nhập, Đăng ký (bấm nút là vào `/chat`)                                            |
| `/chat`                                                                      | Cuộc trò chuyện mới (bấm câu hỏi mẫu → mở hội thoại ví dụ)                             |
| `/chat/1668b312-14e6-58ec-ae77-627f28a85419`                                 | Câu trả lời đã kiểm tra, có thẻ căn cứ GraphRAG màu teal                               |
| `/chat/9636df1f-240d-58b4-9fef-f3a162dc047f`                                 | Trích nguyên văn (fallback); bấm "Chi tiết kỹ thuật" để mở panel                       |
| `/chat/00000000-0000-4000-8000-000000000001`                                 | Các trạng thái còn lại: trả lời một phần, từ chối, LLM không sẵn sàng, lỗi, đang xử lý |
| `/documents`, `/documents/ND332_2026`, `/documents/ND332_2026/ND332_2026.D9` | Tra cứu: danh sách, mục lục, đọc Điều 9                                                |

Đổi theme Sáng / Tối / Theo hệ thống ở nút pill trên thanh đầu trang (trong app) hoặc nút tròn ở trang chủ / đăng nhập.

## Mock API (MSW)

`npm run gen:mock-corpus` một lần, rồi `npm run dev:mock`. Mã mock nằm hết trong `src/mocks/` (PRD_FRONTEND 10.9):

- Dữ liệu lưu ở `localStorage["lqa.mockdb"]`: tài khoản, hội thoại, tin nhắn, đánh giá. Reload vẫn còn. Muốn xoá thì bấm "Xoá dữ liệu mock" trong bảng kịch bản.
- **Kịch bản trả lời**: nút bình thí nghiệm ở góc trái dưới, hoặc thêm `?scenario=<tên>` vào URL. Có 12 kịch bản: `answered`, `fallback`, `refused`, `partial_refusal`, `llm_unavailable`, `failed`, `busy`, `rate_limited`, `not_ready`, `queued`, `drop`, `random`.
- `localStorage["lqa.mockNoDelay"] = "1"` bỏ độ trễ giả (E2E dùng cách này).
- Admin mock: tài khoản `admin` / `admin`.
- Thử từ console trình duyệt: `await (await fetch("/api/v1/meta")).json()`.
