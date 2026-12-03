BEGIN;

-- A workbook question is JSON-backed, so its approved KU mapping must bind
-- to the exact reviewed question revision. No mapping is inferred or seeded.
CREATE TABLE public.workbook_knowledge_map (
    question_id uuid PRIMARY KEY,
    question_revision text NOT NULL CHECK (question_revision ~ '^[0-9a-f]{64}$'),
    knowledge_unit_id uuid NOT NULL REFERENCES public.knowledge_units(id) ON DELETE RESTRICT,
    review_status text NOT NULL CHECK (review_status IN ('approved','rejected')),
    reviewed_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE INDEX idx_workbook_knowledge_map_unit
    ON public.workbook_knowledge_map(knowledge_unit_id)
    WHERE review_status='approved';

ALTER TABLE public.workbook_knowledge_map ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.workbook_knowledge_map FROM PUBLIC, anon, authenticated;

COMMIT;
