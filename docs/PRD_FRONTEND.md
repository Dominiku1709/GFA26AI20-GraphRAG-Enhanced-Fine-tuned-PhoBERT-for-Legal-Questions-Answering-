# PRD — GraphRAG-PhoBERT-LegalQA App · Frontend

| Mục | Giá trị |
|---|---|
| Phiên bản | 1.8 (1.3: chế độ **"Phân tích tình huống"**; 1.4: FD27 hiệu ứng gõ chữ; 1.5: **tệp đính kèm** cho "Kiểm tra văn bản"; 1.6: **trình xem chữ của tệp**; 1.7: **kết quả kiểm tra văn bản**; 1.8: **font Be Vietnam Pro, chữ đậm màu hơn, thẻ căn cứ hiện lần lượt** — xem phụ lục D) |
| Ngày | 2026-12-21 (1.7: 2026-12-21, 1.6: 2026-12-16, 1.5: 2026-12-15, 1.4: 2026-11-21, 1.3: 2026-11-11, 1.2: 2026-11-07) |
| Trạng thái | Sẵn sàng FS0. FS1–FS6 và **FS6b** (chế độ tình huống) chạy hoàn toàn bằng MSW, **không cần backend**. FS7 ghép nối với backend |
| Phạm vi tài liệu | Phần `frontend/` của repo `graphrag-phobert-legalqa-app`. Backend có đặc tả riêng (`docs/PRD.md`) |
| Đặt file tại | `docs/PRD_FRONTEND.md` · log phiên frontend: `docs/logs/frontend/` |
| Thứ tự ưu tiên khi mâu thuẫn | `contract/openapi.yaml` (API) → `docs/PRD.md` phụ lục B (chỉ phần chế độ tình huống) → tài liệu này → `CLAUDE.md` (quy trình làm việc) |
| Tài liệu liên quan | `docs/PRD.md` (backend) v2.1: mục 8.7 (engine tình huống), phụ lục B (contract v2.1.0); phụ lục E (tệp đính kèm, contract v2.3.0) — phần đính kèm làm trên nhánh `feat/attachments` |
| Nguồn thiết kế | Canvas "LegalQA Mockup", trang **"Thư viện luật (bản chốt)"** và **"Thư viện luật — tối"** (8 màn × 2 theme); bản HTML tĩnh + ảnh chụp: `docs/design/LegalQA-ThuVienLuat/` (`sang/`, `toi/`). Các trang canvas khác (Sáng/Tối cũ, Phong cách, Bảng màu, Đỏ đô — phong cách) là phương án đã loại, **không dùng**. Mọi giá trị cần cho code đã chép vào mục 8 và 9, Claude Code **không cần mở canvas** |
| Người đọc | Claude Code + nhóm phát triển |

> Mọi phiên phải đọc `CLAUDE.md`, mục 4, mục 13 và `contract/API_CONTRACT.md` trước khi viết code. Frontend **không gọi API ngoài contract**, không tự thêm endpoint, không tự đổi tên trường.

---

## 1. Sản phẩm

Ứng dụng web một trang (SPA) để người dùng đăng nhập, hỏi đáp về **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15**, **Luật An ninh mạng 116/2025/QH15** và các văn bản hướng dẫn (corpus cố định, mốc 13/09/2026), xem căn cứ pháp lý của từng câu trả lời và tra cứu nguyên văn văn bản. Bố cục tham khảo trang AI Luật (sidebar điều hướng trái, khung chat giữa, lịch sử bên phải) nhưng **dùng thương hiệu riêng**, không dùng tên, logo, màu của AI Luật / LuatVietnam. Phong cách hình ảnh: **"Thư viện luật"** — nền giấy, chữ serif, khung viền vàng kép, sidebar màu da bọc sách, màu chính **đỏ đô** (FD19).

Điểm khác biệt phải nổi bật khi demo trước hội đồng:
- Mỗi câu trả lời có **thẻ căn cứ**; đoạn do **GraphRAG** kéo vào được tô **màu teal (xanh mòng két)** kèm lý do ("Được khoản 4 Điều 12 NĐ 332/2026 dẫn chiếu tới") → minh hoạ RQ2.
- **Panel chi tiết kỹ thuật**: ngữ cảnh đưa cho LLM, bản nháp đầu bị loại vì lỗi kiểm tra trích dẫn (E/W), token, thời gian → minh hoạ RQ3 và trả lời câu hỏi "làm sao biết hệ thống không bịa".
- **Thẻ IRAC** (chế độ phân tích tình huống, thử nghiệm): đối chiếu **từng tình tiết** của vụ việc với **từng điều kiện** của quy định, mỗi dòng có đánh giá Đáp ứng / Không đáp ứng / Chưa rõ và chip căn cứ.

**Chế độ phân tích tình huống (thử nghiệm)** — FD21–FD26. Mặc định app ở chế độ **"Tra cứu"** (như v1.2). Người dùng **tự bật** "Phân tích tình huống" bằng công tắc ở composer rồi kể một vụ việc. Backend trích tình tiết (chỉ các trường có tập giá trị đóng), tìm điều luật theo từng vấn đề, phân tích theo khung **IRAC** (Issue – Rule – Application – Conclusion: Vấn đề – Quy định – Áp dụng – Kết luận), kiểm tra định dạng + trích dẫn, rồi trả khối dữ liệu có cấu trúc `case_analysis`. Frontend vẽ thẻ IRAC **từ khối này**, không phân tích `content`. Tính năng chưa được đánh giá định lượng ⇒ mọi chỗ hiển thị có nhãn **"Thử nghiệm"**. Câu tình huống chậm hơn (ước 30–60 giây, **chưa đo**), gọi LLM tối đa 3 lần, rate limit riêng 3 câu/phút. Backend có thể tắt tính năng (`/meta.case_analysis.enabled = false`) ⇒ frontend ẩn công tắc. Không có chế độ tự động nhận diện tình huống.

### 1.1 Mục tiêu
| ID | Mục tiêu | Đo bằng |
|---|---|---|
| FG1 | Gọi API đúng `contract/openapi.yaml` v2.1.0 (FS1–FS6 chạy được với v2.0.0; FS6b cần v2.1.0); type sinh tự động | `npm run gen:api` không tạo diff; `tsc --noEmit` pass |
| FG2 | Đủ 8 màn theo mockup (gồm trang chủ công khai); chạy với MSW (FS1–FS6b), sau đó với backend `QA_MODE=mock` và backend thật (FS7) **không sửa code ngoài cấu hình** | E2E Playwright pass mọi kịch bản ở cả MSW và backend mock |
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
| FUC0 | Khách chưa đăng nhập mở trang chủ `/`: xem giới thiệu, cách hoạt động, 12 văn bản hỗ trợ; bấm "Đăng ký sử dụng" / "Đăng nhập" |
| FUC1 | Đăng ký bằng tên đăng nhập + mật khẩu; đăng nhập, có "Ghi nhớ đăng nhập"; đăng xuất |
| FUC2 | Mở cuộc trò chuyện mới, chọn câu hỏi mẫu hoặc tự nhập, gửi |
| FUC3 | Thấy tiến trình: xếp hàng (vị trí + ETA) → phân tích → tìm điều luật → mở rộng đồ thị → soạn → kiểm tra trích dẫn (→ soạn lại → trích nguyên văn) |
| FUC4 | Đọc câu trả lời; bấm chip trích dẫn để tới thẻ căn cứ; mở toàn văn Điều trong trang tra cứu |
| FUC5 | Đánh giá 👍 / 👎 (kèm ghi chú tuỳ chọn), bỏ đánh giá; sao chép câu trả lời |
| FUC6 | Xem, đổi tên, xoá hội thoại; cuộn lên để tải tin nhắn cũ |
| FUC7 | Chọn bộ sinh "Mô hình ngôn ngữ" / "Trích nguyên văn" |
| FUC8 | Mở panel chi tiết kỹ thuật cho một câu trả lời bất kỳ |
| FUC9 | Duyệt 16 văn bản, đọc mục lục và nguyên văn từng Điều |
| FUC10 | Chuyển Sáng / Tối / Theo hệ thống ở mọi màn, kể cả trang chủ và trang đăng nhập |
| FUC11 | Bật "Phân tích tình huống", kể vụ việc, đọc thẻ IRAC (vấn đề, quy định, đối chiếu tình tiết – điều kiện, kết luận, câu cần hỏi thêm) |

---

## 2. Phạm vi

### 2.1 Trong phạm vi
- 8 màn: Trang chủ (công khai), Đăng nhập, Đăng ký, Cuộc trò chuyện mới, Hội thoại (gồm mọi trạng thái câu trả lời), Panel chi tiết kỹ thuật, Tra cứu văn bản, trang 404.
- Theme Sáng / Tối / Hệ thống.
- Chế độ phân tích tình huống (thử nghiệm): công tắc chế độ, thẻ IRAC, phần tình huống trong panel kỹ thuật (FS6b).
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
| Stream từng token câu trả lời | Contract D13: chỉ gửi câu trả lời sau khi kiểm tra trích dẫn. Hiệu ứng gõ chữ **sau** kiểm tra: FD27 |
| Huỷ câu hỏi đang xử lý | Contract không có endpoint huỷ; server luôn chạy xong |
| Xoá tài khoản, đổi mật khẩu | Không có trong contract v2.1.0 |
| Chế độ tự động nhận diện tình huống (`auto`) | Backend không hỗ trợ (PRD backend D23: bộ định tuyến regex nhầm 24%) |
| Đổi LLM khi đang chạy (pilot) | Backend không hỗ trợ (D26) |
| Hiển thị số liệu chất lượng của chế độ tình huống | Chưa có đánh giá |

---

## 3. Đầu vào và phụ thuộc

| Đầu vào | Vị trí | Cần từ | Cách kiểm |
|---|---|---|---|
| API contract **v2.0.0** (FS1–FS6) / **v2.1.0** (FS6b) | `contract/openapi.yaml`, `contract/API_CONTRACT.md`, `contract/examples/` | FS1 / FS6b | `info.version`; `python contract/validate_examples.py .` pass |
| Ví dụ chế độ tình huống | `contract/examples/assistant_message_case_fallback.json`, `assistant_message_case_out_of_scope.json` (bắt buộc); `assistant_message_case_answered.json` + `sse_case_answered.txt` (**chỉ** từ lần chạy thật S5 với Ollama thật) | FS6b | file tồn tại; thiếu `case_answered` ⇒ MSW dùng `case_fallback` thay (10.9.4) |
| Corpus (để mock trang tra cứu) | `data/corpus/units.jsonl`, `data/corpus/documents.json` | FS6 | file tồn tại; thiếu ⇒ mock chỉ dùng `unit.json`, `documents.json` trong `contract/examples/` (10.9.5) |
| Backend chạy `QA_MODE=mock` có auth (contract v2.0.0) | `uv run uvicorn app.main:app` ở `backend/` | **FS7** | `GET /api/v1/health` trả 200; đăng ký + đăng nhập được |
| Backend thật (Postgres, Neo4j, Redis, Ollama) | máy demo | FS7 (chạy tay) | `/health` → `ok` |
| Bảng màu, kích thước, nội dung màn hình | mục 8, 9 của tài liệu này | FS1 | — |

- Contract còn ở v1.1.0 ⇒ làm **FS0** trước (phụ lục A). FS0 đã có người làm ⇒ bỏ qua, chỉ kiểm version.
- Tới FS6b mà contract mới là v2.0.0 ⇒ việc 6b.1 làm **C1 của backend** (áp dụng **đúng** `docs/PRD.md` phụ lục B, như tiền lệ FS0), ghi SESSION_LOG để nhánh backend bỏ qua C1. Contract < 2.0.0 ⇒ **dừng, báo nhóm**.
- **Tuyệt đối không viết tay** `assistant_message_case_answered.json` hay câu trả lời IRAC giả làm kết quả "answered".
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
| FD11 | Font tự host bằng `@fontsource` (Cormorant Garamond, Be Vietnam Pro, IBM Plex Mono — cả ba có bộ ký tự tiếng Việt; Be Vietnam Pro thay EB Garamond từ 1.8, FD33), không gọi Google Fonts lúc chạy | Máy demo có thể offline |
| FD12 | Dev: Vite proxy `/api` → `http://localhost:8000`. Demo: nginx phục vụ bản build và proxy `/api` (tắt buffering cho SSE) | Không vướng CORS; SSE không bị giữ |
| FD13 | Chỉ tiếng Việt; ngày `dd/MM/yyyy`, số kiểu Việt (`2.459`, `10,7`), múi giờ `Asia/Ho_Chi_Minh` | Người dùng Việt |
| FD14 | Rẽ nhánh theo `error.code`, **không** theo `message` | Contract 4.7 |
| FD15 | Thương hiệu tạm **"LegalQA"**, logo 3 nút đồ thị trong ô đỏ đô viền vàng (mục 8.5); đổi tên chỉ sửa một hằng số | Chưa chốt tên |
| FD16 | npm làm package manager; Node LTS hiện hành (≥ 22) | Có sẵn trên Windows |
| FD17 | **Mock bằng MSW** (Mock Service Worker) trong trình duyệt, bật bằng `VITE_API_MOCK=msw`; dữ liệu lấy từ `contract/examples/` và corpus; SSE mock bằng `ReadableStream` | Làm giao diện trước khi có backend; app gọi `/api/v1` như thật nên không phải sửa code khi ghép |
| FD18 | Mã MSW nạp bằng `import()` động **chỉ khi** `VITE_API_MOCK === "msw"`; bản build demo không chứa MSW (CI kiểm) | Không lẫn mock vào sản phẩm |
| FD19 | Phong cách **"Thư viện luật"**, màu chính đỏ đô `#7A1F2B`, màu đồ thị teal; token mục 8.1, chữ mục 8.2 (chốt 07/11/2026) | Nhóm + thầy chọn sau khi so 5 phong cách × 5 tông màu; gắn với chủ đề luật, không "giống AI" |
| FD20 | `/` là **trang chủ công khai** (giới thiệu đồ án); khu hỏi đáp chuyển sang `/chat`, hội thoại `/chat/:conversationId` | Hội đồng / người xem mở link là thấy giới thiệu trước khi đăng nhập |
| FD21 | Công tắc chế độ ở composer: **"Tra cứu"** (mặc định) / **"Phân tích tình huống"** + nhãn "Thử nghiệm". Lưu ở store `prefs` trường `mode` nhưng **không persist** (loại khỏi `partialize` của middleware `persist`): mỗi lần tải trang lại về "Tra cứu" | Tính năng thử nghiệm, chậm; tránh người dùng quên đang bật |
| FD22 | Thẻ IRAC dựng từ `case_analysis` (dữ liệu có cấu trúc). **Không** phân tích `content` để dựng IRAC; không render markdown/HTML (FD6 vẫn áp dụng). `content` chỉ dùng cho nút "Sao chép" và làm phương án hiển thị khi `case_analysis = null` | Contract D27 backend: `content` là văn bản thuần; parse lại dễ lệch |
| FD23 | Mọi hiển thị của chế độ tình huống có nhãn **"Thử nghiệm"** và dòng "Tính năng mở rộng, chưa được đánh giá định lượng. Không thay thế tư vấn pháp lý." | Chưa đánh giá; tránh người dùng coi nhãn kết luận là tư vấn pháp lý |
| FD24 | `/meta.case_analysis.enabled = false` (hoặc `/meta` chưa tải xong) ⇒ ẩn công tắc và 2 thẻ câu hỏi mẫu tình huống. Nhận `MODE_UNAVAILABLE` (409) ⇒ đưa công tắc về "Tra cứu", toast "Chế độ phân tích tình huống đang tạm tắt.", `refetch` `/meta` | Backend tắt nhanh được khi demo có sự cố (D30) |
| FD25 | Giới hạn chờ khôi phục khi rớt mạng (thay "tối đa 3 phút"): `(mode = case_analysis ? 300 : 180) + eta_seconds cuối cùng nhận được` (giây) | Câu tình huống chậm gấp 2–3 lần; có thể phải xếp hàng |
| FD26 | `GeneratorToggle` vẫn áp dụng ở chế độ tình huống. Chọn "Trích nguyên văn" (`extractive`) ⇒ backend không gọi LLM và luôn trả **khung đối chiếu** (nhãn `no_conclusion`) | PRD backend 8.7.4: `llm = None` ⇒ khung dự phòng |
| FD27 | Câu trả lời **vừa nhận** (thấy ở trạng thái `pending`, hoặc vừa về qua SSE) hiện dần **từng chữ** như ChatGPT: 70 ms/chữ (khoảng 14 chữ/giây), tối đa 12 giây cả câu; bấm vào câu trả lời ⇒ hiện hết ngay. Đang gõ: `aria-busy`, chưa hiện câu miễn trừ, thẻ căn cứ và thanh 👍/👎. Lịch sử mở lại và `prefers-reduced-motion` ⇒ hiện ngay toàn bộ. Đây **không** phải stream token (2.2, D13): câu trả lời đã qua kiểm tra trích dẫn rồi mới gõ ra | Người dùng muốn cảm giác "đang viết" (2026-11-21) mà không lộ bản nháp chưa kiểm chứng |
| FD28 | `ModeToggle` có tối đa 3 lựa chọn: "Tra cứu" · "Phân tích tình huống" · **"Kiểm tra văn bản"** (`doc_check`); mỗi lựa chọn ẩn theo `/meta` (FD24). Nút 📎 chỉ hiện khi **cả** `/meta.attachments.enabled` **và** `/meta.doc_check.enabled` là `true` (chặt hơn PRD backend E.9) | Tệp chỉ dùng được ở `doc_check` (contract quy tắc 23); 📎 mà không có chế độ nhận tệp là vô dụng |
| FD29 | Ở trang mới `/chat`, tệp đầu tiên **tạo hội thoại** (`POST /conversations`) rồi mới tải lên; nội dung đang gõ theo sang `/chat/:id` | Endpoint tải tệp cần `conversation_id` |
| FD30 | Khay tệp chỉ ở bộ nhớ (`stores/attachments.ts`, không persist): tải lại trang ⇒ khay trống. Tệp vẫn ở server tới khi hết hạn; số "{n}/{max_per_conversation} tệp" lấy từ `GET …/attachments` | Không lưu gì ngoài token và tuỳ chọn ở trình duyệt (11.3) |
| FD31 | Lỗi `ATTACHMENT_*` khi gửi câu hỏi hiện dưới composer (như `INPUT_*`) và khay được kiểm lại (tệp hết hạn ⇒ thẻ xám). Bong bóng lỗi kiểu chatbot **làm sau** | Người dùng chốt 2026-12-15 |
| FD32 | Kéo-thả và dán ảnh (AT9) **không làm** ở FDK1; chỉ chọn tệp bằng 📎 | Người dùng chốt 2026-12-15 |
| FD33 | Chữ nội dung dùng **Be Vietnam Pro** (font không chân, thiết kế cho tiếng Việt); tiêu đề, tên "LegalQA" và tên căn cứ giữ Cormorant Garamond; `--fg`, `--fg-2`, `--fg-muted` đậm màu hơn (8.1) | Người dùng thấy EB Garamond nhiều chân, khó đọc trên màn hình (2026-12-21) |
| FD34 | Thẻ căn cứ của câu trả lời **vừa gõ xong** (FD27) mờ dần lên **lần lượt**, cách nhau 200 ms, mỗi thẻ 300 ms; chỗ của thẻ giữ sẵn nên phần dưới không nhảy. Lịch sử mở lại, `prefers-reduced-motion`, thẻ tình huống và thẻ kiểm tra văn bản ⇒ hiện ngay | Người dùng muốn các căn cứ "nhảy ra từ từ" thay vì hiện cùng lúc (2026-12-21) |

