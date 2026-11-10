"""Owner-approved A1-B1 acceptance tests. No network, Supabase or real PostgreSQL."""
from copy import deepcopy
import json
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.tutor_mock.approved_practice import (
    ApprovedPracticeCatalog, ARTIFACT, ARTIFACT_SHA256, LESSON_ID, CODES)
from app.tutor_mock.domain import FixturePolicy, LearningState, TutorError, grade, validate_plan
from app.tutor_mock.orchestration import MockOrchestrator
from app.tutor_mock.postgres_store import PostgresStore, _plain
from app.tutor_mock.provider import FakeGeminiProvider
from app.tutor_mock.schemas import Scope, TextAnswer, TutorRequest
from app.tutor_mock.store import FakeClock, InMemoryStore
from fake_postgres import FakeDatabase
from test_b3 import builder, hit

SCOPE = Scope(grade_level=3, series_code='CD', lesson_id=LESSON_ID)


def product(session_id=None):
    catalog = ApprovedPracticeCatalog()
    sid = session_id or uuid4()
    doc = catalog._document()
    plan = catalog._plan(sid, doc)
    policy = FixturePolicy(version='approved_a1b1_D01_D02_v1', grant_on_correct=True, reveal_after_attempts=3)
    current = LearningState(session_id=sid, owner_id=uuid4(), mode='practice', context=SCOPE, plan=plan)
    validate_plan(current)
    return catalog, doc, current, policy


def request(current, action, **kwargs):
    if action != 'practice_start':
        kwargs.setdefault('session_exercise_id', current.plan[current.current_index].public.session_exercise_id)
    return TutorRequest(contract_version='week6.v1', client_event_id=uuid4(),
                        expected_state_version=current.version, action=action, **kwargs)


def perform(service, sid, action, **kwargs):
    current = service.store.read(sid).state
    req = request(current, action, **kwargs)
    service.accept(sid, current.owner_id, req)
    return req, service.run(service.claim(sid, req.client_event_id))


def test_owner_approval_exact_scope_content_counts_and_stable_ids():
    catalog, doc, current, policy = product()
    assert doc['source'].startswith('owner-approved AI-authored')
    assert len(current.plan) == 8
    assert sum(len(e.hints) for e in current.plan) == 24
    assert [row['code'] for row in doc['exercises']] == list(CODES)
    assert [e.cognition for e in current.plan] == ['recognition']*3 + ['understanding']*3 + ['application']*2
    assert current.plan[0].public.prompt_text.startswith('Đâu là một trong bốn')
    assert current.plan[0].answer_key.option_id == 'B'
    assert current.plan[1].public.question_type == 'matching'
    assert current.plan[2].answer_key.value is True
    assert current.plan[6].public.question_type == 'fill_answer'
    assert current.plan[7].answer_key.option_id == 'C'
    assert all('Đáp án là ' not in hint for e in current.plan for hint in e.hints)
    assert ApprovedPracticeCatalog()._plan(current.session_id, doc) == current.plan
    assert catalog.revision_fields()['approval_sha256'] == ARTIFACT_SHA256
    assert policy.version == 'approved_a1b1_D01_D02_v1'


def test_tampered_approval_fails_closed(tmp_path):
    copy = tmp_path / 'approval.json'
    copy.write_bytes(ARTIFACT.read_bytes())
    catalog = ApprovedPracticeCatalog(copy)
    assert len(catalog._document()['exercises']) == 8
    data = json.loads(copy.read_text(encoding='utf8'))
    data['exercises'][0]['hints'][0]['text'] += ' BAD'
    copy.write_text(json.dumps(data, ensure_ascii=False), encoding='utf8')
    with pytest.raises(TutorError, match='practice_content_not_approved'):
        catalog._document()
    with pytest.raises(TutorError, match='practice_content_not_approved'):
        catalog.load(uuid4(), catalog.revision_fields())


