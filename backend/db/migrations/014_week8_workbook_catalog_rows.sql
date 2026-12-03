BEGIN;

-- Workbook questions are graded from a pinned source catalog. Their cognitive
-- level has not been reviewed for the reusable Week 6 exercise bank.
ALTER TABLE public.exercises ALTER COLUMN cognitive_level DROP NOT NULL;
ALTER TABLE public.exercises ADD CONSTRAINT ck_workbook_unclassified_cognition
    CHECK (cognitive_level IS NOT NULL OR
           (source_type = 'vbt' AND question_payload->>'catalog' = 'workbook.v1'
            AND is_reusable = FALSE));

COMMIT;
