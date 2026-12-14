"""Opt-in week6.v1 DTOs; deliberately separate from Week 4 schemas."""
from __future__ import annotations

import unicodedata
from typing import Annotated, Literal, Union
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator, field_validator

from app.schemas.session import SessionTitle

Mode = Literal['lesson', 'practice', 'free_chat']
QuestionType = Literal['multiple_choice', 'true_false', 'image', 'matching',
                       'drag_drop', 'fill_answer', 'ordering', 'scenario']
Action = Literal['explain_concept', 'give_example', 'observe', 'reflect', 'deepen',
                 'recap', 'rephrase', 'ready_for_practice', 'practice_start',
                 'submit_answer', 'retry_answer', 'request_hint', 'reveal_answer',
                 'next', 'go_to', 'finish_practice', 'chat', 'set_context']
Count = Annotated[int, Field(strict=True, ge=0)]
Text = Annotated[str, Field(strict=True, min_length=1, max_length=4000)]
ItemID = Annotated[str, Field(strict=True, min_length=1, max_length=128)]
TYPE_MAP = {
    'multiple_choice': ('multiple-choice', 'single_choice'),
    'true_false': ('true-false', 'boolean'),
    'image': ('image-selection', 'single_choice'),
    'matching': ('matching', 'matching'),
    'drag_drop': ('drag-and-drop', 'ordering'),
    'fill_answer': ('fill-answer', 'short_text'),
    'ordering': ('sequence-order', 'ordering'),
    'scenario': ('scenario', 'single_choice'),
}
MODE_ACTIONS = {
    'lesson': {'explain_concept', 'give_example', 'observe', 'reflect', 'deepen',
               'recap', 'rephrase', 'ready_for_practice'},
    'practice': {'practice_start', 'submit_answer', 'retry_answer', 'request_hint',
                 'rephrase', 'reveal_answer', 'next', 'go_to', 'finish_practice'},
    'free_chat': {'chat', 'set_context'},
}


class DTO(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)


def normalized_text(value: str) -> str:
    if '\x00' in value or any(0xD800 <= ord(c) <= 0xDFFF for c in value):
        raise ValueError('Invalid text')
    return unicodedata.normalize('NFC', value).strip()


class Scope(DTO):
    grade_level: Annotated[int, Field(strict=True, ge=3, le=5)] | None = None
    series_code: Literal['CD', 'CTST', 'KNTT'] | None = None
    lesson_id: UUID | None = None
    lesson_code: str | None = Field(default=None, pattern=r'^[A-Za-z0-9-]{1,40}$')


class ContextSelection(DTO):
    grade_level: Annotated[int, Field(strict=True, ge=3, le=5)]
    series_code: Literal['CD', 'CTST', 'KNTT'] | None = None
    lesson_code: str | None = Field(default=None, pattern=r'^[A-Za-z0-9-]{1,40}$')

    @model_validator(mode='after')
    def validate_lesson(self):
        if self.lesson_code is not None:
            from app.services.textbook_catalog import textbook
            book = textbook(self.grade_level, self.series_code)
            if not book or self.lesson_code not in {row['lesson_code'] for row in book['lessons']}:
                raise ValueError('Unknown textbook lesson')
        return self


class TutorConfig(DTO):
    contract_version: Literal['week6.v1']
    client_session_id: UUID
    context: ContextSelection | None = None


class TutorSessionCreate(DTO):
    mode: Mode
    current_lesson_id: UUID | None = None
    title: SessionTitle | None = None
    tutor_config: TutorConfig

    @model_validator(mode='after')
    def check_scope(self):
        if self.mode != 'free_chat' and self.current_lesson_id is None:
            raise ValueError('lesson UUID required')
        if self.tutor_config.context is not None and self.mode != 'free_chat':
            raise ValueError('Context comes from lesson catalog')
        return self


class ChoiceAnswer(DTO):
    kind: Literal['single_choice']
    option_id: ItemID


class BooleanAnswer(DTO):
    kind: Literal['boolean']
    value: StrictBool


class Pair(DTO):
    left_id: ItemID
    right_id: ItemID


