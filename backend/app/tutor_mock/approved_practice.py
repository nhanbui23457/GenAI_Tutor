"""Owner-approved Practice A1-B1 catalog, test-only and fail-closed.

This adapter is intentionally opt-in. It never connects to Supabase on its own;
its initialize() receives the existing session-creation transaction's cursor.
The canonical owner approval is an immutable, SHA-pinned JSON artifact.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from uuid import UUID, NAMESPACE_URL, uuid5

from pydantic import TypeAdapter

from .domain import FixturePolicy, PrivateExercise, TutorError, validate_plan, LearningState
from .schemas import Answer, PublicQuestion, Scope, SolutionDisplay

ARTIFACT = Path(__file__).with_name('data') / 'approved_practice_a1b1_v1.json'
ARTIFACT_SHA256 = '16709e5393300b12b516d096e2cb70c9dc5fedc69d49eeba1c743537b78a909d'
LESSON_ID = UUID('91ebfa59-e661-5c7f-90db-696b8e6a781b')
VERSION = 'practice_a1b1_v1'
POLICY_VERSION = 'approved_a1b1_D01_D02_v1'
# Deterministic PostgreSQL transaction advisory lock, serializing first-use
# inserts across *different* students/workers in the same isolated DB.
_INSTALL_LOCK = int.from_bytes(bytes.fromhex(ARTIFACT_SHA256[:16]), 'big', signed=True)
CODES = ('P01', 'P03', 'P04', 'P02', 'P05', 'N01', 'N02', 'N03')
COGNITION = ('recognition',) * 3 + ('understanding',) * 3 + ('application',) * 2
ANSWER = TypeAdapter(Answer)


def _bad() -> TutorError:
    return TutorError('practice_content_not_approved', 503)


class ApprovedPracticeCatalog:
    def __init__(self, artifact_path: Path = ARTIFACT):
        self.artifact_path = Path(artifact_path)

    def _document(self) -> dict:
        try:
            blob = self.artifact_path.read_bytes()
            if sha256(blob).hexdigest() != ARTIFACT_SHA256:
                raise _bad()
            data = json.loads(blob)
            scope = data['scope']
            if (data['status'] != 'approved' or data['version'] != VERSION
                    or scope != dict(lesson_id=str(LESSON_ID), lesson_code='A1-B1',
                                     grade_level=3, series_code='CD', subject_code='TIN_HOC')
                    or data['exercise_order'] != list(CODES)
                    or len(data['exercises']) != 8
                    or [row['code'] for row in data['exercises']] != list(CODES)
                    or [row['cognition'] for row in data['exercises']] != list(COGNITION)
                    or data['policy'] != dict(version=POLICY_VERSION, grant_on_correct=True,
                        reveal_after_attempts=3, must_have_hint_level_3=True,
                        must_fail_after_hint_3=True, reveal_requires_explicit_action=True)):
                raise _bad()
            exercise_ids, hint_ids = set(), set()
            for row in data['exercises']:
                exercise_ids.add(UUID(row['exercise_id']))
                if len(row['hints']) != 3 or [h['level'] for h in row['hints']] != [1, 2, 3]:
                    raise _bad()
                for h in row['hints']:
                    if not h['text'].strip() or len(h['text']) > 4000:
                        raise _bad()
                    hint_ids.add(UUID(h['id']))
            if len(exercise_ids) != 8 or len(hint_ids) != 24:
                raise _bad()
            return data
        except (OSError, ValueError, TypeError, KeyError) as exc:
            raise _bad() from exc

    @staticmethod
    def revision_fields() -> dict:
        return {'approval_sha256': ARTIFACT_SHA256, 'approval_version': VERSION,
                'policy_version': POLICY_VERSION}

    @staticmethod
    def _scope_ok(scope: Scope) -> bool:
        return scope.lesson_id == LESSON_ID and scope.grade_level == 3 and scope.series_code == 'CD'

    @staticmethod
    def _assignment(session_id: UUID, exercise_id: str) -> UUID:
        return uuid5(NAMESPACE_URL, f'GenAI_Tutor/week6/practice/A1-B1/v1/assignment/{session_id}/{exercise_id}')

    def _plan(self, session_id: UUID, document: dict) -> tuple[PrivateExercise, ...]:
        plan = []
        for row in document['exercises']:
            public = PublicQuestion(session_exercise_id=self._assignment(session_id, row['exercise_id']),
                question_type=row['question_type'], response_mode=row['response_mode'],
                prompt_text=row['prompt_text'], question_payload=row['question_payload'])
            answer = ANSWER.validate_python(row['answer_key'])
            display = SolutionDisplay(answer_text=row['answer_text'], explanation=row['explanation'],
                answer_view=answer if row['question_type'] in {'matching', 'ordering', 'drag_drop'} else None)
            plan.append(PrivateExercise(public=public, answer_key=answer, solution=display,
                cognition=row['cognition'], lesson_id=LESSON_ID, hints=tuple(h['text'] for h in row['hints']),
                accepted_texts=tuple(row['accepted_texts']), grading_rubric='',
                provenance='owner_approved_ai_a1b1_v1', revision=VERSION))
        return tuple(plan)

    def load(self, session_id: UUID, revisions: dict) -> tuple[PrivateExercise, ...]:
        # Called on every read/transaction/recovery. No hidden network/DB access.
        document = self._document()
        for k, v in self.revision_fields().items():
            if revisions.get(k) != v:
                raise TutorError('data_revision_conflict')
        return self._plan(session_id, document)

    @staticmethod
    def _legacy_payload(row: dict):
        payload = row['question_payload']
        if row['question_type'] == 'matching':
            return {'left': payload['left_items'], 'right': payload['right_items']}
        return payload

    @staticmethod
    def _legacy_key(row: dict):
        key = row['answer_key']
        if key['kind'] == 'single_choice':
            return {'correct': [key['option_id']]}
        if key['kind'] == 'boolean':
            return {'correct': key['value']}
        if key['kind'] == 'matching':
            return {'pairs': {p['left_id']: p['right_id'] for p in key['pairs']}}
        raise _bad()

    def _install_exercise(self, cursor, row: dict) -> None:
        eid = UUID(row['exercise_id'])
        cursor.execute("""SELECT id, lesson_id, source_type, question_type, response_mode,
                 cognitive_level, prompt_text, question_payload, answer_key, review_status,
                 is_active, is_reusable, explanation, cognitive_level_source
                 FROM public.exercises WHERE id=%s FOR UPDATE""", (eid,))
        existing = cursor.fetchone()
        if existing:
            if (existing['lesson_id'] != LESSON_ID or existing['source_type'] != 'ai'
                    or existing['question_type'] != row['question_type']
                    or existing['response_mode'] != row['response_mode']
                    or existing['cognitive_level'] != row['cognition']
                    or existing['prompt_text'] != row['prompt_text']
                    or existing['is_active'] is not True):
                raise _bad()
            if existing['review_status'] == 'approved':
                if (existing['question_payload'] != row['question_payload']
                        or existing['answer_key'] != row['answer_key']
                        or existing['explanation'] != row['explanation']
                        or existing['is_reusable'] is not True
                        or existing['cognitive_level_source'] != 'human_reviewed'):
                    raise _bad()
                return
            if row['code'].startswith('N') or existing['review_status'] != 'draft':
                raise _bad()
            if (existing['question_payload'] != self._legacy_payload(row)
                    or existing['answer_key'] != self._legacy_key(row)):
                raise _bad()
            cursor.execute("""UPDATE public.exercises SET question_payload=%s::jsonb,
                answer_key=%s::jsonb, explanation=%s, cognitive_level_source='human_reviewed',
                review_status='approved', is_reusable=TRUE
                WHERE id=%s AND review_status='draft'""",
                (json.dumps(row['question_payload'], ensure_ascii=False),
                 json.dumps(row['answer_key'], ensure_ascii=False), row['explanation'], eid))
            if cursor.rowcount != 1:
                raise _bad()
        else:
            cursor.execute("""INSERT INTO public.exercises
                (id, lesson_id, source_type, source_locator, question_type, response_mode,
                 cognitive_level, cognitive_level_source, prompt_text, question_payload,
                 answer_key, explanation, auto_gradable, review_status, is_reusable, is_active)
                VALUES (%s,%s,'ai',%s,%s,%s,%s,'human_reviewed',%s,%s::jsonb,
                        %s::jsonb,%s,TRUE,'approved',TRUE,TRUE)""",
                (eid, LESSON_ID, f'Owner-approved A1-B1 {VERSION} {row["code"]}',
                 row['question_type'], row['response_mode'], row['cognition'], row['prompt_text'],
                 json.dumps(row['question_payload'], ensure_ascii=False),
                 json.dumps(row['answer_key'], ensure_ascii=False), row['explanation']))

    @staticmethod
    def _install_hint(cursor, exercise_id: UUID, row: dict) -> None:
        hid = UUID(row['id'])
        cursor.execute("""SELECT id, exercise_id, hint_level, hint_text, source, review_status
            FROM public.exercise_hints WHERE exercise_id=%s AND hint_level=%s FOR UPDATE""",
            (exercise_id, row['level']))
        existing = cursor.fetchone()
        if existing:
            if existing['id'] != hid or existing['exercise_id'] != exercise_id or existing['source'] != 'ai':
                raise _bad()
            if existing['review_status'] == 'approved':
                if existing['hint_text'] != row['text']:
                    raise _bad()
            elif existing['review_status'] == 'draft':
                cursor.execute("""UPDATE public.exercise_hints
                    SET hint_text=%s, review_status='approved'
                    WHERE id=%s AND review_status='draft'""", (row['text'], hid))
                if cursor.rowcount != 1:
                    raise _bad()
            else:
                raise _bad()
        else:
            cursor.execute("""INSERT INTO public.exercise_hints
                (id, exercise_id, hint_level, hint_text, hint_payload, source, review_status)
                VALUES (%s,%s,%s,%s,'{}'::jsonb,'ai','approved')""",
                (hid, exercise_id, row['level'], row['text']))

    def initialize(self, cursor, session_id: UUID, scope: Scope):
        if not self._scope_ok(scope):
            raise TutorError('practice_content_not_approved', 503)
        document = self._document()
        plan = self._plan(session_id, document)
        policy = FixturePolicy(version=POLICY_VERSION, grant_on_correct=True, reveal_after_attempts=3)
        validate_plan(LearningState(session_id=session_id, owner_id=UUID(int=0), mode='practice',
                                    context=scope, plan=plan))
        cursor.execute('SELECT pg_advisory_xact_lock(%s::bigint)', (_INSTALL_LOCK,))
        for sequence, row in enumerate(document['exercises'], 1):
            self._install_exercise(cursor, row)
            for hint in row['hints']:
                self._install_hint(cursor, UUID(row['exercise_id']), hint)
            cursor.execute("""INSERT INTO public.session_exercises
                (id, session_id, exercise_id, sequence_no, status)
                VALUES (%s,%s,%s,%s,'assigned')""",
                (plan[sequence - 1].public.session_exercise_id, session_id,
                 UUID(row['exercise_id']), sequence))
        return plan, policy


def configured_practice_catalog():
    from app.core.config import get_settings
    settings = get_settings()
    if settings.week6_practice_approved_enabled and settings.app_env == 'test':
        return ApprovedPracticeCatalog()
    if settings.week6_api_enabled:
        from .database_practice import DatabasePracticeCatalog
        return DatabasePracticeCatalog()
    return None
