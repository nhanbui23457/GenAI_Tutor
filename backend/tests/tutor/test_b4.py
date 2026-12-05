from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from threading import Barrier, Event as ThreadEvent
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.tutor_mock.domain import TutorError
from app.tutor_mock.orchestration import MockOrchestrator, fingerprint
from app.tutor_mock.provider import FakeGeminiProvider
from app.tutor_mock.responses import Acceptance, ReplayResult
from app.tutor_mock.store import FakeClock, InMemoryStore, InjectedCrash
from app.tutor_mock.schemas import TutorRequest
from fixtures import OWNER, POLICY, request, state
from test_b3 import builder, hit


def setup(mode='practice', provider=None):
    current = state(mode)
    store, clock = InMemoryStore(), FakeClock()
    store.add_fixture(current, POLICY)
    service = MockOrchestrator(store, clock, provider or FakeGeminiProvider(), builder([hit()]))
    return service, current.session_id


def perform(service, sid, action, **fields):
    current = service.store.read(sid).state
    req = request(current, action, **fields)
    accepted = service.accept(sid, OWNER, req)
    claim = service.claim(sid, req.client_event_id)
    result = service.run(claim)
    return req, accepted, result


def ready(provider=None):
    service, sid = setup(provider=provider)
    perform(service, sid, 'practice_start')
    return service, sid


def correct_request(service, sid):
    current = service.store.read(sid).state
    return request(current, 'submit_answer', student_answer=current.plan[current.current_index].answer_key)


def test_replay_pending_terminal_is_immutable_and_ownership_checked():
    service, sid = ready()
    req = correct_request(service, sid)
    acceptance = service.accept(sid, OWNER, req)
    replay = service.accept(sid, OWNER, req)
    assert isinstance(replay, Acceptance) and replay.event.replayed
    assert acceptance.messages[0].id == replay.messages[0].id
    result = service.run(service.claim(sid, req.client_event_id))
    replay = service.accept(sid, OWNER, req)
    assert isinstance(replay, ReplayResult) and replay.event.replayed
    assert replay.state_after == result.result.state_after
    assert replay.messages == result.result.messages
    assert service.get_state(sid, OWNER).learning.attempt_no == 1
    assert service.provider.calls == 1
    with pytest.raises(TutorError, match='idempotency_conflict'):
        service.accept(sid, OWNER, req.model_copy(update={'expected_state_version': 999}))
    for read in [lambda: service.get_event(sid, uuid4(), req.client_event_id),
                 lambda: service.get_state(sid, uuid4()), lambda: service.get_history(sid, uuid4()),
                 lambda: service.accept(sid, uuid4(), req)]:
        with pytest.raises(TutorError, match='not_found'):
            read()
    perform(service, sid, 'next')
    assert service.accept(sid, OWNER, req).state_after.state_version < service.get_state(sid, OWNER).state_version


@pytest.mark.parametrize('same_id', [False, True])
def test_two_tabs_parallel_accept(same_id):
    service, sid = ready()
    first = correct_request(service, sid)
    second = first if same_id else first.model_copy(update={'client_event_id': uuid4()})
    barrier = Barrier(2)
    def send(req):
        barrier.wait(timeout=3)
        try:
            return service.accept(sid, OWNER, req)
        except TutorError as exc:
            return exc.code
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(send, [first, second]))
    assert sum(isinstance(x, Acceptance) for x in outcomes) == (2 if same_id else 1)
    assert same_id or 'session_busy' in outcomes
    record = service.store.read(sid)
    active = [e for e in record.events.values() if e.status == 'queued']
    assert len(active) == 1 and len(record.messages) == 3
    service.run(service.claim(sid, active[0].request.client_event_id))
    assert service.get_state(sid, OWNER).learning.attempt_no == 1


def test_matching_fingerprint_sorts_pairs_but_ordering_keeps_order():
    current = state()
    from app.tutor_mock.schemas import TutorRequest
    base = dict(contract_version='week6.v1', client_event_id=uuid4(), expected_state_version=0,
                action='submit_answer', session_exercise_id=uuid4())
    pairs = [{'left_id': 'a', 'right_id': 'x'}, {'left_id': 'b', 'right_id': 'y'}]
    a = TutorRequest(**base, student_answer={'kind': 'matching', 'pairs': pairs})
    b = TutorRequest(**base, student_answer={'kind': 'matching', 'pairs': list(reversed(pairs))})
    assert fingerprint(a) == fingerprint(b)
    a = TutorRequest(**base, student_answer={'kind': 'ordering', 'item_ids': ['a', 'b']})
    b = TutorRequest(**base, student_answer={'kind': 'ordering', 'item_ids': ['b', 'a']})
    assert fingerprint(a) != fingerprint(b)


