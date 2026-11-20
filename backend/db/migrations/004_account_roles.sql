-- Minimal application roles for the explicitly requested admin account.
-- Public registration always uses student; only trusted administration promotes.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '120s';
ALTER TABLE public.students ADD COLUMN IF NOT EXISTS account_role TEXT DEFAULT 'student';
DO $$
BEGIN
    IF (SELECT atttypid FROM pg_attribute WHERE attrelid='public.students'::regclass
        AND attname='account_role' AND NOT attisdropped) <> 'text'::regtype THEN
        RAISE EXCEPTION '004 found an incompatible account_role column';
    END IF;
END $$;
UPDATE public.students SET account_role='student' WHERE account_role IS NULL;
ALTER TABLE public.students ALTER COLUMN account_role SET DEFAULT 'student',
                            ALTER COLUMN account_role SET NOT NULL;
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='public.students'::regclass
                   AND conname='students_account_role_valid') THEN
        ALTER TABLE public.students ADD CONSTRAINT students_account_role_valid
            CHECK (account_role IN ('student','admin'));
    END IF;
END $$;
COMMIT;
