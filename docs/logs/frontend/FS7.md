# FS7 — Ghép nối backend, hoàn thiện, đóng gói (2026-11-17 → 19) — XONG, đã sign-off (2026-11-20)

Đặc tả: `docs/PRD_FRONTEND.md` (v1.3) mục 13 (FS7), 11.1, 11.3, 11.4, 12.1, 12.2. Code nằm trong `frontend/`, cộng thêm service `web` trong `docker-compose.yml` và job `frontend-e2e-backend` trong `.github/workflows/ci.yml` (chỉ thêm khối mới). Không sửa `backend/`: chỉ **chạy** backend chế độ mock để test.

## Quyết định của người dùng (2026-11-17)
- Duyệt FS6. Duyệt danh sách việc FS7, kể cả việc thêm service `web` vào `docker-compose.yml` dùng chung.
- 2026-11-19: contract lên v2.2.0 (backend X1 "câu xã giao" = v2.1.0, C1 "khung chế độ tình huống" = v2.2.0). Thêm việc **7.7 đồng bộ contract** vào FS7. **FS6b (giao diện tình huống) đợi backend** có ví dụ câu trả lời tình huống thật (C2/C3).

## Đã làm
- **7.1** Ghép nối với backend `QA_MODE=mock`:
  - `npm run test:e2e:backend` chạy **cùng bộ spec** với đích backend. Playwright tự bật backend (`uv run uvicorn`, cổng 8010, không cần DB) và `npm run dev` (không MSW) proxy tới đó.
    - Biến môi trường ghi đè `.env` gốc: `APP_ENV=dev`, `MOCK_SCENARIO=answered`, độ trễ 2,4–3,0 s cho cả câu (khoảng 0,4–0,5 s mỗi bước; 0,3–0,6 s ban đầu quá ngắn, máy CI chậm gộp các bước lại nên E3, E10 và test giảm chuyển động đỏ, sửa 2026-11-20), giới hạn tần suất nới rộng vì E2E đăng ký rất nhiều tài khoản từ cùng một địa chỉ.
    - Script gọi thẳng CLI của Playwright, không qua shell, nên chạy được trên cmd/PowerShell và giữ nguyên tham số như `-g "E16|E17"`.
  - `useScenario` dùng cho cả 2 đích: MSW thì đặt `localStorage`; backend thì gắn header `X-Mock-Scenario` vào `POST …/messages`. Kịch bản chỉ MSW có (`drop`, `rate_limited`, `not_ready`) ⇒ `test.skip`, đúng 12.2. Gọi lại giữa test để đổi kịch bản (E8, test axe).
  - Test làm hết hạn phiên bằng cách sửa `lqa.mockdb` ⇒ chỉ chạy với MSW.
  - CI: thêm job `frontend-e2e-backend`, dùng lại đúng version action của các job đang có (`setup-uv@v10.3.3`, `setup-node@v7`).
  - ESLint: tắt `react-hooks/rules-of-hooks` cho `e2e/`. Thư mục này không có React, nhưng luật hiểu nhầm helper `useScenario` là hook.
  - Các chỗ lệch tìm được, và bên sai **so với contract**:

    | Hiện tượng | Bên sai | Đã làm |
    |---|---|---|
    | E3 đòi bước "Đang xếp hàng…" | **test**: contract 4.2 ghi `queued` "chỉ khi phải xếp hàng" | E3 chỉ còn đòi 5 bước xử lý |
    | E9 đòi đúng "sau 10 giây" | **test**: `Retry-After` do server chọn (MSW 10, backend 15) | khớp mọi số giây |
    | `GET /units/ND332_2026.D9` (và `D12.K4`) trả 404, trong khi mục lục của chính backend liệt kê Điều 9 | **backend mock** | ghi ở "Vấn đề cho backend"; E3 (phần câu lý do, link Điều) và E15 đánh `test.fixme` khi chạy với backend. App xử lý đúng: hiện mã khi không tải được vị trí, ẩn link khi không tìm được Điều |

  - Không phải sửa MSW: không thấy chỗ nào MSW làm khác contract.
