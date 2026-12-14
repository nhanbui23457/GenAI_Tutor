"""Synchronous mock T0-T3 orchestration. No API wiring, threads or background jobs started."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
import logging
from uuid import UUID, uuid4

from .context import ContextBuilder, ContextResult, HistoryEntry
from .domain import TutorError
from .provider import Generation, Provider, ProviderInput, ProviderOutput, backend_feedback, fallback, generate
from .reducer import public_state, reduce
from .responses import (Acceptance, CommonMetadata, EventView, LessonMetadata, MockMessage,
                        PracticeMetadata, ReplayResult, ResponseText, TerminalResult, TutorContent)
from .schemas import EventSummary, TutorRequest
from .store import Event, EventStore, FakeClock, SessionRecord

logger = logging.getLogger('genai.tutor.orchestration')

ACTIVE = {'queued', 'running'}
LOCAL_ACTIONS = {'practice_start', 'next', 'go_to', 'finish_practice', 'retry_answer', 'set_context',
                 'ready_for_practice'}


def fingerprint(request: TutorRequest) -> str:
    payload = request.model_dump(mode='json', exclude_unset=True)
    payload.pop('client_event_id')
    answer = payload.get('student_answer')
    if answer and answer['kind'] == 'matching':
        answer['pairs'] = sorted(answer['pairs'], key=lambda p: (p['left_id'], p['right_id']))
    return sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def summary(event: Event, replayed=False) -> EventSummary:
    return EventSummary(client_event_id=event.request.client_event_id, status=event.status,
                        replayed=replayed, accepted_state_version=event.accepted_version)


def authorize(record: SessionRecord, owner: UUID) -> None:
    if record.state.owner_id != owner:
        raise TutorError('not_found', 404)
    if not record.active_owner:
        raise TutorError('inactive_account', 401)
    # Do not expose an owner-approved answer/solution on GET or event replay
    # after the backing approved catalog has changed or been revoked.
    if (record.state.mode == 'practice' and record.state.plan
            and record.state.plan[0].provenance == 'owner_approved_ai_a1b1_v1'
            and not record.catalog_valid):
        raise TutorError('data_revision_conflict')


def pending(record: SessionRecord) -> Event | None:
    values = [e for e in record.events.values() if e.status in ACTIVE]
    if len(values) > 1:
        raise AssertionError('Fake store invariant: only one active event')
    return values[0] if values else None


def data_valid(record: SessionRecord, event: Event) -> bool:
    # Simulated catalog/policy revision check, not a live DB review-status query.
    return (record.catalog_valid and record.state.plan == event.snapshot.plan
            and record.policy == event.policy)


def view_state(record: SessionRecord):
    event = pending(record)
    view = public_state(record.state, record.policy, summary(event) if event else None)
    if not record.active_owner:
        view = view.model_copy(update={'can_send': False, 'allowed_actions': []})
    return view


def timestamp(record: SessionRecord, now: float) -> datetime:
    value = datetime.fromtimestamp(now, tz=timezone.utc)
    return max(value, record.messages[-1].created_at + timedelta(microseconds=1)) if record.messages else value


@dataclass(frozen=True)
class Claim:
    session_id: UUID
    client_event_id: UUID
    token: UUID


class MockOrchestrator:
    def __init__(self, store: EventStore, clock: FakeClock, provider: Provider, context: ContextBuilder,
                 *, practice_ai: bool = True):
        self.store, self.clock, self.provider, self.context = store, clock, provider, context
        # practice_ai=False (máy chủ thật): luyện tập không gọi AI, lời khen/giải thích lấy nguyên
        # văn đáp án + giải thích đã duyệt nên trả về ngay. AI chỉ dùng cho "Gia sư của em".
        self.practice_ai = practice_ai

    def provider_budget(self, mode: str) -> int:
        budget_for_mode = getattr(self.provider, 'time_budget_for', None)
        if budget_for_mode is not None:
            return budget_for_mode(mode)
        return 60 if getattr(self.provider, 'generator', None) == 'ollama' else 15

    def accept(self, session_id: UUID, owner: UUID, request: TutorRequest) -> Acceptance | ReplayResult:
        # Revalidate/copy nested lists, which may be mutable even in a frozen DTO.
        request = TutorRequest.model_validate(request.model_dump(exclude_unset=True))
        digest = fingerprint(request)

        def operation(record):
            authorize(record, owner)
            try:
                request.validate_mode_fields(record.state.mode)
            except ValueError as exc:
                raise TutorError(str(exc), 422) from exc
            existing = record.events.get(request.client_event_id)
            if existing:
                if existing.fingerprint != digest:
                    raise TutorError('idempotency_conflict')
                if existing.result:
                    return ReplayResult(**existing.result.model_dump(), event=summary(existing, True))
                return Acceptance(messages=[next(m for m in record.messages if m.id == existing.user_id)],
                                  event=summary(existing, True), state_version=record.state.version)
            if record.state.session_status != 'active':
                raise TutorError('session_closed')
            if pending(record):
                raise TutorError('session_busy')
            if request.expected_state_version != record.state.version:
                raise TutorError('stale_state')
            if not record.catalog_valid:
                raise TutorError('data_revision_conflict')
            user_id, assistant_id, attempt_id = uuid4(), uuid4(), uuid4()
            # Preflight is pure: malformed answer/phase cannot reserve or increase attempts.
            reduce(record.state, request, record.policy, message_id=assistant_id, attempt_id=attempt_id)
            if request.action == 'rephrase':
                source = next((m for m in record.messages if m.id == request.source_message_id), None)
                source_event = record.events.get(source.event_id) if source else None
                if (source is None or source.role != 'assistant' or source.tutor is None
                        or source.session_id != session_id or source.tutor.mode != record.state.mode
                        or source_event is None or source_event.status not in {'completed', 'fallback'}
                        or source_event.snapshot.owner_id != owner
                        or (record.state.mode == 'practice' and getattr(source.tutor.metadata,
                            'session_exercise_id', None) != request.session_exercise_id)):
                    raise TutorError('hint_source_not_current')
            snapshot = deepcopy(record.state)
            record.state.version += 1
            event = Event(request, digest, snapshot, deepcopy(record.policy), record.state.version,
                          self.clock.now + (120 if self.provider_budget(record.state.mode) > 15 else 60),
                          user_id, assistant_id, attempt_id)
            record.events[request.client_event_id] = event
            message = MockMessage(id=user_id, session_id=session_id, role='user',
                content=request.content or f'Thao tác: {request.action}', created_at=timestamp(record, self.clock.now),
                is_demo=False, event_id=request.client_event_id, tutor=None)
            record.messages.append(message)
            return Acceptance(messages=[message], event=summary(event), state_version=record.state.version)
        return self.store.transaction(session_id, 'T0', operation)

    def get_state(self, session_id: UUID, owner: UUID):
        record = self.store.read(session_id)
        authorize(record, owner)
        return view_state(record)

    def get_event(self, session_id: UUID, owner: UUID, event_id: UUID) -> EventView:
        record = self.store.read(session_id)
        authorize(record, owner)
        event = record.events.get(event_id)
        if event is None:
            raise TutorError('not_found', 404)
        return EventView(event=summary(event), result=event.result)

    def get_history(self, session_id: UUID, owner: UUID) -> list[MockMessage]:
        record = self.store.read(session_id)
        authorize(record, owner)
        return record.messages

    def claim(self, session_id: UUID, event_id: UUID) -> Claim:
        def operation(record):
            event = record.events.get(event_id)
            if event is None:
                raise TutorError('not_found', 404)
            if event.status != 'queued' or self.clock.now >= event.deadline:
                raise TutorError('event_not_claimable')
            if not record.active_owner or record.state.session_status != 'active':
                raise TutorError('session_closed')
            event.status, event.token = 'running', uuid4()
            event.lease_until = min(self.clock.now + (75 if self.provider_budget(event.snapshot.mode) > 15 else 30),
                                    event.deadline)
            event.prepared_effect = reduce(event.snapshot, event.request, event.policy,
                message_id=event.assistant_id, attempt_id=event.attempt_id)
            return Claim(session_id, event_id, event.token)
        return self.store.transaction(session_id, 'T1', operation)

    def _guard(self, record: SessionRecord, claim: Claim) -> Event:
        event = record.events.get(claim.client_event_id)
        if (event is None or event.status != 'running' or event.token != claim.token
                or self.clock.now >= event.lease_until or self.clock.now >= event.deadline):
            raise TutorError('stale_worker')
        if record.state.version != event.accepted_version:
            raise TutorError('stale_state')
        return event

    def mark_provider_started(self, claim: Claim) -> None:
        def operation(record):
            event = self._guard(record, claim)
            if event.snapshot.mode == 'practice':
                index = event.snapshot.current_index
                question = event.prepared_effect.state.questions[index] if index is not None else None
                if question is None or not (question.show_answer and question.can_explain_solution):
                    raise TutorError('practice_feedback_backend_only')
            if event.provider_started_at is not None:
                raise TutorError('provider_already_started')
            if not record.active_owner or record.state.session_status != 'active':
                raise TutorError('session_closed')
            if not data_valid(record, event):
                raise TutorError('data_revision_conflict')
            remaining = min(event.deadline, event.lease_until) - self.clock.now
            if remaining < self.provider_budget(event.snapshot.mode) + 2:
                # Hết hạn TRƯỚC khi gọi mô hình (thường do DB/mạng chậm giữa các bước): ghi log để phân biệt
                # với timeout thật của Gemini.
                logger.warning('provider_budget_exhausted remaining=%.1fs needed=%ss',
                               remaining, self.provider_budget(event.snapshot.mode) + 2)
                raise TutorError('provider_budget_exhausted')
            event.provider_started_at = self.clock.now
        self.store.transaction(claim.session_id, 'T2', operation)

    def _context(self, record: SessionRecord, event: Event) -> ContextResult:
        turns = []
        for message in record.messages:
            source_event = record.events[message.event_id]
            s = source_event.snapshot
            assignment = s.plan[s.current_index].public.session_exercise_id if s.current_index is not None else None
            turns.append(HistoryEntry(s.owner_id, s.session_id, message.role, message.content,
                context_revision=s.context_revision, assignment_id=assignment, is_demo=message.is_demo,
                message_id=message.id, fixture_hint=bool(message.tutor and message.tutor.response.pedagogical_action == 'provide_hint')))
        return self.context.build(event.snapshot, event.request, event.prepared_effect, tuple(turns))

    def run(self, claim: Claim) -> EventView:
        record = self.store.read(claim.session_id)
        event = self._guard(record, claim)
        retrieval_started = self.clock.now
        context = self._context(record, event)  # Retrieval is outside the store lock.
        if self.clock.now - retrieval_started > 5:
            context = ContextResult(context.provider_input, 'retrieval_unavailable', context.forbidden_fragments)
        if event.request.action in LOCAL_ACTIONS:
            output = ProviderOutput(text_display='Backend đã xử lý thao tác.', tts_text='Backend đã xử lý thao tác.',
                                    emotion='neutral', used_evidence_ids=[])
            generation = Generation(output, 'backend', None, False)
        elif context.reason:
            # Fallback xảy ra TRƯỚC khi gọi mô hình: ghi log để biết vì sao không có câu trả lời AI.
            logger.warning('context_fallback mode=%s reason=%s', event.snapshot.mode, context.reason)
            generation = fallback(context.provider_input, context.reason)
        elif not context.provider_input.provider_allowed or (
                context.provider_input.mode == 'practice' and not self.practice_ai):
            # Do not even mark a dispatch for restricted practice feedback (or any practice
            # feedback when practice_ai is off).
            generation = backend_feedback(context.provider_input)
        else:
            try:
                self.mark_provider_started(claim)
            except TutorError as exc:
                if exc.code != 'provider_budget_exhausted':
                    raise
                generation = fallback(context.provider_input, 'provider_timeout')
            else:
                provider_started = self.clock.now
                generation = generate(self.provider, context.provider_input, context.forbidden_fragments)
                logger.info('provider_done mode=%s generator=%s fallback=%s reason=%s elapsed=%.1fs',
                            event.snapshot.mode, generation.generator, generation.is_fallback,
                            generation.reason, self.clock.now - provider_started)
                if self.clock.now - provider_started > self.provider_budget(context.provider_input.mode):
                    generation = fallback(context.provider_input, 'provider_timeout')
        # Only locally built context and the checked generation path may reach T3.
        def operation(record):
            event = self._guard(record, claim)
            return self._finish(record, event, generation, context)
        return self.store.transaction(claim.session_id, 'T3', operation)

    def _finish(self, record: SessionRecord, event: Event, generation: Generation | None,
                context: ContextResult | None, forced_status: str | None = None) -> EventView:
        if event.status not in ACTIVE:
            return EventView(event=summary(event), result=event.result)
        if not record.active_owner or record.state.session_status != 'active':
            forced_status = 'cancelled'
        elif not data_valid(record, event) or record.state.version != event.accepted_version:
            forced_status = 'failed'
        user = next(m for m in record.messages if m.id == event.user_id)
        messages = [user]
        if forced_status:
            record.state.version += 1
            event.status = forced_status
            event.error_code = 'session_closed' if forced_status == 'cancelled' else 'data_revision_conflict'
            event.token = None
            event.result = TerminalResult(messages=messages, reply_mode='none', state_after=view_state(record))
            return EventView(event=summary(event), result=event.result)
        effect = reduce(event.snapshot, event.request, event.policy, message_id=event.assistant_id,
                        attempt_id=event.attempt_id, delivered=generation.delivered)
        effect.state.version = record.state.version + 1
        record.state = effect.state
        event.status = 'fallback' if generation.is_fallback else 'completed'
        event.error_code = generation.reason
        event.token = None
        state_view = view_state(record)
        common = dict(suggested_actions=state_view.allowed_actions, is_fallback=generation.is_fallback,
                      effect_applied=effect.applied, state_version=state_view.state_version)
        learning = state_view.learning
        if record.state.mode == 'practice':
            metadata = PracticeMetadata(**common, session_exercise_id=learning.current_session_exercise_id,
                attempt_no=learning.attempt_no, hint_level=learning.hint_level,
                is_correct=learning.last_attempt.is_correct if learning.last_attempt else None,
                can_explain_solution=learning.can_explain_solution, show_answer=learning.show_answer)
        elif record.state.mode == 'lesson':
            metadata = LessonMetadata(**common, step=learning.step, hint_level=learning.hint_level)
        else:
            metadata = CommonMetadata(**common)
        action = 'explain'
        if generation.reason == 'out_of_scope':
            action = 'refuse_out_of_scope'
        elif generation.is_fallback:
            action = 'clarify'
        elif effect.target_hint or event.request.action == 'rephrase':
            action = 'provide_hint'
        elif effect.is_correct:
            action = 'congratulate'
        output = generation.output
        tutor = TutorContent(generator=generation.generator, mode=record.state.mode,
            status='out_of_scope' if generation.reason == 'out_of_scope' else ('fallback' if generation.is_fallback else 'success'),
            reason_code=generation.reason, response=ResponseText(**output.model_dump(exclude={'used_evidence_ids'}),
                pedagogical_action=action), metadata=metadata,
            source_refs=[s for s in context.source_refs if s.chunk_id in output.used_evidence_ids])
        message = MockMessage(id=event.assistant_id, session_id=record.state.session_id, role='assistant',
            content=output.text_display, created_at=timestamp(record, self.clock.now), is_demo=generation.generator not in {'gemini', 'freellmapi', 'ollama'},
            event_id=event.request.client_event_id, tutor=tutor)
        record.messages.append(message)
        messages.append(message)
        reply_mode = 'fallback' if generation.is_fallback else (generation.generator if generation.generator in {'gemini', 'freellmapi', 'ollama'} else 'mock')
        event.result = TerminalResult(messages=messages, reply_mode=reply_mode, state_after=state_view)
        return EventView(event=summary(event), result=event.result)

    def finalize(self, claim: Claim) -> EventView:
        """Use the guarded pipeline; never accept caller-supplied output or context."""
        return self.run(claim)

    def recover(self, session_id: UUID, event_id: UUID) -> EventView:
        def operation(record):
            event = record.events.get(event_id)
            if event is None:
                raise TutorError('not_found', 404)
            if event.status not in ACTIVE:
                return EventView(event=summary(event), result=event.result)
            if not record.active_owner or record.state.session_status != 'active':
                return self._finish(record, event, None, None, 'cancelled')
            if not data_valid(record, event) or record.state.version != event.accepted_version:
                return self._finish(record, event, None, None, 'failed')
            expired = self.clock.now >= event.deadline or (event.status == 'running' and self.clock.now >= event.lease_until)
            if not expired:
                return EventView(event=summary(event), result=None)
            event.token = None
            if event.provider_started_at is None and self.clock.now < event.deadline:
                event.status, event.lease_until = 'queued', None
                return EventView(event=summary(event), result=None)
            # No RAG/provider under lock. Recompute deterministic effect from the pinned snapshot.
            effect = reduce(event.snapshot, event.request, event.policy,
                            message_id=event.assistant_id, attempt_id=event.attempt_id)
            base = ProviderInput(mode=event.snapshot.mode, action=event.request.action, scope=event.snapshot.context)
            # Safe recovery can preserve grading without inventing a hint delivery.
            context = ContextResult(base, 'recovery_after_interruption', ())
            event.prepared_effect = effect
            return self._finish(record, event, fallback(base, context.reason), context)
        return self.store.transaction(session_id, 'recovery', operation)

    def close(self, session_id: UUID, owner: UUID, status: str = 'abandoned'):
        if status not in {'completed', 'abandoned'}:
            raise TutorError('invalid_status', 422)
        def operation(record):
            authorize(record, owner)
            if record.state.session_status != 'active':
                return view_state(record)
            if record.state.mode == 'practice' and status == 'completed':
                raise TutorError('practice_not_completed')
            record.state.session_status = status
            event = pending(record)
            if event:
                self._finish(record, event, None, None, 'cancelled')
            else:
                record.state.version += 1
            return view_state(record)
        return self.store.transaction(session_id, 'close', operation)

    def resume(self, session_id: UUID, owner: UUID):
        def operation(record):
            authorize(record, owner)
            if record.state.mode == 'practice' and record.state.session_status == 'completed':
                raise TutorError('practice_completed')
            if record.state.session_status != 'active':
                record.state.session_status = 'active'
                record.state.version += 1
            return view_state(record)
        return self.store.transaction(session_id, 'resume', operation)
