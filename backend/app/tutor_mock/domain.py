"""Private mock state and deterministic grading. Never serialize these objects to clients."""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
from uuid import UUID

from .schemas import (Answer, BooleanAnswer, ChoiceAnswer, PublicQuestion, Scope, SolutionDisplay,
                      LastAttempt, MatchingAnswer, OrderingAnswer, TextAnswer, normalized_text)


class TutorError(Exception):
    def __init__(self, code: str, status: int = 409):
        self.code, self.status = code, status
        super().__init__(code)


@dataclass(frozen=True)
class FixturePolicy:
    """Fail-closed policy snapshot. The only approved variant is A1-B1 v1."""
    version: str = 'test_only_D01_D02_v1'
    grant_on_correct: bool = True
    reveal_after_attempts: int = 3

    def __post_init__(self):
        approved = self.version in {'approved_a1b1_D01_D02_v1', 'db_approved_D01_D02_v1'}
        if approved:
            if self.grant_on_correct is not True or self.reveal_after_attempts != 3:
                raise ValueError('Approved D01/D02 policy cannot be modified')
        elif not self.version.startswith('test_only_') or self.reveal_after_attempts < 1:
            raise ValueError('Only explicitly named fixture/approved policies are supported')


@dataclass(frozen=True)
class PrivateExercise:
    public: PublicQuestion
    answer_key: Answer
    solution: SolutionDisplay
    cognition: str
    lesson_id: UUID
    hints: tuple[str, ...] = ()
    accepted_texts: tuple[str, ...] = ()
    alternative_orders: tuple[tuple[str, ...], ...] = ()
    grading_rubric: str = 'PRIVATE_TEST_RUBRIC'
    provenance: str = 'test_fixture_only'
    revision: str = 'fixture_v1'


@dataclass
class QuestionState:
    phase: str = 'awaiting_answer'
    attempts: list[LastAttempt] = field(default_factory=list)
    hint_level: int = 0
    last_hint_message_id: UUID | None = None
    wrong_after_hint3: bool = False
    can_explain_solution: bool = False
    show_answer: bool = False
    permissions_reason: str = 'none'


@dataclass
class LearningState:
    session_id: UUID
    owner_id: UUID
    mode: str
    context: Scope
    version: int = 0
    session_status: str = 'active'
    plan: tuple[PrivateExercise, ...] = ()
    questions: list[QuestionState] = field(default_factory=list)
    current_index: int | None = None
    step: str = 'initial'
    hint_level: int = 0
    last_hint_message_id: UUID | None = None
    context_revision: int = 0
    last_context_message_id: UUID | None = None

    def __post_init__(self):
        if self.mode not in {'lesson', 'practice', 'free_chat'}:
            raise ValueError('Unsupported mode')
        if self.mode != 'free_chat' and (self.context.lesson_id is None or self.context.grade_level is None):
            raise ValueError('Trusted lesson catalog scope required')
        if self.mode != 'practice' and self.plan:
            raise ValueError('Only practice owns a private plan')


def validate_answer(exercise: PrivateExercise, answer: Answer) -> None:
    question, payload = exercise.public, exercise.public.question_payload
    if answer.kind != question.response_mode:
        raise TutorError('invalid_answer', 422)
    if answer.kind == 'single_choice':
        values = payload.image_options if question.question_type == 'image' else payload.options
        if answer.option_id not in {item.id for item in values}:
            raise TutorError('invalid_answer', 422)
    elif isinstance(answer, MatchingAnswer):
        left, right = [p.left_id for p in answer.pairs], [p.right_id for p in answer.pairs]
        if (len(left) != len(set(left)) or len(right) != len(set(right))
                or set(left) != {item.id for item in payload.left_items}
                or set(right) != {item.id for item in payload.right_items}):
            raise TutorError('invalid_answer', 422)
    elif isinstance(answer, OrderingAnswer):
        if len(answer.item_ids) != len(set(answer.item_ids)) or set(answer.item_ids) != {i.id for i in payload.items}:
            raise TutorError('invalid_answer', 422)


def text_key(text: str) -> str:
    return ' '.join(normalized_text(text).split()).lower()


APPROVED_A1B1 = UUID('91ebfa59-e661-5c7f-90db-696b8e6a781b')


def _approved_practice(exercise: PrivateExercise) -> bool:
    return (exercise.provenance == 'db_approved_v1' and exercise.revision == 'db_approved_v1'
            or exercise.provenance == 'owner_approved_ai_a1b1_v1'
            and exercise.revision == 'practice_a1b1_v1'
            and exercise.lesson_id == APPROVED_A1B1)


