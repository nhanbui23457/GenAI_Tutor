from dataclasses import replace
from hashlib import sha256
from uuid import uuid4

import pytest

from app.schemas.retrieval import RetrievalResult
from app.tutor_mock.context import ContextBuilder, FixtureDisclosurePolicy, HistoryEntry, LessonEvidenceBinding
from app.tutor_mock.reducer import reduce
from fixtures import LESSON, OWNER, POLICY, request, state


def hit(cid='k1', text='Kiến thức fixture', **overrides):
    return dict(chunk_id=cid, title='Nguồn fixture', content=text, content_type='knowledge',
        content_sha256=sha256(text.encode()).hexdigest(), grade_level=3, series_code='CD',
        knowledge_units=[{'proposal_key': 'fixture-ku-101', 'role': 'primary'}],
        source={'page_start': 7, 'local_path': 'PRIVATE_PATH'},
        metadata={'answer_key': 'PRIVATE_METADATA'}, parent_question_id=None, context_chunk_ids=[],
        requires_visual_context=False, images=[], score=0.99, context=[], **overrides)


class FakeRetriever:
    def __init__(self, items=None, error=None):
        self.items, self.error, self.calls = items or [], error, 0

    def retrieve(self, query):
        self.calls += 1
        if self.error:
            raise self.error
        return RetrievalResult(status='ok' if self.items else 'no_match', query=query.question,
            grade_level=query.grade_level, series_code=query.series_code, items=self.items)


def builder(items=None, error=None, decision='in_scope'):
    items = items or []
    pins = {p['chunk_id']: p['content_sha256'] for root in items for p in [root, *root['context']]}
    # Independent synthetic authority, not inferred from the retrieved batch.
    bindings = tuple(LessonEvidenceBinding(lesson_id=LESSON, chunk_id=cid,
        knowledge_unit_key='fixture-ku-101', content_sha256=sha256(text.encode()).hexdigest(), role='primary')
        for cid, text in [('k1', 'Kiến thức fixture'), ('linked', 'Một lời giải')])
    return ContextBuilder(FakeRetriever(items, error), FixtureDisclosurePolicy(pins, lesson_bindings=bindings),
                          scope_guard=lambda query, state: decision)


def build(b, current=None, action='observe', history=(), **fields):
    current = current or state('lesson')
    req = request(current, action, **fields)
    effect = reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    return b.build(current, req, effect, history)


def test_allowed_projection_strips_metadata_paths_and_private_history():
    current = state('lesson')
    history = tuple(HistoryEntry(owner, sid, role, content, **extra) for owner, sid, role, content, extra in [
        (OWNER, current.session_id, 'user', 'Hỏi bài.', {}),
        (uuid4(), current.session_id, 'user', 'PRIVATE_OWNER', {}),
        (OWNER, uuid4(), 'user', 'PRIVATE_SESSION', {}),
        (OWNER, current.session_id, 'system', 'PRIVATE_SYSTEM', {}),
        (OWNER, current.session_id, 'assistant', 'PRIVATE_DEMO', {'is_demo': True}),
        (OWNER, current.session_id, 'user', 'PRIVATE_REVISION', {'context_revision': 1}),
    ])
    result = build(builder([hit()]), current, history=history)
    assert result.reason is None
    assert 'PRIVATE_' not in result.provider_input.model_dump_json()
    assert len(result.provider_input.history) == 1
    assert result.source_refs[0].page_start == 7
    assert 'PRIVATE_' not in result.source_refs[0].model_dump_json()


@pytest.mark.parametrize('mutation,reason', [
    ({'content_type': 'solution'}, 'insufficient_context'),
    ({'grade_level': 4}, 'insufficient_context'),
    ({'series_code': 'KNTT'}, 'insufficient_context'),
    ({'requires_visual_context': True}, 'visual_context_missing'),
    ({'content_sha256': 'bad'}, 'insufficient_context'),
    ({'context_chunk_ids': ['missing']}, 'insufficient_context'),
])
def test_scope_solution_hash_and_missing_visual_are_filtered(mutation, reason):
    value = hit()
    value.update(mutation)
    result = build(builder([value]))
    assert result.reason == reason and not result.provider_input.knowledge


def test_errors_no_match_and_ambiguity_are_distinct():
    assert build(builder()).reason == 'no_match'
    assert build(builder(error=RuntimeError('private connection details'))).reason == 'retrieval_unavailable'
    error = RuntimeError('embedding failed')
    error.code = 'embedding_unavailable'
    assert build(builder(error=error)).reason == 'embedding_unavailable'
    for decision, expected in [('ambiguous', 'insufficient_context'), ('out_of_scope', 'out_of_scope')]:
        b = builder([hit()], decision=decision)
        assert build(b).reason == expected and b.retriever.calls == 0


def test_linked_solution_discards_whole_bundle():
    root, linked = hit(), hit('linked', 'Một lời giải')
    linked.pop('score')
    linked.pop('context')
    linked['content_type'] = 'solution'
    root['context'], root['context_chunk_ids'] = [linked], ['linked']
    result = build(builder([root]))
    assert result.reason == 'insufficient_context' and not result.provider_input.knowledge


def test_private_solution_only_after_backend_permission_and_no_rubric():
    current = state()
    current = reduce(current, request(current, 'practice_start'), POLICY,
                     message_id=uuid4(), attempt_id=uuid4()).state
    result = build(builder(), current, action='request_hint')
    assert result.provider_input.hint_text and result.provider_input.solution_display is None
    assert 'PRIVATE_' not in result.provider_input.model_dump_json()
    result = build(builder(), current, action='submit_answer', student_answer=current.plan[0].answer_key)
    assert result.provider_input.solution_display is not None
    assert 'PRIVATE_TEST_RUBRIC' not in result.provider_input.model_dump_json()
    current.plan = (replace(current.plan[0], hints=('PRIVATE_SOLUTION_MARKER',)), *current.plan[1:])
    result = build(builder(), current, action='request_hint')
    assert result.reason == 'hint_data_unavailable' and result.provider_input.hint_text is None


def test_rephrase_uses_only_current_explicit_fixture_hint_not_general_demo_history():
    current = state('lesson')
    hint_id = uuid4()
    current = reduce(current, request(current, 'observe'), POLICY,
                     message_id=hint_id, attempt_id=uuid4(), delivered=True).state
    turns = (HistoryEntry(OWNER, current.session_id, 'assistant', 'Gợi ý fixture trước.',
                          is_demo=True, message_id=hint_id, fixture_hint=True),)
    result = build(builder(), current, action='rephrase', history=turns, source_message_id=hint_id)
    assert result.reason is None and result.provider_input.hint_text == turns[0].content
    assert not result.provider_input.history
    result = build(builder(), current, action='rephrase', history=(), source_message_id=hint_id)
    assert result.reason == 'hint_data_unavailable'
