"""Real Week 6 router/service with in-memory storage and trusted test identity.

These are contract tests, NOT PostgreSQL or real Auth evidence.
"""
from uuid import uuid4

from fastapi import FastAPI
import pytest

from app.api.dependencies import current_student
from app.core.errors import install_error_handlers
from app.tutor_mock.context import LessonEvidenceBinding
from app.tutor_mock.curriculum_context import Week6ContextBuilder
from app.tutor_mock.domain import TutorError
from app.tutor_mock.orchestration import MockOrchestrator
from app.tutor_mock.persistent_api import FreeChatService, PREFIX, get_week6_service, install
from app.tutor_mock.provider import FakeGeminiProvider
from app.tutor_mock.schemas import Scope
from app.tutor_mock.store import InMemoryStore, FakeClock
from fixtures import OWNER, LESSON, POLICY, state
from test_api import asgi_client, session_body
from test_b7_retrieval import theory, ServiceDouble


@pytest.fixture
def runtime(asgi_client):
    current=[OWNER]
    sessions={mode:state(mode) for mode in ('free_chat','lesson','practice')}
    sessions['free_chat'].context=Scope(grade_level=3,series_code='CD')
    item=theory(); rag=ServiceDouble([item])
    binding=LessonEvidenceBinding(lesson_id=LESSON,chunk_id='k1',knowledge_unit_key='fixture-ku-101',
                                  content_sha256=item['content_sha256'],role='primary')
    context=Week6ContextBuilder(rag.factory,lesson_binding_loader=lambda _:(binding,),
        lesson_loader=lambda _:dict(id=LESSON,grade_level=3,series_code='CD',title='Fixture topic'))
    service=FreeChatService(context=context)
    store=InMemoryStore()
    for s in sessions.values(): store.add_fixture(s,POLICY)
    service.store=store
    service.orchestrator=MockOrchestrator(store,FakeClock(),FakeGeminiProvider(),context)
    def deny_create(*args): raise AssertionError('Invalid creation reached storage')
    service.create=deny_create
    app=FastAPI(); install_error_handlers(app); install(app)
    app.dependency_overrides[get_week6_service]=lambda:service
    app.dependency_overrides[current_student]=lambda:dict(id=current[0])
    with asgi_client(app) as client:
        yield client,service,sessions,current


def send(runtime,mode,action,**extra):
    client,service,sessions,_=runtime
    sid=sessions[mode].session_id
    view=service.get_state(sid,OWNER)
    data=dict(contract_version='week6.v1',client_event_id=str(uuid4()),
              expected_state_version=view.state_version,action=action,**extra)
    if mode=='practice' and action!='practice_start':
        data.setdefault('session_exercise_id',str(view.learning.current_session_exercise_id))
    result=client.post(f'{PREFIX}/{sid}/events',json=data)
    return result,data


@pytest.mark.parametrize('mode,action', [('lesson','observe'),('practice','practice_start'),('free_chat','chat')])
def test_new_router_dispatches_all_modes_and_replays(runtime,mode,action):
    result,data=send(runtime,mode,action,**({'content':'Fixture chat'} if mode=='free_chat' else {}))
    assert result.status_code==200,result.text
    client,service,sessions,principal=runtime; sid=sessions[mode].session_id
    count=service.orchestrator.provider.calls
    replay=client.post(f'{PREFIX}/{sid}/events',json=data)
    assert replay.status_code==200 and replay.json()['event']['replayed']
    assert replay.json()['state_after']==result.json()['state_after']
    assert count==service.orchestrator.provider.calls
    principal[0]=uuid4()
    assert client.get(f'{PREFIX}/{sid}').status_code==404
    assert client.post(f'{PREFIX}/{sid}/events',json=data).status_code==404


