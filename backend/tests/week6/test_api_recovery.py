"""API service recovery policy with existing in-memory fixtures; real PG tested separately."""
from uuid import uuid4

import pytest

from app.tutor_mock.domain import TutorError
from app.tutor_mock.orchestration import MockOrchestrator
from app.tutor_mock.persistent_api import FreeChatAction, FreeChatService
from app.tutor_mock.provider import FakeGeminiProvider
from app.tutor_mock.schemas import Scope
from app.tutor_mock.store import FakeClock, InMemoryStore
from fixtures import OWNER, POLICY, state
from test_api import chat_body
from test_b3 import builder, hit


def setup(stage='queued'):
    current = state('free_chat')
    current.context = Scope(grade_level=3, series_code='CD')
    store = InMemoryStore()
    store.add_fixture(current, POLICY)
    clock, provider = FakeClock(), FakeGeminiProvider()
    service = FreeChatService(context=builder([hit()]))
    service.store = store
    service.orchestrator = MockOrchestrator(store, clock, provider, builder([hit()]))
    body = FreeChatAction.model_validate(chat_body())
    service.orchestrator.accept(current.session_id, OWNER, body)
    claim = None
    if stage != 'queued':
        claim = service.orchestrator.claim(current.session_id, body.client_event_id)
        if stage == 'dispatched':
            service.orchestrator.mark_provider_started(claim)
    return service, current.session_id, body, claim


@pytest.mark.parametrize('stage,elapsed,status,calls,reply', [
    ('queued',0,200,1,'mock'),
    ('running',0,202,0,'none'),
    ('dispatched',0,202,0,'none'),
    ('running',31,200,1,'mock'),
    ('dispatched',31,200,0,'fallback'),
    ('queued',61,200,0,'fallback'),
    ('running',61,200,0,'fallback'),
    ('dispatched',61,200,0,'fallback'),
])
def test_replay_recovers_only_when_safe(stage,elapsed,status,calls,reply):
    service,sid,body,claim=setup(stage)
    service.orchestrator.clock.advance(elapsed)
    result,http_status=service.send(sid,OWNER,body)
    assert http_status==status and result.reply_mode==reply and result.event.replayed
    assert service.orchestrator.provider.calls==calls
    record=service.store.read(sid)
    if status==202:
        assert record.state.version==1 and len(record.messages)==1
        assert result.event.status=='running' and not result.can_send
    else:
        assert record.state.version==2 and len(record.messages)==2
        if reply=='fallback':
            assert result.messages[-1].tutor.reason_code=='recovery_after_interruption'
            assert result.messages[-1].tutor.generator=='backend'
        again,code=service.send(sid,OWNER,body)
        assert code==200 and again==result and service.store.read(sid)==record
        assert service.orchestrator.provider.calls==calls
        if claim:
            with pytest.raises(TutorError,match='stale_worker'):
                service.orchestrator.mark_provider_started(claim)


@pytest.mark.parametrize('changed', ['content','expected_state_version'])
def test_conflicting_payload_cannot_trigger_recovery(changed):
    service,sid,body,_=setup('dispatched')
    service.orchestrator.clock.advance(31)
    before=service.store.read(sid)
    bad=body.model_copy(update={changed:'Different request' if changed=='content' else 1})
    with pytest.raises(TutorError,match='idempotency_conflict'):
        service.send(sid,OWNER,bad)
    assert service.store.read(sid)==before and service.orchestrator.provider.calls==0


def test_wrong_owner_cannot_trigger_recovery():
    service,sid,body,_=setup('dispatched')
    service.orchestrator.clock.advance(31)
    before=service.store.read(sid)
    with pytest.raises(TutorError,match='not_found') as error:
        service.send(sid,uuid4(),body)
    assert error.value.status==404 and service.store.read(sid)==before