def test_revision_and_policy_guard():
    cat, doc, current, policy = product()
    for key in ('approval_sha256', 'approval_version', 'policy_version'):
        revisions = cat.revision_fields()
        revisions[key] = 'tampered'
        with pytest.raises(TutorError, match='data_revision_conflict'):
            cat.load(current.session_id, revisions)
    assert cat.load(current.session_id, cat.revision_fields()) == current.plan
    with pytest.raises(ValueError, match='cannot be modified'):
        FixturePolicy(version=policy.version, grant_on_correct=False)
    with pytest.raises(ValueError, match='cannot be modified'):
        FixturePolicy(version=policy.version, reveal_after_attempts=1)
    with pytest.raises(ValueError):
        FixturePolicy(version='approved_unknown')
    for other in [Scope(grade_level=3, series_code='CTST', lesson_id=LESSON_ID),
                  Scope(grade_level=4, series_code='CD', lesson_id=LESSON_ID),
                  Scope(grade_level=3, series_code='CD', lesson_id=uuid4())]:
        with pytest.raises(TutorError, match='practice_content_not_approved'):
            cat.initialize(None, current.session_id, other)


def test_settings_off_by_default_and_production_blocked(monkeypatch):
    monkeypatch.delenv('WEEK6_PRACTICE_APPROVED_ENABLED', raising=False)
    assert Settings().week6_practice_approved_enabled is False
    monkeypatch.setenv('WEEK6_PRACTICE_APPROVED_ENABLED', 'true')
    monkeypatch.setenv('APP_ENV', 'production')
    with pytest.raises(ValueError, match='only in test'):
        Settings()
    monkeypatch.setenv('APP_ENV', 'test')
    with pytest.raises(ValueError, match='local test PostgreSQL'):
        Settings()
    monkeypatch.setenv('DATABASE_URL', 'postgresql://user:pass@localhost:5432/test_db')
    assert Settings().week6_practice_approved_enabled is True
    monkeypatch.setenv('DATABASE_URL', 'postgresql://user:pass@db.example.org:5432/postgres')
    with pytest.raises(ValueError, match='local test PostgreSQL'):
        Settings()


def test_grading_all_eight_and_n02_allowlist():
    _, _, current, _ = product()
    for e in current.plan:
        assert grade(e, e.answer_key) is True
    fill = current.plan[6]
    for value in [' LoA ', 'LOA MÁY TÍNH', 'bộ loa', 'loa ngoài']:
        assert grade(fill, TextAnswer(kind='short_text', text=value)) is True
    for value in ['loa bluetooth', 'tai nghe', 'máy in', 'lôa', 'đèn']:
        assert grade(fill, TextAnswer(kind='short_text', text=value)) is False
    with pytest.raises(TutorError, match='invalid_answer'):
        grade(current.plan[0], TextAnswer(kind='short_text', text='bàn phím'))


def test_approved_policy_reveal_and_no_private_metadata_leak():
    _, _, current, policy = product()
    owner, sid = current.owner_id, current.session_id
    store = InMemoryStore()
    store.add_fixture(current, policy)
    provider = FakeGeminiProvider()
    svc = MockOrchestrator(store, FakeClock(), provider, builder([hit()]))
    perform(svc, sid, 'practice_start')
    wrong = {'kind':'single_choice','option_id':'A'}
    for i in (1,2,3):
        if i > 1: perform(svc, sid, 'retry_answer')
        req, result = perform(svc, sid, 'submit_answer', student_answer=wrong)
        view = svc.get_state(sid, owner).learning
        assert view.last_attempt.is_correct is False
        assert view.attempt_no == i
        assert view.show_answer is False and view.can_explain_solution is False
        assert view.solution_display is None and view.reveal_eligible is False
        assert 'answer_key' not in result.result.model_dump_json()
        assert 'B. Bàn phím' not in result.result.model_dump_json()
    assert view.hint_level == 2
    perform(svc, sid, 'request_hint')
    assert svc.get_state(sid, owner).learning.hint_level == 3
    assert not svc.get_state(sid, owner).learning.reveal_eligible
    perform(svc, sid, 'retry_answer')
    perform(svc, sid, 'submit_answer', student_answer=wrong)
    assert svc.get_state(sid, owner).learning.reveal_eligible is True
    assert provider.calls == 0
    perform(svc, sid, 'reveal_answer')
    assert svc.get_state(sid, owner).learning.solution_display.answer_text == 'B. Bàn phím.'
    assert provider.calls <= 1   # Only authorized solution may invoke the fake provider.


