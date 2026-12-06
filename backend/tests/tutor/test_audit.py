"""Regression tests for the three supplemental B1-B4 audit findings."""
from dataclasses import replace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.tutor_mock.context import ContextBuilder, FixtureDisclosurePolicy, HistoryEntry, LessonEvidenceBinding
from app.tutor_mock.domain import TutorError
from app.tutor_mock.provider import Evidence, FakeGeminiProvider, ProviderFailure, ProviderInput, SafeTurn, generate
from app.tutor_mock.reducer import reduce
from app.tutor_mock.schemas import Scope, TutorRequest, TYPE_MAP
from fixtures import LESSON, OWNER, POLICY, exercise, request, state
from test_b3 import FakeRetriever, builder, hit
from test_b4 import perform, ready


def practice(kind='multiple_choice', hint=False):
    current = state()
    current.plan = (exercise(kind), *current.plan[1:])
    current = reduce(current, request(current, 'practice_start'), POLICY,
                     message_id=uuid4(), attempt_id=uuid4()).state
    if hint:
        current = reduce(current, request(current, 'request_hint'), POLICY,
                         message_id=uuid4(), attempt_id=uuid4(), delivered=True).state
    return current


@pytest.mark.parametrize('kind', ['true_false', 'multiple_choice'])
@pytest.mark.parametrize('correct', [False, True])
def test_closed_binary_context_does_not_supply_logical_answer_oracle(kind, correct):
    current = practice(kind)
    key = current.plan[0].answer_key
    answer = key if correct else (key.model_copy(update={'value': False}) if kind == 'true_false'
                                  else key.model_copy(update={'option_id': 'a'}))
    req = request(current, 'submit_answer', student_answer=answer)
    effect = reduce(current, req, replace(POLICY, grant_on_correct=False),
                    message_id=uuid4(), attempt_id=uuid4())
    assert not effect.state.questions[0].show_answer
    history = (HistoryEntry(OWNER, current.session_id, 'user', 'Em chọn A; câu trước nói lựa chọn này sai.',
                           assignment_id=current.plan[0].public.session_exercise_id),)
    context = builder([hit()]).build(current, req, effect, history)
    value = context.provider_input
    assert value.question is None
    assert value.student_answer is None and value.is_correct is None
    assert not value.history and not value.knowledge and value.user_text is None
    assert value.solution_display is None
    fake = FakeGeminiProvider()
    result = generate(fake, value, context.forbidden_fragments)
    assert fake.calls == 0 and result.generator == 'backend'


@pytest.mark.parametrize('ku', ['different-lesson-ku', 'self-claimed-same-lesson-ku'])
def test_grade_series_score_or_unverified_ku_does_not_prove_lesson(ku):
    current = state('lesson')
    value = hit()
    value['knowledge_units'] = [{'proposal_key': ku, 'role': 'primary'}]
    value['metadata']['lesson_id'] = str(current.context.lesson_id)
    b = ContextBuilder(FakeRetriever([value]), FixtureDisclosurePolicy({value['chunk_id']: value['content_sha256']}),
                       scope_guard=lambda query, state: 'in_scope')
    req = request(current, 'observe')
    effect = reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    result = b.build(current, req, effect)
    assert result.reason == 'insufficient_context' and not result.provider_input.knowledge


def test_practice_rephrase_missing_assignment_is_validation_422():
    current = practice(hint=True)
    req = TutorRequest(contract_version='week6.v1', client_event_id=uuid4(), expected_state_version=0,
                       action='rephrase', source_message_id=current.questions[0].last_hint_message_id)
    with pytest.raises(TutorError) as error:
        reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    assert error.value.status == 422 and error.value.code == 'session_exercise_id_required'


def test_practice_rephrase_wrong_assignment_is_state_409():
    current = practice(hint=True)
    req = request(current, 'rephrase', session_exercise_id=uuid4(),
                  source_message_id=current.questions[0].last_hint_message_id)
    with pytest.raises(TutorError) as error:
        reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    assert error.value.status == 409 and error.value.code == 'assignment_not_current'


@pytest.mark.parametrize('kind', list(TYPE_MAP))
def test_all_eight_types_keep_permitted_hint_local(kind):
    current = practice(kind)
    req = request(current, 'request_hint')
    effect = reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    b = builder([hit()])
    result = b.build(current, req, effect)
    fake = FakeGeminiProvider('blocked')
    generated = generate(fake, result.provider_input)
    assert generated.output.text_display == current.plan[0].hints[0]
    assert generated.delivered and not generated.is_fallback
    assert b.retriever.calls == 0 and fake.calls == 0
    assert result.provider_input.question is None and not result.source_refs


@pytest.mark.parametrize('channel', ['question', 'student_answer', 'is_correct', 'history',
                                     'knowledge', 'user_text', 'solution_display'])
