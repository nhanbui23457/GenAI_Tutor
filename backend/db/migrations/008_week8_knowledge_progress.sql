BEGIN;

-- Every persisted tutor attempt counts once, in the same transaction as the
-- attempt. Only an explicitly mapped primary knowledge unit receives a score.
CREATE OR REPLACE FUNCTION public.record_attempt_knowledge_progress()
RETURNS trigger LANGUAGE plpgsql SET search_path = public AS $$
DECLARE
    v_student uuid;
    v_knowledge uuid;
BEGIN
    SELECT s.student_id, m.knowledge_unit_id
      INTO v_student, v_knowledge
      FROM public.session_exercises se
      JOIN public.learning_sessions s ON s.id = se.session_id
      LEFT JOIN public.exercise_knowledge_map m
        ON m.exercise_id = se.exercise_id AND m.role = 'primary'
     WHERE se.id = NEW.session_exercise_id;

    IF v_knowledge IS NULL THEN
        RETURN NEW;
    END IF;

    INSERT INTO public.student_knowledge_progress
        (student_id, knowledge_unit_id, status, mastery_score, attempts_count,
         correct_count, max_hint_level, first_practiced_at, last_practiced_at)
    VALUES
        (v_student, v_knowledge, 'learning', CASE WHEN NEW.is_correct THEN 1 ELSE 0 END,
         1, CASE WHEN NEW.is_correct THEN 1 ELSE 0 END,
         NEW.hint_level_after, NEW.submitted_at, NEW.submitted_at)
    ON CONFLICT (student_id, knowledge_unit_id) DO UPDATE SET
        attempts_count = public.student_knowledge_progress.attempts_count + 1,
        correct_count = public.student_knowledge_progress.correct_count
                        + CASE WHEN NEW.is_correct THEN 1 ELSE 0 END,
        max_hint_level = greatest(public.student_knowledge_progress.max_hint_level,
                                  NEW.hint_level_after),
        mastery_score = round(
            (public.student_knowledge_progress.correct_count
             + CASE WHEN NEW.is_correct THEN 1 ELSE 0 END)::numeric /
            (public.student_knowledge_progress.attempts_count + 1), 4),
        status = CASE
            WHEN public.student_knowledge_progress.attempts_count + 1 >= 3
              AND (public.student_knowledge_progress.correct_count
                   + CASE WHEN NEW.is_correct THEN 1 ELSE 0 END)::numeric /
                  (public.student_knowledge_progress.attempts_count + 1) >= 0.8
                THEN 'mastered'
            WHEN public.student_knowledge_progress.attempts_count + 1 >= 2
              AND (public.student_knowledge_progress.correct_count
                   + CASE WHEN NEW.is_correct THEN 1 ELSE 0 END)::numeric /
                  (public.student_knowledge_progress.attempts_count + 1) < 0.5
                THEN 'review'
            ELSE 'learning'
        END,
        last_practiced_at = greatest(public.student_knowledge_progress.last_practiced_at,
                                     NEW.submitted_at),
        updated_at = clock_timestamp();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_attempt_knowledge_progress ON public.attempts;
CREATE TRIGGER trg_attempt_knowledge_progress
AFTER INSERT ON public.attempts
FOR EACH ROW EXECUTE FUNCTION public.record_attempt_knowledge_progress();

REVOKE ALL ON FUNCTION public.record_attempt_knowledge_progress() FROM PUBLIC;

COMMIT;
