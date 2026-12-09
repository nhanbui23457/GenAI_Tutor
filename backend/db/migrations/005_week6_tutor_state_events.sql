-- B5 step 1: schema proposal only. Do not apply without deployment approval.
-- Requires the existing 001 schema and Week 4 runtime access controls.
-- Reuse learning_sessions, session_exercises, exercises, exercise_hints,
-- attempts and chat_messages; do not change their columns, data, ACLs or triggers.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '120s';

-- Do not silently expose existing answer/attempt/hint data while adding B5.
-- This is a conservative deployment precondition, not an ACL repair:
-- even SELECT grants filtered by RLS require a separate access review.
DO $$
DECLARE
    private_table TEXT;
    frontend_role TEXT;
BEGIN
    FOREACH frontend_role IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = frontend_role) THEN
            RAISE EXCEPTION '005 requires the reviewed frontend role %', frontend_role;
        END IF;
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = frontend_role
                   AND (rolsuper OR rolbypassrls)) THEN
            RAISE EXCEPTION '005 refuses a privileged frontend role %', frontend_role;
        END IF;
        FOREACH private_table IN ARRAY ARRAY['exercises', 'exercise_hints', 'attempts'] LOOP
            IF has_table_privilege(frontend_role, 'public.' || private_table, 'SELECT')
               OR has_any_column_privilege(frontend_role, 'public.' || private_table, 'SELECT') THEN
                RAISE EXCEPTION '005 requires separate backend-only access review for public.%', private_table;
            END IF;
        END LOOP;
    END LOOP;
END $$;

CREATE TABLE public.session_tutor_state (
    session_id UUID PRIMARY KEY
        REFERENCES public.learning_sessions(id) ON DELETE CASCADE,
    contract_version TEXT NOT NULL DEFAULT 'week6.v1'
        CHECK (contract_version = 'week6.v1'),
    -- Backend computes SHA-256 of UTF-8(student_id::text || ':' || client_session_id::text).
    -- Both UUID strings use canonical lowercase form. This preserves owner-scoped
    -- creation deduplication without copying student_id out of learning_sessions.
    -- The adapter must derive this key from the authenticated parent owner, not input.
    creation_key TEXT NOT NULL UNIQUE CHECK (creation_key ~ '^[0-9a-f]{64}$'),
    creation_fingerprint TEXT NOT NULL CHECK (creation_fingerprint ~ '^[0-9a-f]{64}$'),
    state_version BIGINT NOT NULL DEFAULT 0 CHECK (state_version >= 0),
    -- Only mutable pedagogical state: context selection/revision, current position,
    -- step, per-assignment phase/hint/reveal flags and last hint message references.
    -- Load owner/mode/status/lesson from learning_sessions; plan/order from
    -- session_exercises, answers from exercises, attempts from attempts.
    learning_state JSONB NOT NULL CHECK (jsonb_typeof(learning_state) = 'object'),
    policy_snapshot JSONB NOT NULL CHECK (jsonb_typeof(policy_snapshot) = 'object'),
    -- Pin reviewed catalog revisions/hashes; do not duplicate question/answer bodies.
    catalog_revisions JSONB NOT NULL CHECK (jsonb_typeof(catalog_revisions) = 'object'),
    CONSTRAINT session_tutor_state_no_parent_copy CHECK (
        NOT (learning_state ?| ARRAY['session_id', 'student_id', 'owner_id', 'mode',
                                     'session_status', 'current_lesson_id', 'plan', 'attempts'])
    )
);

