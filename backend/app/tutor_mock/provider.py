"""Network-free Gemini double and output validation; NOT Nhan's runtime prompt."""
from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Literal, Protocol

from pydantic import Field, StrictBool, ValidationError, model_validator

from .schemas import (Action, Answer, DTO, Mode, PublicQuestion, Scope, SolutionDisplay, Text)

logger = logging.getLogger('genai.tutor.provider')


class Evidence(DTO):
    chunk_id: str
    text: Text
    title: str | None = None


class SafeTurn(DTO):
    role: Literal['user', 'assistant']
    content: Text


class ProviderInput(DTO):
    prompt_provenance: Literal['not_nhan_runtime'] = 'not_nhan_runtime'
    mode: Mode
    action: Action
    scope: Scope
    backend_step: str | None = None
    backend_hint_level: int | None = Field(default=None, ge=0, le=3)
    practice_disclosure: Literal['restricted', 'solution_authorized'] = 'restricted'
    question: PublicQuestion | None = None
    student_answer: Answer | None = None
    is_correct: StrictBool | None = None
    hint_text: Text | None = None
    solution_display: SolutionDisplay | None = None
    user_text: Text | None = None
    knowledge: list[Evidence] = Field(default_factory=list, max_length=5)
    history: list[SafeTurn] = Field(default_factory=list, max_length=12)
    # Backend-only lesson citation constraint; absent for existing modes/fixtures.
    lesson_core_evidence_ids: list[str] = Field(default_factory=list, max_length=5)

    @property
    def provider_allowed(self) -> bool:
        return self.mode != 'practice' or self.practice_disclosure == 'solution_authorized'

    @model_validator(mode='after')
    def enforce_practice_disclosure(self):
        if self.lesson_core_evidence_ids and (self.mode != 'lesson' or not set(self.lesson_core_evidence_ids) <= {e.chunk_id for e in self.knowledge}):
            raise ValueError('Invalid Backend lesson evidence constraint')
        if self.mode == 'practice' and not self.provider_allowed:
            if (self.question is not None or self.student_answer is not None or self.is_correct is not None
                    or self.solution_display is not None or self.user_text is not None or self.knowledge or self.history):
                raise ValueError('Restricted practice feedback must not contain an answer oracle')
            # hint_text is retained ONLY for the local Backend renderer. No provider dispatch.
        elif self.practice_disclosure == 'solution_authorized':
            if self.mode != 'practice' or self.solution_display is None:
                raise ValueError('Backend-authorized practice solution required')
        return self


class ProviderOutput(DTO):
    text_display: Text
    tts_text: Text
    emotion: Literal['happy', 'encouraging', 'thinking', 'surprised', 'neutral']
    used_evidence_ids: list[str] = Field(max_length=5)


class Provider(Protocol):
    def generate(self, context: ProviderInput) -> str: ...