---

## 5. Kiến trúc

### 5.1 Tổng quan
```
Trình duyệt
 └─ React SPA (frontend/)
     ├─ Router ─┬─ HomePage (/, công khai) · LoginPage · RegisterPage
     │          └─ RequireAuth ─ AppShell(LeftNav | <Outlet> | RightPanel)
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
 → (chưa có hội thoại) POST /conversations → navigate /chat/:id (replace)
 → thêm tin nhắn user tạm (id tạm) + bong bóng assistant "pending"
 → POST /conversations/:id/messages  {content, generator, mode, debug}  Accept: text/event-stream
     4xx/503 trước khi mở stream → xoá tin tạm, hiện lỗi theo error.code (10.6)
     message.created → thay tin tạm bằng user_message (đã che PII), lưu assistant_message_id
     status*         → cập nhật stage / queue_position / eta_seconds (chế độ tình huống có thêm stage extracting_facts)
     answer          → ghi AssistantMessage vào cache TanStack Query
     done            → kết thúc phiên; invalidate danh sách hội thoại (tiêu đề, thứ tự)
     error           → bong bóng "failed" + nút Thử lại
     rớt mạng        → có assistant_message_id ? poll 2 s/lần, tối đa theo FD25 : tải lại lịch sử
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
| Font | `@fontsource/cormorant-garamond` (500, 600, 700, 500-italic), `@fontsource/be-vietnam-pro` (400, 500, 600, 700, 400-italic), `@fontsource/ibm-plex-mono` (400, 500) |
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
    │   ├── prefs.ts              # generator, debugMode (persist localStorage["lqa.prefs"]); mode (KHÔNG persist, FD21)
    │   └── streams.ts            # phiên SSE theo conversationId
    ├── styles/
    │   ├── tokens.css            # :root + .dark (8.1)
    │   └── index.css             # @import tailwind, @custom-variant dark, @theme inline
    ├── components/
    │   ├── ui/                   # shadcn: button, input, label, dialog, dropdown-menu, sheet, tooltip, textarea, checkbox, toggle-group, skeleton, sonner
    │   ├── layout/               # AppShell, LeftNav, RightPanel, TopBar, MobileNav
    │   ├── brand/                # Logo, BRAND_NAME, Ornament (đường phân cách hình thoi, 8.2)
    │   └── theme/                # ThemeToggle, ThemeMenu
    ├── features/
    │   ├── home/                 # HomePage, HomeHeader, BookShelf, CapabilityCards, StepsSection, ScopeSection, content.ts (9.11)
    │   ├── auth/                 # LoginPage, RegisterPage, api.ts, schemas.ts
    │   ├── conversations/        # HistorySidebar, ConversationItem, RenameDialog, DeleteDialog, api.ts
    │   ├── chat/                 # NewChatPage, ConversationPage, MessageList, UserBubble, AssistantMessage,
    │   │                         # StageProgress, Composer, GeneratorToggle, CitationChip, CitationCard,
    │   │                         # AnswerContent, StatusBadge, SystemWarningBanner, FeedbackBar, api.ts
    │   │                         # components/ModeToggle, CaseAnalysisCard, CaseFactsSummary, ApplicationTable,
    │   │                         #   CaseLabelBadge, VerdictBadge (9.5.5, 9.6)
    │   ├── debug/                # DebugPanel, ContextList, IssueList, StatTiles, CaseCheckSection (9.8), api.ts
    │   ├── documents/            # DocumentsPage, DocumentList, OutlineTree, UnitReader, api.ts
    │   └── system/               # HealthPill, useMeta, NotFoundPage
    ├── lib/
    │   ├── citations.ts          # parseCitations (10.5)
    │   ├── format.ts             # ngày, số, thời gian
    │   ├── labels.ts             # nhãn tiếng Việt cho enum (phụ lục B)
    │   ├── caseLabels.ts         # nhãn tiếng Việt cho enum chế độ tình huống (phụ lục B.2)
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
Chép **đúng** giá trị dưới đây. Component chỉ dùng tên token (class Tailwind sinh từ `@theme inline`), **không** viết mã hex trong component. Tỉ lệ tương phản ghi trong ngoặc là tỉ lệ đã tính cho cặp chữ/nền chính (chuẩn WCAG AA: ≥ 4,5:1 với chữ < 24 px).

**Nền và chữ**
| Token | Vai trò | Sáng | Tối |
|---|---|---|---|
| `--bg` | nền khung chat, nền trang trong app | `#FBF7EE` | `#1C1114` |
| `--bg-2` | nền "giấy da": trang đăng nhập/đăng ký, trang chủ, vùng đọc văn bản | `#F4EDE0` | `#140A0C` |
| `--surface` | thẻ, composer, ô nhập, trang Điều luật | `#FFFDF8` | `#251719` |
| `--surface-2` | cột phải (lịch sử, panel kỹ thuật), cột danh sách văn bản, khối "Cách hoạt động" ở trang chủ | `#F1E8D8` | `#201316` |
| `--surface-3` | bong bóng người dùng, nhãn trung tính ("Trích nguyên văn") | `#EFE5D3` | `#2E1E1C` |
| `--border` | viền thường, đường kẻ | `#D9C9A8` | `#45322B` |
| `--input-border` | viền ô nhập | `#B9A684` | `#5C4838` |
| `--gold` | viền khung kép, đường trang trí, viền composer | `#B08A3E` | `#7D6332` |
| `--gold-strong` | nhãn chữ hoa nhỏ ("LUẬT", "VĂN BẢN HƯỚNG DẪN") trên `--surface-2` | `#74561F` (5,6:1) | `#C2A15A` (7,3:1) |
| `--fg` | chữ chính | `#1A100C` (17,5:1) | `#F8F0E4` (16,3:1) |
| `--fg-2` | chữ phụ đậm (đoạn trích, mô tả) | `#2A1A14` (15,6:1) | `#E8DCCB` (13,6:1) |
| `--fg-muted` | chú thích, ngày, meta (thường in nghiêng) | `#4A3A30` (10,1:1) | `#CDBBA9` (9,9:1) |
| `--placeholder` | placeholder | `#7A665A` (5,3:1) | `#9C887A` (5,1:1) |

**Màu nhấn**
| Token | Vai trò | Sáng | Tối |
|---|---|---|---|
| `--accent` | link, chữ nhấn, chip "tìm trực tiếp", số thứ tự căn cứ | `#7A1F2B` (9,5:1) | `#E8A6AE` (9,2:1) |
| `--accent-hover` | hover link | `#5C1520` | `#F4C3C9` |
| `--accent-solid` | nền nút chính, logo, avatar, nút "Cuộc trò chuyện mới" | `#7A1F2B` | `#7A1F2B` |
| `--accent-solid-fg` | chữ trên `--accent-solid` | `#FBF7EE` (9,5:1) | `#FBF7EE` |
| `--accent-soft` | nền chip / khoản được trích trực tiếp | `#F3E4E2` | `#3A1A20` |
| `--accent-border` | viền khoản được trích trực tiếp | `#D9B3B3` | `#6A3540` |
| `--graph` | **chỉ GraphRAG**: chữ, icon, viền trên thẻ | `#0F766E` (4,7:1 trên `--graph-soft`) | `#5CC2B3` (6,6:1) |
| `--graph-soft` | nền chip / đoạn đồ thị | `#E3F1EC` | `#12302C` |
| `--graph-border` | viền thẻ / khối đồ thị | `#9CCFC4` | `#2C6A61` |
| `--success` / `--success-soft` / `--success-border` | Đã kiểm tra, Còn hiệu lực, Đạt, Hệ thống sẵn sàng | `#2E6B3F` / `#E6F0E1` / `#A9C7A3` | `#7CC28E` / `#16281B` / `#2F5A3A` |
| `--danger` / `--danger-soft` / `--danger-fg` / `--danger-border` | lỗi, xoá, Không đạt, mã E | `#9B2C1F` / `#F8E3DE` / `#6E1E14` / `#E0B0A6` | `#F0A193` / `#3A1714` / `#F5C2B8` / `#6E2F27` |
| `--warn-soft` / `--warn-fg` / `--warn-border` | cảnh báo hệ thống, mã W | `#F6EACB` / `#5C3F00` / `#DEC88A` | `#33280E` / `#E8CB7A` / `#6B5420` |
| `--disabled` / `--disabled-fg` | nút gửi bị khoá (không tính tương phản theo WCAG) | `#EDE4D4` / `#A8988A` | `#2A1D1C` / `#6B5A50` |
| `--shadow` | đổ bóng composer, form, trang Điều | `0 10px 26px rgb(43 18 22 / .10)` | `0 10px 26px rgb(0 0 0 / .35)` |

**Vùng "da bọc sách"** — giống nhau ở cả hai theme: `LeftNav`, hero và footer trang chủ.
| Token | Vai trò | Giá trị |
|---|---|---|
| `--leather` | nền `LeftNav`, hero, footer | `#2B1216` |
| `--leather-fg` / `--leather-fg-strong` / `--leather-muted` | chữ thường / tên thương hiệu, tiêu đề hero / chú thích | `#E6D5C3` / `#F6EBD9` / `#BFA996` |
| `--leather-gold` | nhãn nhóm ("LEGALQA", "TIỆN ÍCH"), link, nút vàng ở hero | `#D9B86A` (9,2:1) |
| `--leather-active-bg` / `--leather-active-ring` | mục nav đang chọn | `rgb(217 184 106 / .16)` / `rgb(217 184 106 / .55)` |
| `--leather-border` | viền đôi bên phải `LeftNav`, khung hero | `#8C6B2E` |
| `--logo-node-accent` | nút vàng của logo | `#D9B86A` |
| `--spine-1` … `--spine-6`, `--shelf` | gáy sách và kệ ở trang chủ (9.11) | `#7A1F2B`, `#5C1520`, `#23413A`, `#5A3A26`, `#24324A`, `#6B2430`; kệ `#6E4A2A` |

Quy tắc màu:
- Teal (`--graph*`) **chỉ** dùng cho nội dung có `source = graph`. Không dùng teal cho trang trí hay trạng thái khác.
- Ở theme tối, **chữ** đỏ đô đổi sang hồng `--accent` (`#E8A6AE`); **nền** nút vẫn là đỏ đô `--accent-solid`. Không dùng `--accent-solid` làm màu chữ.
- Mọi cặp chữ/nền phải đạt **4,5:1** (chữ < 24 px). Đổi token ⇒ kiểm lại bằng axe.
- Màu không phải kênh duy nhất: thẻ đồ thị có thêm nhãn chữ "Từ đồ thị tri thức" và icon.

### 8.2 Kiểu chữ, khoảng cách, viền
| Thành phần | Giá trị |
|---|---|
| Font tiêu đề | `Cormorant Garamond` (500/600/700, nghiêng 500), fallback `Georgia, serif` — H1, H2, tên "LegalQA", số Chương I–V, tên căn cứ trên thẻ |
| Font nội dung | `Be Vietnam Pro` (400/500/600/700, nghiêng 400), fallback `"Segoe UI", system-ui, sans-serif` — mọi chữ còn lại, kể cả nút và ô nhập (FD33; trước 1.8 là EB Garamond) |
| Font mã | `IBM Plex Mono` 400/500 — **chỉ** cho mã đơn vị (`ND332_2026.D9.K5`), mã E/W, số thứ tự ngữ cảnh, mã cấu hình |
| Cỡ chữ | H1 trang chủ 64/600; H1 trang trống 44/600; tiêu đề form 38/600; tiêu đề panel / mục 28–34/600; tên căn cứ 21/700; nội dung câu trả lời **18** (line-height 1,75); bong bóng người dùng 17 (1,55); nút lớn và ô nhập 17; văn bản Điều luật 18 (1,8, căn đều); nav 17; chú thích 14–16 nghiêng; nhãn nhóm 13/600 chữ hoa `letter-spacing .14–.16em`. Be Vietnam Pro trông to hơn EB Garamond cùng cỡ ⇒ 1.8 hạ các cỡ 18–21 px của chữ nội dung xuống 17–19 px; **không** dùng chữ nội dung < 14 px |
| Khoảng cách | thang 4 px; padding khung chính 32–36 px (16 px khi < 768 px) |
| Bo góc | **Gần như vuông**: nút, ô nhập, thẻ, composer 0–3 px; chỉ pill (nút theme, avatar) 999 px |
| Khung viền kép | Họa tiết chính của phong cách. **Khung trong**: `border: 1px solid var(--gold); outline: 1px solid var(--gold); outline-offset: -9px` (form đăng nhập, thẻ trang chủ, thẻ `StageProgress`, trang Điều luật — offset −10 px). **Khung ngoài**: `outline-offset: 3px` với cùng màu nền (nút chính, nút "Cuộc trò chuyện mới", composer) |
| Đường kẻ đôi | `border-bottom: 4px double var(--gold)` dưới header trang chủ / trang đăng nhập và tiêu đề panel kỹ thuật; `border-right: 4px double var(--leather-border)` cho `LeftNav` |
| `Ornament` | SVG 200×16: hai đoạn kẻ ngang `--gold` + hình thoi viền `--gold` + chấm `--accent-solid` ở giữa; đặt dưới H1/H2 căn giữa; `aria-hidden` |
| Thẻ căn cứ / thẻ mục lục | `--surface`, viền 1 px `--border`, **viền trên 3 px** `--accent` (hoặc `--graph` cho đồ thị). Đây là viền trên của thẻ, **không** dùng viền trái làm điểm nhấn |
| Vùng bấm | tối thiểu **44 × 44 px** cho mọi nút icon |
| Độ rộng nội dung | danh sách tin nhắn tối đa 860 px; composer tối đa 980 px; trang Điều luật 820 px; form đăng nhập 560 px |

