"""Mode routing with explicit lesson bindings; no inference from vector scores.

The default fails closed. An opt-in server-side resolver can supply the six
owner-approved test bindings after validating current catalog and corpus pins;
requests and returned RAG metadata cannot approve a binding.
"""
from dataclasses import replace

from .context import ContextBuilder, ContextResult, FixtureDisclosurePolicy
from .provider import ProviderInput
from .lesson_bindings import ApprovedLessonResolver, DatabaseLessonResolver
from .retrieval_context import FreeChatContextBuilder, _ScopedRetrieval


def _lesson(lesson_id):
    from app.services.lesson_service import get_lesson
    return get_lesson(lesson_id)


class _BoundRetrieval(_ScopedRetrieval):
    def __init__(self, factory, bindings):
        super().__init__(factory)
        self.bindings = FixtureDisclosurePolicy(lesson_bindings=tuple(bindings))

    def belongs_to_lesson(self, part, lesson_id, *, primary):
        return self.bindings.belongs_to_lesson(part, lesson_id, primary=primary)


class _NoRetrieval:
    def retrieve(self, query):
        raise AssertionError('Practice/local actions must not retrieve external knowledge')


class Week6ContextBuilder(FreeChatContextBuilder):
    def __init__(self, service_factory=None, *, lesson_binding_loader=None, lesson_loader=None,
                 allow_general_chat=False):
        super().__init__(service_factory, allow_general_chat=allow_general_chat)
        self.lesson_binding_loader = lesson_binding_loader or (lambda _id: ())
        self.lesson_loader = lesson_loader or _lesson

    def build(self, state, request, effect, history=()):
        if state.mode == 'free_chat':
            return super().build(state, request, effect, history)
        if state.mode == 'practice':
            # Reuse disclosure logic: before reveal, even question+wrong binary
            # answer are withheld; hints stay in the deterministic Backend path.
            builder = ContextBuilder(_NoRetrieval(), FixtureDisclosurePolicy(),
                                     scope_guard=lambda *_: 'unknown')
            return builder.build(state, request, effect, history)
        approved = isinstance(self.lesson_binding_loader, (ApprovedLessonResolver, DatabaseLessonResolver))
        bindings = ()
        if approved:
            base = ProviderInput(mode=state.mode, action=request.action, scope=state.context)
            try:
                bindings = tuple(self.lesson_binding_loader(state.context.lesson_id))
            except Exception:
                return ContextResult(base, 'retrieval_unavailable', ())
            if not bindings:
                return ContextResult(base, 'insufficient_context', ())
        if request.action in {'rephrase', 'ready_for_practice'}:
            builder = ContextBuilder(_NoRetrieval(), FixtureDisclosurePolicy(),
                                     scope_guard=lambda *_: 'unknown')
            result = builder.build(state, request, effect, history)
        else:
            base = ProviderInput(mode=state.mode, action=request.action, scope=state.context)
            try:
                if not approved:
                    bindings = tuple(self.lesson_binding_loader(state.context.lesson_id))
                if not bindings or any(b.lesson_id != state.context.lesson_id for b in bindings):
                    return ContextResult(base, 'insufficient_context', ())
                lesson = self.lesson_loader(state.context.lesson_id)
                if (not lesson or lesson['id'] != state.context.lesson_id
                        or lesson['grade_level'] != state.context.grade_level
                        or lesson['series_code'] != state.context.series_code):
                    return ContextResult(base, 'insufficient_context', ())
                retrieval = _BoundRetrieval(self.service_factory, bindings)
                builder = ContextBuilder(retrieval, retrieval,
                    scope_guard=lambda *_: 'in_scope', topic=lesson['title'])
                result = builder.build(state, request, effect, history)
            except Exception:
                return ContextResult(base, 'retrieval_unavailable', ())
        if approved and result.provider_input.knowledge:
            core = {b.chunk_id for b in bindings if b.usage == 'core'}
            knowledge = result.provider_input.knowledge
            if not core & {e.chunk_id for e in knowledge}:
                return ContextResult(base, 'insufficient_context', ())
            # Core first; B01 can accompany core but cannot replace it or be the sole citation.
            knowledge = sorted(knowledge, key=lambda e: e.chunk_id not in core)
            knowledge = [e if e.chunk_id in core else e.model_copy(update={
                'title': 'Kiến thức bổ trợ: ' + (e.title or '')}) for e in knowledge]
            result = replace(result, provider_input=result.provider_input.model_copy(update={
                'knowledge': knowledge,
                'lesson_core_evidence_ids': [e.chunk_id for e in knowledge if e.chunk_id in core]}))
        if result.reason in {'no_match', 'visual_context_missing'}:
            result = replace(result, reason='insufficient_context')
        # State values come exclusively from the Backend snapshot/effect.
        supplied = result.provider_input.model_copy(update={
            'backend_step': state.step,
            'backend_hint_level': effect.target_hint or state.hint_level})
        return replace(result, provider_input=supplied)
