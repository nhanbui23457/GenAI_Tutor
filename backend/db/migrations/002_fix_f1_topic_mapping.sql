BEGIN;

-- Step 21: repair the seeded curriculum mapping for Grade 3 Cánh Diều F1-B1.
-- Source structure:
--   F  = Giải quyết vấn đề với sự trợ giúp của máy tính
--   F1 = Thực hiện công việc theo các bước
--   F1-B1 = Làm việc theo từng bước

INSERT INTO public.curriculum_topics (
    id,
    textbook_edition_id,
    parent_id,
    code,
    title,
    sort_order
)
VALUES (
    'b05ad624-1dfd-5669-b30b-09972eee4481'::uuid,
    '3e929b83-486d-5d12-b7fa-52059993ba86'::uuid,
    NULL,
    'F',
    'Giải quyết vấn đề với sự trợ giúp của máy tính',
    6
)
ON CONFLICT (id) DO UPDATE
SET textbook_edition_id = EXCLUDED.textbook_edition_id,
    parent_id = EXCLUDED.parent_id,
    code = EXCLUDED.code,
    title = EXCLUDED.title,
    sort_order = EXCLUDED.sort_order;

INSERT INTO public.curriculum_topics (
    id,
    textbook_edition_id,
    parent_id,
    code,
    title,
    sort_order
)
VALUES (
    'ed5e3419-f1a1-584a-b8ce-82acf5045a30'::uuid,
    '3e929b83-486d-5d12-b7fa-52059993ba86'::uuid,
    'b05ad624-1dfd-5669-b30b-09972eee4481'::uuid,
    'F1',
    'Thực hiện công việc theo các bước',
    1
)
ON CONFLICT (id) DO UPDATE
SET textbook_edition_id = EXCLUDED.textbook_edition_id,
    parent_id = EXCLUDED.parent_id,
    code = EXCLUDED.code,
    title = EXCLUDED.title,
    sort_order = EXCLUDED.sort_order;

UPDATE public.lessons
SET curriculum_topic_id = 'ed5e3419-f1a1-584a-b8ce-82acf5045a30'::uuid
WHERE id = '61e3328e-77b9-5254-9e87-d061c20f8383'::uuid
  AND code = 'F1-B1';

DO $$
DECLARE
    v_topic_code text;
    v_topic_title text;
    v_parent_code text;
BEGIN
    SELECT child.code, child.title, parent.code
      INTO v_topic_code, v_topic_title, v_parent_code
    FROM public.lessons AS l
    JOIN public.curriculum_topics AS child
      ON child.id = l.curriculum_topic_id
    LEFT JOIN public.curriculum_topics AS parent
      ON parent.id = child.parent_id
    WHERE l.id = '61e3328e-77b9-5254-9e87-d061c20f8383'::uuid;

    IF v_topic_code IS DISTINCT FROM 'F1'
       OR v_topic_title IS DISTINCT FROM 'Thực hiện công việc theo các bước'
       OR v_parent_code IS DISTINCT FROM 'F'
    THEN
        RAISE EXCEPTION
            'F1-B1 mapping verification failed: topic=%, title=%, parent=%',
            v_topic_code, v_topic_title, v_parent_code;
    END IF;
END $$;

COMMIT;

-- Smoke check:
-- SELECT l.code, l.title, ct.code AS topic_code, ct.title AS topic_title
-- FROM public.lessons l
-- JOIN public.curriculum_topics ct ON ct.id = l.curriculum_topic_id
-- WHERE l.code = 'F1-B1';