### 8.3 Theme Sáng / Tối
- Store `theme`: `mode: 'light' | 'dark' | 'system'`, mặc định `'system'`, lưu `localStorage["lqa.theme"]`.
- **Script chặn** (inline, đặt trong `<head>` của `index.html`, trước CSS): đọc `lqa.theme`; tính `dark = mode === 'dark' || (mode !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches)`; gắn/bỏ class `dark` trên `<html>`; đặt `document.documentElement.style.colorScheme`. Bọc `try/catch` (storage có thể bị chặn ⇒ coi như `system`).
- `ThemeProvider`: khi `mode = 'system'` thì lắng nghe `matchMedia(...).addEventListener('change', …)`. Khi đổi theme, thêm class tạm `theme-switching` (tắt `transition` toàn trang) trong 1 frame để không bị nhấp nháy chuyển màu.
- Tailwind: `@custom-variant dark (&:where(.dark, .dark *));` trong `index.css`; token map bằng `@theme inline { --color-bg: var(--bg); … }`.
- **`ThemeToggle`** (dropdown 3 lựa chọn, icon `Sun` / `Moon` / `Monitor`, nhãn "Sáng" / "Tối" / "Theo hệ thống"; `aria-label="Chế độ hiển thị: <hiện tại>"`):
  - Trong `TopBar` của app: dạng pill viền `--gold` có icon + nhãn theme hiện tại, đặt trước avatar (đúng mockup).
  - Trong trang chủ, Đăng nhập / Đăng ký: nút tròn 44 px chỉ có icon, góc trên phải của header.
  - Trong `MobileNav` (< 1024 px): trong menu ngăn kéo, cạnh nút đăng xuất.

### 8.4 Component cơ sở (shadcn)
Cài qua CLI shadcn, sau đó **sửa màu sang token mục 8.1**: `button` (biến thể `primary`, `secondary`, `ghost`, `icon`, `danger-ghost`), `input`, `textarea`, `label`, `checkbox`, `toggle-group` (bộ sinh), `dropdown-menu` (theme, thao tác hội thoại), `dialog` (đổi tên, xác nhận xoá), `sheet` (ngăn kéo trên mobile), `tooltip`, `skeleton`, `sonner` (toast).

### 8.5 Logo
SVG inline 32×32: ô vuông bo 3 px màu `--accent-solid`; khung trong viền `--logo-node-accent` 0,8 px (x = y = 1,5, cạnh 29, bo 2); tam giác viền trắng nối 3 nút tròn bán kính 3 tại (16,10), (10,21), (22,21); hai nút trắng, nút (22,21) màu `--logo-node-accent`.
```svg
<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="3" fill="var(--accent-solid)"/><rect x="1.5" y="1.5" width="29" height="29" rx="2" fill="none" stroke="var(--logo-node-accent)" stroke-width="0.8"/><path d="M10 21 L16 10 L22 21 Z" stroke="#fff" stroke-width="1.6" fill="none" stroke-linejoin="round"/><circle cx="16" cy="10" r="3" fill="#fff"/><circle cx="10" cy="21" r="3" fill="#fff"/><circle cx="22" cy="21" r="3" fill="var(--logo-node-accent)"/></svg>
```
Tên thương hiệu và tagline nằm trong `src/components/brand/brand.ts`: `BRAND_NAME = "LegalQA"`, `BRAND_TAGLINE = "Trợ lý pháp luật dữ liệu & an ninh mạng"`. Tên "LegalQA" luôn viết bằng Cormorant Garamond 700.

---

## 9. Màn hình

### 9.1 Route
| Path | Màn | Bảo vệ | Ghi chú |
|---|---|---|---|
| `/` | Trang chủ (9.11) | công khai | đã đăng nhập: nút header đổi thành "Vào hỏi đáp" + avatar |
| `/login` | Đăng nhập | đã đăng nhập ⇒ chuyển `/chat` | nhận `?next=` |
| `/register` | Đăng ký | đã đăng nhập ⇒ chuyển `/chat` | |
| `/chat` | Cuộc trò chuyện mới | `RequireAuth` | |
| `/chat/:conversationId` | Hội thoại | `RequireAuth` | `?debug=<messageId>` mở panel kỹ thuật |
| `/documents` | Tra cứu — danh sách | `RequireAuth` | |
| `/documents/:docId` | Tra cứu — mục lục văn bản | `RequireAuth` | |
| `/documents/:docId/:unitId` | Tra cứu — đọc một Điều | `RequireAuth` | `?hl=<id1>,<id2>` tô các khoản được trích |
| `*` | 404 | — | |

`/documents/*` và panel kỹ thuật **tải lười** (`React.lazy`). Trang chủ nằm trong chunk đầu (là trang mở đầu tiên).

### 9.2 Khung ứng dụng (`AppShell`)
| Bề rộng | Bố cục |
|---|---|
| ≥ 1280 px | 3 cột: `LeftNav` 272 px · nội dung (co giãn) · `RightPanel` 300 px (lịch sử) hoặc 440 px (panel kỹ thuật) |
| 1024–1279 px | `LeftNav` + nội dung; lịch sử mở bằng nút trên `TopBar` dạng `Sheet` bên phải |
| < 1024 px | `TopBar` (logo, nút menu, nút lịch sử); `LeftNav` và lịch sử là `Sheet`; panel kỹ thuật là `Sheet` toàn màn hình |

**`LeftNav`** (nền `--leather`, viền đôi phải `--leather-border`): logo 44 px + "LegalQA" + tagline nghiêng (bấm ⇒ `/`) · nhãn "LEGALQA" · "Trang chủ LegalQA" (`/`) · nhãn "TIỆN ÍCH" · "Hỏi đáp" (`/chat` hoặc hội thoại đang mở; active khi path là `/chat*`) · "Tra cứu văn bản" (`/documents*`) · kẻ ngang · hộp viền vàng chữ nghiêng "LegalQA trả lời dựa trên **{in_force_document_count} văn bản** còn hiệu lực đến ngày **{cutoff_date}**. Xem danh sách văn bản" (từ `/meta`; link → `/documents`) · khoảng trống · "Hướng dẫn sử dụng" (→ `/#cach-hoat-dong`) · "Thoát" (đăng xuất) · dòng chân nghiêng "Đồ án tốt nghiệp GraphRAG-PhoBERT-LegalQA". Mục đang chọn: nền `--leather-active-bg` + vòng `--leather-active-ring`, chữ đậm. Trên trang Tra cứu và khi mở panel kỹ thuật, ẩn hộp dữ liệu, "Hướng dẫn sử dụng" và dòng chân để nav gọn. Mockup có thêm mục "Cài đặt": **không làm** (không có trong contract).

**`TopBar` của trang chat** (nền `--bg`, viền dưới `--border`): trái là tiêu đề hội thoại (Cormorant 20/600, cắt bằng `…`) và dòng phụ nghiêng `--fg-muted` "Áp dụng pháp luật tại ngày {as_of} · Dữ liệu đến {cutoff_date}" (mockup chỉ vẽ ngày hôm nay — PRD thắng). `as_of` lấy từ câu trả lời mới nhất của hội thoại; chưa có thì lấy ngày hôm nay. Phải là `HealthPill` · `ThemeToggle` · avatar tròn 42 px (nền `--accent-solid`, vòng `--gold`, chữ cái đầu username; bấm mở menu: username, "Đăng xuất").

**`HealthPill`** (`GET /health` mỗi 30 s, chỉ khi tab đang hiện):
| Điều kiện | Nhãn | Màu |
|---|---|---|
| `status = ok` | Hệ thống sẵn sàng | success |
| `components.engine.state = loading` | Hệ thống đang khởi động | warn |
| `status = degraded` | Hoạt động hạn chế (tooltip: thành phần nào `down`) | warn |
| `status = down` hoặc lỗi mạng | Hệ thống gián đoạn | danger |

### 9.3 Đăng nhập / Đăng ký
Nền `--bg-2`. Header: logo + "LegalQA" (trái), nút viền "‹ Quay về trang chủ" (→ `/`), `ThemeToggle` (phải); kẻ đôi `--gold` dưới header. Form giữa trang rộng tối đa 560 px: nền `--bg`, **khung viền kép trong** (8.2), bóng `--shadow`; đầu form là logo 48 px, tiêu đề Cormorant 38, `Ornament`. Ô nhập cao 48 px, viền `--input-border`, góc 2 px, chữ 18. Nút chính rộng hết form, nền `--accent-solid`, khung ngoài. Dòng chân nghiêng: "Đồ án tốt nghiệp GraphRAG-PhoBERT-LegalQA · Thông tin chỉ nhằm tra cứu, không thay thế tư vấn pháp lý."

**Đăng nhập**: tiêu đề "Đăng nhập để tiếp tục"; mô tả "Hỏi đáp Luật Bảo vệ dữ liệu cá nhân và Luật An ninh mạng. Lịch sử trò chuyện được lưu theo tài khoản."; ô "Tên đăng nhập" (`autocomplete=username`); ô "Mật khẩu" có nút hiện/ẩn (`aria-label` đổi theo trạng thái); checkbox "Ghi nhớ đăng nhập trên thiết bị này" (mặc định bật); nút "Đăng nhập"; dòng "Chưa có tài khoản? **Đăng ký**".
- Gọi `POST /auth/login` `{username, password, remember}` → lưu token theo FD5 → chuyển `next` hoặc `/chat`.
- `INVALID_CREDENTIALS` ⇒ báo lỗi chung dưới form: "Tên đăng nhập hoặc mật khẩu không đúng." (không nói rõ sai cái nào).
- `RATE_LIMITED` ⇒ khoá nút, đếm ngược theo `Retry-After`.

**Đăng ký**: tiêu đề "Tạo tài khoản LegalQA"; mô tả "Không cần email. Chỉ cần tên đăng nhập và mật khẩu."; "Tên đăng nhập" (gợi ý: "3–32 ký tự: chữ thường không dấu, số, dấu chấm, gạch dưới."); "Mật khẩu" (gợi ý "Tối thiểu 8 ký tự."); "Nhập lại mật khẩu"; nút "Đăng ký"; "Đã có tài khoản? **Đăng nhập**".
- Kiểm phía client bằng zod, khớp ràng buộc contract (phụ lục A). Tên đăng nhập tự `trim().toLowerCase()` trước khi gửi.
- `USERNAME_TAKEN` ⇒ lỗi dưới ô tên: "Tên đăng nhập đã được sử dụng." (viền `--danger`, `aria-invalid`, `aria-describedby`).
- Thành công ⇒ coi như đăng nhập (`remember = true`), chuyển `/chat`.

### 9.4 Cuộc trò chuyện mới (`/chat`)
- Logo 60 px; H1 (Cormorant 44) "LegalQA sẵn sàng trợ giúp bạn!"; `Ornament`; mô tả "Mỗi câu trả lời đều dẫn tới điều, khoản cụ thể và được kiểm tra trích dẫn trước khi hiển thị."
- 2 nút viền vàng nền `--surface` (góc vuông): "Hướng dẫn sử dụng LegalQA hiệu quả" (→ `/#cach-hoat-dong`), "{in_force_document_count} văn bản LegalQA hỗ trợ" (→ `/documents`).
- Lưới thẻ câu hỏi mẫu: 3 cột ≥ 1024 px, 2 cột 640–1023 px, 1 cột < 640 px; 6 thẻ (4 tra cứu + 2 tình huống), chỉ còn 4 thẻ khi tính năng tình huống tắt (FD24). Thẻ (mockup chưa vẽ — dùng kiểu thẻ căn cứ 8.2: `--surface`, viền `--border`, viền trên 3 px `--gold`, nhãn chữ hoa `--gold-strong`, câu hỏi 18 px); bấm thẻ ⇒ **gửi ngay** câu đó:

| Nhãn | Câu hỏi |
|---|---|
| ĐỊNH NGHĨA | Dữ liệu cá nhân nhạy cảm gồm những loại nào? |
| MỨC PHẠT | Mua bán dữ liệu cá nhân trái phép bị phạt bao nhiêu tiền? |
| THỜI HẠN | Bị lộ dữ liệu khách hàng thì phải báo cho ai trong bao lâu? |
| HƯỚNG DẪN THI HÀNH | Hồ sơ xin giấy phép kinh doanh sản phẩm an ninh mạng gồm những gì? |
| TÌNH HUỐNG | Ứng dụng giao đồ ăn gửi tin nhắn hỏi khách có đồng ý cho dùng dữ liệu để gửi quảng cáo không. Nhiều khách không trả lời, công ty coi như họ đã đồng ý và bắt đầu gửi quảng cáo. Làm vậy có đúng luật không? |
| TÌNH HUỐNG | Công ty tôi bán danh sách số điện thoại khách hàng cho đối tác với giá 50 triệu đồng, không hỏi ý kiến khách. Như vậy có vi phạm không? |

Thẻ "TÌNH HUỐNG" có thêm nhãn nhỏ "Thử nghiệm" (kiểu nhãn ở 9.6); bấm ⇒ chuyển công tắc sang "Phân tích tình huống" **rồi** gửi. Thẻ tra cứu luôn gửi với `mode = lookup` (và đưa công tắc về "Tra cứu").

- `Composer` ở đáy (9.6).

### 9.5 Hội thoại (`/chat/:conversationId`)
**Danh sách tin nhắn**: `useInfiniteQuery` trên `GET …/messages?limit=20`; trang đầu là tin mới nhất; cuộn tới đỉnh ⇒ tải `next_cursor` (giữ nguyên vị trí cuộn). Mở hội thoại ⇒ cuộn xuống cuối. Tin mới đến khi người dùng đang ở gần cuối (≤ 120 px) ⇒ tự cuộn; không thì hiện nút "Tin nhắn mới ↓".

**`UserBubble`**: căn phải, rộng tối đa 600 px, nền `--surface-3`, viền 1 px `--border`, góc vuông, chữ `--fg` 19 px, giữ xuống dòng (`white-space: pre-wrap`).

**`AssistantMessage`** — hàng đầu: logo 38 px, "LegalQA" (Cormorant 24/700), `StatusBadge` (nhãn góc vuông, viền + nền `--*-soft`), khi `mode = case_analysis` thêm `CaseLabelBadge` và nhãn "Thử nghiệm" (9.5.5), dòng phụ "{model} · {timings_ms.total/1000} giây" (vd "Qwen3.5-4B · 10,7 giây"; `cache_hit` ⇒ thêm icon ⚡ với tooltip "Trả lời từ bộ nhớ đệm").