def test_dispatch_boundary_revalidates_all_answer_channels(channel):
    ex = exercise()
    values = {'question': ex.public, 'student_answer': ex.answer_key, 'is_correct': False,
              'history': [SafeTurn(role='assistant', content='Lựa chọn còn lại đúng.')],
              'knowledge': [Evidence(chunk_id='k', text='Thông tin để suy ra đáp án.')],
              'user_text': 'Tôi vừa chọn A và bị chấm sai.', 'solution_display': ex.solution}
    base = ProviderInput(mode='practice', action='request_hint', scope=Scope(grade_level=3))
    fake = FakeGeminiProvider()
    with pytest.raises(ValidationError):
        generate(fake, base.model_copy(update={channel: values[channel]}))
    assert fake.calls == 0


def test_direct_fake_call_and_marker_cannot_bypass_backend_only_policy():
    fake = FakeGeminiProvider()
    base = ProviderInput(mode='practice', action='request_hint', scope=Scope(grade_level=3), hint_text='Gợi ý.')
    with pytest.raises(ProviderFailure, match='practice_feedback_backend_only'):
        fake.generate(base)
    assert fake.calls == 0
    service, sid = ready()
    current = service.store.read(sid).state
    req = request(current, 'request_hint')
    service.accept(sid, OWNER, req)
    claim = service.claim(sid, req.client_event_id)
    with pytest.raises(TutorError, match='practice_feedback_backend_only'):
        service.mark_provider_started(claim)
    assert service.store.read(sid).events[req.client_event_id].provider_started_at is None
    service.run(claim)
    assert service.provider.calls == 0


@pytest.mark.parametrize('show,explain', [(False, False), (True, False), (False, True), (True, True)])
def test_only_backend_effect_with_both_permissions_allows_solution(show, explain):
    current = practice()
    req = request(current, 'submit_answer', student_answer=current.plan[0].answer_key)
    effect = reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    effect.state.questions[0].show_answer = show
    effect.state.questions[0].can_explain_solution = explain
    result = builder().build(current, req, effect)
    fake = FakeGeminiProvider()
    generate(fake, result.provider_input, result.forbidden_fragments)
    assert fake.calls == int(show and explain)
    assert (result.provider_input.solution_display is not None) == (show and explain)
    assert 'PRIVATE_TEST_RUBRIC' not in result.provider_input.model_dump_json()


def bound_builder(items, bindings):
    pins = {p['chunk_id']: p['content_sha256'] for root in items for p in [root, *root['context']]}
    return ContextBuilder(FakeRetriever(items), FixtureDisclosurePolicy(pins, lesson_bindings=tuple(bindings)),
                          scope_guard=lambda query, state: 'in_scope')


def binding(value, lesson=LESSON, key='fixture-ku-101', role='primary'):
    return LessonEvidenceBinding(lesson_id=lesson, chunk_id=value['chunk_id'], knowledge_unit_key=key,
                                 content_sha256=value['content_sha256'], role=role)


def build_lesson(b, current=None):
    current = current or state('lesson')
    req = request(current, 'chat', content='Hỏi kiến thức.') if current.mode == 'free_chat' else request(current, 'observe')
    effect = reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    return b.build(current, req, effect)


def test_two_lessons_same_grade_series_and_high_score_stay_separate():
    other_lesson = uuid4()
    first, other = hit('lesson-a'), hit('lesson-b')
    first['score'], other['score'] = 0.8, 1.0
    other['knowledge_units'] = [{'proposal_key': 'fixture-ku-202', 'role': 'primary'}]
    b = bound_builder([other, first], [binding(first), binding(other, other_lesson, 'fixture-ku-202')])
    result = build_lesson(b)
    assert result.reason is None
    assert [e.chunk_id for e in result.provider_input.knowledge] == ['lesson-a']
    only_foreign = bound_builder([other], [binding(other, other_lesson, 'fixture-ku-202')])
    result = build_lesson(only_foreign)
    assert result.reason == 'insufficient_context' and not result.source_refs
    # Same guard applies to a free_chat explicitly attached to a lesson.
    assert build_lesson(only_foreign, state('free_chat')).reason == 'insufficient_context'


@pytest.mark.parametrize('tamper', ['lesson', 'key', 'hash', 'root_role'])
def test_lesson_binding_must_match_exact_root_evidence(tamper):
    value = hit()
    authority = binding(value)
    updates = {'lesson': {'lesson_id': uuid4()}, 'key': {'knowledge_unit_key': 'unknown-ku'},
               'hash': {'content_sha256': '0' * 64}, 'root_role': {'role': 'supporting'}}
    authority = authority.model_copy(update=updates[tamper])
    result = build_lesson(bound_builder([value], [authority]))
    assert result.reason == 'insufficient_context' and not result.provider_input.knowledge


