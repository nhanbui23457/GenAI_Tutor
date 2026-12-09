"""Free-chat RAG integration: synthetic corpus/service, ASGI, no real services."""
from copy import deepcopy
from hashlib import sha256
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.schemas.retrieval import RetrievalResult
from app.tutor_mock.api import PREFIX, create_mock_app, mock_owner
from app.tutor_mock.reducer import reduce
from app.tutor_mock.retrieval_context import FreeChatContextBuilder
from app.tutor_mock.schemas import Scope
from fixtures import LESSON, OWNER, POLICY, request, state
from test_api import asgi_client, chat_body, session_body
from test_b3 import hit


def theory(**changes):
    item = hit()
    item.update(content_type='theory')
    item.update(changes)
    return item


class CorpusDouble:
    """Trusted fixture snapshot independent of the returned retrieval batch."""
    def __init__(self, approved):
        self.approved = {v['chunk_id']: deepcopy(v) for v in approved}

    def allowed(self, grade, series):
        return {cid: v['content_sha256'] for cid, v in self.approved.items()
                if (grade is None or v['grade_level'] == grade)
                and (series is None or v['series_code'] == series)}

    def bundle(self, cid):
        item = deepcopy(self.approved[cid])
        item.pop('score')
        return item


class ServiceDouble:
    def __init__(self, approved, items=None, error=None, response_changes=None):
        self.corpus = CorpusDouble(approved)
        self.items = deepcopy(approved if items is None else items)
        self.error, self.response_changes = error, response_changes or {}
        self.queries = []
        self.factory_calls = 0

    def factory(self):
        self.factory_calls += 1
        return self

    def retrieve(self, query):
        self.queries.append(query)
        if self.error:
            raise self.error
        result = dict(status='ok' if self.items else 'no_match', query=query.question,
            grade_level=query.grade_level, series_code=query.series_code, items=self.items)
        result.update(self.response_changes)
        return RetrievalResult.model_validate(result)


def free_state(grade=3, series='CD', lesson=None):
    current = state('free_chat')
    current.context = Scope(grade_level=grade, series_code=series, lesson_id=lesson)
    return current


def build(service, current=None):
    current = current or free_state()
    req = request(current, 'chat', content='Explain this knowledge.')
    effect = reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    return FreeChatContextBuilder(service.factory).build(current, req, effect)


@pytest.mark.parametrize('grade,series', [(3, 'CD'), (4, 'CTST'), (5, 'KNTT'), (3, None)])
def test_valid_source_preserves_exact_scope_and_only_public_evidence(grade, series):
    item = theory(grade_level=grade, series_code=series or 'KNTT')
    item['metadata']['lesson_id'] = str(LESSON)
    service = ServiceDouble([item])
    current = free_state(grade, series)
    result = build(service, current)
    assert result.reason is None
    assert service.queries[0].model_dump() == dict(question='Explain this knowledge.',
        grade_level=grade, series_code=series, lesson_code=None, limit=5)
    assert result.provider_input.scope == current.context
    assert result.provider_input.scope.lesson_id is None
    assert [e.chunk_id for e in result.provider_input.knowledge] == ['k1']
    assert result.provider_input.knowledge[0].text == item['content']
    assert result.source_refs[0].page_start == 7
    assert 'PRIVATE_' not in result.provider_input.model_dump_json()
    assert 'PRIVATE_' not in result.source_refs[0].model_dump_json()
    assert 'fixture-ku-101' not in result.provider_input.model_dump_json()


def test_selected_textbook_lesson_cannot_receive_other_lessons_or_private_bundles():
    from app.tutor_mock.schemas import ContextSelection
    from pydantic import ValidationError
    selected = theory()
    selected['metadata']['lesson_code'] = 'A1-B1'
    other = theory(chunk_id='k2')
    other['metadata']['lesson_code'] = 'A2-B1'
    private = theory(chunk_id='k3', content_type='solution')
    private['metadata']['lesson_code'] = 'A1-B1'
    service = ServiceDouble([selected, other, private])
    current = free_state()
    current.context = current.context.model_copy(update={'lesson_code': 'A1-B1'})
    result = build(service, current)
    assert result.reason is None and [e.chunk_id for e in result.provider_input.knowledge] == ['k1']
    assert service.queries[0].lesson_code == 'A1-B1'
    current.context = current.context.model_copy(update={'lesson_code': 'A3-B1'})
    assert build(service, current).reason == 'insufficient_context'
    for grade, series, code in [(3, 'CD', 'not-a-lesson'), (4, 'KNTT', 'A1-B1')]:
        with pytest.raises(ValidationError):
            ContextSelection(grade_level=grade, series_code=series, lesson_code=code)


def test_selected_lesson_does_not_open_unreturned_visual_bundles():
    selected = theory()
    selected['metadata']['lesson_code'] = 'A1-B1'
    unrelated = theory(chunk_id='k2', requires_visual_context=True)
    unrelated['metadata']['lesson_code'] = 'A2-B1'
    service = ServiceDouble([selected, unrelated], items=[selected])
    original = service.corpus.bundle
    def bundle(cid):
        if cid == 'k2':
            raise AssertionError('Unreturned visual evidence must not be loaded')
        return original(cid)
    service.corpus.bundle = bundle
    current = free_state()
    current.context = current.context.model_copy(update={'lesson_code': 'A1-B1'})
    result = build(service, current)
    assert result.reason is None
    assert [e.chunk_id for e in result.provider_input.knowledge] == ['k1']


