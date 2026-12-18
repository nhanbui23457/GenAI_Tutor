BEGIN;

-- Thứ tự hiển thị không trùng (danh sách kiểm tra lỗi 16/12/2026, mục "Lỗi thứ tự hiển thị").
--
-- Trước đây admin nhập tự do "Thứ tự hiển thị", nên nhiều chủ đề trong cùng bộ sách
-- có cùng số (vd. Tin học 3 Cánh Diều: A, A1, F1 đều là 1) và học sinh thấy chủ đề
-- "Thực hiện công việc theo các bước" (bài 29–31) đứng trước "Thông tin và xử lí thông tin".
-- Từ nay API quản trị tự đánh số lại 1, 2, 3… mỗi lần lưu; migration này sửa dữ liệu cũ một lần.
--
-- 1. Chủ đề trong một bộ sách: xếp theo bài đang hiện đầu tiên của chủ đề (số thứ tự bài
--    cũ được đánh liên tục cho cả cuốn sách, đúng mục lục). Chủ đề chưa có bài đang hiện
--    xếp sau, chủ đề đã ẩn xếp cuối cùng.
-- 2. Bài trong một chủ đề: giữ thứ tự hiện tại, đánh số lại 1, 2, 3…
-- Chạy lại nhiều lần vẫn cho cùng kết quả. Không đổi mã, tên, bài làm hay tiến độ.

WITH first_lesson AS (
    SELECT curriculum_topic_id, min(sort_order) AS first_order
    FROM public.lessons
    WHERE is_active
    GROUP BY curriculum_topic_id
), ranked AS (
    SELECT t.id,
           row_number() OVER (
               PARTITION BY t.textbook_edition_id
               ORDER BY NOT t.is_active, f.first_order IS NULL, f.first_order, t.sort_order, t.code, t.id
           )::int AS position
    FROM public.curriculum_topics t
    LEFT JOIN first_lesson f ON f.curriculum_topic_id = t.id
)
UPDATE public.curriculum_topics t
SET sort_order = ranked.position
FROM ranked
WHERE t.id = ranked.id AND t.sort_order IS DISTINCT FROM ranked.position;

WITH ranked AS (
    SELECT id,
           row_number() OVER (
               PARTITION BY curriculum_topic_id
               ORDER BY sort_order, code, id
           )::int AS position
    FROM public.lessons
)
UPDATE public.lessons l
SET sort_order = ranked.position
FROM ranked
WHERE l.id = ranked.id AND l.sort_order IS DISTINCT FROM ranked.position;

COMMIT;
