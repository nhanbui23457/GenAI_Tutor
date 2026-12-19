"""Dependency-injected RAG/context disclosure for mock tests, not a new RAG mapping."""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from typing import Callable, Literal, Mapping, Protocol
from uuid import UUID

from pydantic import Field

from app.schemas.retrieval import RetrievalQuery, RetrievalResult
from app.services.textbook_catalog import book_reference

from .domain import LearningState
from .provider import Evidence, ProviderInput, SafeTurn
from .reducer import Effect
from .schemas import DTO, TutorRequest


class Retriever(Protocol):
    # The existing Week 5 RetrievalService satisfies this interface unchanged.
    def retrieve(self, query: RetrievalQuery) -> RetrievalResult: ...


@dataclass(frozen=True)
class HistoryEntry:
    owner_id: UUID
    session_id: UUID
    role: str
    content: str
    context_revision: int = 0
    assignment_id: UUID | None = None
    is_demo: bool = False
    public: bool = True
    message_id: UUID | None = None
    fixture_hint: bool = False


class LessonEvidenceBinding(DTO):
    """Explicit trusted fixture record; never derived from score or returned metadata."""
    lesson_id: UUID
    chunk_id: str
    knowledge_unit_key: str
    content_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    role: Literal['primary', 'supporting']


class DisclosurePolicy(Protocol):
    safe_hashes: Mapping[str, str]

    def belongs_to_lesson(self, part, lesson_id: UUID, *, primary: bool) -> bool: ...


@dataclass(frozen=True)
class FixtureDisclosurePolicy:
    """Exact content pins for synthetic fixtures. Empty means deny all RAG text.

    This does not approve any production chunk or rewrite Week 5 authority.
    """
    safe_hashes: Mapping[str, str] = field(default_factory=dict)
    version: Literal['test_only_disclosure_v1'] = 'test_only_disclosure_v1'
    lesson_bindings: tuple[LessonEvidenceBinding, ...] = ()

    def belongs_to_lesson(self, part, lesson_id: UUID, *, primary: bool) -> bool:
        return any(binding.lesson_id == lesson_id and binding.chunk_id == part.chunk_id
                   and binding.content_sha256 == part.content_sha256
                   and (not primary or binding.role == 'primary')
                   and any(link.proposal_key == binding.knowledge_unit_key and link.role == binding.role
                           for link in part.knowledge_units)
                   for binding in self.lesson_bindings)


class SourceRef(DTO):
    chunk_id: str
    title: str | None
    series_code: str
    page_start: int | None
    page_end: int | None
    # Tên sách và số trang in trên sách, để hiện cho học sinh (page_start/page_end là trang tệp PDF).
    book_title: str | None = None
    book_page_start: int | None = None
    book_page_end: int | None = None


@dataclass(frozen=True)
class ContextResult:
    provider_input: ProviderInput
    reason: str | None
    forbidden_fragments: tuple[str, ...]
    source_refs: tuple[SourceRef, ...] = ()


def private_fragments(state: LearningState, allow_solution: bool) -> tuple[str, ...]:
    if state.current_index is None:
        return ()
    ex = state.plan[state.current_index]
    # Raw rubric never goes to the model, even after reveal.
    result = [ex.grading_rubric]
    if not allow_solution:
        result.extend([ex.solution.answer_text, ex.solution.explanation])
        if ex.answer_key.kind == 'short_text':
            result.extend([ex.answer_key.text, *ex.accepted_texts])
    return tuple(s for s in result if s)


def contains_private(text: str, fragments: tuple[str, ...]) -> bool:
    return any(part.casefold() in text.casefold() for part in fragments)


