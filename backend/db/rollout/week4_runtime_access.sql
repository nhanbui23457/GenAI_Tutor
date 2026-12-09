-- Authorized Week 4 rollout: limit Data API access to the three runtime tables.
-- Run before 003, after a verified backup. Do not change other application ACLs.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '120s';

DO $$
BEGIN
    IF current_user <> 'postgres' OR NOT EXISTS (
        SELECT 1 FROM pg_roles WHERE rolname = current_user AND (rolbypassrls OR rolsuper)
    ) THEN
        RAISE EXCEPTION 'Week 4 access rollout requires the reviewed backend owner role';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = 'public' AND tablename IN ('students', 'learning_sessions', 'chat_messages')
    ) THEN
        RAISE EXCEPTION 'Runtime policies changed; review before rollout';
    END IF;
    IF (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relname IN ('students', 'learning_sessions', 'chat_messages')
          AND c.relkind = 'r' AND c.relowner = (SELECT oid FROM pg_roles WHERE rolname = current_user)
          AND NOT c.relforcerowsecurity) <> 3 THEN
        RAISE EXCEPTION 'Runtime tables or ownership changed; review before rollout';
    END IF;
END $$;

REVOKE ALL PRIVILEGES ON TABLE public.students, public.learning_sessions, public.chat_messages
FROM PUBLIC, anon, authenticated;
ALTER TABLE public.students ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.learning_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;

DO $$
DECLARE
    table_name TEXT;
    role_name TEXT;
BEGIN
    FOREACH table_name IN ARRAY ARRAY['students', 'learning_sessions', 'chat_messages'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_class WHERE oid = to_regclass('public.' || table_name)
                       AND relrowsecurity AND NOT relforcerowsecurity) THEN
            RAISE EXCEPTION 'Runtime RLS verification failed';
        END IF;
        FOREACH role_name IN ARRAY ARRAY['anon', 'authenticated'] LOOP
            IF has_table_privilege(role_name, 'public.' || table_name,
                                   'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER,MAINTAIN')
               OR has_any_column_privilege(role_name, 'public.' || table_name,
                                           'SELECT,INSERT,UPDATE,REFERENCES') THEN
                RAISE EXCEPTION 'Runtime effective table/column privilege remains';
            END IF;
        END LOOP;
        IF EXISTS (SELECT 1 FROM pg_class c CROSS JOIN LATERAL aclexplode(c.relacl) a
                   WHERE c.oid = to_regclass('public.' || table_name) AND a.grantee = 0)
           OR EXISTS (SELECT 1 FROM pg_attribute c CROSS JOIN LATERAL aclexplode(c.attacl) a
                      WHERE c.attrelid = to_regclass('public.' || table_name) AND a.grantee = 0) THEN
            RAISE EXCEPTION 'Runtime PUBLIC privilege remains';
        END IF;
        IF NOT has_table_privilege(current_user, 'public.' || table_name, 'SELECT')
           OR NOT has_table_privilege(current_user, 'public.' || table_name, 'INSERT')
           OR NOT has_table_privilege(current_user, 'public.' || table_name, 'UPDATE') THEN
            RAISE EXCEPTION 'Backend owner privileges missing';
        END IF;
    END LOOP;
END $$;
COMMIT;
