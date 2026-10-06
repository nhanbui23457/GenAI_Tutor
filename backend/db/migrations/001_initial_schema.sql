BEGIN;

-- =========================================================
-- GenAI Tutor - Initial PostgreSQL / Supabase schema
-- Backend migration 001
-- =========================================================

-- pgvector is kept in Supabase's conventional extensions schema.
CREATE SCHEMA IF NOT EXISTS extensions;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;

-- ---------------------------------------------------------
-- Helper: maintain updated_at automatically.
-- ---------------------------------------------------------
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

-- =========================================================
-- 1. CURRICULUM
-- =========================================================

CREATE TABLE public.book_series (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    is_reference BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- At most one book series is the system reference series.
CREATE UNIQUE INDEX uq_book_series_one_reference
    ON public.book_series (is_reference)
    WHERE is_reference = TRUE;

CREATE TABLE public.textbook_editions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    book_series_id UUID NOT NULL
        REFERENCES public.book_series(id) ON DELETE RESTRICT,
    grade_level SMALLINT NOT NULL
        CHECK (grade_level BETWEEN 1 AND 5),
    subject_code TEXT NOT NULL DEFAULT 'TIN_HOC',
    title TEXT NOT NULL,
    edition_year SMALLINT,
    UNIQUE (book_series_id, grade_level, subject_code, edition_year)
);

CREATE INDEX idx_textbook_editions_series_grade
    ON public.textbook_editions (book_series_id, grade_level);

CREATE TABLE public.curriculum_topics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    textbook_edition_id UUID NOT NULL
        REFERENCES public.textbook_editions(id) ON DELETE RESTRICT,
    parent_id UUID
        REFERENCES public.curriculum_topics(id) ON DELETE RESTRICT,
    code TEXT NOT NULL,
    title TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0
        CHECK (sort_order >= 0),
    UNIQUE (textbook_edition_id, code)
);

CREATE INDEX idx_curriculum_topics_edition
    ON public.curriculum_topics (textbook_edition_id, sort_order);
CREATE INDEX idx_curriculum_topics_parent
    ON public.curriculum_topics (parent_id);

CREATE TABLE public.lessons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    curriculum_topic_id UUID NOT NULL
        REFERENCES public.curriculum_topics(id) ON DELETE RESTRICT,
    code TEXT NOT NULL,
    title TEXT NOT NULL,
    lesson_number INTEGER,
    sort_order INTEGER NOT NULL DEFAULT 0
        CHECK (sort_order >= 0),
    UNIQUE (curriculum_topic_id, code)
);

CREATE INDEX idx_lessons_topic
    ON public.lessons (curriculum_topic_id, sort_order);

-- =========================================================
-- 2. CANONICAL KNOWLEDGE
-- =========================================================