class MatchingAnswer(DTO):
    kind: Literal['matching']
    pairs: Annotated[list[Pair], Field(min_length=1, max_length=100)]


class OrderingAnswer(DTO):
    kind: Literal['ordering']
    item_ids: Annotated[list[ItemID], Field(min_length=1, max_length=100)]


class TextAnswer(DTO):
    kind: Literal['short_text']
    text: Text

    @field_validator('text')
    @classmethod
    def normalize(cls, value):
        result = normalized_text(value)
        if not result:
            raise ValueError('Empty answer')
        return result


Answer = Annotated[Union[ChoiceAnswer, BooleanAnswer, MatchingAnswer,
                         OrderingAnswer, TextAnswer], Field(discriminator='kind')]


class TutorRequest(DTO):
    contract_version: Literal['week6.v1']
    client_event_id: UUID
    expected_state_version: Count
    action: Action
    content: Text | None = None
    session_exercise_id: UUID | None = None
    student_answer: Answer | None = None
    source_message_id: UUID | None = None
    context: ContextSelection | None = None

    def validate_mode_fields(self, mode: Mode) -> None:
        """Validate after loading the trusted session mode, not a client-supplied mode."""
        if self.action == 'rephrase':
            if mode == 'practice' and self.session_exercise_id is None:
                raise ValueError('session_exercise_id_required')
            if mode != 'practice' and self.session_exercise_id is not None:
                raise ValueError('unexpected_assignment')

    @field_validator('content')
    @classmethod
    def normalize(cls, value):
        if value is None:
            return value
        result = normalized_text(value)
        if not result:
            raise ValueError('Empty content')
        return result

    @model_validator(mode='after')
    def action_fields(self):
        for field, required in [('content', self.action == 'chat'),
                                ('student_answer', self.action == 'submit_answer'),
                                ('source_message_id', self.action == 'rephrase'),
                                ('context', self.action == 'set_context')]:
            present = field in self.model_fields_set
            if present != required or (present and getattr(self, field) is None):
                raise ValueError(f'{field} does not match action')
        # rephrase may target a lesson hint (no assignment) or a practice hint.
        # go_to mang mã câu muốn chuyển tới; finish_practice nộp cả bài nên không gắn câu nào.
        needs_assignment = self.action in MODE_ACTIONS['practice'] - {'practice_start', 'rephrase', 'finish_practice'}
        present = 'session_exercise_id' in self.model_fields_set
        if present and self.session_exercise_id is None:
            raise ValueError('Null assignment is not allowed')
        if self.action != 'rephrase' and present != needs_assignment:
            raise ValueError('Assignment does not match action')
        return self


class Item(DTO):
    id: ItemID
    text: Text


class ImageItem(DTO):
    id: ItemID
    label: Text
    media_ref: Text


class Choices(DTO):
    options: Annotated[list[Item], Field(min_length=2, max_length=100)]


class Images(DTO):
    image_options: Annotated[list[ImageItem], Field(min_length=2, max_length=100)]


class PairsDisplay(DTO):
    left_items: Annotated[list[Item], Field(min_length=1, max_length=100)]
    right_items: Annotated[list[Item], Field(min_length=1, max_length=100)]


class ItemsDisplay(DTO):
    items: Annotated[list[Item], Field(min_length=2, max_length=100)]


class EmptyPayload(DTO):
    pass


class PublicQuestion(DTO):
    session_exercise_id: UUID
    question_type: QuestionType
    response_mode: Literal['single_choice', 'boolean', 'matching', 'ordering', 'short_text']
    prompt_text: Text
    instruction: Text | None = None
    question_payload: Choices | Images | PairsDisplay | ItemsDisplay | EmptyPayload

    @model_validator(mode='after')
    def matching_payload(self):
        expected = {'multiple_choice': Choices, 'scenario': Choices, 'image': Images,
                    'matching': PairsDisplay, 'ordering': ItemsDisplay, 'drag_drop': ItemsDisplay,
                    'true_false': EmptyPayload, 'fill_answer': EmptyPayload}[self.question_type]
        if not isinstance(self.question_payload, expected) or self.response_mode != TYPE_MAP[self.question_type][1]:
            raise ValueError('Type/payload/response_mode mismatch')
        for values in self.question_payload.model_dump().values():
            ids = [item['id'] for item in values]
            if len(set(ids)) != len(ids):
                raise ValueError('Duplicate display IDs')
        if isinstance(self.question_payload, PairsDisplay):
            if len(self.question_payload.left_items) != len(self.question_payload.right_items):
                raise ValueError('Matching must be one-to-one')
        return self


