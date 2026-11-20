"""Synthetic test data authored for B1-B4; never seed or approved product content."""
from uuid import UUID, uuid4

from pydantic import TypeAdapter

from app.tutor_mock.domain import FixturePolicy, LearningState, PrivateExercise
from app.tutor_mock.schemas import Answer, PublicQuestion, Scope, SolutionDisplay, TYPE_MAP, TutorRequest

LESSON = UUID(int=101)
OWNER = UUID(int=201)
POLICY = FixturePolicy()


def exercise(kind='multiple_choice', index=0):
    items = [{'id': 'a', 'text': 'Mục A'}, {'id': 'b', 'text': 'Mục B'}]
    payload, answer = {}, {}
    if kind in {'multiple_choice', 'scenario'}:
        payload, answer = {'options': items}, {'kind': 'single_choice', 'option_id': 'b'}
    elif kind == 'image':
        payload = {'image_options': [{'id': i['id'], 'label': i['text'], 'media_ref': '/test/' + i['id']} for i in items]}
        answer = {'kind': 'single_choice', 'option_id': 'b'}
    elif kind == 'true_false':
        answer = {'kind': 'boolean', 'value': True}
    elif kind == 'matching':
        payload = {'left_items': items, 'right_items': [{'id': 'x', 'text': 'X'}, {'id': 'y', 'text': 'Y'}]}
        answer = {'kind': 'matching', 'pairs': [{'left_id': 'a', 'right_id': 'y'}, {'left_id': 'b', 'right_id': 'x'}]}
    elif kind in {'ordering', 'drag_drop'}:
        payload, answer = {'items': items}, {'kind': 'ordering', 'item_ids': ['b', 'a']}
    else:
        answer = {'kind': 'short_text', 'text': 'Bàn phím'}
    return PrivateExercise(
        public=PublicQuestion(session_exercise_id=UUID(int=301 + index), question_type=kind,
            response_mode=TYPE_MAP[kind][1], prompt_text='Câu hỏi fixture', question_payload=payload),
        answer_key=TypeAdapter(Answer).validate_python(answer), lesson_id=LESSON,
        solution=SolutionDisplay(answer_text='PRIVATE_SOLUTION_MARKER', explanation='Lời giải fixture'),
        cognition=(['recognition'] * 3 + ['understanding'] * 3 + ['application'] * 2)[index],
        hints=('Gợi ý quan sát.', 'Gợi ý liên hệ.', 'Gợi ý kiểm tra.'),
        accepted_texts=('bàn nhập',) if kind == 'fill_answer' else ())


def state(mode='practice'):
    return LearningState(session_id=uuid4(), owner_id=OWNER, mode=mode,
        context=Scope(grade_level=3, series_code='CD', lesson_id=LESSON),
        plan=tuple(exercise(kind, i) for i, kind in enumerate(TYPE_MAP)) if mode == 'practice' else ())


def request(current, action, **fields):
    if current.mode == 'practice' and action != 'practice_start':
        fields.setdefault('session_exercise_id', current.plan[current.current_index].public.session_exercise_id)
    return TutorRequest(contract_version='week6.v1', client_event_id=uuid4(),
                        expected_state_version=current.version, action=action, **fields)
