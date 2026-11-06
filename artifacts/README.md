# artifacts/ (không có trong git)

Đặt các file sau từ Drive nhóm / repo nghiên cứu (tại tag):

```
artifacts/
├── models/F1-D2-s42/        # toàn bộ thư mục sentence-transformers (config.json, model.safetensors, tokenizer, 1_Pooling/…)
└── index/F1-D2-s42/
    ├── faiss.index          # chỉ dùng cho scripts/migrate_vectors.py và parity
    └── meta.json            # ids (4.056), status, info (encoder F1-D2-s42, dim 768)
```

Sau khi đặt file: `uv run python scripts/verify_inputs.py --write` (lần đầu, tạo `manifest.json`), các lần sau chạy không có `--write` để kiểm sha256 (PRD mục 3, 8.6).
