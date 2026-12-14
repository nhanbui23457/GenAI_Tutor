BEGIN;

-- Tin học 3 Chân trời sáng tạo (CTST) và Kết nối tri thức (KNTT): danh mục SGK
-- cũ không ghi chủ đề, nên 16 bài của mỗi bộ bị gom vào một chủ đề mã rỗng
-- "Danh sách bài học". Chia lại theo mục lục sách. Mã chủ đề trùng với kho nội
-- dung SGK đã duyệt (CTST: A–F, KNTT: 1–6) để Tí Bot ghép đúng nội dung từng bài.
--
-- Chỉ chuyển bài còn nằm trong chủ đề mã rỗng; không đổi mã bài, câu hỏi, vở
-- bài tập hay tiến độ học sinh. Chủ đề đã có (cùng mã) được giữ nguyên tên.
-- Chạy lại nhiều lần vẫn cho cùng kết quả; DB chưa có hai bộ sách này thì không đổi gì.

DROP TABLE IF EXISTS pg_temp.grade3_topic_map;
CREATE TEMP TABLE grade3_topic_map (
    series_code text NOT NULL,
    topic_code text NOT NULL,
    title text NOT NULL,
    sort_order integer NOT NULL,
    lesson_codes text[] NOT NULL
) ON COMMIT DROP;

INSERT INTO grade3_topic_map VALUES
    ('CTST', 'A', 'Máy tính và em', 1, ARRAY['B1', 'B2', 'B3', 'B4', 'B5']),
    ('CTST', 'B', 'Mạng máy tính và Internet', 2, ARRAY['B6']),
    ('CTST', 'C', 'Tổ chức lưu trữ, tìm kiếm và trao đổi thông tin', 3, ARRAY['B7', 'B8']),
    ('CTST', 'D', 'Đạo đức, pháp luật và văn hoá trong môi trường số', 4, ARRAY['B9']),
    ('CTST', 'E', 'Ứng dụng tin học', 5, ARRAY['B10', 'B11A', 'B11B']),
    ('CTST', 'F', 'Giải quyết vấn đề với sự trợ giúp của máy tính', 6, ARRAY['B12', 'B13', 'B14', 'B15']),
    ('KNTT', '1', 'Máy tính và em', 1, ARRAY['B1', 'B2', 'B3', 'B4', 'B5']),
    ('KNTT', '2', 'Mạng máy tính và Internet', 2, ARRAY['B6']),
    ('KNTT', '3', 'Tổ chức lưu trữ, tìm kiếm và trao đổi thông tin', 3, ARRAY['B7', 'B8', 'B9']),
    ('KNTT', '4', 'Đạo đức, pháp luật và văn hoá trong môi trường số', 4, ARRAY['B10']),
    ('KNTT', '5', 'Ứng dụng tin học', 5, ARRAY['B11', 'B12', 'B13']),
    ('KNTT', '6', 'Giải quyết vấn đề với sự trợ giúp của máy tính', 6, ARRAY['B14', 'B15', 'B16']);

-- 1. Tạo chủ đề cho bộ sách đã có trong DB.
INSERT INTO public.curriculum_topics (textbook_edition_id, code, title, sort_order)
SELECT e.id, m.topic_code, m.title, m.sort_order
FROM grade3_topic_map m
JOIN public.book_series s ON s.code = m.series_code
JOIN public.textbook_editions e
  ON e.book_series_id = s.id AND e.grade_level = 3 AND e.subject_code = 'TIN_HOC'
ON CONFLICT (textbook_edition_id, code) DO NOTHING;

-- 2. Chuyển bài từ chủ đề mã rỗng sang chủ đề đúng.
UPDATE public.lessons l
SET curriculum_topic_id = target.id
FROM grade3_topic_map m
JOIN public.book_series s ON s.code = m.series_code
JOIN public.textbook_editions e
  ON e.book_series_id = s.id AND e.grade_level = 3 AND e.subject_code = 'TIN_HOC'
JOIN public.curriculum_topics target
  ON target.textbook_edition_id = e.id AND target.code = m.topic_code
JOIN public.curriculum_topics placeholder
  ON placeholder.textbook_edition_id = e.id AND placeholder.code = ''
WHERE l.curriculum_topic_id = placeholder.id
  AND l.code = ANY (m.lesson_codes);

-- 3. Ẩn chủ đề mã rỗng khi không còn bài nào đang hiện trong đó.
UPDATE public.curriculum_topics placeholder
SET is_active = false
FROM public.textbook_editions e
JOIN public.book_series s ON s.id = e.book_series_id
WHERE placeholder.textbook_edition_id = e.id
  AND placeholder.code = ''
  AND e.grade_level = 3 AND e.subject_code = 'TIN_HOC'
  AND s.code IN ('CTST', 'KNTT')
  AND NOT EXISTS (
      SELECT 1 FROM public.lessons l
      WHERE l.curriculum_topic_id = placeholder.id AND l.is_active
  );

COMMIT;
