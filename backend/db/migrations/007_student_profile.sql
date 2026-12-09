BEGIN;
SET LOCAL lock_timeout = '5s';
CREATE TABLE public.student_profiles (
    student_id UUID PRIMARY KEY REFERENCES public.students(id) ON DELETE CASCADE,
    grade_level SMALLINT CHECK (grade_level BETWEEN 3 AND 5),
    school TEXT NOT NULL DEFAULT '' CHECK (length(school) <= 160),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE public.student_profiles ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.student_profiles FROM PUBLIC;
DO $$ DECLARE r TEXT; BEGIN
    FOREACH r IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('REVOKE ALL ON public.student_profiles FROM %I', r);
        END IF;
    END LOOP;
END $$;
COMMIT;
