"""Free-chat bridge to the unchanged Week 5 service and pinned ApprovedCorpus.

Retrieval authorization is not approval of a practice bank or a lesson/KU binding.
Only textual theory/summary bundles are eligible here; required context stays whole.
"""
from dataclasses import replace
from typing import Callable, TYPE_CHECKING

from app.schemas.retrieval import RetrievalHit, RetrievalQuery, RetrievalResult

from .context import ContextBuilder, ContextResult, HistoryEntry
from .domain import LearningState
from .provider import ProviderInput
from .reducer import Effect
from .schemas import TutorRequest

# Calibrated on the frozen Week 5 semantic cases for free_chat evidence only:
# the highest eligible theory/summary score among ten unsupported questions
# was 0.842; 29/30 supported cases have eligible evidence at or above 0.85.
# A conservative refusal is preferable to dispatching unrelated SGK text.
FREE_CHAT_EVIDENCE_FLOOR = 0.85

if TYPE_CHECKING:
    from app.services.retrieval_service import RetrievalService


def _existing_service():
    # Reuse the existing DI factory, lazily: app construction does not load models,
    # connect to the vector DB or initialize a retrieval client.
    from app.api.routes.retrieval import get_retrieval_service
    return get_retrieval_service()


class _ScopedRetrieval:
    """One build only: independent corpus pins cannot leak between sessions."""
    def __init__(self, factory):
        self.factory = factory
        self.safe_hashes: dict[str, str] = {}

    def belongs_to_lesson(self, part, lesson_id, *, primary):
        # Week 5 editorial proposal keys do not prove a database lesson UUID.
        return False

    def retrieve(self, query: RetrievalQuery) -> RetrievalResult:
        service = self.factory()
        corpus = service.corpus
        self.safe_hashes = dict(corpus.allowed(query.grade_level, query.series_code))
        # RetrievalService filters lesson metadata BEFORE vector ranking. Expand
        # only the returned candidates below, where canonical identity, lesson and
        # content type are checked again. Opening every bundle in the book here
        # needlessly hashes images and expands linked context for unrelated lessons.
        empty = RetrievalResult(status='no_match', query=query.question,
            grade_level=query.grade_level, series_code=query.series_code, items=[])
        if not self.safe_hashes:
            return empty
        result = RetrievalResult.model_validate(service.retrieve(query))
        if (result.status == 'no_match' or result.query != query.question
                or result.grade_level != query.grade_level or result.series_code != query.series_code):
            return empty
        items = []
        for item in result.items:
            if item.chunk_id not in self.safe_hashes:
                continue
            try:
                canonical = RetrievalHit.model_validate({**corpus.bundle(item.chunk_id), 'score': item.score})
            except ValueError:
                # Includes Week 5 ContextUnavailable (missing/unapproved linked context).
                continue
            if canonical != item:
                continue
            if item.score < FREE_CHAT_EVIDENCE_FLOOR:
                continue
            if any(part.content_type.casefold() not in {'theory', 'summary'}
                   for part in [item, *item.context]):
                continue
            if query.lesson_code is not None and any(
                    part.metadata.get('lesson_code') != query.lesson_code for part in [item, *item.context]):
                continue
            items.append(item)
        return result.model_copy(update={'status': 'ok' if items else 'no_match', 'items': items})


class FreeChatContextBuilder(ContextBuilder):
    """Use the existing disclosure/history guards; never enable lesson/practice RAG."""
    def __init__(self, service_factory: Callable[[], 'RetrievalService'] | None = None,
                 *, allow_general_chat: bool = False):
        self.service_factory = service_factory or _existing_service
        self.allow_general_chat = allow_general_chat

    def build(self, state: LearningState, request: TutorRequest, effect: Effect,
              history: tuple[HistoryEntry, ...] = ()) -> ContextResult:
        if state.mode != 'free_chat' or state.context.lesson_id is not None:
            base = ProviderInput(mode=state.mode, action=request.action, scope=state.context)
            return ContextResult(base, 'insufficient_context', ())
        retrieval = _ScopedRetrieval(self.service_factory)
        # This admits only broad free_chat scope. It asserts no lesson/KU relation.
        builder = ContextBuilder(retrieval, retrieval, scope_guard=lambda _query, _state: 'in_scope')
        result = builder.build(state, request, effect, history)
        if (self.allow_general_chat and request.action == 'chat' and result.provider_input.user_text
                and result.reason in {'no_match', 'visual_context_missing', 'insufficient_context',
                                      'embedding_unavailable', 'retrieval_unavailable'}):
            return replace(result, reason=None)
        if result.reason in {'no_match', 'visual_context_missing'}:
            return replace(result, reason='insufficient_context')
        return result
