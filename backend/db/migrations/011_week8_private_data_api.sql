BEGIN;

-- The browser uses FastAPI, never Supabase Data API. Keep answer keys and
-- student records inaccessible to anon/authenticated even before policies.
-- Run on the remote project only after checking that no external client uses
-- direct Data API table access.
DO $$
DECLARE table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'attempts', 'book_series', 'chunk_knowledge_map', 'curriculum_topics',
        'exercise_hints', 'exercise_knowledge_map', 'exercises',
        'knowledge_concepts', 'knowledge_units', 'lesson_knowledge_map',
        'lessons', 'rag_chunks', 'session_exercises', 'source_documents',
        'student_knowledge_progress', 'student_lesson_progress', 'textbook_editions',
        'students', 'learning_sessions', 'chat_messages',
        'session_tutor_state', 'tutor_events', 'workbook_progress',
        'workbook_events', 'student_profiles', 'lesson_rag_bindings'
    ] LOOP
        IF to_regclass('public.' || table_name) IS NULL THEN
            RAISE EXCEPTION 'Expected table missing: %', table_name;
        END IF;
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC, anon, authenticated', table_name);
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', table_name);
        IF has_table_privilege('anon', 'public.' || table_name, 'SELECT') OR
           has_table_privilege('authenticated', 'public.' || table_name, 'SELECT') THEN
            RAISE EXCEPTION 'Effective Data API read privilege remains on %', table_name;
        END IF;
    END LOOP;
    IF to_regclass('public.schema_migrations') IS NOT NULL THEN
        REVOKE ALL ON TABLE public.schema_migrations FROM PUBLIC, anon, authenticated;
        ALTER TABLE public.schema_migrations ENABLE ROW LEVEL SECURITY;
    END IF;
END $$;

COMMIT;