@pytest.mark.parametrize('mode,action,prompt', [
    ('free_chat', 'chat', 'ai_chatbot.md'),
    ('lesson', 'observe', 'ai_goi_mo.md'),
])
def test_api_rag_evidence_reaches_approved_prompt_transport_without_real_gemini(runtime, mode, action, prompt):
    """HTTP -> orchestration -> scoped retrieval -> prompt -> fake SDK -> validation.

    Storage/retrieval are doubles here; native PostgreSQL/E5 is tested by the
    browser runner. The transport double remains visibly labelled as a demo.
    """
    import json
    from pathlib import Path
    from app.tutor_mock.gemini_provider import GeminiProvider
    from test_b7 import ClientDouble, Factory, response, output

    factory = Factory(ClientDouble(result=response(output(used_evidence_ids=['k1']))))
    adapter = GeminiProvider(api_key='synthetic-test-only-not-a-credential',
                             model='fixture-model', client_factory=factory, curriculum_modes=True)
    adapter.generator = 'mock'
    runtime[1].orchestrator.provider = adapter
    result, body = send(runtime, mode, action, **({'content': 'Explain this fixture.'} if mode == 'free_chat' else {}))
    assert result.status_code == 200, result.text
    data = result.json()
    assert data['reply_mode'] == 'mock'
    message = data['messages'][-1]
    assert message['is_demo'] and message['tutor']['status'] == 'success'
    assert [s['chunk_id'] for s in message['tutor']['source_refs']] == ['k1']
    call = factory.client.calls[0]
    directory = Path(__file__).resolve().parents[3] / 'data_pipeline/Prompt_Socratic'
    assert (directory / 'prompt_socratic_tq.md').read_bytes().decode('utf-8') in call['config'].system_instruction
    assert (directory / prompt).read_bytes().decode('utf-8') in call['config'].system_instruction
    payload = json.loads(call['contents'])
    assert payload['prompt_provenance'] == 'nhan_socratic_' + mode
    assert payload['knowledge'][0]['chunk_id'] == 'k1'
    assert payload['knowledge'][0]['text'] == theory()['content']
    assert not {'answer_key', 'grading_rubric', 'solution_display'} & payload.keys()
    sid = runtime[2][mode].session_id
    replay = runtime[0].post(f'{PREFIX}/{sid}/events', json=body)
    assert replay.json()['event']['replayed'] and len(factory.client.calls) == 1
    assert factory.client.closed


@pytest.mark.parametrize('case',['free_chat_lesson','lesson_without_id','practice_context','unsupported_mode'])
def test_invalid_creation_is_rejected_before_db(runtime,case):
    data=session_body('free_chat' if case=='free_chat_lesson' else 'lesson')
    if case=='free_chat_lesson': data['current_lesson_id']=str(LESSON)
    elif case=='lesson_without_id': data.pop('current_lesson_id')
    elif case=='practice_context':
        data['mode']='practice'; data['tutor_config']['context']=dict(grade_level=3)
    else: data['mode']='unknown'
    assert runtime[0].post(PREFIX,json=data).status_code==422


def test_free_chat_action_validation_keeps_existing_422(runtime):
    assert send(runtime,'free_chat','observe')[0].status_code==422


def test_practice_rephrase_422_409_and_no_private_input(runtime):
    assert send(runtime,'practice','practice_start')[0].status_code==200
    result,_=send(runtime,'practice','submit_answer',student_answer=dict(kind='single_choice',option_id='a'))
    assert result.status_code==200
    client,service,sessions,_=runtime; sid=sessions['practice'].session_id
    view=result.json()['state_after']; hint=view['learning']['last_hint_message_id']
    missing=dict(contract_version='week6.v1',client_event_id=str(uuid4()),
                 expected_state_version=view['state_version'],action='rephrase',source_message_id=hint)
    assert client.post(f'{PREFIX}/{sid}/events',json=missing).status_code==422
    bad=dict(missing,session_exercise_id=str(uuid4()))
    assert client.post(f'{PREFIX}/{sid}/events',json=bad).status_code==409
    result,_=send(runtime,'practice','rephrase',source_message_id=hint)
    assert result.status_code==200 and result.json()['state_after']['learning']['hint_level']==1
    assert service.orchestrator.provider.calls==0
    assert 'PRIVATE_' not in result.text