def test_owner_approved_postgres_store_roundtrip_via_sql_double():
    from copy import deepcopy
    cat, doc, current, policy = product()
    db = FakeDatabase()
    db.seed_parent(current)
    for row in db.tables['assignments'].values():
        idx = row['sequence_no']-1
        row['exercise'].update(source_type='ai', cognitive_level_source='human_reviewed',
                               is_reusable=True, explanation=current.plan[idx].solution.explanation)
        for h in row['hints']:
            h['source'] = 'ai'
    store = PostgresStore(db.connect, catalog_loader=cat.load)
    store.initialize(current, policy, uuid4())
    raw = db.tables['states'][current.session_id]
    assert raw['policy_snapshot']['version'] == 'approved_a1b1_D01_D02_v1'
    assert raw['catalog_revisions']['approval_sha256'] == ARTIFACT_SHA256
    assert store.read(current.session_id).state == current
    service = MockOrchestrator(store, FakeClock(), FakeGeminiProvider(), builder([hit()]))
    perform(service, current.session_id, 'practice_start')
    first = service.store.read(current.session_id).state
    req = request(first, 'submit_answer', student_answer=first.plan[0].answer_key)
    service.accept(current.session_id, current.owner_id, req)
    service.run(service.claim(current.session_id, req.client_event_id))
    assert service.get_state(current.session_id, current.owner_id).learning.show_answer
    replay = MockOrchestrator(PostgresStore(db.connect,catalog_loader=cat.load),service.clock,service.provider,service.context)
    assert replay.accept(current.session_id,current.owner_id,req).event.replayed
    assert len(db.tables['attempts']) == 1
    for forbidden in ('answer_key','grading_rubric','accepted_texts'):
        assert forbidden not in json.dumps(list(db.tables['states'].values()),default=str)
    # Revocation changes never silently authorize another answer.
    entry = next(iter(db.tables['assignments'].values()))
    entry['hints'][0]['review_status'] = 'draft'
    next_state = replay.store.read(current.session_id).state
    with pytest.raises(TutorError,match='data_revision_conflict'):
        replay.get_state(current.session_id, current.owner_id)
    with pytest.raises(TutorError,match='data_revision_conflict'):
        replay.accept(current.session_id,current.owner_id,
                      request(next_state,'next'))
    with pytest.raises(TutorError,match='data_revision_conflict'):
        replay.accept(current.session_id,current.owner_id,req)  # replay denied too


class CursorDouble:
    """Checks DML control flow, not PostgreSQL's SQL parser/MVCC."""
    def __init__(self, data=None):
        self.exercises = {} if data is None else deepcopy(data['exercises'])
        self.hints = {} if data is None else deepcopy(data['hints'])
        self.assignments=[]
        self.rowcount=0
        self.result=None
        self.statements=[]
    def fetchone(self):return self.result
    def execute(self,sql,params=()):
        self.statements.append((sql,params))
        self.rowcount=0;self.result=None
        if sql.startswith('SELECT pg_advisory_xact_lock'):
            assert len(params)==1 and isinstance(params[0],int)
            return
        if sql.startswith('SELECT id, lesson_id, source_type'):
            self.result=deepcopy(self.exercises.get(params[0]));return
        if sql.startswith('SELECT id, exercise_id, hint_level'):
            self.result=deepcopy(self.hints.get((params[0],params[1])));return
        if sql.startswith('UPDATE public.exercises'):
            payload,key,explanation,eid=params
            item=self.exercises[eid]
            assert item['review_status']=='draft'
            item.update(question_payload=json.loads(payload),answer_key=json.loads(key),
                        explanation=explanation,cognitive_level_source='human_reviewed',
                        review_status='approved',is_reusable=True)
            self.rowcount=1;return
        if sql.startswith('INSERT INTO public.exercises'):
            (eid,lesson,locator,qtype,response,cognition,prompt,payload,key,explanation)=params
            assert eid not in self.exercises
            self.exercises[eid]=dict(id=eid,lesson_id=lesson,source_type='ai',question_type=qtype,
                 response_mode=response,cognitive_level=cognition,prompt_text=prompt,
                 question_payload=json.loads(payload),answer_key=json.loads(key),review_status='approved',
                 is_active=True,is_reusable=True,explanation=explanation,cognitive_level_source='human_reviewed')
            self.rowcount=1;return
        if sql.startswith('UPDATE public.exercise_hints'):
            txt,hid=params
            item=next(x for x in self.hints.values() if x['id']==hid)
            assert item['review_status']=='draft'
            item.update(hint_text=txt,review_status='approved');self.rowcount=1;return
        if sql.startswith('INSERT INTO public.exercise_hints'):
            hid,eid,level,txt=params
            assert (eid,level) not in self.hints
            self.hints[(eid,level)]=dict(id=hid,exercise_id=eid,hint_level=level,
                                        hint_text=txt,source='ai',review_status='approved')
            self.rowcount=1;return
        if sql.startswith('INSERT INTO public.session_exercises'):
            self.assignments.append(params);self.rowcount=1;return
        raise AssertionError('Unrecognized product SQL: '+sql[:80])


