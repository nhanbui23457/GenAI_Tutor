"""Public mock results; no FastAPI routes are installed by this module."""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import StrictBool

from .context import SourceRef
from .schemas import (Action, Count, DTO, EventSummary, Mode, Text, TutorStateView)


class ResponseText(DTO):
    text_display: Text
    tts_text: Text
    emotion: Literal['happy', 'encouraging', 'thinking', 'surprised', 'neutral']
    pedagogical_action: Literal['explain', 'provide_hint', 'congratulate', 'clarify', 'refuse_out_of_scope']


class CommonMetadata(DTO):
    suggested_actions: list[Action]
    is_fallback: StrictBool
    effect_applied: StrictBool
    state_version: Count


class LessonMetadata(CommonMetadata):
    step: str
    hint_level: Count


class PracticeMetadata(CommonMetadata):
    session_exercise_id: UUID | None
    attempt_no: Count
    hint_level: Count
    is_correct: StrictBool | None
    can_explain_solution: StrictBool
    show_answer: StrictBool


class TutorContent(DTO):
    contract_version: Literal['week6.v1'] = 'week6.v1'
    generator: Literal['mock', 'gemini', 'freellmapi', 'ollama', 'backend']
    status: Literal['success', 'fallback', 'out_of_scope']
    reason_code: str | None
    mode: Mode
    response: ResponseText
    metadata: PracticeMetadata | LessonMetadata | CommonMetadata
    source_refs: list[SourceRef]


class MockMessage(DTO):
    id: UUID
    session_id: UUID
    role: Literal['user', 'assistant']
    content: Text
    created_at: datetime
    is_demo: StrictBool
    event_id: UUID  # Public client_event_id; internal lease/server IDs stay private.
    tutor: TutorContent | None


class TerminalResult(DTO):
    messages: list[MockMessage]
    reply_mode: Literal['none', 'mock', 'gemini', 'freellmapi', 'ollama', 'fallback']
    state_after: TutorStateView


class EventView(DTO):
    event: EventSummary
    result: TerminalResult | None


class Acceptance(DTO):
    messages: list[MockMessage]
    reply_mode: Literal['none'] = 'none'
    event: EventSummary
    state_version: Count
    can_send: Literal[False] = False


class ReplayResult(TerminalResult):
    event: EventSummary