def test_stale_version_invalid_answer_have_no_partial_accept():
    service, sid = ready()
    req = correct_request(service, sid)
    before = service.store.read(sid)
    for bad, code in [(req.model_copy(update={'expected_state_version': 0}), 'stale_state'),
                      (req.model_copy(update={'student_answer': req.student_answer.model_copy(update={'option_id': 'bad'})}), 'invalid_answer')]:
        with pytest.raises(TutorError, match=code):
            service.accept(sid, OWNER, bad)
        assert service.store.read(sid) == before


@pytest.mark.parametrize('point', [f'T{i}.{boundary}' for i in range(4) for boundary in ['before_commit', 'after_commit']])
def test_crash_at_every_transaction_boundary(point):
    service, sid = ready()
    req = correct_request(service, sid)
    service.store.arm_fault(point)
    with pytest.raises(InjectedCrash, match=point):
        service.accept(sid, OWNER, req)
        service.run(service.claim(sid, req.client_event_id))
    service = MockOrchestrator(service.store, service.clock, service.provider, service.context)
    # A new orchestrator, same fake store: this simulates worker restart, NOT disk recovery.
    if point == 'T0.before_commit':
        assert req.client_event_id not in service.store.read(sid).events
        service.accept(sid, OWNER, req)
    service.clock.advance(31)
    event = service.recover(sid, req.client_event_id)
    if event.event.status == 'queued':
        service.run(service.claim(sid, req.client_event_id))
    result = service.get_event(sid, OWNER, req.client_event_id)
    assert result.event.status in {'completed', 'fallback'}
    assert service.get_state(sid, OWNER).learning.attempt_no == 1
    assert len(service.get_history(sid, OWNER)) == 4
    assert service.provider.calls <= 1
    old = deepcopy(result.result)
    service.recover(sid, req.client_event_id)
    assert service.accept(sid, OWNER, req).messages == old.messages


def test_two_workers_and_old_token_cannot_apply_twice():
    service, sid = ready()
    req = correct_request(service, sid)
    service.accept(sid, OWNER, req)
    old = service.claim(sid, req.client_event_id)
    with pytest.raises(TutorError, match='event_not_claimable'):
        service.claim(sid, req.client_event_id)
    service.clock.advance(31)
    assert service.recover(sid, req.client_event_id).event.status == 'queued'
    new = service.claim(sid, req.client_event_id)
    assert old.token != new.token
    with pytest.raises(TutorError, match='stale_worker'):
        service.run(old)
    service.run(new)
    with pytest.raises(TutorError, match='stale_worker'):
        service.run(new)
    assert service.get_state(sid, OWNER).learning.attempt_no == 1


def test_marker_without_dispatch_recovers_without_second_call():
    service, sid = ready()
    req = correct_request(service, sid)
    service.accept(sid, OWNER, req)
    claim = service.claim(sid, req.client_event_id)
    service.mark_provider_started(claim)
    with pytest.raises(TutorError, match='provider_already_started'):
        service.run(claim)
    service.clock.advance(31)
    result = service.recover(sid, req.client_event_id)
    assert result.event.status == 'fallback' and service.provider.calls == 0
    assert result.result.state_after.learning.attempt_no == 1


def test_queued_deadline_recovery_grades_and_does_not_invent_hint():
    service, sid = ready()
    current = service.store.read(sid).state
    req = request(current, 'submit_answer', student_answer={'kind': 'single_choice', 'option_id': 'a'})
    service.accept(sid, OWNER, req)
    service.clock.advance(61)
    view = service.recover(sid, req.client_event_id).result.state_after
    assert view.learning.attempt_no == 1 and view.learning.hint_level == 0
    assert view.learning.last_attempt.is_correct is False and service.provider.calls == 0