- **7.2** E2E:
  - **E16** (mới): chọn Tối ⇒ tải lại ⇒ khung hình đầu đã tối (ghi lúc `DOMContentLoaded`: `html.dark` + `color-scheme: dark`, nền body tối). "Theo hệ thống" đổi theo hệ điều hành ngay, không cần tải lại.
  - **E17** (đã có từ FS3): thêm trang hội thoại có câu trả lời và trang đọc Điều có khoản được tô.
  - E1–E17 chạy ở 3 khổ trên cả 2 đích (bảng kết quả ở dưới).
- **7.3** Trợ năng, giảm chuyển động, trạng thái chung:
  - `prefers-reduced-motion`: spinner của khung tiến trình thành **chấm đứng yên**; sheet, menu, dialog hiện ra không trượt, không mờ dần; không cuộn mượt (đã có từ FS5). Có E2E cho cái chấm.
  - Rà 11.1:
    - không có `onClick` trên `div`/`span`;
    - focus ring 2 px `--accent` toàn cục;
    - dialog/sheet của Radix tự đưa focus vào, `Esc` để đóng, đóng xong trả focus về nút mở;
    - axe phủ mọi màn ở cả 2 theme (từ FS5–FS6).
  - Trạng thái chung (9.10) đã có đủ: skeleton, "Không tải được dữ liệu." + "Thử lại", hội thoại không tồn tại, banner mất mạng, trang 404.