| `state` / `status` | Hiển thị |
|---|---|
| `pending` | `StageProgress` (9.5.1) |
| `failed` | khung `--danger-soft`: `error.message` + nút "Thử lại" (gửi lại nội dung của tin `reply_to`) |
| `completed` / `answered` | badge success "Đã kiểm tra trích dẫn" + `AnswerContent` + căn cứ + `FeedbackBar` |
| `completed` / `fallback` | badge trung tính "Trích nguyên văn" + hộp giải thích "Bản soạn bằng mô hình chưa vượt qua kiểm tra trích dẫn sau 2 lần, nên hệ thống trả về nguyên văn các điều khoản liên quan." (khi `generator = extractive` do người dùng chọn: "Bạn đã chọn chế độ trích nguyên văn."; khi có `system_warnings`: không hiện hộp này, hiện banner 9.5.3) |
| `completed` / `refused` | badge trung tính "Không tìm thấy căn cứ"; không có khối căn cứ |
| `partial_refusal = true` | thêm badge warn "Trả lời một phần" |

Câu trả lời `mode = case_analysis`: xem **9.5.5** (thay `AnswerContent` bằng `CaseAnalysisCard`; badge và hộp giải thích riêng).

Thứ tự trong một câu trả lời: banner `system_warnings` → khung `effective_note` (nếu khác rỗng, nền `--warn-soft`) → `AnswerContent` → khối "Căn cứ pháp lý ({n})" (Cormorant 24/600, kéo một đường kẻ `--gold` tới hết dòng) → `FeedbackBar`.

#### 9.5.1 `StageProgress`
Khung rộng tối đa 540 px, nền `--surface`, **khung viền kép trong** (offset −7 px): spinner (vòng `--accent-soft`, cung `--accent`) + nhãn stage hiện tại (Cormorant 24/600) + đồng hồ "{n} giây" tính từ lúc gửi; danh sách 5 bước cố định "Phân tích câu hỏi", "Tìm điều luật liên quan", "Mở rộng theo đồ thị tri thức", "Soạn câu trả lời", "Kiểm tra trích dẫn" — bước xong có dấu ✓ (`--success`), bước hiện tại **hình thoi** đặc `--accent`, bước sau hình thoi rỗng viền `--disabled-fg`; chân khung "Câu trả lời chỉ hiển thị sau khi đã kiểm tra trích dẫn. Thường mất 10–30 giây." Có `aria-live="polite"` và chỉ đọc thay đổi nhãn.
- `queued`: thay danh sách bằng "Đang xếp hàng — vị trí {queue_position}" + đếm ngược "còn khoảng {eta_seconds} giây" (về 0 thì hiện "sắp tới lượt…", **không** coi là lỗi).
- `regenerating`: thêm dòng warn "Trích dẫn chưa đạt, đang soạn lại…", quay lại bước "Soạn câu trả lời".
- `fallback`: dòng "Chuyển sang trích nguyên văn điều luật…".
- Nhãn đầy đủ: contract mục 4.4 (chép vào `lib/labels.ts`).
- **Chế độ tình huống** (`mode = case_analysis`): danh sách **6 bước** "Phân tích câu hỏi" (`analyzing`) · "Trích tình tiết" (`extracting_facts`) · "Tìm điều luật theo từng vấn đề" (`retrieving`) · "Mở rộng theo đồ thị tri thức" (`expanding_graph`) · "Phân tích IRAC" (`generating`) · "Kiểm tra trích dẫn" (`verifying`). Nhãn stage hiện tại theo phụ lục B.2 (vd `generating` ⇒ "Đang phân tích theo IRAC…"; `regenerating` ⇒ dòng warn "Phân tích chưa đạt kiểm tra, đang soạn lại…", quay lại bước "Phân tích IRAC"; `fallback` ⇒ "Chuyển sang khung đối chiếu…"). Chân khung: "Câu trả lời chỉ hiển thị sau khi đã kiểm tra trích dẫn. Phân tích tình huống thường mất 30–60 giây." Nhãn "Thử nghiệm" cạnh nhãn stage. Chế độ lấy từ `AssistantMessage.mode` (có ngay từ lúc `pending`), không lấy từ công tắc.

#### 9.5.2 `AnswerContent` và căn cứ
- Nội dung chia đoạn theo `\n\n`; trong đoạn giữ `\n` thành xuống dòng.
- Mã trích dẫn ⇒ `CitationChip` (thuật toán 10.5). Chip là `<button>` chữ Be Vietnam Pro 15 px, viền 1 px cùng màu chữ, góc vuông, không xuống dòng: "**{số thứ tự}** · {nhãn ngắn}" — nhãn ngắn là `location` bỏ phần tên văn bản (vd "khoản 5 Điều 9"). Màu `--accent` / `--accent-soft`; nếu căn cứ có `source = graph` thì `--graph` / `--graph-soft`. Bấm ⇒ cuộn tới thẻ căn cứ và nháy viền 1 lần.
- Câu miễn trừ cuối `content` (= `/meta.texts.disclaimer`) tách ra thành dòng riêng 13 px `--fg-muted`. **Không** thêm câu miễn trừ lần nữa.
- **`CitationCard`** (thứ tự theo `citations[]`; kiểu thẻ 8.2 — viền trên 3 px `--accent`, hoặc `--graph` + viền `--graph-border` với thẻ đồ thị): ô số thứ tự vuông · `location` (Cormorant 21/700) · nhãn nguồn ("Tìm trực tiếp" chữ nghiêng `--fg-muted`, viền `--border`, hoặc icon đồ thị + "Từ đồ thị tri thức" nền `--graph-soft`) · hiệu lực ("Còn hiệu lực · từ dd/MM/yyyy" màu success, hoặc "Hết hiệu lực" màu danger). Thẻ đồ thị: viền `--graph-border` và dòng lý do màu `--graph` (`lib/reason.ts`, contract 5.3; `{seed}` hiển thị bằng `location` lấy từ `GET /units/{seed}`, có cache; chưa tải xong thì hiện mã). Đoạn `text` in nghiêng 17 px `--fg-2`, cắt 3 dòng; nút "Xem thêm" mở rộng tại chỗ; link "Xem toàn văn {Điều n} →" tới `/documents/{document_id}/{articleId}?hl={citation.id}` (articleId: 10.7).

#### 9.5.3 Banner và hộp phụ
- `system_warnings` không rỗng ⇒ banner `--warn-soft` / `--warn-fg`, mỗi cảnh báo một dòng `message`.
- `effective_note` khác rỗng ⇒ khung lưu ý phía trên câu trả lời.

#### 9.5.4 `FeedbackBar`
Nút 👍 (`aria-label="Câu trả lời hữu ích"`, `aria-pressed`), 👎 (`aria-label="Câu trả lời chưa tốt"`), "Sao chép" (copy `content` với mã đã thay bằng `(location)`; toast "Đã sao chép"), nút viền "Chi tiết kỹ thuật" (mở `?debug={messageId}`).
- Bấm nút đang chọn ⇒ `DELETE /messages/{mid}/feedback`; bấm nút khác ⇒ `PUT {score}`. Cập nhật lạc quan, lỗi thì hoàn tác + toast.
- Chọn 👎 ⇒ mở popover tuỳ chọn "Góp ý thêm (không bắt buộc)" textarea ≤ 500 ký tự, nút "Gửi" ⇒ `PUT {score: -1, note}`.
- Chỉ hiện khi `state = completed` (contract trả 409 `INVALID_STATE` nếu chưa xong).

#### 9.5.5 Câu trả lời chế độ tình huống (`mode = case_analysis`)
Áp dụng khi `state = completed`. Dùng token và phong cách sẵn có — **không thêm màu mới**.

**Badge và hộp giải thích**
| `status` | `StatusBadge` | Ghi chú |
|---|---|---|
| `answered` | success "Đã kiểm tra trích dẫn" | |
| `fallback` | trung tính "Khung đối chiếu" (thay "Trích nguyên văn") | hộp giải thích đặt **trong** thẻ, trước mục "Vấn đề" (xem (h)) |
| `refused` | trung tính "Không tìm thấy căn cứ" | nhãn `out_of_scope`; không khối căn cứ |

Hộp giải thích khi `fallback` (nền `--surface-3`, viền `--border`, chữ nghiêng 16 px):
- Mặc định: "Bản phân tích của mô hình chưa vượt qua kiểm tra sau 2 lần, nên hệ thống chỉ trình bày khung đối chiếu và nguyên văn căn cứ, không tự kết luận."
- `generator = extractive` (người dùng chọn, FD26): "Bạn đã chọn chế độ trích nguyên văn: hệ thống chỉ trình bày khung đối chiếu và nguyên văn căn cứ, không tự kết luận."
- Có `system_warnings` (vd LLM không kết nối được): không hiện hộp này, hiện banner 9.5.3 như chế độ tra cứu.

**`CaseAnalysisCard`** (thay `AnswerContent`; khối "Căn cứ pháp lý" và `FeedbackBar` giữ nguyên bên dưới): nền `--surface`, **khung viền kép trong** (offset −7 px), rộng tối đa 860 px, padding 24–28 px. Thứ tự:
- (a) Dòng đầu: "Phân tích tình huống" (Cormorant 22/700) · `CaseLabelBadge` · nhãn "Thử nghiệm".
- (b) `CaseFactsSummary` — nút gập/mở (mặc định **gập**, `aria-expanded`), nhãn "Tình tiết đã nhận diện"; mở ra là các chip chữ 14 px (nền `--surface-3`, viền `--border`, góc vuông): vai trò, loại dữ liệu, mỗi hành vi một chip, sự đồng ý, thu tiền. Bỏ chip có giá trị `unknown` hoặc `null`. Không hiện nguồn (LLM/quy tắc) ở đây.
- (h) `is_fallback_frame = true` ⇒ hộp giải thích ở trên, đặt **trước** (c).
- (c) "Vấn đề" (Cormorant 20/600) + đoạn `issue` (20 px, line-height 1,75).
- (d) "Quy định" + danh sách `rules`; mỗi chuỗi dựng chip bằng `parseCitations` (10.5).
- (e) "Áp dụng" + **`ApplicationTable`**: `<table>` 3 cột "Tình tiết" | "Điều kiện của quy định" (có chip) | "Đánh giá" (`VerdictBadge`); hàng kẻ `--border`, đầu cột chữ hoa 13/600 `--gold-strong`. Dòng có `verdict = null` (sai dạng): gộp 3 cột, hiện nguyên `line` chữ nghiêng `--fg-muted` + ghi chú nhỏ "Dòng này không đúng định dạng đối chiếu." Dòng có `fact`/`condition` = `null` nhưng có `verdict` ⇒ ô trống hiện "—". < 768 px: mỗi dòng thành một thẻ nhỏ (Tình tiết / Điều kiện / Đánh giá xếp dọc), giữ thứ tự đọc.
- (f) "Kết luận" + đoạn `conclusion` (có chip).
- (g) `follow_up_questions` không rỗng ⇒ hộp nền `--warn-soft`, viền `--warn-border`, tiêu đề "Cần làm rõ thêm" (Cormorant 20/600, chữ `--warn-fg`) + danh sách câu hỏi.
- (i) `label = out_of_scope` ⇒ chỉ hiện (a) + đoạn `/meta.texts.case_refusal`; **không** có (b)–(g).
- (j) Dòng chân 13 px `--fg-muted`: "Tính năng mở rộng, chưa được đánh giá định lượng. Không thay thế tư vấn pháp lý."
- Chip trong thẻ IRAC là `CitationChip` hiện có (accent / graph theo `source` của căn cứ); bấm ⇒ cuộn tới `CitationCard` như 9.5.2.
- `case_analysis = null` (không xảy ra với backend đúng contract) ⇒ hiển thị `content` bằng `AnswerContent` + nhãn "Thử nghiệm", `console.warn`.
- Nút "Sao chép" dùng `content` (mã thay bằng `(location)` như 9.5.4).

**Màu badge** (luôn có chữ trong badge — màu không phải kênh duy nhất):
| Badge | Giá trị → màu |
|---|---|
| `CaseLabelBadge` | `violation` ⇒ danger · `no_violation` ⇒ success · `obligation_required` ⇒ accent (nền `--accent-soft`, chữ `--accent`) · `needs_more_info` ⇒ warn · `out_of_scope`, `no_conclusion` ⇒ trung tính (`--surface-3`) |
| `VerdictBadge` | `met` ⇒ success · `not_met` ⇒ danger · `unclear` ⇒ warn |
| Nhãn "Thử nghiệm" | nền `--warn-soft`, chữ `--warn-fg`, viền `--warn-border`, 12/600 |

Nhãn tiếng Việt: phụ lục B.2 (`lib/caseLabels.ts`). Enum lạ (backend mới hơn) ⇒ hiện mã thô + `console.warn`, **không** crash.