def test_late_provider_return_after_recovery_is_discarded_and_lock_is_not_held():
    entered, release = ThreadEvent(), ThreadEvent()
    class DelayedFake(FakeGeminiProvider):
        def generate(self, context):
            entered.set()
            assert release.wait(timeout=5)
            return super().generate(context)
    service, sid = ready(DelayedFake())
    req = correct_request(service, sid)
    service.accept(sid, OWNER, req)
    claim = service.claim(sid, req.client_event_id)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(service.run, claim)
        assert entered.wait(timeout=3)
        try:
            assert not service.get_state(sid, OWNER).can_send
            service.clock.advance(31)
            terminal = service.recover(sid, req.client_event_id)
            assert terminal.event.status == 'fallback'
        finally:
            release.set()
        with pytest.raises(TutorError, match='stale_worker'):
            future.result(timeout=3)
    assert service.get_event(sid, OWNER, req.client_event_id).result == terminal.result
    assert service.provider.calls == 1


@pytest.mark.parametrize('scenario', ['timeout', 'quota', 'blocked', 'invalid_output'])
def test_provider_failure_keeps_backend_grade(scenario):
    service, sid = ready(FakeGeminiProvider(scenario))
    req = correct_request(service, sid)
    service.accept(sid, OWNER, req)
    view = service.run(service.claim(sid, req.client_event_id))
    assert view.event.status == 'fallback'
    assert view.result.state_after.learning.last_attempt.is_correct is True
    assert view.result.state_after.learning.attempt_no == 1
    assert view.result.messages[-1].is_demo


def test_history_metadata_and_read_refresh_do_not_generate():
    service, sid = setup('lesson')
    req, _, result = perform(service, sid, 'observe')
    message = result.result.messages[-1]
    assert message.content == message.tutor.response.text_display
    assert message.tutor.metadata.hint_level == 1
    for _ in range(3):
        service.get_state(sid, OWNER)
        service.get_history(sid, OWNER)
        service.get_event(sid, OWNER, req.client_event_id)
    assert service.provider.calls == 1
    perform(service, sid, 'rephrase', source_message_id=message.id)
    assert service.get_state(sid, OWNER).learning.hint_level == 1
    history = service.get_history(sid, OWNER)
    assert all(a.created_at < b.created_at for a, b in zip(history, history[1:]))


def test_close_resume_and_inactive_catalog_recovery():
    service, sid = ready()
    req = correct_request(service, sid)
    service.accept(sid, OWNER, req)
    claim = service.claim(sid, req.client_event_id)
    version = service.get_state(sid, OWNER).state_version
    service.close(sid, OWNER)
    assert service.get_state(sid, OWNER).state_version == version + 1
    assert service.get_event(sid, OWNER, req.client_event_id).event.status == 'cancelled'
    service.resume(sid, OWNER)
    with pytest.raises(TutorError, match='stale_worker'):
        service.run(claim)
    assert service.accept(sid, OWNER, req).reply_mode == 'none'
    assert service.get_state(sid, OWNER).learning.attempt_no == 0
    req = correct_request(service, sid)
    service.accept(sid, OWNER, req)
    service.store.transaction(sid, 'fixture-revoke', lambda r: setattr(r, 'catalog_valid', False))
    assert service.recover(sid, req.client_event_id).event.status == 'failed'
    assert service.get_state(sid, OWNER).learning.attempt_no == 0


def test_fixture_completion_and_freechat_context_remain_separate():
    service, sid = ready()
    for i in range(8):
        current = service.store.read(sid).state
        perform(service, sid, 'submit_answer', student_answer=current.plan[i].answer_key)
        if i < 7:
            perform(service, sid, 'next')
    final = service.get_state(sid, OWNER)
    assert final.learning.completed_count == 8 and final.learning.practice_completion
    with pytest.raises(TutorError, match='practice_completed'):
        service.resume(sid, OWNER)
    service, sid = setup('free_chat')
    perform(service, sid, 'chat', content='Em trả lời như thế có đúng không?')
    view = service.get_state(sid, OWNER)
    assert view.learning.model_dump() == {'context_revision': 0, 'last_context_message_id': None}
    metadata = service.get_history(sid, OWNER)[-1].tutor.metadata.model_dump()
    assert not any(k in metadata for k in ['score', 'is_correct', 'attempt_no'])


