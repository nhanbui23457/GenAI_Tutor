BEGIN;

-- A reviewed relation between a real lesson UUID and an accepted corpus chunk.
-- No rows are auto-approved by this migration.
CREATE TABLE public.lesson_rag_bindings (
    lesson_id uuid NOT NULL REFERENCES public.lessons(id) ON DELETE CASCADE,
    chunk_id uuid NOT NULL,
    content_sha256 text NOT NULL CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
    knowledge_unit_key text NOT NULL,
    role text NOT NULL CHECK (role IN ('primary', 'supporting')),
    usage text NOT NULL CHECK (usage IN ('core', 'auxiliary')),
    review_status text NOT NULL DEFAULT 'draft'
        CHECK (review_status IN ('draft', 'pending_review', 'approved', 'rejected')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (lesson_id, chunk_id)
);

CREATE INDEX idx_lesson_rag_approved
    ON public.lesson_rag_bindings (lesson_id, review_status)
    WHERE review_status = 'approved';

ALTER TABLE public.lesson_rag_bindings ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.lesson_rag_bindings FROM PUBLIC;
DO $$
DECLARE r text;
BEGIN
    FOREACH r IN ARRAY ARRAY['anon','authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname=r) THEN
            EXECUTE format('REVOKE ALL ON public.lesson_rag_bindings FROM %I', r);
        END IF;
    END LOOP;
END $$;

COMMIT;