CREATE TABLE public.knowledge_concepts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE public.knowledge_units (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT NOT NULL UNIQUE,
    grade_level SMALLINT NOT NULL
        CHECK (grade_level BETWEEN 1 AND 5),
    domain_code TEXT NOT NULL,
    concept_id UUID NOT NULL
        REFERENCES public.knowledge_concepts(id) ON DELETE RESTRICT,
    title TEXT NOT NULL,
    learning_objective TEXT NOT NULL,
    scope TEXT NOT NULL DEFAULT 'core'
        CHECK (scope IN ('core', 'extension', 'elective')),
    confidence TEXT NOT NULL DEFAULT 'high'
        CHECK (confidence IN ('high', 'medium', 'needs_review')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX idx_knowledge_units_grade_domain
    ON public.knowledge_units (grade_level, domain_code);
CREATE INDEX idx_knowledge_units_concept
    ON public.knowledge_units (concept_id);

CREATE TABLE public.lesson_knowledge_map (
    lesson_id UUID NOT NULL
        REFERENCES public.lessons(id) ON DELETE CASCADE,
    knowledge_unit_id UUID NOT NULL
        REFERENCES public.knowledge_units(id) ON DELETE CASCADE,
    coverage_role TEXT NOT NULL
        CHECK (coverage_role IN ('introduced', 'reinforced', 'assessed')),
    match_level TEXT NOT NULL DEFAULT 'full'
        CHECK (match_level IN ('full', 'partial', 'extended')),
    confidence TEXT NOT NULL DEFAULT 'high'
        CHECK (confidence IN ('high', 'medium', 'needs_review')),
    notes TEXT,
    PRIMARY KEY (lesson_id, knowledge_unit_id)
);

CREATE INDEX idx_lesson_knowledge_map_ku
    ON public.lesson_knowledge_map (knowledge_unit_id, coverage_role);

-- =========================================================
-- 3. SOURCE DOCUMENTS + RAG
-- =========================================================

CREATE TABLE public.source_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    textbook_edition_id UUID NOT NULL
        REFERENCES public.textbook_editions(id) ON DELETE RESTRICT,
    lesson_id UUID
        REFERENCES public.lessons(id) ON DELETE RESTRICT,
    document_type TEXT NOT NULL
        CHECK (document_type IN ('sgk', 'vbt', 'vbt_solution', 'other')),
    title TEXT NOT NULL,
    file_name TEXT NOT NULL,
    storage_path TEXT,
    file_checksum TEXT,
    source_origin TEXT NOT NULL DEFAULT 'unknown'
        CHECK (source_origin IN ('official', 'online_extract', 'user_provided', 'unknown')),
    verification_status TEXT NOT NULL DEFAULT 'needs_review'
        CHECK (verification_status IN ('verified', 'needs_review', 'rejected')),
    page_count INTEGER
        CHECK (page_count IS NULL OR page_count > 0),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_source_documents_edition
    ON public.source_documents (textbook_edition_id, document_type);
CREATE INDEX idx_source_documents_lesson
    ON public.source_documents (lesson_id);
CREATE INDEX idx_source_documents_checksum
    ON public.source_documents (file_checksum)
    WHERE file_checksum IS NOT NULL;

CREATE TABLE public.rag_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_document_id UUID NOT NULL
        REFERENCES public.source_documents(id) ON DELETE RESTRICT,
    lesson_id UUID
        REFERENCES public.lessons(id) ON DELETE RESTRICT,

    content_type TEXT NOT NULL
        CHECK (content_type IN ('theory', 'example', 'question', 'solution', 'summary')),
    title TEXT,
    content TEXT NOT NULL,
    sequence_no INTEGER NOT NULL
        CHECK (sequence_no >= 0),

    page_start INTEGER
        CHECK (page_start IS NULL OR page_start > 0),
    page_end INTEGER
        CHECK (page_end IS NULL OR page_end > 0),
    source_locator TEXT,
    source_question_code TEXT,

    parent_question_id UUID
        REFERENCES public.rag_chunks(id) ON DELETE SET NULL,
    solution_type TEXT
        CHECK (
            solution_type IS NULL OR
            solution_type IN ('answer_only', 'worked_solution', 'step_by_step', 'rubric')
        ),

    has_image BOOLEAN NOT NULL DEFAULT FALSE,
    verification_status TEXT NOT NULL DEFAULT 'needs_review'
        CHECK (verification_status IN ('verified', 'needs_review', 'rejected')),
    mapping_status TEXT NOT NULL DEFAULT 'needs_review'
        CHECK (mapping_status IN ('mapped', 'unmapped_context', 'needs_review')),

    token_count INTEGER
        CHECK (token_count IS NULL OR token_count >= 0),
    metadata JSONB NOT NULL DEFAULT '{}'::JSONB,

    -- Dimension intentionally left unrestricted until the embedding model is fixed.
    -- The application must use one active model/dimension for retrieval.
    embedding extensions.vector,
    embedding_dimensions SMALLINT
        CHECK (embedding_dimensions IS NULL OR embedding_dimensions > 0),
    embedding_model TEXT,
    embedding_version TEXT,
    content_hash TEXT,
    embedding_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (embedding_status IN ('pending', 'ready', 'stale', 'failed', 'not_required')),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (source_document_id, sequence_no),

    CHECK (page_end IS NULL OR page_start IS NULL OR page_end >= page_start),
    CHECK (
        (content_type = 'solution') OR
        (solution_type IS NULL)
    ),
    CHECK (
        (embedding_status <> 'ready') OR
        (embedding IS NOT NULL AND embedding_model IS NOT NULL AND embedding_dimensions IS NOT NULL)
    )
);

CREATE INDEX idx_rag_chunks_document
    ON public.rag_chunks (source_document_id, sequence_no);
CREATE INDEX idx_rag_chunks_lesson_type
    ON public.rag_chunks (lesson_id, content_type, verification_status);
CREATE INDEX idx_rag_chunks_parent_question
    ON public.rag_chunks (parent_question_id)
    WHERE parent_question_id IS NOT NULL;
CREATE INDEX idx_rag_chunks_question_code
    ON public.rag_chunks (source_document_id, source_question_code)
    WHERE source_question_code IS NOT NULL;
CREATE INDEX idx_rag_chunks_embedding_ready
    ON public.rag_chunks (embedding_status)
    WHERE embedding_status = 'ready';
CREATE INDEX idx_rag_chunks_metadata_gin
    ON public.rag_chunks USING GIN (metadata);

CREATE TABLE public.chunk_knowledge_map (
    chunk_id UUID NOT NULL
        REFERENCES public.rag_chunks(id) ON DELETE CASCADE,
    knowledge_unit_id UUID NOT NULL
        REFERENCES public.knowledge_units(id) ON DELETE CASCADE,
    role TEXT NOT NULL
        CHECK (role IN ('primary', 'supporting')),
    confidence TEXT NOT NULL DEFAULT 'high'
        CHECK (confidence IN ('high', 'medium', 'needs_review')),
    PRIMARY KEY (chunk_id, knowledge_unit_id)
);

-- Each chunk can have at most one primary KU, while supporting KUs may be many.
CREATE UNIQUE INDEX uq_chunk_one_primary_ku
    ON public.chunk_knowledge_map (chunk_id)
    WHERE role = 'primary';

CREATE INDEX idx_chunk_knowledge_map_ku
    ON public.chunk_knowledge_map (knowledge_unit_id, role);

-- =========================================================
-- 4. EXERCISE BANK
-- =========================================================

CREATE TABLE public.exercises (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lesson_id UUID NOT NULL
        REFERENCES public.lessons(id) ON DELETE RESTRICT,

    source_document_id UUID
        REFERENCES public.source_documents(id) ON DELETE RESTRICT,
    source_type TEXT NOT NULL
        CHECK (source_type IN ('sgk', 'vbt', 'ai')),
    source_locator TEXT,

    source_question_chunk_id UUID
        REFERENCES public.rag_chunks(id) ON DELETE SET NULL,
    source_solution_chunk_id UUID
        REFERENCES public.rag_chunks(id) ON DELETE SET NULL,

    question_type TEXT NOT NULL
        CHECK (
            question_type IN (
                'multiple_choice',
                'true_false',
                'matching',
                'drag_drop',
                'fill_answer',
                'image',
                'scenario',
                'ordering'
            )
        ),
    response_mode TEXT NOT NULL
        CHECK (
            response_mode IN (
                'single_choice',
                'multi_choice',
                'boolean',
                'short_text',
                'matching',
                'ordering',
                'drag_drop',
                'hotspot'
            )
        ),

    cognitive_level TEXT NOT NULL
        CHECK (cognitive_level IN ('recognition', 'understanding', 'application')),
    cognitive_level_source TEXT NOT NULL DEFAULT 'ai_estimated'
        CHECK (cognitive_level_source IN ('source_explicit', 'human_reviewed', 'ai_estimated')),

    prompt_text TEXT NOT NULL,
    question_payload JSONB NOT NULL DEFAULT '{}'::JSONB,
    answer_key JSONB NOT NULL DEFAULT '{}'::JSONB,
    grading_rubric JSONB,
    media JSONB NOT NULL DEFAULT '{}'::JSONB,
    explanation TEXT,

    auto_gradable BOOLEAN NOT NULL DEFAULT TRUE,
    review_status TEXT NOT NULL DEFAULT 'draft'
        CHECK (review_status IN ('draft', 'pending_review', 'approved', 'rejected')),
    is_reusable BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    parent_exercise_id UUID
        REFERENCES public.exercises(id) ON DELETE SET NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_exercises_lesson
    ON public.exercises (lesson_id, review_status, is_active);
CREATE INDEX idx_exercises_source
    ON public.exercises (source_document_id, source_type);
CREATE INDEX idx_exercises_parent
    ON public.exercises (parent_exercise_id)
    WHERE parent_exercise_id IS NOT NULL;

CREATE TABLE public.exercise_knowledge_map (
    exercise_id UUID NOT NULL
        REFERENCES public.exercises(id) ON DELETE CASCADE,
    knowledge_unit_id UUID NOT NULL
        REFERENCES public.knowledge_units(id) ON DELETE CASCADE,
    role TEXT NOT NULL
        CHECK (role IN ('primary', 'supporting')),
    PRIMARY KEY (exercise_id, knowledge_unit_id)
);

-- One exercise has exactly zero-or-one primary row at DB level;
-- application/import validation requires an approved exercise to have one primary KU.
CREATE UNIQUE INDEX uq_exercise_one_primary_ku
    ON public.exercise_knowledge_map (exercise_id)
    WHERE role = 'primary';

CREATE INDEX idx_exercise_knowledge_map_ku
    ON public.exercise_knowledge_map (knowledge_unit_id, role);

CREATE TABLE public.exercise_hints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exercise_id UUID NOT NULL
        REFERENCES public.exercises(id) ON DELETE CASCADE,
    hint_level SMALLINT NOT NULL
        CHECK (hint_level BETWEEN 1 AND 3),
    hint_text TEXT NOT NULL,
    hint_payload JSONB NOT NULL DEFAULT '{}'::JSONB,
    source TEXT NOT NULL DEFAULT 'ai'
        CHECK (source IN ('manual', 'source', 'ai')),
    review_status TEXT NOT NULL DEFAULT 'draft'
        CHECK (review_status IN ('draft', 'pending_review', 'approved', 'rejected')),
    UNIQUE (exercise_id, hint_level)
);

CREATE INDEX idx_exercise_hints_exercise
    ON public.exercise_hints (exercise_id, hint_level);

-- =========================================================
-- 5. STUDENTS + LEARNING RUNTIME
-- =========================================================

CREATE TABLE public.students (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    login_code TEXT NOT NULL UNIQUE,
    nickname TEXT NOT NULL,
    avatar_url TEXT,

    pin_hash TEXT NOT NULL,
    recovery_code_hash TEXT NOT NULL,
    auth_user_id UUID UNIQUE,

    failed_login_count INTEGER NOT NULL DEFAULT 0
        CHECK (failed_login_count >= 0),
    locked_until TIMESTAMPTZ,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_students_nickname
    ON public.students (nickname);

CREATE TABLE public.learning_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL
        REFERENCES public.students(id) ON DELETE CASCADE,
    current_lesson_id UUID
        REFERENCES public.lessons(id) ON DELETE RESTRICT,
    mode TEXT NOT NULL
        CHECK (mode IN ('lesson', 'practice', 'quiz', 'free_chat')),
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'completed', 'abandoned')),
    context_summary TEXT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMPTZ,
    CHECK (ended_at IS NULL OR ended_at >= started_at)
);