### 9.6 `Composer`
- Khung góc vuông, nền `--surface`, **khung ngoài** viền `--gold` (8.2), bóng `--shadow`. Nút "Tuỳ chọn" và nút gửi vuông 44 px; nút gửi nền `--accent-solid` khi gửi được, `--disabled` khi khoá. Chữ nhập 19 px.
- `textarea` tự cao 2–8 dòng, `aria-label="Câu hỏi"`; placeholder "Nhập câu hỏi về Luật BVDLCN hoặc Luật An ninh mạng…" (trang mới) / "Hỏi tiếp về Luật BVDLCN hoặc Luật An ninh mạng…" (đang trong hội thoại).
- Enter = gửi; Shift+Enter = xuống dòng; không gửi khi đang gõ IME (`isComposing`).
- Hàng công cụ: `ModeToggle` (dưới) · `GeneratorToggle` ("Mô hình ngôn ngữ" / "Trích nguyên văn", lưu `prefs.generator`) · checkbox "Chế độ kỹ thuật" (`prefs.debugMode`: gửi `debug: true` và tự mở panel cho câu trả lời mới) · bộ đếm "{n} / {max_question_chars} ký tự" (từ `/meta.limits`, đếm sau `trim()`, đổi màu danger khi vượt) · nút gửi (icon mũi tên, `aria-label="Gửi câu hỏi"`).
- Khoá gửi khi: rỗng sau trim; vượt giới hạn; hội thoại này đang có phiên SSE; đang đếm ngược `Retry-After`. Khi khoá vì đang xử lý: placeholder "Đang xử lý câu hỏi trước, vui lòng chờ…", composer mờ 70 %.
- Dòng dưới composer: `/meta.texts.disclaimer`.
- **`ModeToggle`** (đứng đầu hàng công cụ, trước `GeneratorToggle`): `toggle-group` góc vuông "Tra cứu" | "Phân tích tình huống" | "Kiểm tra văn bản" (FD28: lựa chọn nào tắt trong `/meta` thì ẩn, còn 1 thì ẩn cả nhóm; màn hẹp tự xuống dòng), bên phải là nhãn "Thử nghiệm" (kiểu 9.5.5). `aria-label="Chế độ trả lời"`, mỗi nút `aria-pressed`. Đang chọn: nền `--accent-solid`, chữ `--accent-solid-fg`; không chọn: nền `--surface`, viền `--input-border`. Ẩn theo FD24. Khoá (không đổi được) khi hội thoại đang có phiên SSE. Giá trị gửi kèm request là `mode`.
- Khi chế độ là "Phân tích tình huống": placeholder "Kể lại tình huống: ai làm gì, với loại dữ liệu nào, có hỏi ý kiến người có dữ liệu không, có thu tiền không…"; dòng gợi ý dưới ô nhập 14 px nghiêng `--fg-muted`: "Mỗi lượt phân tích dùng nhiều tài nguyên; tối đa 3 câu/phút." Giới hạn ký tự không đổi (từ `/meta.limits`).
- **Tệp đính kèm** (PRD backend E.9, FD28–FD32; `features/chat/AttachmentTray.tsx`, `attachments.ts`):
  - Nút 📎 (`aria-label="Đính kèm tệp"`) vuông 44 px dưới nút "Tuỳ chọn". Ở "Kiểm tra văn bản": mở hộp chọn tệp (`multiple`, `accept` = `/meta.attachments.media_types`). Ở chế độ khác: không mở, hiện dòng `role="status"` "Tệp dùng ở chế độ Kiểm tra văn bản." + nút "Chuyển sang Kiểm tra văn bản".
  - Kiểm ở client trước khi tải (`lib/pickCheck.ts`, số lấy từ `/meta.attachments`, không hard-code): loại tệp, `max_mb`, `max_per_message`, `max_per_conversation`. Tệp bị loại ⇒ lý do `role="alert"` dưới composer; tệp hợp lệ vẫn tải.
  - Tải ngay khi chọn (`POST …/attachments`, `FormData`), poll `GET /attachments/{id}` mỗi 1 giây, tối đa 120 giây ("Đọc tệp quá lâu, hãy gỡ tệp rồi thử lại").
  - `AttachmentTray` trên ô nhập: thẻ (ảnh thu nhỏ `blob:` hoặc icon), "Tệp {index} · {filename}", trạng thái ("Đang tải lên…" / "Đang đọc…" / "Sẵn sàng · n trang" / `error.message` / "Đã hết hạn, hãy tải tệp lên lại"), dòng cảnh báo, nút ✕ "Gỡ …" (`DELETE`). Dưới khay: "{n}/{max_per_conversation} tệp trong hội thoại".
  - `ID_DOCUMENT`, `PERSONAL_DATA_LIST` ⇒ hộp thoại (E.3.5) tiêu đề "Tệp n · tên", nội dung = `warning.message`, nút "Vẫn dùng" / "Gỡ tệp"; đóng bằng Esc = giữ tệp. Mỗi lúc một hộp thoại.
  - Ở "Kiểm tra văn bản": placeholder "Đính kèm văn bản rồi nhập yêu cầu, ví dụ: …"; dòng nhỏ `/meta.texts.attachment_privacy_notice`; nút gửi khoá khi chưa có tệp sẵn sàng hoặc còn tệp đang đọc (gợi ý "Hãy đính kèm văn bản cần kiểm tra…" / "Đang đọc chữ trong tệp…"). Gửi kèm `attachment_ids` = các tệp sẵn sàng; sau `message.created` các tệp đó rời khay.
  - **`AttachmentViewer`** (FDK2 phần 1, `features/chat/AttachmentViewer.tsx`): thẻ sẵn sàng có nút chữ "Xem chữ" sau trạng thái; dòng cảnh báo `LOW_CONFIDENCE` thêm "Mở trình xem để kiểm tra". Mở `Sheet` bên phải (rộng tối đa 672 px; màn hẹp: hết chiều ngang), tiêu đề "Tệp n · tên", mô tả ở B.3. Trên cùng: ảnh của chính người dùng (`blob:`, không tải từ server); PDF hoặc tệp hết hạn ⇒ "Tệp gốc không được lưu, chỉ còn phần chữ đã đọc." Dưới: `GET /attachments/{id}/text`, mỗi trang một mục "Trang n" (⚠ "Chữ đọc chưa chắc chắn" khi tệp có cảnh báo `LOW_CONFIDENCE` cho trang đó; frontend không tự so ngưỡng), mỗi đoạn "Đoạn k" (k lấy từ `chunk_id`) + nhãn "Đã sửa" khi `edited`. "Sửa" ⇒ ô nhập (tối đa 2000 ký tự theo schema `AttachmentTextUpdate`; `/meta` không có số này) + "Huỷ" / "Lưu"; `PATCH` trả cả văn bản (server che PII lại) và thay cache. 410 ⇒ lý do trong bảng, thẻ xám; lỗi khác ⇒ dòng `role="alert"` dưới đoạn. Focus: "Sửa" ⇒ ô nhập; "Lưu" / "Huỷ" ⇒ nút "Sửa"; đóng ⇒ nút đã mở bảng.
  - **Mở trình xem từ server** (FDK2 phần 2, `OpenInViewer`): tệp đã gửi rời khay, nên thẻ kết quả và dải tệp mở trình xem bằng `Attachment` lấy từ `GET …/attachments` (không có ảnh ⇒ "Tệp gốc không được lưu…"). Mở từ một căn cứ thì cuộn tới đoạn `chunk_id` và viền đoạn đó.
  - **Dải tệp dưới câu hỏi** (`MessageFiles`): contract chỉ có `attachment_ids` ở câu trả lời, nên tệp hiện dưới câu hỏi mà câu trả lời đó trả lời (`reply_to`). Mỗi tệp: "Tệp n · tên" (bấm ⇒ trình xem); không còn trong danh sách ⇒ thẻ xám "Tệp đã hết hạn". Câu trả lời tạm (`pending`) mang sẵn `attachment_ids` đã gửi.
  - **`DocCheckCard`** (FDK2 phần 2, `features/chat/DocCheckCard.tsx`; contract 5.7, PRD backend E.5): khung viền kép như thẻ tình huống, tiêu đề "Kết quả kiểm tra văn bản" + "Thử nghiệm"; dòng tóm tắt từ `summary`; "Căn cứ được viện dẫn": mỗi căn cứ một ô (cụm nguyên văn; nhãn kết quả ✓ Hợp lệ / ⚠ Hết hiệu lực / ✗ Không tồn tại / ? Ngoài phạm vi, Không xác định; mã mở trang Điều với `?hl=` — `unit_id` khi `ok`, ngược lại `evidence_unit_id`, căn cứ cấp văn bản không có mã; "Tệp n · trang p · đoạn k" mở trình xem; `message`); "Đối chiếu con số": "m khớp, mm không khớp" + mỗi con số (giá trị ↔ cụm, nhãn Khớp / Không khớp / Không đối chiếu được, mã, đoạn, "Quy định: …", `message`); chân: `doc_check_disclaimer` + `disclaimer`. Danh sách, không dùng bảng (390 px). Hiện nguyên thẻ, không gõ chữ (FD27). `refused` hoặc thiếu `doc_check` ⇒ `content`. Câu `doc_check` không có huy hiệu "Đã kiểm tra trích dẫn", dòng phụ chỉ có thời gian.
  - **Đang chờ**: `StageProgress` của `doc_check` chỉ có một dòng "Đang kiểm tra các căn cứ được viện dẫn…" (câu của contract 4.4) + "Thử nghiệm", không có danh sách bước và câu chân (trả lời trong khoảng 50 ms).

### 9.7 Lịch sử hội thoại (`HistorySidebar`)
- Cột nền `--surface-2`, viền trái `--border`. Nút "＋ Cuộc trò chuyện mới" (→ `/chat`) rộng hết cột, nền `--accent-solid`, khung ngoài; tiêu đề "Gần đây" Cormorant 28.
- `useInfiniteQuery` `GET /conversations?limit=20`; nút "Tải thêm" khi còn `next_cursor`.
- Nhóm theo `updated_at` (giờ VN), nhãn nghiêng `--fg-muted`: "Hôm nay", "Hôm qua", "7 ngày trước", "Cũ hơn".
- Mục: tiêu đề (cắt `…`; `null` ⇒ "Cuộc trò chuyện mới"); mục đang mở nền `--surface` + viền `--border` + `aria-current="page"`, kèm 2 nút icon "Đổi tên" và "Xoá". Mục khác hiện 2 nút này khi hover/focus.
- Đổi tên: `Dialog` ô nhập 1–120 ký tự ⇒ `PATCH`. Xoá: `Dialog` xác nhận "Xoá cuộc trò chuyện này? Không thể hoàn tác." ⇒ `DELETE`; nếu đang mở thì chuyển `/chat`.
- Trạng thái trống: "Chưa có cuộc trò chuyện nào."; đang tải: 5 dòng `Skeleton`.

### 9.8 Panel chi tiết kỹ thuật (`DebugPanel`)
- Kiểu: nền `--surface-2`; tiêu đề "Chi tiết kỹ thuật" Cormorant 30 với kẻ đôi `--gold` bên dưới; ô thống kê nền `--surface` viền `--border` (nhãn nghiêng, số Cormorant 24/700); tiêu đề nhóm Cormorant 22/700; badge Đạt/Không đạt góc vuông.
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
- **Chế độ tình huống** (`mode = case_analysis`), component `CaseCheckSection`:
  - Ô thống kê: "Số lần sinh" = `debug.tries` (số lần sinh IRAC, 0–2); thêm ô "Lần gọi LLM" = `usage.llm_calls` (0–3).
  - Mục 4–5 thay bằng:
    - (4′) **TÌNH TIẾT ĐÃ NHẬN DIỆN**: bảng Trường / Giá trị (nhãn tiếng Việt, phụ lục B.2) / Nguồn ("Mô hình" | "Quy tắc", từ `facts.source`). Gồm cả lĩnh vực (`domain`) và giá trị `unknown`.
    - (5′) **KIỂM TRA PHÂN TÍCH** (từ `case_analysis.check`): badge Đạt/Không đạt; `format_issues` (nền `--warn-soft`, mã mono F1–F4 / LLM + phần + `message`); lỗi E (nền `--danger-soft`) và cảnh báo W / KL1 (nền `--warn-soft`), mỗi dòng ghi phần ("Quy định" / "Áp dụng" / "Kết luận") + "Câu {sentence_index}" + `score` khi có; "Mã được trích" (`cited_ids`, mono). Có `last_llm_attempt` ⇒ khối gập "Lần sinh cuối của mô hình (bị loại)" cùng định dạng.
  - `debug.check = null` và `debug.first_draft = null` là **bình thường** ở chế độ này: không hiện "Chưa có dữ liệu" cho hai mục đó.

### 9.9 Tra cứu văn bản
- Kiểu: cột danh sách nền `--surface-2`; vùng đọc nền `--bg-2`; Điều luật đặt trên "trang giấy" `--surface` rộng 820 px, **khung viền kép trong** (offset −10 px), bóng `--shadow`, tiêu đề Điều căn giữa (Cormorant 34/700) + `Ornament`, nội dung 18/1,8 căn đều. Khoản được trích: khối nền `--accent-soft` viền `--accent-border` (trực tiếp) hoặc `--graph-soft` viền `--graph-border` (đồ thị), nhãn nhỏ đậm ở đầu khối. Nút "‹ Điều trước" / "Điều sau ›" viền `--fg`, "Quay lại câu trả lời" nền `--accent-solid`.
- **Cột danh sách** (320 px; < 1024 px là màn riêng): H1 "Tra cứu văn bản" (Cormorant 32); nhãn nhóm chữ hoa `--gold-strong`; mục đang chọn nền `--surface` viền `--gold`; ô tìm (lọc phía client theo `short_title`, `number`, `title`, không phân biệt dấu); 3 nhóm theo `layer`: "VĂN BẢN CHÍNH" (`core`), "VĂN BẢN HƯỚNG DẪN" (`supplementary`), "HẾT HIỆU LỰC · CHỈ THÔNG TIN" (`historical`). Mục: `short_title` (600) + dòng phụ (`number` · "hiệu lực dd/MM/yyyy"). Văn bản `has_full_text = false`: không phải link, nhãn "Hết hiệu lực" màu danger.
- **`/documents/:docId`**: thẻ thông tin (`title`, `number`, `issuer`, "Ban hành …", "Hiệu lực từ …", badge hiệu lực, link `source_url` nếu có, mở tab mới) + **mục lục** từ `GET /documents/{doc_id}/outline` (phụ lục A): cây Chương → Mục → Điều, mặc định mở hết, mỗi Điều là link.
- **`/documents/:docId/:unitId`**: breadcrumb (`Unit.path` + số Điều) · thẻ thông tin văn bản rút gọn · H2 "Điều {number}. {heading}" · nội dung: mỗi Khoản một khối "**{n}.** {lead/text}", các Điểm thụt 24 px "{a})". Lấy Khoản/Điểm qua `children_ids` (gọi song song `GET /units/{id}`, cache vô hạn vì corpus cố định). Khoản có id trong `?hl=` được tô: nền `--accent-soft` + nhãn "Được trích dẫn · tìm trực tiếp", hoặc nền `--graph-soft` + viền `--graph-border` + nhãn "Được trích dẫn · từ đồ thị tri thức" (nguồn lấy từ state điều hướng; không có thì dùng màu accent). Tự cuộn tới khoản tô đầu tiên.
- Chân trang: "← Điều trước" / "Điều sau →" (tính từ `children_ids` của cha trong mục lục) và nút chính "Quay lại câu trả lời" khi đến từ một câu trả lời (`location.state.from`).

### 9.10 Trạng thái chung
| Tình huống | Hiển thị |
|---|---|
| Đang tải trang | Skeleton đúng hình bố cục, không spinner toàn trang |
| Lỗi tải dữ liệu | Khối "Không tải được dữ liệu." + nút "Thử lại" (`refetch`) |
| Hội thoại không tồn tại (`NOT_FOUND`) | toast "Cuộc trò chuyện không còn tồn tại." ⇒ chuyển `/chat` |
| Mất mạng (`navigator.onLine = false`) | banner trên cùng "Mất kết nối mạng." |
| 404 route | "Không tìm thấy trang." + link về `/` |

### 9.11 Trang chủ (`/`, công khai)
Một trang cuộn dọc, không dùng `AppShell`. Bản tham chiếu: `docs/design/LegalQA-ThuVienLuat/{sang,toi}/01-trang-chu.html` (sáng và tối).

**Dữ liệu**: `GET /meta` (công khai theo phụ lục A.1) cho `in_force_document_count`, `cutoff_date`. Danh sách 12 văn bản lấy từ **hằng số** `src/features/home/content.ts` (vì `/documents` cần đăng nhập; corpus cố định). Dev mode: `console.warn` nếu số phần tử hằng số ≠ `in_force_document_count`.

| Khối | Nội dung |
|---|---|
| Header (dính đầu trang, nền `--bg-2`, kẻ đôi `--gold` dưới) | Logo 44 + "LegalQA" + tagline nghiêng · nav: "Trang chủ", "Cách hoạt động" (`#cach-hoat-dong`), "Tra cứu văn bản" (`/documents`; chưa đăng nhập ⇒ `/login?next=/documents`), "Phạm vi" (`#pham-vi`) · `ThemeToggle` · "Đăng ký" (viền) · "Đăng nhập" (nền `--accent-solid`). Đã đăng nhập: thay 2 nút cuối bằng "Vào hỏi đáp" (→ `/chat`) + avatar |
| Hero (nền `--leather`, khung viền kép `--leather-border` cách mép 28 px) | Trái: "LegalQA" nghiêng `--leather-gold`; H1 Cormorant 64/600 "Trợ lý pháp luật về dữ liệu cá nhân và an ninh mạng"; mô tả 21 px; ghi chú "(*) Phiên bản hiện tại hỗ trợ {n} văn bản còn hiệu lực đến ngày {cutoff_date}: {liệt kê}"; nút "Đăng ký sử dụng" (nền `--leather-gold`, chữ `--leather`) + "Đăng nhập" (viền `--leather-gold`). Phải: **`BookShelf`** — 12 gáy sách đứng trên một kệ: 2 gáy luật rộng 58 px cao ~340 px có băng vàng trên/dưới, 10 gáy văn bản hướng dẫn rộng 26–34 px cao 226–296 px, chữ dọc (`writing-mode: vertical-rl; transform: rotate(180deg)`), màu lấy lần lượt `--spine-1…6`; chú thích nghiêng "12 văn bản trên kệ, nối với nhau bằng đồ thị dẫn chiếu". Cả khối là `role="img"` với `aria-label` liệt kê văn bản |
| "LegalQA có thể làm gì cho bạn?" | H2 Cormorant 50 căn giữa + `Ornament`; lưới 3 thẻ (`repeat(auto-fit, minmax(min(300px,100%),1fr))`), mỗi thẻ: khung viền kép trong, icon trong vòng tròn 78 px (`--accent-solid`; thẻ thứ 2 dùng `--graph`), H3 Cormorant 28, mô tả 18. Nội dung 3 thẻ: "Trả lời có căn cứ đến từng khoản", "Lần theo dẫn chiếu giữa các văn bản", "Kiểm tra trích dẫn trước khi trả lời" (chữ như mockup) |
| `#cach-hoat-dong` "Mỗi câu trả lời đi qua 5 bước" | Nền `--surface-2`, kẻ trên/dưới `--border`; 5 cột "Chương I…V" (số La Mã Cormorant 52 `--accent`; Chương III màu `--graph`): Phân tích câu hỏi · Tìm điều luật · Mở rộng theo đồ thị · Soạn câu trả lời · Kiểm tra trích dẫn, mô tả như mockup |
| `#pham-vi` "Văn bản LegalQA hỗ trợ" | 2 "phiếu thư viện" cho 2 luật (nền kẻ dòng, viền trên 4 px `--accent-solid`, lỗ đục tròn ở đáy, `aria-hidden` cho phần trang trí): số hiệu nghiêng, tên Cormorant 28, "Hiệu lực từ …"; lưới 10 phiếu nhỏ cho văn bản hướng dẫn (NĐ 330/2026 kèm "· xử phạt"); câu nghiêng "Câu hỏi ngoài phạm vi nhận câu trả lời “Không tìm thấy căn cứ” thay vì một câu trả lời phỏng đoán."; nút "Đăng ký sử dụng" |
| Footer (nền `--leather`, kẻ đôi trên) | "LegalQA" + "Đồ án tốt nghiệp GraphRAG-PhoBERT-LegalQA. Thông tin chỉ nhằm tra cứu, không thay thế tư vấn pháp lý." · link "Hỏi đáp", "Tra cứu văn bản", "Dữ liệu đến {cutoff_date}" |

