# GraphRAG-PhoBERT-LegalQA — App

Hệ thống hỏi đáp pháp luật về **Luật Bảo vệ dữ liệu cá nhân (91/2025/QH15)** và **Luật An ninh mạng (116/2025/QH15)** cùng các văn bản hướng dẫn, có trích dẫn căn cứ.
Pipeline: PhoBERT fine-tuned + BM25 (RRF) → GraphRAG trên Knowledge Graph (Neo4j) → Qwen3.5-4B (Ollama) → kiểm tra trích dẫn.

> Trạng thái: **khởi tạo** — backend được xây theo từng session trong `docs/PRD.md` mục 13. Tiến độ: `docs/SESSION_LOG.md`.

## Cấu trúc
| Thư mục | Nội dung |
|---|---|
| `backend/` | FastAPI serving backend (tạo ở S0) |
| `frontend/` | Giao diện web (session riêng) |
| `data/` | Corpus (16 văn bản: 12 đang hiệu lực + 4 lịch sử chỉ metadata), Knowledge Graph CSV, tham số truy hồi đã chốt |
| `artifacts/` | Trọng số PhoBERT + chỉ mục — **không có trong git**, xem `artifacts/README.md` |
| `docs/` | PRD, nhật ký session |

## Nguồn số liệu
Mọi số liệu đánh giá trong luận văn lấy từ repo nghiên cứu `legal-graphrag` tại tag cố định. Repo này chỉ phục vụ hệ thống và được kiểm bằng parity test (PRD mục 12.2).

## Thông tin pháp lý
Thông tin chỉ nhằm tra cứu, không thay thế tư vấn pháp lý. Corpus là snapshot các văn bản ban hành/hiệu lực đến 13/09/2026.
