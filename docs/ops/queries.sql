-- Truy vấn mẫu cho người vận hành (PRD 11.5, S3 3.4). Chạy bằng psql hoặc DBeaver trên DB của app:
--   docker compose exec -T postgres psql -U legalqa -d legalqa < docs/ops/queries.sql   (ở thư mục gốc repo)
-- Mọi nội dung trong DB đã che PII. Không có IP. Đổi khoảng ngày ở các dòng `created_at >=`.
-- Cột `mode` (tra cứu / tình huống) sẽ có từ C3; khi đó thêm `mode` vào GROUP BY của các truy vấn 1–4.

-- 1. Số câu hỏi theo ngày (UTC) và kết quả
SELECT date_trunc('day', created_at)::date AS day,
       count(*)                                              AS total,
       count(*) FILTER (WHERE status = 'answered')           AS answered,
       count(*) FILTER (WHERE status = 'fallback')           AS fallback,
       count(*) FILTER (WHERE status = 'refused')            AS refused,
       count(*) FILTER (WHERE state = 'failed')              AS failed,
       count(*) FILTER (WHERE cache_hit)                     AS cache_hits
FROM messages
WHERE role = 'assistant' AND state IN ('completed', 'failed') AND created_at >= now() - interval '30 days'
GROUP BY 1 ORDER BY 1;

-- 2. Thời gian xử lý (ms) theo bộ sinh, bỏ câu lấy từ cache
SELECT generator,
       count(*)                                                        AS answers,
       round(percentile_cont(0.5)  WITHIN GROUP (ORDER BY ms_total)::numeric)      AS total_p50,
       round(percentile_cont(0.95) WITHIN GROUP (ORDER BY ms_total)::numeric)      AS total_p95,
       round(percentile_cont(0.95) WITHIN GROUP (ORDER BY ms_queue_wait)::numeric) AS queue_wait_p95,
       round(avg(llm_calls), 2)                                        AS llm_calls_avg
FROM messages
WHERE role = 'assistant' AND state = 'completed' AND NOT cache_hit AND created_at >= now() - interval '30 days'
GROUP BY 1;

-- 3. Token gửi vào / sinh ra (chỉ câu có gọi LLM)
SELECT round(avg(prompt_tokens))                                              AS prompt_avg,
       round(percentile_cont(0.95) WITHIN GROUP (ORDER BY prompt_tokens)::numeric) AS prompt_p95,
       max(prompt_tokens)                                                     AS prompt_max,
       round(avg(completion_tokens))                                          AS completion_avg
FROM messages
WHERE role = 'assistant' AND llm_calls > 0 AND created_at >= now() - interval '30 days';

-- 4. Câu trả lời rơi về trích nguyên văn vì LLM (Ollama tắt / lỗi) hoặc cache tạm tắt
SELECT w ->> 'code' AS warning, count(*)
FROM messages, jsonb_array_elements(system_warnings) AS w
WHERE role = 'assistant' AND created_at >= now() - interval '30 days'
GROUP BY 1 ORDER BY 2 DESC;

-- 5. Mã lỗi / cảnh báo của bước kiểm tra trích dẫn
SELECT issue ->> 'code' AS code, count(*)
FROM messages,
     jsonb_array_elements(coalesce(check_result -> 'errors', '[]') || coalesce(check_result -> 'warnings', '[]')) AS issue
WHERE role = 'assistant' AND state = 'completed' AND created_at >= now() - interval '30 days'
GROUP BY 1 ORDER BY 2 DESC;

-- 6. Phản hồi 👎 mới nhất kèm câu hỏi (đã che PII)
SELECT f.updated_at, f.note, q.content AS question, m.status, m.generator, m.id AS message_id
FROM feedback f
JOIN messages m ON m.id = f.message_id
LEFT JOIN messages q ON q.id = m.reply_to
WHERE f.score = -1
ORDER BY f.updated_at DESC
LIMIT 20;

-- 7. Tin nhắn kẹt ở `pending` (bình thường = 0; khi khởi động app tự đánh dấu `failed`)
SELECT id, conversation_id, created_at FROM messages WHERE state = 'pending' ORDER BY created_at;

-- 8. Câu trả lời lưu với config_version khác bản đã đánh giá (b4c24a0975c8) — prompt hoặc tham số truy hồi đã đổi
SELECT config_version, count(*), min(created_at), max(created_at)
FROM messages WHERE role = 'assistant' AND config_version IS DISTINCT FROM 'b4c24a0975c8' AND state = 'completed'
GROUP BY 1;

-- 9. Dung lượng sẽ bị xoá bởi scripts/purge_logs.py (hội thoại người dùng đã xoá)
SELECT count(DISTINCT c.id) AS conversations, count(m.id) AS messages
FROM conversations c LEFT JOIN messages m ON m.conversation_id = c.id
WHERE c.deleted_at IS NOT NULL;