CREATE INDEX idx_learning_sessions_student
    ON public.learning_sessions (student_id, status, started_at DESC);
CREATE INDEX idx_learning_sessions_lesson
    ON public.learning_sessions (current_lesson_id)
    WHERE current_lesson_id IS NOT NULL;

CREATE TABLE public.session_exercises (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL
        REFERENCES public.learning_sessions(id) ON DELETE CASCADE,
    exercise_id UUID NOT NULL
        REFERENCES public.exercises(id) ON DELETE RESTRICT,
    sequence_no INTEGER NOT NULL
        CHECK (sequence_no >= 1),
    status TEXT NOT NULL DEFAULT 'assigned'
        CHECK (status IN ('assigned', 'answered', 'skipped')),
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    UNIQUE (session_id, sequence_no),
    CHECK (completed_at IS NULL OR completed_at >= assigned_at)
);

CREATE INDEX idx_session_exercises_session
    ON public.session_exercises (session_id, status, sequence_no);
CREATE INDEX idx_session_exercises_exercise
    ON public.session_exercises (exercise_id);

CREATE TABLE public.attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_exercise_id UUID NOT NULL
        REFERENCES public.session_exercises(id) ON DELETE CASCADE,
    attempt_no INTEGER NOT NULL
        CHECK (attempt_no >= 1),
    student_answer JSONB NOT NULL,
    is_correct BOOLEAN NOT NULL,
    score NUMERIC(5,4)
        CHECK (score IS NULL OR (score >= 0 AND score <= 1)),
    hint_level_before SMALLINT NOT NULL DEFAULT 0
        CHECK (hint_level_before BETWEEN 0 AND 3),
    hint_level_after SMALLINT NOT NULL DEFAULT 0
        CHECK (hint_level_after BETWEEN 0 AND 3),
    feedback TEXT,
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (session_exercise_id, attempt_no),
    CHECK (hint_level_after >= hint_level_before)
);

