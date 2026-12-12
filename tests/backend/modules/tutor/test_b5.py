"""B5 contract tests through a SQL connection double; no real DB claims."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from threading import Barrier
from uuid import uuid4

import pytest

from app.tutor_mock.domain import TutorError
from app.tutor_mock.orchestration import MockOrchestrator
from app.tutor_mock.postgres_store import PostgresStore, _json
from app.tutor_mock.provider import FakeGeminiProvider
from app.tutor_mock.store import FakeClock
from fake_postgres import FakeDatabase
from fixtures import OWNER, POLICY, request, state
from test_b3 import builder, hit


def setup(mode='free_chat'):
    current = state(mode)
    # Global assignment UUIDs must never be reused across sessions.
    current.plan = tuple(replace(e, public=e.public.model_copy(
        update={'session_exercise_id': uuid4()})) for e in current.plan)
    db = FakeDatabase()
    db.seed_parent(current)
    loader = lambda sid, revisions: deepcopy(current.plan)
    store = PostgresStore(db.connect, catalog_loader=loader)
    client_id = uuid4()
    store.initialize(current, POLICY, client_id)
    service = MockOrchestrator(store, FakeClock(), FakeGeminiProvider(), builder([hit()]))
    return db, service, current, client_id


def restart(db, service, current):
    # New adapter and orchestrator; only raw DB rows and explicitly pinned catalog survive.
    store = PostgresStore(db.connect, catalog_loader=lambda sid, rev: deepcopy(current.plan))
    return MockOrchestrator(store, service.clock, service.provider, service.context)


def perform(service, sid, action, **fields):
    current = service.store.read(sid).state
    req = request(current, action, **fields)
    service.accept(sid, OWNER, req)
    return req, service.run(service.claim(sid, req.client_event_id))


@pytest.mark.parametrize('mode', ['free_chat', 'lesson', 'practice'])
def test_state_roundtrip_and_initialization_idempotency(mode):
    db, service, current, client_id = setup(mode)
    assert service.store.read(current.session_id).state == current
    service.store.initialize(current, POLICY, client_id)
    assert len(db.tables['states']) == 1
    assert restart(db, service, current).store.read(current.session_id).state == current
    raw = db.tables['states'][current.session_id]['learning_state']
    assert not {'owner_id', 'session_id', 'mode', 'plan', 'attempts', 'answer_key'} & raw.keys()
    with pytest.raises(TutorError, match='idempotency_conflict'):
        service.store.initialize(current, POLICY, uuid4())


def test_freechat_terminal_replay_survives_restart_without_second_provider_call():
    db, service, current, _ = setup()
    req, result = perform(service, current.session_id, 'chat', content='Explain this fixture.')
    restored = restart(db, service, current)
    replay = restored.accept(current.session_id, OWNER, req)
    assert replay.event.replayed
    assert replay.messages == result.result.messages
    assert replay.state_after == result.result.state_after
    assert service.provider.calls == 1
    assert len(db.tables['messages']) == 2 and len(db.tables['events']) == 1
    assert restored.store.read(current.session_id).state.version == 2
    history = restored.get_history(current.session_id, OWNER)
    assert history == replay.messages
    for row in db.tables['messages'].values():
        assert set(row['metadata']) == {'is_demo', 'client_event_id', 'tutor'}
        assert 'execution_snapshot' not in _json(row['metadata'])


def test_pending_replay_and_request_fingerprint_conflict_after_restart():
    db, service, current, _ = setup()
    req = request(current, 'chat', content='First')
    accepted = service.accept(current.session_id, OWNER, req)
    other = restart(db, service, current)
    replay = other.accept(current.session_id, OWNER, req)
    assert replay.event.replayed and replay.messages == accepted.messages
    with pytest.raises(TutorError, match='idempotency_conflict'):
        other.accept(current.session_id, OWNER, req.model_copy(update={'content': 'Changed'}))
    assert len(db.tables['messages']) == 1 and service.provider.calls == 0


@pytest.mark.parametrize('same_event', [True, False])
def test_concurrent_accept_is_serialized_in_connection_model(same_event):
    db, service, current, _ = setup()
    first = request(current, 'chat', content='First')
    second = first if same_event else request(current, 'chat', content='Second')
    barrier = Barrier(2)
    def accept(req):
        barrier.wait(timeout=5)
        try:
            return restart(db, service, current).accept(current.session_id, OWNER, req)
        except TutorError as exc:
            return exc.code
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(accept, [first, second]))
    if same_event:
        assert sorted(r.event.replayed for r in results) == [False, True]
    else:
        assert results.count('session_busy') == 1
    assert len(db.tables['events']) == 1 and len(db.tables['messages']) == 1
    assert service.store.read(current.session_id).state.version == 1


@pytest.mark.parametrize('fault', ['insert_message', 'insert_event', 'update_state', 'commit'])
def test_t0_failure_rolls_back_every_write(fault):
    db, service, current, _ = setup()
    before = deepcopy(db.tables)
    req = request(current, 'chat', content='Rollback')
    db.fail_at = fault
    with pytest.raises(RuntimeError, match='injected'):
        service.accept(current.session_id, OWNER, req)
    assert db.tables == before and db.rollbacks == 1
    service.accept(current.session_id, OWNER, req)
    assert len(db.tables['events']) == 1


def test_lost_commit_acknowledgement_uses_durable_event_replay():
    db, service, current, _ = setup()
    req = request(current, 'chat', content='Lost ack')
    db.lose_ack = True
    with pytest.raises(RuntimeError, match='lost commit'):
        service.accept(current.session_id, OWNER, req)
    replay = restart(db, service, current).accept(current.session_id, OWNER, req)
    assert replay.event.replayed and len(db.tables['messages']) == 1


def test_parent_row_lock_and_read_snapshot_sql_requested():
    db, service, current, _ = setup()
    service.store.read(current.session_id)
    service.accept(current.session_id, OWNER, request(current, 'chat', content='Lock'))
    queries = [sql for sql, _ in db.sql]
    assert any('FOR UPDATE OF s FOR SHARE OF st' in sql for sql in queries)
    assert 'SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY' in queries
    def provider(context):
        assert not db.in_transaction
        return FakeGeminiProvider().generate(context)
    service.provider.generate = provider
    event_id = next(iter(db.tables['events']))[1]
    service.run(service.claim(current.session_id, event_id))


def test_practice_attempt_hint_and_history_restore_without_private_snapshot_copy():
    db, service, current, _ = setup('practice')
    perform(service, current.session_id, 'practice_start')
    req, result = perform(service, current.session_id, 'submit_answer',
                          student_answer={'kind': 'single_choice', 'option_id': 'a'})
    other = restart(db, service, current)
    view = other.get_state(current.session_id, OWNER)
    assert view.learning.attempt_no == 1 and view.learning.hint_level == 1
    assert not view.learning.show_answer and service.provider.calls == 0
    assert len(db.tables['attempts']) == 1
    attempt = next(iter(db.tables['attempts'].values()))
    assert attempt['hint_level_before'] == 0 and attempt['hint_level_after'] == 1
    replay = other.accept(current.session_id, OWNER, req)
    assert replay.messages == result.result.messages
    raw = _json(
        [db.tables['states'][current.session_id]['learning_state'],
         [e['execution_snapshot'] for e in db.tables['events'].values()]])
    assert 'PRIVATE_SOLUTION_MARKER' not in raw and 'answer_key' not in raw and 'grading_rubric' not in raw


def test_t3_attempt_insert_failure_is_atomic_and_claim_can_retry():
    db, service, current, _ = setup('practice')
    perform(service, current.session_id, 'practice_start')
    req = request(service.store.read(current.session_id).state, 'submit_answer',
                  student_answer={'kind': 'single_choice', 'option_id': 'a'})
    service.accept(current.session_id, OWNER, req)
    claim = service.claim(current.session_id, req.client_event_id)
    before = deepcopy(db.tables)
    db.fail_at = 'insert_attempt'
    with pytest.raises(RuntimeError, match='injected'):
        service.run(claim)
    assert db.tables == before
    result = restart(db, service, current).run(claim)
    assert result.result.state_after.learning.attempt_no == 1
    assert len(db.tables['attempts']) == 1


def test_recovery_after_dispatch_marker_does_not_call_provider_again():
    db, service, current, _ = setup()
    req = request(current, 'chat', content='Recover')
    service.accept(current.session_id, OWNER, req)
    claim = service.claim(current.session_id, req.client_event_id)
    service.mark_provider_started(claim)
    other = restart(db, service, current)
    other.clock.advance(31)
    result = other.recover(current.session_id, req.client_event_id)
    assert result.event.status == 'fallback' and service.provider.calls == 0
    with pytest.raises(TutorError, match='stale_worker'):
        service.run(claim)
    assert len(db.tables['messages']) == 2


def test_old_worker_fenced_after_lease_reclaim():
    db, service, current, _ = setup()
    req = request(current, 'chat', content='Lease')
    service.accept(current.session_id, OWNER, req)
    old = service.claim(current.session_id, req.client_event_id)
    service.clock.advance(31)
    other = restart(db, service, current)
    assert other.recover(current.session_id, req.client_event_id).event.status == 'queued'
    new = other.claim(current.session_id, req.client_event_id)
    with pytest.raises(TutorError, match='stale_worker'):
        service.run(old)
    other.run(new)
    assert len(db.tables['messages']) == 2


def test_sessions_are_isolated_and_wrong_owner_is_rejected():
    db, service, current, _ = setup()
    second = state('free_chat')
    second.owner_id = uuid4()
    db.seed_parent(second)
    service.store.initialize(second, POLICY, uuid4())
    untouched = deepcopy(db.tables['states'][second.session_id])
    req, _ = perform(service, current.session_id, 'chat', content='Only session one')
    assert db.tables['states'][second.session_id] == untouched
    assert service.store.read(second.session_id).messages == []
    with pytest.raises(TutorError, match='not_found'):
        service.accept(second.session_id, OWNER, req)
    with pytest.raises(TutorError, match='not_found'):
        service.store.initialize(replace(second, owner_id=OWNER), POLICY, uuid4())


@pytest.mark.parametrize('field', ['session_id', 'owner_id', 'mode'])
def test_callback_cannot_reassign_state(field):
    db, service, current, _ = setup()
    before = deepcopy(db.tables)
    with pytest.raises(TutorError, match='state_identity_changed'):
        service.store.transaction(current.session_id, 'bad',
            lambda record: setattr(record.state, field, 'lesson' if field == 'mode' else uuid4()))
    assert db.tables == before


def test_foreign_message_uuid_collision_aborts_before_overwrite():
    db, service, current, _ = setup()
    req = request(current, 'chat', content='Collision')
    service.accept(current.session_id, OWNER, req)
    event = service.store.read(current.session_id).events[req.client_event_id]
    foreign = state('free_chat')
    db.seed_parent(foreign)
    db.tables['messages'][event.assistant_id] = dict(id=event.assistant_id,
        session_id=foreign.session_id, role='assistant', content='Other session', metadata={})
    claim = service.claim(current.session_id, req.client_event_id)
    with pytest.raises(TutorError, match='message_id_conflict'):
        service.run(claim)
    assert db.tables['messages'][event.assistant_id]['content'] == 'Other session'
    assert db.tables['events'][(current.session_id, req.client_event_id)]['status'] == 'running'


def test_foreign_attempt_uuid_collision_aborts_without_grade_or_assistant():
    db, service, current, _ = setup('practice')
    perform(service, current.session_id, 'practice_start')
    req = request(service.store.read(current.session_id).state, 'submit_answer',
                  student_answer={'kind': 'single_choice', 'option_id': 'a'})
    service.accept(current.session_id, OWNER, req)
    event = service.store.read(current.session_id).events[req.client_event_id]
    foreign = state('practice')
    db.seed_parent(foreign)
    db.tables['attempts'][event.attempt_id] = dict(id=event.attempt_id,
        session_exercise_id=foreign.plan[0].public.session_exercise_id, attempt_no=1,
        student_answer={'kind': 'single_choice', 'option_id': 'b'}, is_correct=True)
    claim = service.claim(current.session_id, req.client_event_id)
    before = deepcopy(db.tables)
    with pytest.raises(TutorError, match='attempt_id_conflict'):
        service.run(claim)
    assert db.tables == before


def test_attempt_assignment_from_other_session_is_rejected(monkeypatch):
    from fake_postgres import FakeCursor
    db, service, current, _ = setup('practice')
    perform(service, current.session_id, 'practice_start')
    req = request(service.store.read(current.session_id).state, 'submit_answer',
                  student_answer={'kind': 'single_choice', 'option_id': 'a'})
    service.accept(current.session_id, OWNER, req)
    claim = service.claim(current.session_id, req.client_event_id)
    before = deepcopy(db.tables)
    original = FakeCursor.execute
    def foreign_assignment(cursor, sql, params=()):
        original(cursor, sql, params)
        if '/* b5:assignment */' in sql:
            cursor.result[0]['session_id'] = uuid4()
    monkeypatch.setattr(FakeCursor, 'execute', foreign_assignment)
    with pytest.raises(TutorError, match='attempt_session_mismatch'):
        service.run(claim)
    assert db.tables == before


@pytest.mark.parametrize('change', ['exercise', 'hint'])
def test_revoked_catalog_fails_closed_without_grading(change):
    db, service, current, _ = setup('practice')
    perform(service, current.session_id, 'practice_start')
    req = request(service.store.read(current.session_id).state, 'submit_answer',
                  student_answer={'kind': 'single_choice', 'option_id': 'a'})
    service.accept(current.session_id, OWNER, req)
    row = db.tables['assignments'][current.plan[0].public.session_exercise_id]
    if change == 'exercise':
        row['exercise']['review_status'] = 'draft'
    else:
        row['hints'][0]['review_status'] = 'draft'
    result = restart(db, service, current).recover(current.session_id, req.client_event_id)
    assert result.event.status == 'failed'
    assert len(db.tables['attempts']) == 0


def test_practice_missing_catalog_resolver_is_explicit_blocker():
    db, service, current, _ = setup('practice')
    with pytest.raises(TutorError, match='practice_catalog_not_ready'):
        PostgresStore(db.connect).read(current.session_id)


def test_draft_catalog_cannot_initialize():
    current = state('practice')
    db = FakeDatabase()
    db.seed_parent(current)
    db.tables['assignments'][current.plan[0].public.session_exercise_id]['exercise']['review_status'] = 'draft'
    store = PostgresStore(db.connect, catalog_loader=lambda sid, rev: current.plan)
    with pytest.raises(TutorError, match='practice_catalog_not_ready'):
        store.initialize(current, POLICY, uuid4())
    assert not db.tables['states']


@pytest.mark.parametrize('close_kind', ['legacy_close', 'inactive_owner'])
def test_external_week4_status_or_account_change_cancels_pending(close_kind):
    db, service, current, _ = setup()
    req = request(current, 'chat', content='Cancel')
    service.accept(current.session_id, OWNER, req)
    if close_kind == 'legacy_close':
        db.tables['parents'][current.session_id]['status'] = 'abandoned'
    else:
        db.tables['parents'][current.session_id]['active_owner'] = False
    result = restart(db, service, current).recover(current.session_id, req.client_event_id)
    assert result.event.status == 'cancelled' and service.provider.calls == 0
    assert len(db.tables['messages']) == 1


def test_close_resume_updates_parent_and_state_atomically():
    db, service, current, _ = setup()
    service.close(current.session_id, OWNER)
    assert db.tables['parents'][current.session_id]['status'] == 'abandoned'
    other = restart(db, service, current)
    assert other.get_state(current.session_id, OWNER).session_status == 'abandoned'
    other.resume(current.session_id, OWNER)
    assert db.tables['parents'][current.session_id]['status'] == 'active'
    assert other.get_state(current.session_id, OWNER).state_version == 2


def test_replay_is_not_rebuilt_from_later_state_or_results():
    db, service, current, _ = setup()
    req, first = perform(service, current.session_id, 'chat', content='First')
    perform(service, current.session_id, 'set_context', context={'grade_level': 3, 'series_code': 'CD'})
    replay = restart(db, service, current).accept(current.session_id, OWNER, req)
    assert replay.state_after == first.result.state_after
    assert replay.state_after.state_version < service.get_state(current.session_id, OWNER).state_version
    replay.messages.clear()
    assert len(service.accept(current.session_id, OWNER, req).messages) == 2


def test_persisted_attempt_fk_cannot_point_at_another_sessions_attempt():
    db, service, current, _ = setup('practice')
    perform(service, current.session_id, 'practice_start')
    req, _ = perform(service, current.session_id, 'submit_answer',
                     student_answer={'kind': 'single_choice', 'option_id': 'a'})
    foreign = state('practice')
    db.seed_parent(foreign)
    attempt_id = uuid4()
    db.tables['attempts'][attempt_id] = dict(id=attempt_id,
        session_exercise_id=foreign.plan[0].public.session_exercise_id, attempt_no=1,
        student_answer={'kind': 'single_choice', 'option_id': 'b'}, is_correct=True)
    db.tables['events'][(current.session_id, req.client_event_id)]['attempt_id'] = attempt_id
    with pytest.raises(TutorError, match='stored_event_link_mismatch'):
        restart(db, service, current).store.read(current.session_id)


def test_default_factory_reuses_week4_client_lazily(monkeypatch):
    import sys
    from types import ModuleType
    from app.tutor_mock.postgres_store import _default_connection
    client = ModuleType('app.db.client')
    sentinel = object()
    client.get_connection = lambda: sentinel
    monkeypatch.setitem(sys.modules, 'app.db.client', client)
    assert _default_connection() is sentinel


def test_practice_rephrase_and_later_attempt_restore_historical_counts():
    db, service, current, _ = setup('practice')
    perform(service, current.session_id, 'practice_start')
    first, first_result = perform(service, current.session_id, 'submit_answer',
                                  student_answer={'kind': 'single_choice', 'option_id': 'a'})
    service = restart(db, service, current)
    hint = service.get_state(current.session_id, OWNER).learning.last_hint_message_id
    perform(service, current.session_id, 'rephrase', source_message_id=hint)
    assert service.get_state(current.session_id, OWNER).learning.hint_level == 1
    perform(service, current.session_id, 'retry_answer')
    _, second = perform(service, current.session_id, 'submit_answer', student_answer=current.plan[0].answer_key)
    restored = restart(db, service, current)
    assert restored.get_state(current.session_id, OWNER).learning.attempt_no == 2
    assert restored.get_state(current.session_id, OWNER).learning.show_answer
    snapshot = restored.store.read(current.session_id).events[first.client_event_id].snapshot
    assert snapshot.questions[0].attempts == []
    replay = restored.accept(current.session_id, OWNER, first)
    assert replay.state_after == first_result.result.state_after
    assert replay.state_after.learning.attempt_no == 1
    assert not replay.state_after.learning.show_answer
    assert len(db.tables['attempts']) == 2


def test_all_eight_fixture_types_complete_and_restore_parent_status():
    db, service, current, _ = setup('practice')
    perform(service, current.session_id, 'practice_start')
    for index in range(8):
        service = restart(db, service, current)
        perform(service, current.session_id, 'submit_answer', student_answer=current.plan[index].answer_key)
        if index < 7:
            perform(service, current.session_id, 'next')
    restored = restart(db, service, current)
    view = restored.get_state(current.session_id, OWNER)
    assert view.learning.practice_completion and view.learning.completed_count == 8
    assert len(db.tables['attempts']) == 8
    assert db.tables['parents'][current.session_id]['status'] == 'completed'
    assert view.session_status == 'completed'


def test_replay_performs_no_write_statements():
    db, service, current, _ = setup()
    req, _ = perform(service, current.session_id, 'chat', content='Replay')
    db.sql.clear()
    service.accept(current.session_id, OWNER, req)
    assert not any('INSERT INTO' in sql or 'UPDATE public.' in sql or 'DELETE FROM' in sql
                   for sql, _ in db.sql)


def test_corrupt_event_message_link_is_rejected_on_read():
    db, service, current, _ = setup()
    req, _ = perform(service, current.session_id, 'chat', content='Link')
    foreign = state('free_chat')
    db.seed_parent(foreign)
    mid = uuid4()
    db.tables['messages'][mid] = dict(id=mid, session_id=foreign.session_id,
                                     role='assistant', content='Foreign', metadata={})
    db.tables['events'][(current.session_id, req.client_event_id)]['assistant_message_id'] = mid
    with pytest.raises(TutorError, match='message_session_mismatch'):
        service.store.read(current.session_id)