class ProviderFailure(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class Generation:
    output: ProviderOutput
    generator: Literal['mock', 'gemini', 'freellmapi', 'ollama', 'backend']
    reason: str | None
    delivered: bool

    @property
    def is_fallback(self) -> bool:
        return self.reason is not None


class FakeGeminiProvider:
    """No environment/config/key/client, no sleeping; failures are deterministic."""
    generator = 'mock'
    SCENARIOS = {'success', 'timeout', 'quota', 'blocked', 'invalid_output',
                 'extra_fields', 'unknown_evidence', 'fallback'}

    def __init__(self, scenario: str = 'success', *, raw_output: str | None = None):
        if scenario not in self.SCENARIOS:
            raise ValueError('Unknown fake scenario')
        self.scenario, self.raw_output = scenario, raw_output
        self.calls = 0

    def generate(self, context: ProviderInput) -> str:
        context = ProviderInput.model_validate(context.model_dump())
        if not context.provider_allowed:
            raise ProviderFailure('practice_feedback_backend_only')
        self.calls += 1
        errors = {'timeout': 'provider_timeout', 'quota': 'provider_quota',
                  'blocked': 'provider_blocked', 'fallback': 'provider_unavailable'}
        if self.scenario in errors:
            raise ProviderFailure(errors[self.scenario])
        if self.raw_output is not None:
            return self.raw_output
        if self.scenario == 'invalid_output':
            return '{invalid JSON'
        text = context.hint_text or 'Phản hồi giả lập: em hãy tiếp tục quan sát nhé.'
        if context.solution_display:
            text = context.solution_display.answer_text + '\n' + context.solution_display.explanation
        result = ProviderOutput(text_display=text, tts_text=text, emotion='encouraging',
                                used_evidence_ids=[e.chunk_id for e in context.knowledge])
        if self.scenario == 'extra_fields':
            return result.model_dump_json()[:-1] + ',"show_answer":true}'
        if self.scenario == 'unknown_evidence':
            return result.model_copy(update={'used_evidence_ids': ['unprovided-id']}).model_dump_json()
        return result.model_dump_json()


def validate_output(raw: str, context: ProviderInput, forbidden_fragments: tuple[str, ...] = ()) -> ProviderOutput:
    result = ProviderOutput.model_validate_json(raw)
    allowed = {e.chunk_id for e in context.knowledge}
    if not set(result.used_evidence_ids) <= allowed:
        raise ValueError('Unprovided evidence')
    if context.lesson_core_evidence_ids and not set(result.used_evidence_ids) & set(context.lesson_core_evidence_ids):
        raise ValueError('Lesson response requires core evidence, not auxiliary alone')
    for text in (result.text_display, result.tts_text):
        if not text.strip() or any(part and part.casefold() in text.casefold() for part in forbidden_fragments):
            raise ValueError('Disallowed content')
    return result


def fallback(context: ProviderInput, reason: str) -> Generation:
    text = context.hint_text or 'Chưa thể tạo phản hồi lúc này. Kết quả đã được Backend xử lý nếu hợp lệ.'
    if context.mode == 'free_chat' and not context.hint_text:
        text = {
            'ollama_unavailable': 'Gia sư AI chưa kết nối được với Ollama. Em thử lại sau nhé.',
            'ollama_model_missing': 'Gia sư AI chưa có mô hình Ollama trên máy. Em thử lại sau nhé.',
            'provider_not_configured': 'Gia sư AI chưa được cấu hình. Em thử lại sau nhé.',
            'provider_timeout': 'Gia sư AI trả lời quá lâu. Em thử lại nhé.',
            'provider_invalid_output': 'Gia sư AI chưa tạo được câu trả lời hợp lệ. Em thử lại nhé.',
            'provider_quota': 'Gia sư AI đang đạt giới hạn lượt hỏi. Em chờ một lúc rồi thử lại nhé.',
            'provider_unavailable': 'Chưa kết nối được với dịch vụ gia sư AI. Em thử lại sau nhé.',
            'provider_sdk_unavailable': 'Dịch vụ gia sư AI chưa được cài đặt đầy đủ. Em báo thầy cô kiểm tra giúp nhé.',
            'provider_blocked': 'Gia sư AI chưa thể trả lời câu này. Em thử diễn đạt lại câu hỏi nhé.',
            # Lý do phát sinh ở bước dựng ngữ cảnh/RAG (trước khi gọi mô hình). Trước đây các
            # lý do này rơi về câu chung "Kết quả đã được Backend xử lý", gây khó hiểu trong chat tự do.
            'insufficient_context': 'Gia sư AI chưa tìm thấy nội dung sách phù hợp để trả lời câu này. Em chọn lớp, bộ sách hoặc hỏi cụ thể hơn nhé.',
            'embedding_unavailable': 'Gia sư AI chưa tra cứu được tài liệu lúc này. Em thử lại sau nhé.',
            'retrieval_unavailable': 'Gia sư AI chưa tra cứu được tài liệu lúc này. Em thử lại sau nhé.',
        }.get(reason, text)
    if context.solution_display:
        text = context.solution_display.answer_text + '\n' + context.solution_display.explanation
    return Generation(ProviderOutput(text_display=text, tts_text=text, emotion='neutral', used_evidence_ids=[]),
                      'backend', reason, bool(context.hint_text or context.solution_display))


def backend_feedback(context: ProviderInput) -> Generation:
    """Deterministic pre-reveal feedback: do not let a model infer or expand a hint."""
    text = context.hint_text or 'Backend đã ghi nhận thao tác. Em có thể tiếp tục theo hướng dẫn.'
    if context.solution_display:
        text = context.solution_display.answer_text + '\n' + context.solution_display.explanation
    return Generation(ProviderOutput(text_display=text, tts_text=text, emotion='encouraging',
                                     used_evidence_ids=[]), 'backend', None,
                      bool(context.hint_text or context.solution_display))


def generate(provider: Provider, context: ProviderInput, forbidden_fragments: tuple[str, ...] = ()) -> Generation:
    # Revalidate mutable nested lists/model_copy updates at the dispatch boundary.
    context = ProviderInput.model_validate(context.model_dump())
    if not context.provider_allowed:
        return backend_feedback(context)
    try:
        output = validate_output(provider.generate(context), context, forbidden_fragments)
        # Backend provider identity, never a field returned by the model.
        identity = getattr(provider, 'generator', 'mock')
        source = identity if identity in {'gemini', 'freellmapi', 'ollama'} else 'mock'
        return Generation(output, source, None, True)
    except ProviderFailure as exc:
        logger.warning('provider_fallback code=%s', exc.code)
        return fallback(context, exc.code)
    except (ValidationError, ValueError, TypeError):
        logger.warning('provider_fallback code=provider_invalid_output')
        return fallback(context, 'provider_invalid_output')