CREATE TABLE public.tutor_events (
    session_id UUID NOT NULL
        REFERENCES public.session_tutor_state(session_id) ON DELETE CASCADE,
    client_event_id UUID NOT NULL,
    fingerprint TEXT NOT NULL CHECK (fingerprint ~ '^[0-9a-f]{64}$'),
    status TEXT NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'running', 'completed', 'fallback', 'cancelled', 'failed')),
    accepted_version BIGINT NOT NULL CHECK (accepted_version >= 1),
    -- Canonical request fields not represented by the event key/version columns.
    request_payload JSONB NOT NULL CHECK (jsonb_typeof(request_payload) = 'object'),
    -- Historical snapshot required for recovery, not another current session row.
    -- Holds pre-effect learning state, pinned policy/catalog revisions and reserved
    -- assistant/attempt UUIDs. Reserved UUIDs are NOT FKs to rows not yet inserted.
    execution_snapshot JSONB NOT NULL CHECK (jsonb_typeof(execution_snapshot) = 'object'),
    deadline TIMESTAMPTZ NOT NULL,
    lease_token UUID,
    lease_until TIMESTAMPTZ,
    provider_started_at TIMESTAMPTZ,
    -- Only link rows that exist by commit: user message at T0; assistant/attempt at T3.
    -- Deferred checks also allow existing parent-session CASCADE deletion to finish.
    user_message_id UUID NOT NULL UNIQUE
        REFERENCES public.chat_messages(id) DEFERRABLE INITIALLY DEFERRED,
    assistant_message_id UUID UNIQUE
        REFERENCES public.chat_messages(id) DEFERRABLE INITIALLY DEFERRED,
    attempt_id UUID UNIQUE
        REFERENCES public.attempts(id) DEFERRABLE INITIALLY DEFERRED,
    -- Immutable public terminal response for exact replay after subsequent turns.
    -- Historical response/state is intentional; never serialize execution_snapshot.
    result_payload JSONB CHECK (jsonb_typeof(result_payload) = 'object'),
    error_code TEXT CHECK (error_code IS NULL OR length(btrim(error_code)) > 0),
    PRIMARY KEY (session_id, client_event_id),
    UNIQUE (session_id, accepted_version),
    CONSTRAINT tutor_events_worker_token CHECK (
        (status = 'running') = (lease_token IS NOT NULL)
    ),
    CONSTRAINT tutor_events_running_lease CHECK (
        status <> 'running' OR lease_until IS NOT NULL
    ),
    CONSTRAINT tutor_events_queued_undispatched CHECK (
        status <> 'queued' OR (lease_until IS NULL AND provider_started_at IS NULL)
    ),
    CONSTRAINT tutor_events_lease_deadline CHECK (
        lease_until IS NULL OR lease_until <= deadline
    ),
    CONSTRAINT tutor_events_dispatch_deadline CHECK (
        provider_started_at IS NULL OR provider_started_at < deadline
    ),
    CONSTRAINT tutor_events_terminal_result CHECK (
        (status IN ('completed', 'fallback', 'cancelled', 'failed')) = (result_payload IS NOT NULL)
    ),
    CONSTRAINT tutor_events_completed_message CHECK (
        status NOT IN ('completed', 'fallback') OR assistant_message_id IS NOT NULL
    ),
    CONSTRAINT tutor_events_no_early_effect_links CHECK (
        status IN ('completed', 'fallback') OR (assistant_message_id IS NULL AND attempt_id IS NULL)
    ),
    CONSTRAINT tutor_events_distinct_messages CHECK (
        user_message_id IS DISTINCT FROM assistant_message_id
    )
);

-- A duplicate event ID is caught by the PK; a different concurrent event by this index.
CREATE UNIQUE INDEX uq_tutor_events_one_active_per_session
    ON public.tutor_events (session_id)
    WHERE status IN ('queued', 'running');

-- Backend-only tables: no frontend policies, grants, RPCs or SECURITY DEFINER functions.
-- The migration/table owner retains access, consistent with Week 4's direct SQL backend.
-- A different backend DB role would need a separately reviewed deployment grant.
REVOKE ALL PRIVILEGES ON TABLE public.session_tutor_state, public.tutor_events
    FROM PUBLIC, anon, authenticated;
ALTER TABLE public.session_tutor_state ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tutor_events ENABLE ROW LEVEL SECURITY;

-- Adapter obligations (not implemented by this migration): lock the parent session
-- and check its authenticated owner/status plus state version/token at each boundary;
-- verify linked message/attempt rows belong to that session and have the right roles;
-- validate JSON via week6.v1 and use reviewed policies/catalog only;
-- T3 writes state, attempt, messages and terminal event in one transaction.
-- RAG/provider calls stay outside SQL transactions; deadlines use a real shared clock.
-- No default policy, question, hint, seed, score or application row is inserted here.
COMMIT;

-- Failure before COMMIT rolls back both new tables. After an approved deployment,
-- retain these tables when rolling back application code; do not discard learning data.