CREATE INDEX idx_attempts_session_exercise
    ON public.attempts (session_exercise_id, attempt_no);

CREATE TABLE public.chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL
        REFERENCES public.learning_sessions(id) ON DELETE CASCADE,
    role TEXT NOT NULL
        CHECK (role IN ('student', 'assistant', 'system')),
    message_type TEXT NOT NULL DEFAULT 'general'
        CHECK (message_type IN ('general', 'question', 'answer', 'hint', 'explanation', 'feedback')),
    content TEXT NOT NULL,
    exercise_id UUID
        REFERENCES public.exercises(id) ON DELETE SET NULL,
    lesson_id UUID
        REFERENCES public.lessons(id) ON DELETE SET NULL,
    target_knowledge_unit_id UUID
        REFERENCES public.knowledge_units(id) ON DELETE SET NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_chat_messages_session_time
    ON public.chat_messages (session_id, created_at);
CREATE INDEX idx_chat_messages_target_ku
    ON public.chat_messages (target_knowledge_unit_id)
    WHERE target_knowledge_unit_id IS NOT NULL;

-- =========================================================
-- 6. PROGRESS
-- =========================================================

CREATE TABLE public.student_knowledge_progress (
    student_id UUID NOT NULL
        REFERENCES public.students(id) ON DELETE CASCADE,
    knowledge_unit_id UUID NOT NULL
        REFERENCES public.knowledge_units(id) ON DELETE RESTRICT,
    status TEXT NOT NULL DEFAULT 'unknown'
        CHECK (status IN ('unknown', 'learning', 'review', 'mastered')),
    mastery_score NUMERIC(5,4) NOT NULL DEFAULT 0
        CHECK (mastery_score >= 0 AND mastery_score <= 1),
    attempts_count INTEGER NOT NULL DEFAULT 0
        CHECK (attempts_count >= 0),
    correct_count INTEGER NOT NULL DEFAULT 0
        CHECK (correct_count >= 0),
    max_hint_level SMALLINT NOT NULL DEFAULT 0
        CHECK (max_hint_level BETWEEN 0 AND 3),
    first_practiced_at TIMESTAMPTZ,
    last_practiced_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (student_id, knowledge_unit_id),
    CHECK (correct_count <= attempts_count),
    CHECK (
        last_practiced_at IS NULL OR
        first_practiced_at IS NULL OR
        last_practiced_at >= first_practiced_at
    )
);