class ContextBuilder:
    def __init__(self, retriever: Retriever, disclosure: DisclosurePolicy, *,
                 scope_guard: Callable[[str, LearningState], str], topic: str = 'Bài học fixture'):
        self.retriever, self.disclosure = retriever, disclosure
        self.scope_guard, self.topic = scope_guard, topic

    def build(self, state: LearningState, request: TutorRequest, effect: Effect,
              history: tuple[HistoryEntry, ...] = ()) -> ContextResult:
        ex = state.plan[state.current_index] if state.current_index is not None else None
        after_q = effect.state.questions[state.current_index] if ex else None
        allow_solution = bool(after_q and after_q.show_answer and after_q.can_explain_solution)
        forbidden = private_fragments(state, allow_solution)
        hint = None
        if ex and effect.target_hint and len(ex.hints) >= effect.target_hint:
            hint = ex.hints[effect.target_hint - 1]
        if ex and request.action == 'rephrase':
            level = state.questions[state.current_index].hint_level
            hint = ex.hints[level - 1] if level and len(ex.hints) >= level else None
        # Gợi ý admin soạn và duyệt (câu trong DB) hiện nguyên văn; chỉ dữ liệu thử nghiệm mới bị lọc.
        if hint and ex.provenance != 'db_approved_v1' and contains_private(hint, forbidden):
            hint = None
        if state.mode == 'practice' and not allow_solution:
            # Even question + a wrong answer on a binary item reveals the other answer.
            # Remove ALL answer-bearing channels and keep the permitted hint local.
            base = ProviderInput(mode=state.mode, action=request.action, scope=state.context, hint_text=hint)
            needs_hint = bool(effect.target_hint or request.action == 'rephrase')
            return ContextResult(base, 'hint_data_unavailable' if needs_hint and not hint else None, forbidden)
        assignment = ex.public.session_exercise_id if ex else None
        safe_history = []
        for turn in history:
            if (turn.owner_id != state.owner_id or turn.session_id != state.session_id
                    or turn.role not in {'user', 'assistant'} or not turn.public
                    or turn.context_revision != state.context_revision
                    or turn.assignment_id != assignment or contains_private(turn.content, forbidden)):
                continue
            if (state.mode == 'lesson' and request.action == 'rephrase'
                    and turn.role == 'assistant' and turn.message_id == state.last_hint_message_id
                    and (not turn.is_demo or turn.fixture_hint)):
                # Explicit synthetic hint replay for the fake provider, never general demo history.
                hint = turn.content if len(turn.content) <= 4000 else None
            if turn.is_demo:
                continue
            if turn.content.strip() and len(turn.content) <= 4000:
                safe_history.append(SafeTurn(role=turn.role, content=turn.content))
        safe_history = safe_history[-12:]
        # A question/answer is a typed allowlist projection, not a private object dump.
        base = ProviderInput(mode=state.mode, action=request.action, scope=state.context,
            practice_disclosure='solution_authorized' if allow_solution else 'restricted',
            question=ex.public if ex else None, student_answer=request.student_answer,
            is_correct=effect.is_correct, hint_text=hint,
            solution_display=ex.solution if ex and allow_solution else None,
            user_text=request.content, history=safe_history)
        if contains_private(base.model_dump_json(exclude={'solution_display'}), forbidden):
            # Fail closed rather than pass a tainted question/media/student input to a model.
            base = ProviderInput(mode=state.mode, action=request.action, scope=state.context)
            return ContextResult(base, 'insufficient_context', forbidden)
        if ex and (effect.target_hint or request.action == 'rephrase'):
            return ContextResult(base, None if hint else 'hint_data_unavailable', forbidden)
        if state.mode == 'lesson' and request.action == 'rephrase':
            return ContextResult(base, None if hint else 'hint_data_unavailable', forbidden)
        if allow_solution:
            return ContextResult(base, None, forbidden)
        if request.action in {'practice_start', 'next', 'go_to', 'finish_practice', 'retry_answer',
                              'set_context', 'ready_for_practice'}:
            return ContextResult(base, None, forbidden)
        if state.context.grade_level is None:
            return ContextResult(base, 'insufficient_context', forbidden)
        query = request.content or (ex.public.prompt_text if ex else self.topic)
        scope = self.scope_guard(query, state)
        if scope != 'in_scope':
            return ContextResult(base, 'out_of_scope' if scope == 'out_of_scope' else 'insufficient_context', forbidden)
        try:
            result = self.retriever.retrieve(RetrievalQuery(question=query,
                grade_level=state.context.grade_level, series_code=state.context.series_code,
                lesson_code=state.context.lesson_code, limit=5))
            result = RetrievalResult.model_validate(result)
        except Exception as exc:
            code = getattr(exc, 'code', None)
            return ContextResult(base, code if code in {'embedding_unavailable', 'retrieval_unavailable'} else 'retrieval_unavailable', forbidden)
        if result.status == 'no_match':
            return ContextResult(base, 'no_match', forbidden)
        evidence, refs = {}, {}
        visual_missing = False
        for root in result.items:
            bundle = [root, *root.context]
            # All required linked context must survive; never cut an unsafe premise out.
            if not set(root.context_chunk_ids) <= {part.chunk_id for part in root.context}:
                continue
            safe = True
            for part in bundle:
                if part.requires_visual_context:
                    visual_missing, safe = True, False  # B3 text double cannot verify images.
                expected = self.disclosure.safe_hashes.get(part.chunk_id)
                if (not expected or expected != part.content_sha256
                        or expected != sha256(part.content.encode('utf-8')).hexdigest()
                        or part.grade_level != state.context.grade_level
                        or (state.context.series_code and part.series_code != state.context.series_code)
                        or part.content_type.casefold() in {'solution', 'answer', 'answer_key', 'rubric'}
                        or len(part.content) > 4000 or not part.content.strip()
                        or contains_private(part.content, forbidden)
                        or contains_private(part.title or '', forbidden)):
                    safe = False
                if (state.context.lesson_id is not None and not self.disclosure.belongs_to_lesson(
                        part, state.context.lesson_id, primary=part is root)):
                    safe = False
            if not safe or len(set(evidence) | {p.chunk_id for p in bundle}) > 5:
                continue
            for part in bundle:
                evidence[part.chunk_id] = Evidence(chunk_id=part.chunk_id, text=part.content, title=part.title)
                def page(name):
                    value = part.source.get(name)
                    return value if type(value) is int and value >= 1 else None
                book = book_reference(part.grade_level, part.series_code, part.source) or (None, None, None)
                refs[part.chunk_id] = SourceRef(chunk_id=part.chunk_id, title=part.title,
                    series_code=part.series_code, page_start=page('page_start'), page_end=page('page_end'),
                    book_title=book[0], book_page_start=book[1], book_page_end=book[2])
        if not evidence:
            return ContextResult(base, 'visual_context_missing' if visual_missing else 'insufficient_context', forbidden)
        return ContextResult(base.model_copy(update={'knowledge': list(evidence.values())}), None,
                             forbidden, tuple(refs.values()))
