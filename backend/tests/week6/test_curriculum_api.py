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