CREATE INDEX idx_student_knowledge_progress_status
    ON public.student_knowledge_progress (student_id, status, mastery_score);

CREATE TABLE public.student_lesson_progress (
    student_id UUID NOT NULL
        REFERENCES public.students(id) ON DELETE CASCADE,
    lesson_id UUID NOT NULL
        REFERENCES public.lessons(id) ON DELETE RESTRICT,
    status TEXT NOT NULL DEFAULT 'not_started'
        CHECK (status IN ('not_started', 'in_progress', 'completed')),
    completed_exercises INTEGER NOT NULL DEFAULT 0
        CHECK (completed_exercises >= 0),
    correct_exercises INTEGER NOT NULL DEFAULT 0
        CHECK (correct_exercises >= 0),
    stars SMALLINT NOT NULL DEFAULT 0
        CHECK (stars BETWEEN 0 AND 3),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (student_id, lesson_id),
    CHECK (correct_exercises <= completed_exercises),
    CHECK (completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at)
);

CREATE INDEX idx_student_lesson_progress_status
    ON public.student_lesson_progress (student_id, status);

-- =========================================================
-- updated_at triggers
-- =========================================================

CREATE TRIGGER trg_source_documents_updated_at
BEFORE UPDATE ON public.source_documents
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TRIGGER trg_rag_chunks_updated_at
BEFORE UPDATE ON public.rag_chunks
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TRIGGER trg_exercises_updated_at
BEFORE UPDATE ON public.exercises
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TRIGGER trg_students_updated_at
BEFORE UPDATE ON public.students
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TRIGGER trg_student_knowledge_progress_updated_at
BEFORE UPDATE ON public.student_knowledge_progress
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TRIGGER trg_student_lesson_progress_updated_at
BEFORE UPDATE ON public.student_lesson_progress
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

COMMIT;