- **7.4** Đóng gói. Ảnh image đã kiểm trên Docker Hub ngày 2026-11-17: `node:24.22.3-alpine3.24`, `nginx:1.30.6-alpine3.24`.
  - `frontend/Dockerfile` 2 tầng: build bằng Node (kèm `check:no-msw` và `check:csp`), rồi chép `dist/` sang nginx. Build context là thư mục gốc.
  - `frontend/Dockerfile.dockerignore`: `.dockerignore` gốc (của backend) loại trừ `frontend/`, nên file này thay thế nó khi build image web. Không sửa file dùng chung.
  - `frontend/nginx.conf`:
    - `try_files $uri /index.html`;
    - `/api/` chuyển sang `http://api:8000` với `proxy_buffering off`, `proxy_cache off`, `proxy_read_timeout 300s`, HTTP/1.1, có gửi `X-Forwarded-For`;
    - header CSP đúng 11.3 (script theme cho phép bằng `sha256`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`.
  - `npm run check:csp`: báo lỗi khi script theme trong `index.html` đổi mà CSP chưa cập nhật. Chạy trong CI và trong Docker build.
  - `docker-compose.yml`: service `web` (profile `app`, cổng `127.0.0.1:${WEB_PORT:-8080}`, phụ thuộc `api`).
  - **Chạy thử 2026-11-20** (`docker compose --profile app up -d --build`, `.env` của máy demo: `QA_MODE=real`, `WEB_PORT=8090`): 5 container lên; `/api/v1/health` qua nginx = `degraded` (PostgreSQL, Neo4j, Redis, engine `up`; Ollama `down` vì chưa bật). Header CSP, `nosniff`, `no-referrer` đúng.
    - SSE qua nginx **không dồn cục**: câu đầu (`extractive`) nhận `status` ở 0,04 s → 1,25 s → 2,57 s → 2,62 s, `answer` ở 2,84 s. Trong trình duyệt, khung tiến trình đổi theo từng bước (có lần cách nhau 1,1 s), rồi ra câu "Trích nguyên văn" kèm 2 thẻ căn cứ (LLM tắt ⇒ engine trích nguyên văn).
    - Theme Tối giữ đúng khi tải lại (script theme được CSP cho phép theo `sha256`).
    - Console báo 1 lỗi CSP `script-src eval`: zod 4 thử `Function("")` để chọn chế độ JIT (lỗi bị bắt, app vẫn chạy). Sửa: `z.config({ jitless: true })` trong `src/features/auth/schemas.ts`. Build lại ⇒ console sạch.
- **7.5** Chạy tay với backend thật (2026-11-20, Docker như 7.4, Ollama native 0.40.9 — CLAUDE.md ghi 0.40.6 —, `qwen3.5:4b` digest `d8b0f5e9760c` khớp). `verify_inputs.py`: dữ liệu, artifacts (PhoBERT `F1-D2-s42`, FAISS), đầu vào parity, engine vendored đều OK.
  - `llm`, lần đầu (mô hình chưa nạp): `status` ở 0,02 / 0,02 / 0,11 / 0,13 s, rồi đứng ở "Đang soạn câu trả lời…" tới 71,4 s ⇒ `answered`, 5 căn cứ, `llm_calls` 1.
  - `llm` trong trình duyệt (mô hình đã nạp): khung tiến trình đi đủ 5 bước, "Đang kiểm tra trích dẫn…" ở 7,9 s; nhãn "Đã kiểm tra trích dẫn", dòng phụ "Qwen3.5-4B · 7,3 giây", 5 thẻ (1 thẻ "Từ đồ thị tri thức" có câu lý do theo vị trí), link "Xem toàn văn Điều"; panel kỹ thuật mở đủ mục (thống kê, phân tích câu hỏi, 6 đoạn ngữ cảnh, bản nháp đầu, kiểm tra cuối). Console sạch.
  - `extractive`: 0,14 s, `fallback`, 2 căn cứ, `llm_calls` 0. Khi Ollama tắt, câu `llm` cũng ra "Trích nguyên văn" kèm bước "Chuyển sang trích nguyên văn điều luật…" (7.4).
- **7.6** `frontend/README.md` viết lại: cài đặt, 3 cách chạy (`dev:mock`, `dev`, Docker), kịch bản mock (MSW và backend), đổi tên thương hiệu, bảng lệnh, xử lý sự cố.

- **7.7** Đồng bộ contract v2.2.0:
  - **7.7a** `gen:api`. Tin nhắn chờ (app và mock) có `mode: "lookup"`, `case_analysis: null`. Nhãn mới: bước `extracting_facts` ("Đang trích tình tiết của tình huống…"), nguồn `attached` ("Đính kèm theo quy tắc" / "Đính kèm"); thẻ căn cứ lấy nhãn nguồn theo `source`, không còn mặc định "Tìm trực tiếp". Panel kỹ thuật bỏ mục "Kiểm tra câu trả lời cuối" khi `debug.check = null`. `BUSY.details.eta_seconds` đã được xử lý từ FS4.
  - **7.7b** Câu xã giao (`status = chitchat`, contract 5.1, quy tắc 8.17) hiện như tin nhắn thường: không nhãn, không dòng phụ (trước đó app ghi sai "Trích nguyên văn"), không thẻ căn cứ, không nút "Chi tiết kỹ thuật", vẫn có 👍/👎 và Sao chép. Dòng "Áp dụng pháp luật tại ngày…" bỏ qua câu không có `as_of`. MSW nhận diện vài câu chào / cảm ơn / tạm biệt (hoặc câu không có chữ, số) như backend, trả `sse_chitchat.txt`, trước mọi kịch bản trừ `rate_limited`. Có unit test.
  - **7.7c** E2E "Xin chào!" chạy trên cả MSW và backend mock.
  - Không làm giao diện tình huống (công tắc, thẻ IRAC…): thuộc FS6b. App không gửi `mode`, nên luôn ở chế độ tra cứu (contract quy tắc 8.18).

## Còn lại
- Không còn việc của FS7. Chờ người dùng: bỏ 2 `test.fixme` (backend đã sửa unit). Đã sign-off 2026-11-20 (CI xanh sau push).

## Kiểm tra (2026-11-17)
- Sau 7.4/7.5 (2026-11-20): `lint`, `typecheck`, `prettier --check`, `test` (56/56), `build`, `check:no-msw`, `check:csp` pass; `test:e2e` (MSW) 90/90. CI xanh cả 3 job ở `1645168`.
- Sau 7.7 (2026-11-19): `lint`, `prettier --check`, `typecheck`, `test` (56/56), `build`, `check:no-msw`, `check:csp` đều pass; `gen:api` không tạo diff với contract v2.2.0.
- `test:e2e` (MSW): **90/90** (30 kịch bản × 3 khổ, khoảng 3 phút).
- `test:e2e:backend`: **72 qua, 18 bỏ qua** (6 kịch bản × 3 khổ):
  - 3 kịch bản chỉ MSW có (`drop`, `rate_limited`, `not_ready`);
  - hết hạn phiên (sửa `lqa.mockdb`);
  - 2 `fixme` (E3 phần câu lý do/link Điều, E15) do backend mock thiếu unit.
- JS tải ban đầu: 188,7 KB gzip (≤ 250 KB).
- `git diff 122e0b8 -- backend/`: rỗng.

## DoD FS7 (PRD 1.3 mục 13)
- [~] E2E pass trên cả MSW và backend mock, không sửa code app: MSW pass hết; backend pass trừ 2 `fixme`. Backend đã sửa (`7c0a29a`); bỏ 2 `fixme` khi người dùng đồng ý.
- [x] `docker compose --profile app up` mở được app (2026-11-20, cổng 8090 theo `.env` máy demo).
- [x] SSE qua nginx không bị dồn cục; console không lỗi CSP (sau khi tắt phép thử `eval` của zod).
- [x] axe pass (cả 2 theme, cả panel kỹ thuật).
- [x] Bản build không chứa MSW.
- [x] CI xanh trên GitHub (2026-11-20, cả 3 job, sau khi sửa các test phụ thuộc tốc độ máy CI).

## Lệch PRD / ghi chú
- Toast (sonner) không có `role="status"` trên từng toast; thư viện đặt `aria-live="polite"` trên vùng chứa toast. Trình đọc màn hình đọc như nhau, nên giữ nguyên.
- nginx chưa đặt header cache cho `assets/`. `shortcut`: ổn với khoảng 6 người dùng; thêm `Cache-Control` dài hạn cho `assets/` (tên file có mã băm) nếu cần nhanh hơn.

- CI chậm (2026-11-20): job `frontend` đỏ ở E3 (câu lý do GraphRAG) và axe. Thử lại trên máy với CPU chậm 4 lần (CDP `Emulation.setCPUThrottlingRate`) thì axe bắt được một lỗi thật: 3 khung "đang tải" (`DebugPanel`, `ConversationPage`, `HistorySidebar`) có `aria-label` trên `div` không có `role`, nên bị `aria-prohibited-attr` ⇒ đã thêm `role="status"`, giống danh sách văn bản. E3 và cuộc hội thoại của test axe được chờ tối đa 15 s (mock tải corpus 4,9 MB). CI tải trace Playwright lên khi E2E đỏ (`actions/upload-artifact@v7`, tag đã kiểm trên GitHub).

## Vấn đề cho backend
1. **Đã sửa ở backend `7c0a29a`** (chờ người dùng quyết bỏ 2 `test.fixme`). Mock `GET /units/{id}` chỉ có unit của contract examples** (`document_service.py`, `_collect_units`), trong khi `GET /documents/{id}/outline` dựng từ cả `data/corpus/units.jsonl`. Hậu quả: mục lục liệt kê "Điều 9" nhưng mở ra 404; thẻ căn cứ không có link "Xem toàn văn Điều"; câu lý do GraphRAG hiện mã `ND332_2026.D12.K4` thay vì vị trí. Đề nghị: khi có `units.jsonl` thì phục vụ mọi unit từ file đó (như mock MSW của frontend). Sửa xong thì bỏ 2 `test.fixme` trong `e2e/answer.e2e.ts` và `e2e/documents.e2e.ts`.
2. **Đã sửa ở backend** (`docker-compose.yml` đặt `FORWARDED_ALLOW_IPS`). Sau nginx, mọi request tới API có cùng địa chỉ nguồn (container `web`). `REGISTER_RATE_LIMIT` (theo IP) vì vậy dùng chung cho mọi người dùng. nginx đã gửi `X-Forwarded-For`, nhưng uvicorn mặc định chỉ tin header này từ `127.0.0.1`. Đề nghị: chạy uvicorn với `--forwarded-allow-ips` là mạng compose (hoặc đặt `FORWARDED_ALLOW_IPS`), vẫn không lưu IP. Việc này quan trọng hơn khi có Cloudflare Tunnel.

## Sign-off
- Người duyệt: … | Ngày: … | Ghi chú: …