- Hero, header và footer giống nhau ở 2 theme (vùng da bọc sách); các khối còn lại đổi theo token.
- < 768 px: hero xếp dọc (kệ sách thu nhỏ theo chiều rộng, giữ tỉ lệ); nav header vào menu ngăn kéo.
- Không gọi API nào ngoài `/meta` và (nếu có token) `/auth/me`.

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
`streamAnswer({ conversationId, content, generator, mode, debug, signal, handlers })` dùng `fetchEventSource` (body gửi `mode`, mặc định `"lookup"`):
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
- **Khôi phục**: có `assistantId` ⇒ poll `GET …/messages/{assistantId}` mỗi 2 s khi `state = pending`, dừng khi `completed` / `failed`, tối đa theo **FD25** (hết giờ ⇒ "Chưa nhận được câu trả lời. Hãy tải lại sau." + nút "Tải lại"); chưa có ⇒ `refetch(['messages', convId])`, câu hỏi chưa có trong lịch sử thì trả nội dung về composer để gửi lại.
- Rời trang khi đang stream ⇒ `abort()` phía client (server vẫn chạy). Khi mở lại hội thoại, mọi tin assistant `state = pending` trong lịch sử ⇒ tự poll như trên.
- Mỗi hội thoại tối đa **1** phiên đang chạy; các hội thoại khác vẫn gửi được (server tự xếp hàng).

### 10.5 Tách mã trích dẫn (`lib/citations.ts`)
Theo contract 5.2:
1. Tìm mọi khớp `/\[([^\[\]]+)\]/g` trong `content`.
2. Tách nội dung theo `;` hoặc `,`, `trim()` từng token.
3. Token có trong `citations[].id` ⇒ thành phần chip; token không khớp ⇒ giữ nguyên chữ (kể cả ngoặc).
4. Ngoặc có cả token khớp lẫn không khớp ⇒ chip cho token khớp, chữ thường cho phần còn lại.
5. Trả về mảng `Segment = {type:'text', value} | {type:'cite', id, index}`; `index` = vị trí trong `citations[]` (đánh số từ 1).

Chế độ tình huống: chạy `parseCitations` trên **từng** chuỗi `rules[]`, `condition` (hoặc `line` khi dòng sai dạng) của `application[]`, và `conclusion`; danh sách id tra cứu lấy từ `citations[]` của câu trả lời (đánh số chung với khối "Căn cứ pháp lý").

Unit test tối thiểu: một mã; nhiều mã `[A; B]`; `[A, B]`; mã không tồn tại; ngoặc không phải mã (`[1]`, `[EMAIL]`); mã lặp lại nhiều lần; nội dung không có mã; dữ liệu từ `contract/examples/assistant_message_*.json`.

### 10.6 Bảng lỗi → giao diện (`api/errors.ts`)
| `error.code` | HTTP | Ở đâu | Frontend làm gì |
|---|---|---|---|
| `INPUT_EMPTY`, `INPUT_TOO_LONG` | 422 | gửi câu hỏi | lỗi dưới composer (lẽ ra đã chặn ở client) |
| `VALIDATION_ERROR` | 422 | mọi nơi | toast "Dữ liệu gửi lên không hợp lệ."; `console.error(details.fields)` |
| `RATE_LIMITED` | 429 | gửi câu hỏi, đăng nhập, đăng ký | khoá nút, đếm ngược `Retry-After` giây |
| `BUSY` | 503 | gửi câu hỏi | toast "Hệ thống đang bận, vui lòng thử lại sau {n} giây."; có `details.eta_seconds` ⇒ "Hệ thống đang bận (ước tính chờ {eta} giây), vui lòng thử lại sau {Retry-After} giây."; khoá gửi trong `Retry-After` |
| `MODE_UNAVAILABLE` | 409 | gửi câu hỏi `mode = case_analysis` / `doc_check` | FD24: công tắc về "Tra cứu", toast "Chế độ {tên chế độ} đang tạm tắt.", `refetch` `/meta`; trả nội dung về composer |
| `ATTACHMENT_TYPE`, `ATTACHMENT_LIMIT` | 415 / 422 | tải tệp | lỗi trên thẻ tệp (`error.message`); lẽ ra đã chặn ở client |
| `ATTACHMENT_NOT_ALLOWED`, `ATTACHMENT_REQUIRED`, `ATTACHMENT_LIMIT`, `ATTACHMENT_NOT_READY`, `ATTACHMENT_FAILED`, `ATTACHMENT_EXPIRED` | 422 / 409 / 410 | gửi câu hỏi | FD31: `error.message` dưới composer, trả nội dung về composer, kiểm lại khay |
| `ATTACHMENT_EXPIRED` | 410 | poll tệp | thẻ xám "Đã hết hạn, hãy tải tệp lên lại" |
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

### 10.9 Lớp mock MSW (FS1–FS6b)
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
| `case_answered` | `assistant_message_case_answered.json` + `sse_case_answered.txt`; **chưa có file ⇒ dùng `case_fallback`** và `ScenarioPanel` hiện dòng "Chưa có ví dụ chạy thật" |
| `case_fallback` | `assistant_message_case_fallback.json` |
| `case_out_of_scope` | `assistant_message_case_out_of_scope.json` |
| `case_disabled` | `/meta.case_analysis.enabled = false`; mọi request `mode = case_analysis` ⇒ 409 `MODE_UNAVAILABLE` |
| `case_rate_limited` | request `mode = case_analysis` ⇒ 429 `RATE_LIMITED`, `Retry-After: 20` |
| `attachment_ready` | tệp tải lên đọc xong sau 1,5–3 s (300 ms khi `mockNoDelay`) = `attachment_ready.json` |
| `attachment_warning` | như trên, kết quả = `attachment_warning.json` (`ID_DOCUMENT`) |
| `attachment_failed` | kết quả = `attachment_failed.json` |
| `attachment_expired` | (chỉ MSW) tệp hết hạn 2,5 s sau khi tải ⇒ 410 `ATTACHMENT_EXPIRED` |
| `attachments_off` | (chỉ MSW) `/meta.attachments.enabled = false`, `/meta.doc_check.enabled = false`; mọi endpoint tệp ⇒ 409 `MODE_UNAVAILABLE` |