def grade(exercise: PrivateExercise, answer: Answer) -> bool:
    if exercise.provenance != 'test_fixture_only' and not _approved_practice(exercise):
        raise TutorError('practice_catalog_not_ready')
    validate_answer(exercise, answer)
    key = exercise.answer_key
    if isinstance(answer, TextAnswer):
        return text_key(answer.text) in {text_key(t) for t in (key.text, *exercise.accepted_texts)}
    if isinstance(answer, MatchingAnswer):
        return {p.left_id: p.right_id for p in answer.pairs} == {p.left_id: p.right_id for p in key.pairs}
    if isinstance(answer, OrderingAnswer):
        return tuple(answer.item_ids) in (tuple(key.item_ids), *exercise.alternative_orders)
    return answer == key


def validate_plan(state: LearningState) -> None:
    if len(state.plan) != 8 or [e.cognition for e in state.plan] != ['recognition'] * 3 + ['understanding'] * 3 + ['application'] * 2:
        raise TutorError('practice_catalog_not_ready')
    if len({e.public.session_exercise_id for e in state.plan}) != 8:
        raise TutorError('practice_catalog_not_ready')
    for exercise in state.plan:
        if exercise.lesson_id != state.context.lesson_id:
            raise TutorError('practice_catalog_not_ready')
        if exercise.provenance != 'test_fixture_only' and not (
                _approved_practice(exercise) and (
                    exercise.provenance == 'db_approved_v1' or
                    state.context.grade_level == 3 and state.context.series_code == 'CD')):
            raise TutorError('practice_catalog_not_ready')
        validate_answer(exercise, exercise.answer_key)
        if len(exercise.hints) > 3 or any(not h.strip() or len(h) > 4000 for h in exercise.hints):
            raise TutorError('practice_catalog_not_ready')
        for order in exercise.alternative_orders:
            validate_answer(exercise, OrderingAnswer(kind='ordering', item_ids=list(order)))


def reveal_eligible(question: QuestionState, policy: FixturePolicy) -> bool:
    return (question.phase == 'incorrect_feedback' and len(question.attempts) >= policy.reveal_after_attempts
            and question.hint_level == 3 and question.wrong_after_hint3)


def _canonical(answer: Answer) -> list:
    if isinstance(answer, ChoiceAnswer):
        return ['single_choice', answer.option_id]
    if isinstance(answer, BooleanAnswer):
        return ['boolean', answer.value]
    if isinstance(answer, MatchingAnswer):
        return ['matching', sorted([p.left_id, p.right_id] for p in answer.pairs)]
    if isinstance(answer, OrderingAnswer):
        return ['ordering', list(answer.item_ids)]
    return ['short_text', text_key(answer.text)]


def answer_digest(session_exercise_id: UUID, answer: Answer) -> str:
    """Mã băm một chiều của đáp án; trang luyện tập băm lựa chọn của em theo cùng quy tắc
    (frontend/src/lib/instantCheck.ts) để biết đúng/sai ngay mà không nhận đáp án thô."""
    body = json.dumps(_canonical(answer), ensure_ascii=False, separators=(',', ':'))
    return sha256(f'{session_exercise_id}|{body}'.encode('utf-8')).hexdigest()


def answer_digests(exercise: PrivateExercise) -> list[str]:
    sid, key = exercise.public.session_exercise_id, exercise.answer_key
    answers = [key]
    if isinstance(key, TextAnswer):
        answers += [TextAnswer(kind='short_text', text=t) for t in exercise.accepted_texts if t.strip()]
    elif isinstance(key, OrderingAnswer):
        answers += [OrderingAnswer(kind='ordering', item_ids=list(o)) for o in exercise.alternative_orders]
    return list(dict.fromkeys(answer_digest(sid, a) for a in answers))


def instant_hints(exercise: PrivateExercise) -> list[str]:
    """Gợi ý gửi sẵn cho trang. Câu admin soạn và duyệt (db_approved_v1): gửi nguyên văn cả 3 mức.
    Dữ liệu thử nghiệm: bỏ từ mức đầu tiên có chứa đáp án/lời giải (như context.py)."""
    if exercise.provenance == 'db_approved_v1':
        return list(exercise.hints[:3])
    secret = [exercise.grading_rubric, exercise.solution.answer_text, exercise.solution.explanation]
    if isinstance(exercise.answer_key, TextAnswer):
        secret += [exercise.answer_key.text, *exercise.accepted_texts]
    result = []
    for hint in exercise.hints[:3]:
        if any(part and part.casefold() in hint.casefold() for part in secret):
            break
        result.append(hint)
    return result
