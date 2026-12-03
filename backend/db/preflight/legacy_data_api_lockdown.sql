-- One-time, reviewed preflight for the existing Supabase 001-004 schema.
-- Run only after identifying any external clients of the direct Data API.
-- Migration 005 intentionally refuses public reads of answers and attempts;
-- this closes those reads and the other legacy tables before 005-013 run.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '120s';

DO $$
DECLARE
    table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'attempts', 'book_series', 'chat_messages', 'chunk_knowledge_map',
        'curriculum_topics', 'exercise_hints', 'exercise_knowledge_map',
        'exercises', 'knowledge_concepts', 'knowledge_units',
        'learning_sessions', 'lesson_knowledge_map', 'lessons', 'rag_chunks',
        'session_exercises', 'source_documents', 'student_knowledge_progress',
        'student_lesson_progress', 'students', 'textbook_editions'
    ] LOOP
        IF to_regclass('public.' || table_name) IS NULL THEN
            RAISE EXCEPTION 'Expected legacy table missing: %', table_name;
        END IF;
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC, anon, authenticated', table_name);
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', table_name);
        IF has_table_privilege('anon', 'public.' || table_name, 'SELECT') OR
           has_table_privilege('authenticated', 'public.' || table_name, 'SELECT') OR
           has_any_column_privilege('anon', 'public.' || table_name, 'SELECT') OR
           has_any_column_privilege('authenticated', 'public.' || table_name, 'SELECT') THEN
            RAISE EXCEPTION 'Effective Data API read privilege remains on %', table_name;
        END IF;
    END LOOP;
END $$;

COMMIT;
