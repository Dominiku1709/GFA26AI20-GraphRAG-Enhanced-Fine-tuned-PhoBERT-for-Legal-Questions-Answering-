# frontend/

SPA React + Vite + TypeScript của LegalQA. Đặc tả: `docs/PRD_FRONTEND.md`. API: `contract/openapi.yaml` (v2.0.0, nguồn chuẩn). Nhật ký các phiên: `docs/logs/frontend/`.

> **Trạng thái: FS1 giai đoạn A (trang dummy).** Các trang đang đọc dữ liệu tĩnh trong `src/dummy/` (lấy từ `contract/examples/` và corpus), chưa gọi API, chưa có đăng nhập thật. `src/dummy/` sẽ được thay dần bằng dữ liệu thật ở FS2–FS6 rồi xoá.

## Chạy

```bash
npm install
npm run dev        # http://localhost:5173
```

Cần Node ≥ 22 (đã thử với 24.11.1).

| Lệnh                | Việc                                                                                  |
| ------------------- | ------------------------------------------------------------------------------------- |
| `npm run dev`       | Dev server (proxy `/api` → `VITE_PROXY_TARGET`, mặc định `http://localhost:8000`)     |
| `npm run build`     | Typecheck + build vào `dist/`                                                         |
| `npm run lint`      | ESLint                                                                                |
| `npm run format`    | Prettier                                                                              |
| `npm run typecheck` | `tsc -b`                                                                              |
| `npm run gen:api`   | Sinh `src/api/schema.d.ts` từ `../contract/openapi.yaml` (không sửa tay file sinh ra) |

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
