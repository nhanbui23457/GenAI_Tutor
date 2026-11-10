"""T3 boundary regressions: caller payloads must never become committed responses."""
from dataclasses import replace

import pytest

from app.tutor_mock.domain import TutorError
from app.tutor_mock.provider import FakeGeminiProvider, Generation, ProviderOutput
from fixtures import OWNER, request
from test_b4 import ready, setup


def pending(mode='practice'):
    service, sid = ready() if mode == 'practice' else setup(mode)
    current = service.store.read(sid).state
    req = request(current, 'request_hint' if mode == 'practice' else 'observe')
    service.accept(sid, OWNER, req)
    claim = service.claim(sid, req.client_event_id)
    record = service.store.read(sid)
    context = service._context(record, record.events[req.client_event_id])
    return service, sid, req, claim, context


def forged(text='UNVERIFIED_OUTPUT', *, generator='mock', tts=None, evidence=()):
    return Generation(ProviderOutput(text_display=text, tts_text=tts or text,
        emotion='neutral', used_evidence_ids=list(evidence)), generator, None, True)


def assert_rejected(service, sid, claim, generation, context):
    before = service.store.read(sid)
    calls = service.provider.calls
    try:
        service.finalize(claim, generation, context)
    except (TypeError, TutorError):
        pass
    # A bypass must fail on the writes it causes, not merely on a chosen error code.
    assert service.store.read(sid) == before, 'Untrusted finalization wrote a response or learning effect'
    assert service.provider.calls == calls


@pytest.mark.parametrize('generator', ['mock', 'backend'])
@pytest.mark.parametrize('channel', ['text', 'tts'])
def test_unrevealed_practice_rejects_forged_generation(generator, channel):
    service, sid, req, claim, context = pending()
    record = service.store.read(sid)
    assert not record.state.questions[0].show_answer
    assert record.events[req.client_event_id].provider_started_at is None
    secret = record.state.plan[0].solution.answer_text
    payload = forged(secret if channel == 'text' else 'Ordinary text',
                     tts=secret if channel == 'tts' else 'Ordinary speech', generator=generator)
    assert_rejected(service, sid, claim, payload, context)


def test_semantic_answer_not_in_forbidden_fragments_is_also_rejected():
    service, sid, _, claim, context = pending()
    text = 'The correct choice is option B.'
    assert not any(part.casefold() in text.casefold() for part in context.forbidden_fragments)
    assert_rejected(service, sid, claim, forged(text, generator='backend'), context)


@pytest.mark.parametrize('generator', ['mock', 'backend'])
@pytest.mark.parametrize('marker', [False, True])
def test_lesson_raw_output_cannot_skip_dispatch_or_validation(generator, marker):
    service, sid, req, claim, context = pending('lesson')
    if marker:
        service.mark_provider_started(claim)
    assert service.provider.calls == 0
    payload = forged(generator=generator, evidence=('unprovided-id',))
    assert_rejected(service, sid, claim, payload, context)
    event = service.store.read(sid).events[req.client_event_id]
    assert (event.provider_started_at is not None) == marker


@pytest.mark.parametrize('kind', ['foreign_event', 'forged_source'])
def test_finalize_rejects_caller_context_even_with_a_dispatch_marker(kind):
    service, sid, _, claim, context = pending('lesson')
    service.mark_provider_started(claim)
    if kind == 'foreign_event':
        other, other_sid, _, _, context = pending('lesson')
        assert other_sid != sid and other.provider.calls == 0
    else:
        ref = context.source_refs[0].model_copy(update={'title': 'FORGED_SOURCE', 'page_start': 999})
        context = replace(context, source_refs=(ref,))
    payload = forged(evidence=tuple(e.chunk_id for e in context.provider_input.knowledge))
    assert_rejected(service, sid, claim, payload, context)


def test_finalize_itself_delivers_only_backend_hint_before_reveal_and_replays_once():
    service, sid, req, claim, _ = pending()
    expected = service.store.read(sid).state.plan[0].hints[0]
    service.provider = FakeGeminiProvider(raw_output=forged('PRIVATE_SOLUTION_MARKER').output.model_dump_json())
    result = service.finalize(claim)
    message = result.result.messages[-1]
    assert message.content == expected and message.tutor.response.tts_text == expected
    assert message.tutor.generator == 'backend'
    assert result.result.state_after.learning.hint_level == 1
    assert not result.result.state_after.learning.show_answer
    assert service.provider.calls == 0
    assert service.store.read(sid).events[req.client_event_id].provider_started_at is None
    before = service.store.read(sid)
    with pytest.raises(TutorError, match='stale_worker'):
        service.finalize(claim)
    assert service.store.read(sid) == before
    assert service.accept(sid, OWNER, req).messages == result.result.messages


@pytest.mark.parametrize('scenario', ['success', 'invalid_output', 'unknown_evidence'])
def test_direct_finalize_uses_normal_dispatch_and_output_validation(scenario):
    service, sid, req, claim, context = pending('lesson')
    service.provider = FakeGeminiProvider(scenario)
    result = service.finalize(claim)
    assert service.provider.calls == 1
    assert service.store.read(sid).events[req.client_event_id].provider_started_at is not None
    message = result.result.messages[-1]
    if scenario == 'success':
        assert result.event.status == 'completed' and message.tutor.generator == 'mock'
        assert message.tutor.source_refs == list(context.source_refs)
        assert result.result.state_after.learning.hint_level == 1
    else:
        assert result.event.status == 'fallback'
        assert message.tutor.generator == 'backend'
        assert message.tutor.reason_code == 'provider_invalid_output'
        assert not message.tutor.source_refs
        assert result.result.state_after.learning.hint_level == 0