def test_sql_install_clean_db_and_seeded_draft_without_silent_overwrite():
    cat,doc,current,policy=product()
    cursor=CursorDouble()
    plan,p=cat.initialize(cursor,current.session_id,SCOPE)
    assert len(plan)==8 and p==policy and len(cursor.exercises)==8 and len(cursor.hints)==24
    assert cursor.statements[0][0].startswith('SELECT pg_advisory_xact_lock')
    assert len(cursor.assignments)==8
    assert [a[-1] for a in cursor.assignments]==list(range(1,9))
    assert all(e['review_status']=='approved' for e in cursor.exercises.values())
    assert all(h['review_status']=='approved' for h in cursor.hints.values())
    # Seeded P01 draft must be an exact match of its unapproved original before conversion.
    first=doc['exercises'][0];eid=UUID(first['exercise_id'])
    seeded={'exercises':{eid:dict(cursor.exercises[eid],review_status='draft',is_reusable=False,
             question_payload=cat._legacy_payload(first),answer_key=cat._legacy_key(first),
             explanation=first['explanation'],cognitive_level_source='ai_estimated')},
            'hints':{(eid,h['level']):dict(cursor.hints[(eid,h['level'])],hint_text='old draft',review_status='draft')
                     for h in first['hints']}}
    cursor=CursorDouble(seeded)
    cat.initialize(cursor,uuid4(),SCOPE)
    assert cursor.exercises[eid]['review_status']=='approved'
    assert cursor.exercises[eid]['answer_key']==first['answer_key']
    assert all(cursor.hints[(eid,i)]['review_status']=='approved' for i in [1,2,3])
    seeded['exercises'][eid]['answer_key']={'correct':['A']}
    cursor=CursorDouble(seeded)
    with pytest.raises(TutorError,match='practice_content_not_approved'):
        cat.initialize(cursor,uuid4(),SCOPE)


def test_full_approved_eight_question_plan_completes_without_extra_grading():
    _, _, current, policy = product()
    store = InMemoryStore()
    store.add_fixture(current, policy)
    provider = FakeGeminiProvider()
    service = MockOrchestrator(store, FakeClock(), provider, builder([hit()]))
    perform(service, current.session_id, 'practice_start')
    for index in range(8):
        latest = service.store.read(current.session_id).state
        assert latest.current_index == index
        selected = latest.plan[index]
        _, result = perform(service, current.session_id, 'submit_answer',
                            student_answer=selected.answer_key)
        view = service.get_state(current.session_id, current.owner_id)
        assert view.learning.last_attempt.is_correct is True
        assert view.learning.solution_display is not None
        assert view.learning.can_explain_solution is True
        assert view.learning.attempt_no == 1
        assert 'answer_key' not in result.result.model_dump_json()
        if index < 7:
            perform(service, current.session_id, 'next')
    end = service.get_state(current.session_id, current.owner_id)
    assert end.learning.practice_completion
    assert end.learning.summary.correct_first_attempt_count == 8
    assert end.learning.summary.correct_eventually_count == 8
    assert end.learning.summary.total_attempts == 8
    assert end.session_status == 'completed'