class SolutionDisplay(DTO):
    answer_text: Text
    explanation: Text
    answer_view: MatchingAnswer | OrderingAnswer | None = None

    @model_validator(mode='after')
    def fits_response(self):
        if len(self.answer_text) + 1 + len(self.explanation) > 4000:
            raise ValueError('Approved solution must fit a response without truncation')
        return self


class LastAttempt(DTO):
    id: UUID
    attempt_no: Count
    is_correct: StrictBool
    student_answer: Answer


class Summary(DTO):
    correct_eventually_count: Count = 0
    correct_first_attempt_count: Count = 0
    revealed_count: Count = 0
    total_attempts: Count = 0


class Navigation(DTO):
    kind: Literal['start_practice'] = 'start_practice'
    lesson_id: UUID


class LessonView(DTO):
    step: Literal['initial', 'observe', 'reflect', 'deepen', 'explain_concept',
                  'give_example', 'recap', 'ready_for_practice']
    hint_level: Annotated[int, Field(strict=True, ge=0, le=3)]
    last_hint_message_id: UUID | None
    navigation_intent: Navigation | None


class QuestionStatus(DTO):
    session_exercise_id: UUID
    sequence_no: Annotated[int, Field(strict=True, ge=1, le=8)]
    status: Literal['not_started', 'in_progress', 'correct', 'revealed']


class InstantCheck(DTO):
    """Để trang tự chấm ngay: chỉ có mã băm một chiều của đáp án (không phải đáp án thô)
    và các gợi ý đã duyệt của câu đang làm."""
    answer_digests: Annotated[list[Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]], Field(min_length=1, max_length=50)]
    hints: Annotated[list[Text], Field(max_length=3)] = []


class PracticeView(DTO):
    phase: Literal['not_started', 'in_progress', 'completed']
    current_sequence_no: int | None
    current_session_exercise_id: UUID | None
    question_phase: Literal['awaiting_answer', 'incorrect_feedback', 'resolved_correct', 'resolved_revealed'] | None
    current_question: PublicQuestion | None
    attempt_no: Count
    last_attempt: LastAttempt | None
    hint_level: Annotated[int, Field(strict=True, ge=0, le=3)]
    can_explain_solution: StrictBool
    show_answer: StrictBool
    reveal_eligible: StrictBool
    permissions_reason: Literal['none', 'answered_correctly', 'approved_reveal_policy']
    last_hint_message_id: UUID | None
    solution_display: SolutionDisplay | None
    completed_count: Count
    practice_completion: StrictBool
    summary: Summary
    questions: list[QuestionStatus] = []
    instant_check: InstantCheck | None = None


class FreeChatView(DTO):
    context_revision: Count
    last_context_message_id: UUID | None


EventStatus = Literal['queued', 'running', 'completed', 'fallback', 'cancelled', 'failed']


class EventSummary(DTO):
    client_event_id: UUID
    status: EventStatus
    replayed: StrictBool = False
    accepted_state_version: Count


class TutorStateView(DTO):
    contract_version: Literal['week6.v1'] = 'week6.v1'
    session_id: UUID
    mode: Mode
    state_version: Count
    session_status: Literal['active', 'completed', 'abandoned']
    context: Scope
    context_ready: StrictBool
    can_send: StrictBool
    pending_event: EventSummary | None
    allowed_actions: list[Action]
    learning: LessonView | PracticeView | FreeChatView

    @model_validator(mode='after')
    def mode_view(self):
        if not isinstance(self.learning, {'lesson': LessonView, 'practice': PracticeView,
                                          'free_chat': FreeChatView}[self.mode]):
            raise ValueError('Learning state does not match mode')
        return self