def test_lesson_step_cannot_advance_on_provider_fallback(runtime):
    runtime[1].orchestrator.provider=FakeGeminiProvider('timeout')
    result,_=send(runtime,'lesson','observe')
    assert result.status_code==200 and result.json()['reply_mode']=='fallback'
    assert result.json()['state_after']['learning']['hint_level']==0
    assert result.json()['state_after']['learning']['step']=='initial'


def test_eight_types_and_completion_through_persistent_router_contract(runtime):
    view=send(runtime,'practice','practice_start')[0].json()['state_after']
    plan=runtime[2]['practice'].plan
    for index,ex in enumerate(plan):
        assert view['learning']['current_question']['question_type']==ex.public.question_type
        assert view['learning']['solution_display'] is None
        result,_=send(runtime,'practice','submit_answer',student_answer=ex.answer_key.model_dump())
        assert result.status_code==200,result.text
        view=result.json()['state_after']
        assert view['learning']['last_attempt']['is_correct']
        if index<7: view=send(runtime,'practice','next')[0].json()['state_after']
    assert view['learning']['practice_completion'] and view['session_status']=='completed'
    assert view['learning']['summary']['total_attempts']==8


@pytest.fixture
def study_api(asgi_client, monkeypatch):
    from types import SimpleNamespace
    from app.api.routes import curriculum
    monkeypatch.setattr(curriculum, 'get_settings', lambda: SimpleNamespace(week6_practice_approved_enabled=True, tutor_provider='fake'))
    app = FastAPI()
    install_error_handlers(app)
    app.include_router(curriculum.router)
    with asgi_client(app) as client:
        yield client


@pytest.mark.parametrize('grade,series,count', [(3, 'CD', 33), (3, 'CTST', 16), (3, 'KNTT', 16), (4, 'CD', 33), (5, 'CD', 33)])
def test_study_catalog_serves_only_approved_texts_for_selected_book(study_api, grade, series, count):
    from app.services.retrieval_catalog import ApprovedCorpus, sha
    corpus = ApprovedCorpus()
    allowed = corpus.allowed(grade, series)
    response = study_api.get(f'/api/v1/curriculum?grade_level={grade}&series_code={series}')
    assert response.status_code == 200
    lessons = response.json()
    assert len(lessons) == count and len({row['lesson_code'] for row in lessons}) == count
    for row in lessons:
        assert 'sections' not in row
        detail = study_api.get(f"/api/v1/curriculum/{grade}/{series}/{row['lesson_code']}")
        assert detail.status_code == 200
        payload = detail.json()
        assert payload['grade_level'] == grade and payload['series_code'] == series
        assert len(payload['sections']) == row['section_count']
        assert payload['page_end'] >= payload['page_start'] > 0
        for section in payload['sections']:
            assert section['content_type'] in {'theory', 'summary'}
            assert sha(section['content'].encode('utf-8')) == allowed[section['id']]
            assert set(section) == {'id', 'title', 'content', 'content_type', 'source_title', 'page_start', 'page_end'}
        assert bool(payload['practice_lesson_id']) == (grade == 3 and series == 'CD' and row['lesson_code'] == 'A1-B1')


@pytest.mark.parametrize('grade,series', [(4, 'CTST'), (4, 'KNTT'), (5, 'KNTT'), (5, 'CTST')])
def test_missing_or_out_of_scope_books_do_not_reuse_another_books_lessons(study_api, grade, series):
    assert study_api.get(f'/api/v1/curriculum?grade_level={grade}&series_code={series}').json() == []
    assert study_api.get(f'/api/v1/curriculum/{grade}/{series}/A1-B1').status_code == 404


def test_study_catalog_fail_closed_if_approved_artifact_changes(study_api, monkeypatch):
    from pathlib import Path
    from app.services.retrieval_catalog import DATASET
    original = Path.read_bytes
    def altered(path):
        return b'{}' if path.as_posix().endswith(DATASET) else original(path)
    monkeypatch.setattr(Path, 'read_bytes', altered)
    response = study_api.get('/api/v1/curriculum?grade_level=3')
    assert response.status_code == 503
    assert response.json()['detail']['code'] == 'retrieval_catalog_unavailable'
