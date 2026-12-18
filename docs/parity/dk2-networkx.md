# Parity — Pha A — GRAPH_BACKEND=networkx

- Thời điểm: 2026-12-18T08:43:21Z
- Tham chiếu: `reference_dev50.jsonl` (sha256 `455da898c1fd`)
- Bản mới: `run-dk2-networkx.jsonl` (sha256 `455da898c1fd`)
- Truy hồi (ms, gồm mở rộng đồ thị): trung vị 60.0, p95 87.7, lớn nhất 102.8 (n = 50)

| Cổng | Điều kiện | Đạt |
|---|---|---|
| P1 | analysis trùng hoàn toàn | 50/50 |
| P2 | top-50 tầng 1 trùng id và thứ tự (cho phép đổi chỗ khi chênh điểm < 1e-5) | 50/50 |
| P3 | context (id, thứ tự, nguồn, lý do) trùng hoàn toàn | 50/50 |
| P4 | answer, trạng thái, mã trích dẫn, check trùng hoàn toàn | 50/50 |

**Kết quả: ĐẠT**

## P2 — đổi chỗ do hoà điểm

Không có.

## Câu trượt

Không có.