def test_week4_dtos_still_have_original_contract_no_runtime_import():
    from app.schemas.session import MessageCreate, MessageResult, SessionCreate
    assert MessageCreate(content=' hello ').content == 'hello'
    assert SessionCreate().mode == 'free_chat'
    assert MessageResult(messages=[], reply_mode='demo').reply_mode == 'demo'
    with pytest.raises(ValidationError):
        MessageCreate(content='hello', client_event_id=uuid4())
    with pytest.raises(ValidationError):
        MessageResult(messages=[], reply_mode='mock')


@pytest.mark.parametrize('change', ['inactive_owner', 'revision', 'policy'])
def test_revocation_after_marker_cancels_or_fails_without_grading(change):
    service, sid = ready()
    req = correct_request(service, sid)
    service.accept(sid, OWNER, req)
    claim = service.claim(sid, req.client_event_id)
    service.mark_provider_started(claim)
    def revoke(record):
        if change == 'inactive_owner':
            record.active_owner = False
        elif change == 'revision':
            record.state.plan = (replace(record.state.plan[0], revision='revoked_v2'), *record.state.plan[1:])
        else:
            record.policy = replace(record.policy, version='test_only_new_policy')
    service.store.transaction(sid, 'fixture-revoke', revoke)
    result = service.recover(sid, req.client_event_id)
    assert result.event.status == ('cancelled' if change == 'inactive_owner' else 'failed')
    assert result.result.state_after.learning.attempt_no == 0 and service.provider.calls == 0
    if change == 'inactive_owner':
        assert not result.result.state_after.can_send
        with pytest.raises(TutorError, match='inactive_account'):
            service.get_state(sid, OWNER)


def test_elapsed_provider_and_retrieval_fake_budgets():
    service, sid = ready()
    class SlowFake(FakeGeminiProvider):
        def generate(self, context):
            service.clock.advance(16)
            return super().generate(context)
    service.provider = SlowFake()
    _, _, result = perform(service, sid, 'submit_answer', student_answer=service.store.read(sid).state.plan[0].answer_key)
    assert result.event.status == 'fallback'
    assert result.result.messages[-1].tutor.reason_code == 'provider_timeout'
    assert result.result.state_after.learning.attempt_no == 1 and service.provider.calls == 1
    service, sid = setup('lesson')
    inner = service.context.retriever
    class SlowRAG:
        def retrieve(self, query):
            service.clock.advance(6)
            return inner.retrieve(query)
    service.context.retriever = SlowRAG()
    _, _, result = perform(service, sid, 'observe')
    assert result.result.messages[-1].tutor.reason_code == 'retrieval_unavailable'
    assert result.result.state_after.learning.hint_level == 0 and service.provider.calls == 0


def test_transaction_failure_does_not_release_pending_until_recovery_commits():
    service, sid = ready()
    req = correct_request(service, sid)
    service.accept(sid, OWNER, req)
    claim = service.claim(sid, req.client_event_id)
    service.mark_provider_started(claim)
    service.clock.advance(31)
    service.store.arm_fault('recovery.before_commit')
    with pytest.raises(InjectedCrash):
        service.recover(sid, req.client_event_id)
    assert not service.get_state(sid, OWNER).can_send
    assert service.get_state(sid, OWNER).learning.attempt_no == 0
    result = service.recover(sid, req.client_event_id)
    assert result.result.state_after.can_send and result.result.state_after.learning.attempt_no == 1


def test_client_cannot_mutate_store_by_changing_returned_list():
    service, sid = ready()
    returned = service.get_history(sid, OWNER)
    returned.clear()
    assert len(service.get_history(sid, OWNER)) == 2
    private_copy = service.store.read(sid)
    private_copy.state.plan[0].public.question_payload.options.clear()
    assert len(service.get_state(sid, OWNER).learning.current_question.question_payload.options) == 2


def test_second_tab_after_first_terminal_is_stale_not_rebased():
    service, sid = ready()
    old_request = correct_request(service, sid)
    current = service.store.read(sid).state
    perform(service, sid, 'submit_answer', student_answer=current.plan[0].answer_key)
    with pytest.raises(TutorError, match='stale_state'):
        service.accept(sid, OWNER, old_request)
    assert service.get_state(sid, OWNER).learning.attempt_no == 1
