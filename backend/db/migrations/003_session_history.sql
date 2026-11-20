-- Week 4 upgrade. Apply only after explicit deployment approval.
-- Additive and transactional; no students, messages or RAG data are rewritten.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '120s';

DO $$
BEGIN
    IF to_regclass('public.learning_sessions') IS NULL
       OR to_regclass('public.chat_messages') IS NULL
       OR to_regclass('public.students') IS NULL THEN
        RAISE EXCEPTION '003 requires the existing runtime schema from 001';
    END IF;
END $$;

-- Prevent writes racing the backfill. Timeout aborts the whole migration.
LOCK TABLE public.learning_sessions, public.chat_messages IN SHARE ROW EXCLUSIVE MODE;
ALTER TABLE public.learning_sessions ADD COLUMN IF NOT EXISTS title TEXT;
ALTER TABLE public.learning_sessions ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ;

DO $$
BEGIN
    IF (SELECT atttypid FROM pg_attribute WHERE attrelid = 'public.learning_sessions'::regclass
        AND attname = 'title' AND NOT attisdropped) <> 'text'::regtype
       OR (SELECT atttypid FROM pg_attribute WHERE attrelid = 'public.learning_sessions'::regclass
        AND attname = 'updated_at' AND NOT attisdropped) <> 'timestamptz'::regtype THEN
        RAISE EXCEPTION '003 found incompatible title/updated_at columns; inspect before applying';
    END IF;
END $$;

-- Only fill new/unset fields. Preserve all existing timestamps and messages.
UPDATE public.learning_sessions SET title = 'Cuộc trò chuyện mới' WHERE title IS NULL;
UPDATE public.learning_sessions AS s
SET updated_at = GREATEST(s.started_at, s.ended_at,
    (SELECT MAX(m.created_at) FROM public.chat_messages AS m WHERE m.session_id = s.id))
WHERE s.updated_at IS NULL;

ALTER TABLE public.learning_sessions
    ALTER COLUMN title SET DEFAULT 'Cuộc trò chuyện mới',
    ALTER COLUMN title SET NOT NULL,
    ALTER COLUMN updated_at SET DEFAULT clock_timestamp(),
    ALTER COLUMN updated_at SET NOT NULL;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'public.learning_sessions'::regclass
                   AND conname = 'learning_sessions_title_valid') THEN
        ALTER TABLE public.learning_sessions ADD CONSTRAINT learning_sessions_title_valid
            CHECK (char_length(title) BETWEEN 1 AND 120 AND title = btrim(title)
                   AND title !~ '[[:cntrl:]]');
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_learning_sessions_activity
    ON public.learning_sessions (student_id, updated_at DESC, id DESC);

-- Separate functions: do not modify set_updated_at() used by other domains.
CREATE OR REPLACE FUNCTION public.week4_session_activity()
RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog, public AS $$
BEGIN
    IF NEW.title IS DISTINCT FROM OLD.title OR NEW.status IS DISTINCT FROM OLD.status
       OR NEW.ended_at IS DISTINCT FROM OLD.ended_at THEN
        NEW.updated_at := GREATEST(clock_timestamp(), OLD.updated_at + INTERVAL '1 microsecond',
                                   NEW.updated_at, NEW.started_at, NEW.ended_at);
    END IF;
    RETURN NEW;
END $$;

CREATE OR REPLACE FUNCTION public.week4_message_activity()
RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog, public AS $$
BEGIN
    UPDATE public.learning_sessions
    SET updated_at = GREATEST(clock_timestamp(), updated_at + INTERVAL '1 microsecond', NEW.created_at)
    WHERE id = NEW.session_id;
    RETURN NEW;
END $$;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid = 'public.learning_sessions'::regclass
                   AND tgname = 'trg_week4_session_activity') THEN
        CREATE TRIGGER trg_week4_session_activity BEFORE UPDATE ON public.learning_sessions
        FOR EACH ROW EXECUTE FUNCTION public.week4_session_activity();
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid = 'public.chat_messages'::regclass
                   AND tgname = 'trg_week4_message_activity') THEN
        CREATE TRIGGER trg_week4_message_activity AFTER INSERT ON public.chat_messages
        FOR EACH ROW EXECUTE FUNCTION public.week4_message_activity();
    END IF;
END $$;

-- Postconditions run before COMMIT; failure leaves the original database intact.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM public.learning_sessions WHERE title IS NULL OR updated_at IS NULL) THEN
        RAISE EXCEPTION '003 backfill verification failed';
    END IF;
END $$;
COMMIT;

-- Rollback: on failure, ROLLBACK the transaction (no partial schema/backfill).
-- After COMMIT, roll back the application to the prior version, keeping the
-- additive columns/index/triggers and all data. Old inserts use the defaults;
-- old message/close writes still update activity. Do not DROP columns/tables.
-- See docs/WEEK4_CHAT_HISTORY_UPGRADE.md for deployment and verification steps.