@pytest.mark.parametrize('case', ['no_match', 'unapproved', 'grade', 'series', 'response_scope',
                                 'tampered', 'solution', 'question', 'missing_linked', 'visual'])
def test_missing_or_unsuitable_source_fails_closed(case):
    approved, items, response = [theory()], [theory()], {}
    if case == 'no_match':
        items = []
    elif case == 'unapproved':
        items[0]['chunk_id'] = 'draft'
    elif case in {'grade', 'series'}:
        field, value = ('grade_level', 4) if case == 'grade' else ('series_code', 'KNTT')
        approved[0][field] = items[0][field] = value
    elif case == 'response_scope':
        response = {'grade_level': 4}
    elif case == 'tampered':
        items[0].update(content='Unapproved replacement',
                        content_sha256=sha256(b'Unapproved replacement').hexdigest())
    else:
        field, value = {'solution': ('content_type', 'solution'), 'question': ('content_type', 'question'),
            'missing_linked': ('context_chunk_ids', ['missing']), 'visual': ('requires_visual_context', True)}[case]
        approved[0][field] = items[0][field] = value
    service = ServiceDouble(approved, items, response_changes=response)
    result = build(service)
    assert result.reason == 'insufficient_context'
    assert not result.provider_input.knowledge and not result.source_refs


def test_free_chat_rejects_weak_semantic_evidence_before_ai_dispatch():
    weak = theory(score=0.842)
    result = build(ServiceDouble([weak]))
    assert result.reason == 'insufficient_context'
    assert result.provider_input.knowledge == []
    strong = theory(score=0.85)
    assert build(ServiceDouble([strong])).reason is None


@pytest.mark.parametrize('current', [free_state(None, None), free_state(lesson=LESSON)])
def test_missing_grade_or_unverified_lesson_never_dispatches_rag(current):
    service = ServiceDouble([theory()])
    result = build(service, current)
    assert result.reason == 'insufficient_context'
    assert not result.provider_input.knowledge and service.factory_calls == 0


@pytest.mark.parametrize('mode,action', [('lesson', 'observe'), ('practice', 'practice_start')])
def test_bridge_does_not_enable_lesson_or_practice(mode, action):
    service = ServiceDouble([theory()])
    current = state(mode)
    req = request(current, action)
    effect = reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    result = FreeChatContextBuilder(service.factory).build(current, req, effect)
    assert result.reason == 'insufficient_context' and service.factory_calls == 0


@pytest.mark.parametrize('code', ['embedding_unavailable', 'retrieval_unavailable', None])
def test_service_failure_is_not_misreported_as_missing_context(code):
    error = RuntimeError('PRIVATE_SERVICE_DETAILS')
    error.code = code
    result = build(ServiceDouble([theory()], error=error))
    assert result.reason == ('embedding_unavailable' if code == 'embedding_unavailable' else 'retrieval_unavailable')
    assert not result.provider_input.knowledge
    assert 'PRIVATE_SERVICE_DETAILS' not in repr(result)


@pytest.mark.parametrize('scenario', ['success', 'no_match', 'wrong_scope', 'low_confidence', 'service_error'])
def test_api_rag_provider_fallback_and_replay(asgi_client, scenario):
    item = theory()
    if scenario == 'wrong_scope':
        item['series_code'] = 'KNTT'
    if scenario == 'low_confidence':
        item['score'] = 0.842
    service = ServiceDouble([item], [] if scenario == 'no_match' else [item],
                            error=RuntimeError('PRIVATE_SERVICE_DETAILS') if scenario == 'service_error' else None)
    app = create_mock_app(retrieval_service_factory=service.factory,
                          provider_settings=SimpleNamespace(tutor_provider='fake'))
    app.dependency_overrides[mock_owner] = lambda: OWNER
    assert service.factory_calls == 0
    tutor = app.state.tutor_mock
    with asgi_client(app) as client:
        created = client.post(PREFIX, json=session_body())
        assert created.status_code == 201
        sid = created.json()['session_id']
        body = chat_body()
        response = client.post(f'{PREFIX}/{sid}/events', json=body)
        assert response.status_code == 200, response.text
        result = response.json()
        success = scenario == 'success'
        reason = None if success else ('retrieval_unavailable' if scenario == 'service_error' else 'insufficient_context')
        assert result['reply_mode'] == ('mock' if success else 'fallback')
        assert result['event']['status'] == ('completed' if success else 'fallback')
        assert result['state_after']['state_version'] == 2
        content = result['messages'][-1]['tutor']
        assert content['reason_code'] == reason
        assert [s['chunk_id'] for s in content['source_refs']] == (['k1'] if success else [])
        assert tutor.provider.calls == int(success)
        assert 'PRIVATE_' not in response.text
        assert len(service.queries) == (0 if scenario == 'wrong_scope' else 1)
        before = tutor.store.read(UUID(sid))
        calls = (len(service.queries), service.factory_calls, tutor.provider.calls)
        replay = client.post(f'{PREFIX}/{sid}/events', json=body)
        assert replay.status_code == 200 and replay.json()['event']['replayed']
        assert replay.json()['messages'] == result['messages']
        assert replay.json()['state_after'] == result['state_after']
        assert tutor.store.read(UUID(sid)) == before
        assert (len(service.queries), service.factory_calls, tutor.provider.calls) == calls