def test_foreign_linked_context_invalidates_entire_bundle():
    root, linked = hit(), hit('linked')
    linked.pop('score')
    linked.pop('context')
    linked['knowledge_units'] = [{'proposal_key': 'foreign-ku', 'role': 'supporting'}]
    root['context'], root['context_chunk_ids'] = [linked], ['linked']
    b = bound_builder([root], [binding(root), binding(linked, uuid4(), 'foreign-ku', 'supporting')])
    assert build_lesson(b).reason == 'insufficient_context'
    # Positive control: supporting content with an explicit binding to THIS lesson is usable.
    b = bound_builder([root], [binding(root), binding(linked, LESSON, 'foreign-ku', 'supporting')])
    result = build_lesson(b)
    assert result.reason is None
    assert {e.chunk_id for e in result.provider_input.knowledge} == {'k1', 'linked'}


def test_freechat_without_lesson_does_not_invent_a_lesson_binding():
    current = state('free_chat')
    current.context = current.context.model_copy(update={'lesson_id': None})
    result = build_lesson(bound_builder([hit()], []), current)
    assert result.reason is None and result.provider_input.scope.lesson_id is None


@pytest.mark.parametrize('field,value', [('source_message_id', None), ('source_message_id', 'not-uuid'),
                                        ('session_exercise_id', None), ('session_exercise_id', 'not-uuid')])
def test_malformed_rephrase_ids_are_schema_validation_errors(field, value):
    current = practice(hint=True)
    body = request(current, 'rephrase', source_message_id=current.questions[0].last_hint_message_id).model_dump(exclude_unset=True)
    body[field] = value
    with pytest.raises(ValidationError):
        TutorRequest.model_validate(body)


def test_missing_rephrase_source_is_schema_error_and_lesson_assignment_is_422():
    with pytest.raises(ValidationError):
        TutorRequest(contract_version='week6.v1', client_event_id=uuid4(), expected_state_version=0, action='rephrase')
    lesson = state('lesson')
    req = request(lesson, 'rephrase', source_message_id=uuid4(), session_exercise_id=uuid4())
    with pytest.raises(TutorError) as error:
        reduce(lesson, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    assert error.value.status == 422 and error.value.code == 'unexpected_assignment'


def test_practice_rephrase_store_validates_shape_state_and_persists_only_once():
    service, sid = ready()
    _, _, hint = perform(service, sid, 'request_hint')
    current = service.store.read(sid).state
    source = hint.result.messages[-1].id
    valid = request(current, 'rephrase', source_message_id=source)
    missing = TutorRequest.model_validate(valid.model_dump(exclude={'session_exercise_id'}, exclude_unset=True))
    invalids = [(missing, 422, 'session_exercise_id_required'),
                (valid.model_copy(update={'session_exercise_id': uuid4()}), 409, 'assignment_not_current'),
                (valid.model_copy(update={'source_message_id': uuid4()}), 409, 'hint_source_not_current')]
    for req, status, code in invalids:
        before = service.store.read(sid)
        with pytest.raises(TutorError) as error:
            service.accept(sid, OWNER, req)
        assert (error.value.status, error.value.code) == (status, code)
        assert service.store.read(sid) == before
    service.accept(sid, OWNER, valid)
    # Conditional shape validation is deterministic even if another event is pending.
    with pytest.raises(TutorError) as error:
        service.accept(sid, OWNER, missing.model_copy(update={'client_event_id': uuid4()}))
    assert error.value.status == 422
    result = service.run(service.claim(sid, valid.client_event_id))
    assert result.result.state_after.learning.hint_level == 1
    assert result.result.state_after.learning.attempt_no == 0
    assert service.provider.calls == 0
    assert service.accept(sid, OWNER, valid).messages == result.result.messages
    # A new event using the former hint source is stale, even though its UUID was once valid.
    req = request(service.store.read(sid).state, 'rephrase', source_message_id=source)
    with pytest.raises(TutorError, match='hint_source_not_current'):
        service.accept(sid, OWNER, req)


def test_rephrase_cannot_use_user_message_even_if_fixture_state_is_corrupt():
    service, sid = ready()
    _, _, result = perform(service, sid, 'request_hint')
    user_message = result.result.messages[0]
    service.store.transaction(sid, 'fixture-corruption',
        lambda r: setattr(r.state.questions[0], 'last_hint_message_id', user_message.id))
    req = request(service.store.read(sid).state, 'rephrase', source_message_id=user_message.id)
    before = service.store.read(sid)
    with pytest.raises(TutorError) as error:
        service.accept(sid, OWNER, req)
    assert error.value.code == 'hint_source_not_current' and error.value.status == 409
    assert service.store.read(sid) == before