Tệp (FDK1): kịch bản `attachment_*` được đọc **lúc tải tệp**; câu hỏi gửi trong các kịch bản này trả như `answered` / `case_answered`. Handler tệp kiểm magic bytes (JPEG/PNG/PDF, không tin tên tệp), `max_mb`, `max_per_conversation`, chủ sở hữu (404), hết hạn (410). `/meta.doc_check` lấy từ `meta.json` (`attachments_off` ⇒ tắt cả `doc_check`). Câu hỏi `doc_check` (FDK2 phần 2): kiểm tệp theo quy tắc 23, rồi stream `message.created` → `status {checking_references}` → `answer` (ví dụ thật `assistant_message_doc_check.json`, `attachment_ids` theo request) → `done`; không kịch bản nào khác áp vào ngoài `rate_limited` (quy tắc 8.26, dùng chung giới hạn với tra cứu), không câu xã giao. Endpoint đọc / sửa chữ (#27–#28, FDK2 phần 1): chữ lấy từ `contract/examples/attachment_text.json` (đổi `F1.` thành `F{index}.` như mock backend), chỉ trả khi tệp `ready`; `PATCH` kiểm `chunk_id`, độ dài 1–2000, đoạn không có ⇒ 422, che PII lại rồi lưu.

Chế độ tình huống: handler đọc `mode` trong body. `mode = lookup` (hoặc không gửi) ⇒ như cũ. `mode = case_analysis` ⇒ dùng kịch bản `case_*` đang chọn; nếu kịch bản đang chọn là kịch bản tra cứu (`answered`, `fallback`…) ⇒ dùng `case_answered`. `/meta` mock có `case_analysis {enabled: true, experimental: true, …}` và `texts.case_refusal` (lấy từ ví dụ `meta.json` v2.1.0 nếu có).

Ghi chú: câu trả lời mock **không phụ thuộc câu hỏi** (luôn là ví dụ trong contract); id, `conversation_id`, `reply_to`, thời điểm được thay cho khớp hội thoại hiện tại. Tin assistant được lưu vào `db` với `state = pending` trước `message.created`, cập nhật khi xong — giống backend thật.

#### 10.9.5 SSE và dữ liệu văn bản
- `sse.ts`: đọc file `sse_*.txt` (import `?raw`), tách khung theo dòng trống, phát qua `ReadableStream` với khoảng cách 300–900 ms giữa các khung (khung `generating` giữ 2–4 s); thêm `: ping` khi một khoảng chờ > 3 s. Response header `Content-Type: text/event-stream`, `Cache-Control: no-cache`.
- Chế độ tình huống khi **không có** file `.txt`: phát `message.created` → `analyzing` → `extracting_facts` → `retrieving` → `expanding_graph` → `generating` → `verifying` → `answer` → `done`; khoảng cách lâu hơn tra cứu (khung `generating` giữ 4–8 s). Câu trả lời mock giữ nguyên nội dung ví dụ, chỉ thay id, `conversation_id`, `reply_to`, thời điểm.
- `include_debug=true` ⇒ trả `debug` lấy từ ví dụ có debug; ví dụ không có debug ⇒ dùng `assistant_message_fallback_debug.json` phần `debug` (ghi chú trên UI mock là chấp nhận được).
- **Văn bản** (`/documents`, `/documents/{id}/outline`, `/units/{id}`): `npm run gen:mock-corpus` (script `tsx`) đọc `../data/corpus/documents.json` và `units.jsonl`, ánh xạ sang schema contract theo `contract/API_CONTRACT.md` mục 9 (cấp `chuong/muc/dieu/khoan/diem` → `chapter/section/article/clause/point`, `con_hieu_luc/het_hieu_luc` → `in_force/expired`, `layer` `chinh/tuy_chon/lich_su` → `core/supplementary/historical`), dựng `location` ("khoản 5 Điều 9 NĐ 332/2026", "điểm g khoản 2 Điều 7 Luật ANM 2025"), `Unit.text` theo contract 8.7, outline Chương → Mục → Điều; ghi `src/mocks/fixtures/corpus.json` (gitignore). Không có `data/corpus` ⇒ script in cảnh báo và mock chỉ phục vụ `documents.json` + `unit.json` trong `contract/examples/`.
- Mọi object mock được kiểm bằng type contract; `gen:mock-corpus` tự kiểm 5 đơn vị mẫu bằng JSON Schema rút từ `openapi.yaml` (dùng `ajv`) — thêm `ajv` vào devDependencies cho riêng việc này.

#### 10.9.6 Dùng lại trong test
- Vitest: `src/mocks/node.ts` (`setupServer(...handlers)`) cho component test cần gọi API.
- Playwright (FS1–FS6b): `webServer` chạy `npm run dev:mock`; chọn kịch bản bằng `page.addInitScript(() => localStorage.setItem("lqa.mockScenario", "<kịch bản>"))` hoặc `?scenario=`.

---

## 11. Yêu cầu phi chức năng

### 11.1 Truy cập
- Mọi điều khiển là phần tử thật (`button`, `a`, `input`, `label`); không gắn `onClick` lên `div`/`span`.
- Thứ tự Tab hợp lý; focus ring rõ (2 px `--accent`, offset 2 px) ở cả hai theme.
- Mở dialog/sheet ⇒ focus vào phần tử đầu, `Esc` để đóng, đóng xong trả focus về nút mở.
- Icon trang trí `aria-hidden`; nút chỉ có icon có `aria-label`.
- `StageProgress` `aria-live="polite"`; toast `role="status"`.
- Tôn trọng `prefers-reduced-motion`: tắt spinner xoay (thay bằng chấm), tắt cuộn mượt.
- `ApplicationTable` là `<table>` có `<caption>` ẩn thị giác "Đối chiếu tình tiết với điều kiện" và `<th scope="col">`; trên mobile thành danh sách thẻ nhưng giữ thứ tự đọc. `VerdictBadge`, `CaseLabelBadge` luôn có chữ.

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
| unit | Vitest | `parseCitations` (kể cả trên `rules` / `condition` / `conclusion` của ví dụ `case_*`), `streamReducer`, `mapErrorToUi`, `lib/format`, `lib/reason`, store `theme` (tính `dark`), zod schema đăng ký, `caseLabels` (mọi giá trị enum sinh từ schema đều có nhãn), giới hạn chờ FD25, store `prefs` không persist `mode` | Có |
| component | Vitest + Testing Library | `AssistantMessage` với **mọi** file `contract/examples/assistant_message_*.json`; `CitationCard` (2 nguồn); `StageProgress` (mọi stage); `Composer` (bộ đếm, Enter/Shift+Enter, khoá gửi); `ThemeToggle`; `CaseAnalysisCard` với mọi `assistant_message_case_*.json` đang có; `ApplicationTable` có dòng `verdict = null`; `ModeToggle` (ẩn/hiện theo `/meta`, `aria-pressed`) | Có |
| e2e (MSW) | Playwright + `npm run dev:mock` | 12.2 | Có |
| a11y | `@axe-core/playwright` | mọi màn, cả 2 theme | Có |
| e2e (backend mock) | Playwright + backend `QA_MODE=mock` (`npm run test:e2e:backend`) | 12.2, cùng file spec | Có từ FS7 (job riêng, khởi động backend) |
| e2e thật | Playwright + backend thật | 1 câu hỏi `llm` + 1 câu `extractive` | Không (chạy tay trên máy demo) |

### 12.2 Kịch bản E2E
Một bộ spec chạy được cả hai đích. Helper `useScenario(page, name)` trong `e2e/fixtures.ts`:
- Đích MSW (FS1–FS6b): `page.addInitScript` đặt `localStorage["lqa.mockScenario"]`.
- Đích backend mock (FS7): `page.route('**/api/v1/conversations/*/messages', r => r.continue({ headers: { ...r.request().headers(), 'x-mock-scenario': name } }))`.
Đích chọn bằng biến môi trường `E2E_TARGET=msw|backend`. Kịch bản chỉ có ở MSW (`drop`, `rate_limited`, `not_ready`) được `test.skip` khi `E2E_TARGET=backend` nếu backend chưa hỗ trợ. **Không** thêm code test vào app.

| # | Kịch bản | Kiểm |
|---|---|---|
| E1 | Đăng ký → đăng xuất → đăng nhập (có/không Ghi nhớ) | token ở đúng storage; reload giữ/mất phiên đúng |
| E0 | Trang chủ `/` khi chưa đăng nhập | hiện đủ 5 khối 9.11; "Đăng ký sử dụng" → `/register`; "Tra cứu văn bản" → `/login?next=/documents`; không có request nào ngoài `/meta` |
| E2 | Truy cập `/chat` khi chưa đăng nhập | về `/login?next=/chat`; đăng nhập xong quay lại `/chat` |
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
| E18 | Chọn "Phân tích tình huống" → gửi (kịch bản `case_answered`, chưa có ví dụ thật thì `case_fallback`) | thấy stage "Trích tình tiết" → thẻ IRAC + nhãn "Thử nghiệm" |
| E19 | `case_out_of_scope` | chỉ câu từ chối, không bảng Áp dụng |
| E20 | `case_fallback` | hộp giải thích khung đối chiếu đặt trước "Vấn đề"; nhãn "Chưa tự kết luận (trích căn cứ)" |
| E21 | `case_disabled` | công tắc ẩn; gửi tình huống (qua thẻ mẫu khi `/meta` cũ còn trong cache) ⇒ toast, công tắc về "Tra cứu" |
| E22 | Reload trang | công tắc về "Tra cứu" (không persist) |

E3–E17 phải vẫn pass (chế độ tra cứu không đổi). `case_disabled`, `case_rate_limited` chỉ có ở MSW (mock backend chưa có) ⇒ `test.skip` E21 khi `E2E_TARGET=backend`.

Tệp đính kèm (FDK1, FDK2; `e2e/attachments.e2e.ts`; PRD backend E.5, E.9). Đích backend: `playwright.config.ts` đặt `ATTACHMENTS_ENABLED=true`, `DOC_CHECK_ENABLED=true` (backend mock chạy bộ kiểm tra thật trên chữ của ảnh mẫu, ra cùng 6 căn cứ như ví dụ); `useScenario` gắn header `X-Mock-Scenario` cho cả `POST …/attachments`; `withFilesOff(page)` sửa `/meta` để tắt tệp cho E30 (MSW: kịch bản `attachments_off`). Ở đích backend, các lệnh chờ trong file này tối đa 30 giây: backend đọc từng tệp một (mock 2,4–3 giây mỗi tệp), 4 worker chạy song song có thể xếp hàng quá 10 giây.

| # | Kịch bản | Kiểm |
|---|---|---|
| E23 | "Kiểm tra văn bản" → 📎 ảnh ở trang mới | tạo hội thoại, nội dung đang gõ theo sang; "Đang đọc…" + gửi khoá → "Sẵn sàng"; request có `mode: doc_check` và đúng `attachment_ids`; thấy thẻ kết quả, khay trống, "Tệp 1 · tên" dưới câu hỏi |
| E24 | Tệp `.txt`, ảnh > `max_mb` | lý do dưới composer; không có request tải lên; không tạo hội thoại |
| E25 | `attachment_warning` | hộp thoại `ID_DOCUMENT`; "Gỡ tệp" ⇒ `DELETE`, khay trống; tải lại → "Vẫn dùng" ⇒ thẻ có dòng cảnh báo, gửi được |
| E26 | (FDK2 phần 2) `doc_check` → `DocCheckCard` | tóm tắt "6 căn cứ: 4 hợp lệ, 1 hết hiệu lực, 1 không tồn tại, 0 ngoài phạm vi"; 6 căn cứ (NĐ 13/2023 "Hết hiệu lực", khoản 9 Điều 53 "Không tồn tại"); 150.000.000 đồng "Không khớp", "Quy định: từ 70.000.000 đồng đến 100.000.000 đồng"; câu miễn trừ; "Tệp 1 · trang 1 · đoạn 4" mở trình xem, đoạn 4 trong khung nhìn; mã `ND330_2026.D53.K3.Pa` ⇒ trang Điều 53 `?hl=`; tải lại ⇒ thẻ và dải tệp vẫn còn |
| E27 | `doc_check` không tệp; `attachment_failed` | gửi khoá, Enter không gửi; thẻ hiện lỗi đọc tệp, gửi vẫn khoá |
| E28 | 📎 ở "Tra cứu" / "Phân tích tình huống" | không mở hộp chọn tệp; gợi ý + nút chuyển ⇒ đang ở "Kiểm tra văn bản" |
| E29 | `attachment_expired` (chỉ MSW) | gửi ⇒ 410 ⇒ lý do dưới composer, thẻ xám "Đã hết hạn…", gửi khoá |
| E30 | `attachments_off` (MSW) / `/meta` gốc (backend) | không có 📎, không có "Kiểm tra văn bản" |
| E31 | (FDK2 phần 1) "Xem chữ" trên thẻ sẵn sàng | bảng "Tệp 1 · tên" có ảnh, "Trang 1", 5 đoạn; "Sửa đoạn 2" ⇒ focus ô nhập; "Lưu" ⇒ `PATCH {chunk_id: "F1.P1.C2", text}`, đoạn hiện số điện thoại đã che "[SĐT]" + "Đã sửa", focus về "Sửa"; Esc ⇒ focus về "Xem chữ"; mở lại vẫn còn bản sửa |

Thêm axe (sáng + tối) khi hộp thoại cảnh báo mở, trên thẻ tệp, trong trình xem chữ (đang đọc và đang sửa) và trên thẻ kết quả kiểm tra. E3–E22 vẫn pass.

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
| 1.6 | Trang `/_styleguide` (chỉ khi `import.meta.env.DEV`): mọi token, nút, chip, badge, khung viền kép, `Ornament`, vùng da bọc sách ở cả 2 theme |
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
| 3.5 | Trang chủ công khai `HomePage` + `BookShelf` (9.11) |
| 3.6 | E2E E0, E12 (phần không cần gửi câu hỏi), E17 |

**DoD**: bố cục đúng ở 3 viewport cả 2 theme, khớp ảnh trong `docs/design/LegalQA-ThuVienLuat/*/anh-chup/`; CRUD hội thoại chạy với MSW, reload vẫn giữ; trang chủ mở được khi chưa đăng nhập; axe 0 lỗi serious.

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

**DoD**: mọi file ví dụ render không lỗi ở cả 2 theme; thẻ đồ thị có màu teal + nhãn chữ + lý do.

### FS6 — Panel kỹ thuật + Tra cứu văn bản
| # | Việc |
|---|---|
| 6.1 | `DebugPanel` (9.8) |
| 6.2 | `DocumentsPage`, `OutlineTree`, `UnitReader`, tô `?hl=`, Điều trước/sau (9.9, 10.7) |
| 6.3 | E2E E14, E15 |

**DoD**: từ một câu trả lời mở được panel kỹ thuật và Điều gốc có khoản được tô; tải lười đúng chunk.

### FS6b — Chế độ phân tích tình huống (thử nghiệm)
Điều kiện: FS4–FS6 đã sign-off; PRD v1.3 đã sign-off.

| # | Việc |
|---|---|
| 6b.1 | Kiểm `info.version` (mục 3): ≥ 2.1.0 ⇒ `npm run gen:api`; = 2.0.0 ⇒ làm C1 theo **đúng** `docs/PRD.md` phụ lục B, chạy `openapi-spec-validator` + `validate_examples.py`, ghi `API_CONTRACT.md` mục 12 và SESSION_LOG; < 2.0.0 ⇒ dừng. Type mới export ở `src/api/types.ts` |
| 6b.2 | `lib/caseLabels.ts` (phụ lục B.2) + unit test lặp qua enum sinh từ schema |
| 6b.3 | `ModeToggle`, `prefs.mode` không persist, `Composer` gửi `mode`, FD24 (ẩn khi tắt, xử lý `MODE_UNAVAILABLE`) |
| 6b.4 | `StageProgress` chế độ tình huống (9.5.1) |
| 6b.5 | `CaseAnalysisCard`, `CaseFactsSummary`, `ApplicationTable`, `CaseLabelBadge`, `VerdictBadge`, badge + hộp giải thích (9.5.5) |
| 6b.6 | `DebugPanel` phần tình huống, `CaseCheckSection` (9.8) |
| 6b.7 | FD25 giới hạn chờ khôi phục theo chế độ |
| 6b.8 | MSW: `mode`, kịch bản `case_*`, `/meta.case_analysis` (10.9.4–10.9.5); 2 thẻ câu hỏi mẫu tình huống (9.4) |
| 6b.9 | Test: unit + component (12.1), E2E E18–E22, chạy lại E3–E17 |

**DoD**: mọi file `assistant_message_case_*.json` đang có render đúng ở cả 2 theme và 3 viewport; công tắc ẩn khi tắt; E18–E22 pass với MSW; E3–E17 vẫn pass; axe 0 lỗi serious/critical; rà code không có chỗ nào parse `content` để dựng IRAC; bản build không chứa MSW.

> **Mốc cứng sau FS6b** (trước đây: sau FS6): dừng làm giao diện, ghi "UI hoàn tất với MSW" vào `docs/logs/frontend/FS6b.md`. Nhóm chuyển sang PRD backend v2.1 (phụ lục C) và backend S0–S2. **Không** làm thêm tính năng UI trong lúc chờ.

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

### FDK1 — Tệp đính kèm (giao diện, nhánh `feat/attachments`)
Điều kiện: backend có 6 endpoint tệp ở `QA_MODE=mock` (DK1), contract v2.3.0. Nguồn: `docs/PRD.md` phụ lục E.9, E.3.5, E.7. Log: `docs/logs/frontend/FDK1.md`.

| # | Việc |
|---|---|
| FDK1.1 | `gen:api` theo v2.3.0; type `Attachment*`; nhãn `lib/attachmentLabels.ts` (phụ lục B.3) + test lặp qua enum |
| FDK1.2 | `ModeToggle` 3 lựa chọn (FD28), `lib/modes.ts` |
| FDK1.3 | MSW: 4 endpoint tệp (#23–#26), kịch bản `attachment_*`, `attachments_off`; `/meta.doc_check` bật |
| FDK1.4 | `AttachButton`, khay + thẻ, tải ngay, poll 1 s / 120 s, đếm n/20; FD29 |
| FDK1.5 | Kiểm ở client theo `/meta.attachments` |
| FDK1.6 | Gợi ý chuyển chế độ ngoài "Kiểm tra văn bản"; gửi khoá khi chưa có tệp sẵn sàng |
| FDK1.7 | Hộp thoại `ID_DOCUMENT` / `PERSONAL_DATA_LIST`, dòng cảnh báo trên thẻ, `PrivacyNotice` |
| FDK1.8 | Lỗi `ATTACHMENT_*` khi gửi (FD31) |
| FDK1.9 | E2E E23–E25, E27–E30 + axe, cả 2 đích |
| FDK1.10 | Tài liệu: PRD này v1.5, log FDK1 |

**DoD**: E23–E25, E27–E30 pass trên MSW và backend mock (E29 chỉ MSW); E1–E22 vẫn pass; axe 0 lỗi serious/critical; không số giới hạn nào hard-code.

### FDK2 — Kiểm tra văn bản (2 phần)
**Phần 1 — trình xem chữ (không cần DK2)**. Điều kiện: endpoint #27–#28 ở backend `QA_MODE=mock` (DK1), ví dụ `attachment_text.json`. Log: `docs/logs/frontend/FDK2.md`.

| # | Việc |
|---|---|
| FDK2.1 | MSW: `GET` / `PATCH /attachments/{id}/text` (#27–#28) + unit test |
| FDK2.2 | `useAttachmentText`, `saveChunk` (`attachments.ts`), khoá cache `attachmentText` |
| FDK2.3 | `AttachmentViewer`: ảnh của người dùng hoặc "Tệp gốc không được lưu…", chữ theo trang / đoạn, ⚠ trang `LOW_CONFIDENCE`, "Đã sửa" |
| FDK2.4 | Sửa một đoạn: ô nhập, "Huỷ" / "Lưu", 410 ⇒ thẻ xám, lỗi dưới đoạn |
| FDK2.5 | "Xem chữ" trên thẻ sẵn sàng; "Mở trình xem để kiểm tra" ở dòng `LOW_CONFIDENCE` |
| FDK2.6 | E2E E31 + axe trong trình xem, cả 2 đích |
| FDK2.7 | Tài liệu: PRD này v1.6, log FDK2 |

**DoD phần 1**: E31 pass trên MSW và backend mock; E1–E30 vẫn pass; axe 0 lỗi serious / critical trong trình xem (đang đọc và đang sửa), sáng và tối.

**Phần 2 — kết quả kiểm tra (sau DK2, duyệt 2026-12-20)**. Điều kiện: ví dụ `assistant_message_doc_check.json`, `meta.json.doc_check`; backend `DOC_CHECK_ENABLED`.

| # | Việc |
|---|---|
| FDK2.8 | MSW: bỏ phần giả `/meta.doc_check` + 409; câu `doc_check` trả ví dụ thật qua stage `checking_references` |
| FDK2.9 | Nhãn kết quả căn cứ / con số (contract 6), `chunkLabel` |
| FDK2.10 | `DocCheckCard`; trình xem mở được tệp trên server, tới đúng đoạn |
| FDK2.11 | `AssistantMessage` hiện thẻ (`refused` ⇒ `content`); `StageProgress` một dòng cho `doc_check` |
| FDK2.12 | Dải tệp dưới câu hỏi (`attachment_ids` của câu trả lời), mở trình xem, xám khi hết hạn |
| FDK2.13 | E2E: E23 tới thẻ kết quả, E26, E30 ở backend sửa `/meta`; axe trên thẻ; backend `DOC_CHECK_ENABLED=true` |
| FDK2.14 | Tài liệu: PRD này v1.7, log FDK2 phần 2 |

**DoD phần 2**: E26 pass trên MSW và backend mock; E1–E31 vẫn pass; axe 0 lỗi serious / critical trên thẻ kết quả, sáng và tối. `AttachmentCitationChip` hoãn cùng DK3.

### FT1 — Font và màu chữ (1.8, nhánh `style/font`)
Người dùng mở riêng cho việc chỉnh giao diện này (2026-12-21), ngoài giai đoạn đóng băng tính năng.

| # | Việc |
|---|---|
| FT1.1 | Cài `@fontsource/be-vietnam-pro`, gỡ `@fontsource/eb-garamond` |
| FT1.2 | `--font-sans` = Be Vietnam Pro; bỏ `--font-serif`, nút và `ThemeToggle` dùng `font-sans` |
| FT1.3 | Hạ cỡ chữ nội dung (8.2) |
| FT1.4 | `--fg`, `--fg-2`, `--fg-muted` đậm màu hơn ở nền sáng, sáng hơn ở nền tối (8.1) |
| FT1.5 | Ảnh xem trước 390 / 1440 px, sáng và tối, người dùng duyệt |
| FT1.6 | Tài liệu: PRD này v1.8, log FT1 |
| FT1.7 | Kiểm tra cuối phiên, E2E MSW + backend, axe |
| FT1.8 | FD34: thẻ căn cứ hiện lần lượt; kiểm tra trong test FD27 |

**DoD**: E0–E31 vẫn pass ở MSW và backend mock; axe 0 lỗi serious / critical ở cả hai nền; test FD27 kiểm độ trễ thẻ (0, 200 ms) và lịch sử không có hiệu ứng.

### FS8 — Giao diện admin (tuỳ chọn)
Đăng nhập admin (`/admin/login`, token riêng `sessionStorage["lqa.admin"]`), danh sách phản hồi (lọc 👍/👎, cursor), trang thống kê (`/admin/stats`, gồm khối `graph`). Chỉ làm khi FS0–FS7 xong và còn thời gian.

**Thứ tự cắt nếu thiếu thời gian**: FS8 → **FS6b** (khi đó backend đặt `CASE_ANALYSIS_ENABLED=false`) → mục lục + Điều trước/sau ở FS6 (giữ trang đọc Điều mở từ thẻ căn cứ) → E2E ở viewport 1024 → popover ghi chú 👎. **Không cắt**: theme Sáng/Tối, `StageProgress`, thẻ căn cứ đồ thị, panel kỹ thuật, khôi phục rớt mạng.

---

## 14. Rủi ro

| Rủi ro | Ảnh hưởng | Giảm thiểu |
|---|---|---|
| Contract v2.0.0 chưa xong | Type sai, phải viết lại lớp API | FS0 làm đầu tiên (0,5 ngày) |
| MSW lệch backend thật (thứ tự sự kiện, mã lỗi, phân trang) | Lỗi lộ ra muộn ở FS7 | Mock dùng chính `contract/examples/` + type contract; unit test mock; một bộ E2E chạy cả 2 đích |
| UI kéo dài, lấn thời gian backend | Không kịp parity / demo thật | Mốc cứng sau FS6b; thứ tự cắt mục 13 |
| Ví dụ `case_answered` chưa có (chờ S5 chạy Ollama thật) | Không kiểm được thẻ IRAC đầy đủ (có nhãn kết luận thật) | MSW dùng `case_fallback`; component test chạy lại khi có file; **không** viết tay ví dụ |
| Câu tình huống chậm (30–60 s, chưa đo) | Người dùng tưởng treo | `StageProgress` 6 bước + đồng hồ giây + câu chân "thường mất 30–60 giây"; FD25 |
| Người dùng tin nhãn kết luận như tư vấn pháp lý | Hiểu sai, rủi ro khi bảo vệ | FD23: nhãn "Thử nghiệm" + câu miễn trừ ở mọi chỗ; không hiện số liệu chất lượng |
| Logic mock lọt vào bản build | App demo gọi dữ liệu giả | FD18 + `check:no-msw` trong CI |
| nginx / proxy giữ buffer SSE | Stage hiện dồn cục, timeout | `proxy_buffering off`, `X-Accel-Buffering: no` (backend), heartbeat 15 s |
| Rớt mạng làm thư viện gửi lại POST | Hỏi trùng, tốn GPU | `onerror` luôn `throw`; E11 |
| Token trong storage bị XSS đọc | Lộ tài khoản | FD6, CSP, rule ESLint |
| Mã trích dẫn LLM viết sai định dạng | Chip không hiện | Token không khớp giữ nguyên chữ; test với dữ liệu thật |
| Màu tối không đạt tương phản | Fail a11y | Token đã tính tỉ lệ (8.1); axe ở cả 2 theme |
| Font serif tiếng Việt hiển thị dấu xấu ở cỡ nhỏ | Khó đọc | Không dùng chữ nội dung < 14 px (8.2); kiểm trên Windows + Chrome ở FS1 |
| Thời gian ít (backend + frontend + báo cáo) | Trễ | Thứ tự cắt mục 13 |

---

## 15. Câu hỏi mở (không chặn FS0–FS1)
| ID | Câu hỏi | Mặc định |
|---|---|---|
| FQ1 | Tên thương hiệu chính thức? | "LegalQA" (sửa một hằng số) |
| FQ2 | Thời hạn token: không ghi nhớ / ghi nhớ? | 12 giờ / 30 ngày (backend cấu hình) |
| FQ3 | Có làm FS8 (admin UI) không? | Không, trừ khi thầy yêu cầu |
| FQ4 | Câu hỏi mẫu ở trang mới có cần đổi theo bộ DEV đã kiểm tra là trả lời tốt? | Dùng 4 câu ở 9.4; nhóm thay bằng câu đã chạy thử `answered` trước demo |
| FQ5 | Có hiển thị nhãn kết luận tình huống trong danh sách lịch sử hội thoại không? | Không |
| FQ6 | Có nút chuyển một câu trả lời tra cứu thành "phân tích tình huống" (gửi lại cùng câu với `mode` mới) không? | Không (ngoài phạm vi) |
| FQ7 | Giới hạn 1.000 ký tự có đủ cho lời kể tình huống? | Theo backend (PRD Q8: giữ 1.000); frontend chỉ đọc `/meta.limits` |
| FQ8 | Câu "tối đa 3 câu/phút" ở composer đang viết cứng, `/meta` không có giá trị rate limit | Viết cứng trong `caseLabels.ts`; đổi nếu backend đổi `RATE_LIMIT_CASE` |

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
### B.1 Chung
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

### B.2 Chế độ tình huống (`lib/caseLabels.ts` — chép đúng)
| Nhóm | Nhãn |
|---|---|
| `CaseLabel` | `violation` "Có dấu hiệu vi phạm" · `no_violation` "Không vi phạm" · `obligation_required` "Phải thực hiện nghĩa vụ" · `needs_more_info` "Cần thêm thông tin" · `out_of_scope` "Ngoài phạm vi văn bản" · `no_conclusion` "Chưa tự kết luận (trích căn cứ)" |
| `ApplicationVerdict` | `met` "Đáp ứng" · `not_met` "Không đáp ứng" · `unclear` "Chưa rõ" |
| `CaseRole` | `controller` "Bên kiểm soát dữ liệu" · `processor` "Bên xử lý dữ liệu" · `third_party` "Bên thứ ba" · `state_agency` "Cơ quan nhà nước" · `data_subject` "Chủ thể dữ liệu" · `unknown` "Chưa rõ" |
| `CaseDomain` | `general` "Chung" · `advertising` "Quảng cáo" · `employment` "Lao động" · `recruitment` "Tuyển dụng" · `health_insurance` "Sức khoẻ, bảo hiểm" · `banking_finance` "Tài chính, ngân hàng" · `social_media` "Mạng xã hội" · `cloud_computing` "Điện toán đám mây" · `children` "Trẻ em" · `other` "Khác" |
| `CaseDataType` | `basic` "Dữ liệu cá nhân cơ bản" · `sensitive` "Dữ liệu cá nhân nhạy cảm" · `children` "Dữ liệu của trẻ em" · `biometric` "Dữ liệu sinh trắc học" · `location` "Dữ liệu vị trí" · `unknown` "Chưa rõ" |
| `CaseAction` | `collection` "Thu thập" · `sharing_disclosure` "Chia sẻ, cung cấp" · `trading` "Mua bán" · `cross_border_transfer` "Chuyển dữ liệu ra nước ngoài" · `breach` "Lộ, lọt dữ liệu" · `advertising` "Quảng cáo" · `deletion` "Xoá, huỷ" · `request_refusal` "Từ chối yêu cầu của chủ thể" · `monitoring` "Giám sát" · `storage` "Lưu trữ" · `consent_withdrawal` "Rút lại sự đồng ý" · `credit_scoring` "Chấm điểm tín dụng" · `document_verification` "Xác thực giấy tờ" · `public_disclosure` "Công khai" |
| `CaseConsent` | `given` "Có đồng ý" · `not_given` "Không đồng ý" · `silence` "Im lặng (không trả lời)" · `withdrawn` "Đã rút lại" · `unknown` "Chưa rõ" |
| `paid` | `true` "Có thu tiền" · `false` "Không thu tiền" · `null` (không hiện) |
| `facts.source` | `llm` "Mô hình" · `rule` "Quy tắc" |
| `FormatIssueCode` | `F1` "Thiếu mục" · `F2` "Nhãn không hợp lệ" · `F3` "Dòng Quy định không có mã căn cứ" · `F4` "Dòng Áp dụng sai dạng" · `LLM` "Lỗi gọi mô hình" |
| `CheckIssueCode` (thêm) | `KL1` "Kết luận chắc chắn trong khi mọi tình tiết đều chưa rõ" |
| `CaseSection` | `rules` "Quy định" · `application` "Áp dụng" · `conclusion` "Kết luận" |
| Stage (chế độ tình huống) | `extracting_facts` "Đang trích tình tiết…" · `generating` "Đang phân tích theo IRAC…" · `regenerating` "Phân tích chưa đạt kiểm tra, đang soạn lại…" · `fallback` "Chuyển sang khung đối chiếu…" (các stage còn lại dùng nhãn tra cứu) |
| Status (chế độ tình huống) | `fallback` "Khung đối chiếu" (thay "Trích nguyên văn") |
| Công tắc | "Tra cứu" · "Phân tích tình huống" · "Thử nghiệm" |
| Câu cố định | chân thẻ (FD23) · hộp giải thích (9.5.5) · placeholder và gợi ý composer (9.6) · toast FD24 · BUSY có ETA (10.6) |

### B.3 Tệp đính kèm (`lib/attachmentLabels.ts`)
| Nhóm | Nhãn |
|---|---|
| `AttachmentWarningCode` (trên thẻ) | `ID_DOCUMENT` "Có vẻ là giấy tờ tùy thân" · `PERSONAL_DATA_LIST` "Danh sách dữ liệu của nhiều người" · `LAW_TEXT` "Văn bản luật đã có trong hệ thống" · `LOW_CONFIDENCE` "Chữ đọc chưa chắc chắn" (+ "(trang n)") · `NO_TEXT` "Không đọc được chữ" · `TRUNCATED_PAGES` "Chỉ đọc các trang đầu". `LAW_TEXT`, `TRUNCATED_PAGES` hiện `warning.message` của backend |
| Trạng thái tệp | `processing` "Đang đọc" · `ready` "Sẵn sàng" · `failed` "Không đọc được" |
| Chế độ | `doc_check` "Kiểm tra văn bản"; stage `checking_references` "Đang kiểm tra các căn cứ được viện dẫn…" |
| Câu cố định | placeholder "Đính kèm văn bản rồi nhập yêu cầu, ví dụ: Kiểm tra giúp tôi các căn cứ được viện dẫn trong văn bản này." · "Hãy đính kèm văn bản cần kiểm tra (nút ghim bên trái) rồi gửi." · "Đang đọc chữ trong tệp, gửi được khi tệp sẵn sàng." · "Tệp dùng ở chế độ Kiểm tra văn bản." · "Chuyển sang Kiểm tra văn bản" |
| Kết quả kiểm tra (`REFERENCE_RESULT_LABELS`, `NUMBER_RESULT_LABELS`, `DOC_CHECK_TEXTS`) | căn cứ: `ok` "Hợp lệ" · `expired` "Hết hiệu lực" · `not_found` "Không tồn tại" · `out_of_corpus` "Ngoài phạm vi dữ liệu (không kết luận)" · `unresolved` "Không xác định được văn bản"; con số: `match` "Khớp" · `mismatch` "Không khớp" · `not_checkable` "Không đối chiếu được"; "Kết quả kiểm tra văn bản" · "Căn cứ được viện dẫn" · "Đối chiếu con số" · "Quy định: …" · "Tệp đã hết hạn" · "Tệp n · trang p · đoạn k" · tóm tắt "Đã kiểm tra {n} căn cứ được viện dẫn: {ok} hợp lệ, {exp} hết hiệu lực, {nf} không tồn tại, {oc} ngoài phạm vi dữ liệu[, {u} không xác định được văn bản]." |
| Trình xem chữ (`VIEWER_TEXTS`) | "Xem chữ" · "Mở trình xem để kiểm tra" · mô tả "Chữ đọc được từ tệp. Đoạn nào đọc sai thì sửa lại trước khi gửi. Số điện thoại, email, số giấy tờ được che khi lưu." · "Tệp gốc không được lưu, chỉ còn phần chữ đã đọc." · "Trang n" · "Đoạn k" · "Đã sửa" · "Sửa" / "Huỷ" / "Lưu" · "Không có chữ nào trong tệp." · "Không lưu được đoạn này. Vui lòng thử lại." |

---

## Phụ lục C — Tác động lên PRD backend (`docs/PRD.md` v2.0) — cho nhóm, không phải việc của Claude Code ở nhánh frontend
**Trạng thái (11/11/2026)**: PRD backend v2.1 đã áp dụng các mục dưới (D21, session SA, bảng `users`). Ghi chú thêm cho v1.3: mock backend (`docs/PRD.md` 10.1) chưa có kịch bản `case_disabled`, `case_rate_limited` ⇒ nếu cần E2E đích backend cho E21 thì nhánh backend bổ sung.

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
| 1.8 | 2026-12-21 | **Font và màu chữ** (FT1): FD11 + FD33 chữ nội dung Be Vietnam Pro thay EB Garamond (tiêu đề giữ Cormorant); mục 6 dòng Font; 8.1 `--fg`, `--fg-2`, `--fg-muted` mới kèm tỉ lệ tương phản; 8.2 cỡ chữ nội dung nhỏ lại; FD34 thẻ căn cứ hiện lần lượt sau hiệu ứng gõ chữ; mục 13 FT1 |
| 1.7 | 2026-12-21 | **Kết quả kiểm tra văn bản** (FDK2 phần 2) theo `docs/PRD.md` E.5, contract 5.7 (sau DK2): 9.6 `DocCheckCard`, trình xem mở từ server tới đúng đoạn, dải tệp dưới câu hỏi, `StageProgress` một dòng; 10.9 MSW trả `doc_check` thật; 12.2 E23 tới thẻ, E26, axe trên thẻ, `DOC_CHECK_ENABLED` ở đích backend, `withFilesOff`; mục 13 FDK2.8–2.14; B.3 nhãn kết quả |
| 1.6 | 2026-12-16 | **Trình xem chữ của tệp** (FDK2 phần 1) theo `docs/PRD.md` E.9 `AttachmentViewer`, contract #27–#28: FDK2 tách 2 phần (phần 2 chờ DK2); 9.6 `AttachmentViewer`; 10.9 MSW #27–#28; 12.2 E31, axe trong trình xem, chờ 30 giây ở đích backend; phụ lục B.3 nhãn trình xem |
| 1.5 | 2026-12-15 | **Tệp đính kèm** (FDK1) theo `docs/PRD.md` phụ lục E.9, contract v2.3.0: FD28–FD32 (📎 cần cả `attachments` và `doc_check` bật, tệp đầu tạo hội thoại, khay không persist, lỗi `ATTACHMENT_*` dưới composer — bong bóng làm sau, không kéo-thả / dán); 9.6 phần tệp; 10.6 lỗi `ATTACHMENT_*`; 10.9.4 kịch bản `attachment_*`, `attachments_off`; 12.2 E23–E30; mục 13 FDK1, FDK2; phụ lục B.3 |
| 1.4 | 2026-11-21 | **FD27**: câu trả lời mới hiện dần từng chữ (sau kiểm tra trích dẫn, không phải stream token); mục 2.2 dẫn sang FD27 |
| 1.3 | 2026-11-11 | **Chế độ "Phân tích tình huống"** (Ch.20B, IRAC, thử nghiệm) theo `docs/PRD.md` v2.1 phụ lục B (contract v2.1.0): FD21–FD26 (công tắc không persist, thẻ IRAC từ `case_analysis`, nhãn "Thử nghiệm", ẩn khi tắt / `MODE_UNAVAILABLE`, giới hạn chờ theo chế độ, bộ sinh `extractive` ⇒ khung đối chiếu); 9.5.5 `CaseAnalysisCard`; `StageProgress` 6 bước; `ModeToggle`; phần tình huống trong panel kỹ thuật; 2 thẻ mẫu tình huống (lưới 6 thẻ); lỗi `MODE_UNAVAILABLE`, `BUSY` có ETA; MSW `case_*`; E18–E22; phiên **FS6b**, mốc cứng dời sang sau FS6b; phụ lục B.2 nhãn |
| 1.2 | 2026-11-07 | **Chốt giao diện "Thư viện luật" tông đỏ đô** (FD19): thay toàn bộ token 8.1 (thêm nhóm "da bọc sách", teal cho GraphRAG thay cam), kiểu chữ 8.2 (Cormorant Garamond + EB Garamond + IBM Plex Mono, khung viền kép, `Ornament`, góc vuông), logo 8.5; **trang chủ công khai `/`** (FD20, 9.11, E0, FS 3.5) và chuyển chat sang `/chat`, `/chat/:id`; `LeftNav` nền da, `ThemeToggle` lên `TopBar`; bỏ mục "Cài đặt" của mockup; nguồn thiết kế = trang canvas "Thư viện luật" + `LegalQA-ThuVienLuat.zip` |
| 1.1 | 2026-11-06 | **Làm giao diện trước**: FS1–FS6 không cần backend, mock bằng MSW (FD17, FD18, mục 10.9); bỏ Prism; thêm scripts `dev:mock`, `gen:mock-corpus`, `test:e2e:backend`, `check:no-msw`; kịch bản mock `drop`, `rate_limited`, `not_ready`; một bộ E2E chạy 2 đích (MSW / backend); FS7 thành phiên ghép nối; mốc cứng sau FS6; PRD backend v2.1 (phụ lục C) hoãn tới sau FS6. Contract v2.0.0 (FS0) vẫn làm đầu tiên |
| 1.0 | 2026-11-06 | Bản đầu |
