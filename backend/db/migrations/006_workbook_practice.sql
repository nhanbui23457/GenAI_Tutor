-- Source-book practice: independent of the accepted eight-question A1-B1 plan.
BEGIN;
SET LOCAL lock_timeout = '5s';
CREATE TABLE public.workbook_progress (
    student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
    question_id UUID NOT NULL,
    revision TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 0 CHECK (version >= 0),
    state JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (student_id, question_id)
);
CREATE TABLE public.workbook_events (
    student_id UUID NOT NULL REFERENCES public.students(id) ON DELETE CASCADE,
    event_id UUID NOT NULL,
    question_id UUID NOT NULL,
    request JSONB NOT NULL,
    result JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (student_id, event_id),
    FOREIGN KEY (student_id, question_id)
        REFERENCES public.workbook_progress(student_id, question_id) ON DELETE CASCADE
);
CREATE INDEX workbook_events_question ON public.workbook_events(student_id, question_id, created_at);
ALTER TABLE public.workbook_progress ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.workbook_events ENABLE ROW LEVEL SECURITY;
-- Server role only. No browser database grants or RLS policies.
REVOKE ALL ON public.workbook_progress, public.workbook_events FROM PUBLIC;
DO $$ DECLARE r TEXT; BEGIN
    FOREACH r IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('REVOKE ALL ON public.workbook_progress, public.workbook_events FROM %I', r);
        END IF;
    END LOOP;
END $$;
COMMIT;
