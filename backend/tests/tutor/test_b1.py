from copy import deepcopy
from dataclasses import replace
from uuid import uuid4

import pytest
from pydantic import TypeAdapter, ValidationError

from app.tutor_mock.domain import TutorError, grade
from app.tutor_mock.reducer import public_state, reduce
from app.tutor_mock.schemas import Answer, PublicQuestion, TYPE_MAP, TutorRequest
from fixtures import POLICY, exercise, request, state


def step(current, action, delivered=False, **fields):
    return reduce(current, request(current, action, **fields), POLICY,
                  message_id=uuid4(), attempt_id=uuid4(), delivered=delivered)


@pytest.mark.parametrize('kind', list(TYPE_MAP))
def test_exact_eight_types_grade_on_backend(kind):
    ex = exercise(kind)
    assert grade(ex, ex.answer_key) is True
    assert len(TYPE_MAP) == 8
    assert 'answer_key' not in ex.public.model_dump_json()
    assert 'PRIVATE_' not in ex.public.model_dump_json()


@pytest.mark.parametrize('extra', [{'hint_level': 3}, {'metadata': {}}, {'show_answer': True},
                                 {'answer_key': 'x'}, {'score': 100}, {'rubric': 'x'}, {'content': None}])
def test_request_rejects_backend_fields_and_inapplicable_null(extra):
    body = request(state('lesson'), 'observe').model_dump(exclude_unset=True)
    with pytest.raises(ValidationError):
        TutorRequest.model_validate({**body, **extra})


def test_answers_validate_ids_counts_booleans_and_accent_rules():
    adapter = TypeAdapter(Answer)
    invalid = [('multiple_choice', {'kind': 'single_choice', 'option_id': 'unknown'}),
               ('matching', {'kind': 'matching', 'pairs': [{'left_id': 'a', 'right_id': 'x'}]}),
               ('ordering', {'kind': 'ordering', 'item_ids': ['a', 'a']})]
    for kind, answer in invalid:
        with pytest.raises(TutorError, match='invalid_answer'):
            grade(exercise(kind), adapter.validate_python(answer))
    with pytest.raises(ValidationError):
        adapter.validate_python({'kind': 'boolean', 'value': 'false'})
    for text in ['  BÀN   PHÍM  ', 'bàn nhập']:
        assert grade(exercise('fill_answer'), adapter.validate_python({'kind': 'short_text', 'text': text}))
    assert not grade(exercise('fill_answer'), adapter.validate_python({'kind': 'short_text', 'text': 'ban phim'}))
    ex = exercise('matching')
    reverse = adapter.validate_python({'kind': 'matching', 'pairs': [p.model_dump() for p in reversed(ex.answer_key.pairs)]})
    assert grade(ex, reverse)


def test_public_payload_forbids_hidden_answers():
    raw = exercise('matching').public.model_dump()
    raw['question_payload']['pairs'] = [{'left_id': 'a', 'right_id': 'y'}]
    with pytest.raises(ValidationError):
        PublicQuestion.model_validate(raw)


def test_hint_rephrase_wrong_retry_and_reveal_fixture_are_pure():
    original = state()
    current = step(original, 'practice_start').state
    before = deepcopy(current)
    current = step(current, 'request_hint', delivered=True).state
    assert before.questions[0].hint_level == 0 and original.questions == []
    hint = current.questions[0].last_hint_message_id
    current = step(current, 'rephrase', delivered=True, source_message_id=hint).state
    assert current.questions[0].hint_level == 1 and not current.questions[0].attempts
    assert current.questions[0].last_hint_message_id != hint
    with pytest.raises(TutorError, match='hint_source_not_current'):
        step(current, 'rephrase', source_message_id=hint)
    wrong = {'kind': 'single_choice', 'option_id': 'a'}
    current = step(current, 'submit_answer', student_answer=wrong, delivered=True).state
    current = step(current, 'retry_answer').state
    current = step(current, 'submit_answer', student_answer=wrong, delivered=True).state
    assert current.questions[0].hint_level == 2
    current = step(current, 'request_hint', delivered=True).state
    assert not public_state(current, POLICY).learning.reveal_eligible
    current = step(current, 'retry_answer').state
    current = step(current, 'submit_answer', student_answer=wrong).state
    assert public_state(current, POLICY).learning.reveal_eligible
    assert public_state(current, POLICY).learning.solution_display is None
    current = step(current, 'reveal_answer').state
    assert public_state(current, POLICY).learning.summary.revealed_count == 1
    assert public_state(current, POLICY).learning.summary.correct_eventually_count == 0
    assert public_state(current, POLICY).learning.solution_display is not None
    current = step(current, 'next').state
    view = public_state(current, POLICY)
    assert view.learning.attempt_no == 0 and not view.learning.show_answer
    assert 'PRIVATE_' not in view.model_dump_json()


def test_provider_failure_does_not_increment_hint_or_erase_grade():
    current = step(state(), 'practice_start').state
    current = step(current, 'request_hint').state
    assert current.questions[0].hint_level == 0
    current = step(current, 'submit_answer', student_answer={'kind': 'single_choice', 'option_id': 'a'}).state
    assert len(current.questions[0].attempts) == 1 and current.questions[0].hint_level == 0


def test_plan_completion_once_and_draft_rejected():
    current = state()
    bad = deepcopy(current)
    bad.plan = (replace(bad.plan[0], provenance='draft'), *bad.plan[1:])
    with pytest.raises(TutorError, match='practice_catalog_not_ready'):
        step(bad, 'practice_start')
    current = step(current, 'practice_start').state
    for i in range(8):
        current = step(current, 'submit_answer', student_answer=current.plan[i].answer_key).state
        if i < 7:
            current = step(current, 'next').state
    view = public_state(current, POLICY)
    assert view.learning.practice_completion and not view.can_send
    assert view.learning.summary.correct_first_attempt_count == 8
    with pytest.raises(TutorError, match='session_closed'):
        step(current, 'next')


def test_lesson_hint_sequence_and_freechat_never_grade():
    current = state('lesson')
    with pytest.raises(TutorError, match='action_invalid_phase'):
        step(current, 'deepen')
    for action in ['observe', 'reflect', 'deepen', 'recap']:
        current = step(current, action, delivered=True).state
    assert public_state(current, POLICY).learning.hint_level == 3
    current = step(current, 'ready_for_practice').state
    assert public_state(current, POLICY).learning.navigation_intent is not None
    chat = state('free_chat')
    chat.context = chat.context.model_copy(update={'lesson_id': None})
    chat = step(chat, 'chat', content='Em nghĩ đáp án là B.').state
    chat = step(chat, 'set_context', context={'grade_level': 4, 'series_code': None}).state
    view = public_state(chat, POLICY)
    assert view.learning.context_revision == 1 and view.context.grade_level == 4
    assert not any(k in view.learning.model_dump() for k in ['attempt_no', 'is_correct', 'score'])


def test_solution_and_hint_limits_do_not_require_truncating_answers():
    from app.tutor_mock.schemas import SolutionDisplay, TutorSessionCreate
    with pytest.raises(ValidationError):
        SolutionDisplay(answer_text='a' * 2000, explanation='b' * 2000)
    current = state()
    current.plan = (replace(current.plan[0], hints=('x' * 4001,)), *current.plan[1:])
    with pytest.raises(TutorError, match='practice_catalog_not_ready'):
        step(current, 'practice_start')
    with pytest.raises(ValidationError):
        TutorSessionCreate(mode='free_chat', title='   ', tutor_config={
            'contract_version': 'week6.v1', 'client_session_id': uuid4()})
