BEGIN;

ALTER TABLE public.curriculum_topics
    ADD COLUMN is_active boolean NOT NULL DEFAULT true;

ALTER TABLE public.lessons
    ADD COLUMN content_md text,
    ADD COLUMN cover_image_path text,
    ADD COLUMN is_active boolean NOT NULL DEFAULT true;

ALTER TABLE public.students
    ADD COLUMN admin_note text;

ALTER TABLE public.lessons
    ADD CONSTRAINT lessons_content_md_limit CHECK (content_md IS NULL OR length(content_md) <= 100000),
    ADD CONSTRAINT lessons_cover_image_path_limit
        CHECK (cover_image_path IS NULL OR length(cover_image_path) <= 500);

COMMIT;
