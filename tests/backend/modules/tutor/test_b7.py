"""B7: SDK/client doubles only; the unchanged no_network fixture remains active."""
from contextlib import AbstractContextManager, contextmanager
import json
from types import SimpleNamespace

import httpx
import pytest
from google import genai
from google.genai import errors, types

from app.core.config import Settings, get_settings
from app.tutor_mock import gemini_provider as module
from app.tutor_mock.api import PREFIX, create_mock_app, mock_owner
from app.tutor_mock.gemini_provider import GeminiProvider, create_provider
from app.tutor_mock.provider import (Evidence, FakeGeminiProvider, ProviderInput,
                                     ProviderOutput, SafeTurn, generate)
from app.tutor_mock.schemas import Scope
from fixtures import OWNER
from test_api import asgi_client, chat_body, session_body
from test_b3 import builder, hit

TEST_KEY = 'synthetic-test-only-not-a-credential'
TEST_MODEL = 'fixture-model'


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch):
    for name in ('TUTOR_PROVIDER', 'GEMINI_API_KEY', 'GEMINI_MODEL', 'GOOGLE_API_KEY',
                 'GOOGLE_GENAI_USE_VERTEXAI'):
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def context(**kwargs):
    return ProviderInput(mode='free_chat', action='chat', scope=Scope(grade_level=3),
                         user_text='Explain this fixture.', **kwargs)


def output(**kwargs):
    values = dict(text_display='Fixture reply', tts_text='Fixture reply',
                  emotion='neutral', used_evidence_ids=[])
    values.update(kwargs)
    return json.dumps(values)


def response(raw=None, finish='STOP'):
    return types.GenerateContentResponse(candidates=[types.Candidate(
        finish_reason=finish,
        content=types.Content(role='model', parts=[types.Part(text=raw if raw is not None else output())]))])


class ClientDouble(AbstractContextManager):
    def __init__(self, result=None, error=None):
        self.result = response() if result is None else result
        self.error = error
        self.models = self
        self.calls = []
        self.closed = False

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.result

    def __exit__(self, *args):
        self.closed = True


class Factory:
    def __init__(self, client=None):
        self.client = client or ClientDouble()
        self.calls = []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        return self.client


def settings(**kwargs):
    values = dict(tutor_provider='gemini', gemini_api_key=TEST_KEY, gemini_model=TEST_MODEL)
    values.update(kwargs)
    return Settings(**values)


def test_fake_is_default_even_with_key_and_model_in_environment(monkeypatch):
    monkeypatch.setenv('GEMINI_API_KEY', TEST_KEY)
    monkeypatch.setenv('GEMINI_MODEL', TEST_MODEL)
    factory = Factory()
    provider = create_provider(client_factory=factory)
    assert isinstance(provider, FakeGeminiProvider)
    assert generate(provider, context()).generator == 'mock'
    assert factory.calls == []


def test_explicit_env_switch_builds_gemini_without_creating_client(monkeypatch):
    monkeypatch.setenv('TUTOR_PROVIDER', 'gemini')
    monkeypatch.setenv('GEMINI_API_KEY', TEST_KEY)
    monkeypatch.setenv('GEMINI_MODEL', TEST_MODEL)
    factory = Factory()
    assert isinstance(create_provider(client_factory=factory), GeminiProvider)
    assert factory.calls == []


def test_settings_hide_key_and_reject_unknown_switch():
    assert TEST_KEY not in repr(settings())
    with pytest.raises(ValueError, match='TUTOR_PROVIDER must be fake, gemini, freellmapi or ollama'):
        settings(tutor_provider='typo')


@pytest.mark.parametrize('missing', ['gemini_api_key', 'gemini_model'])
def test_missing_configuration_falls_back_without_client(missing):
    factory = Factory()
    provider = create_provider(settings(**{missing: '  '}), client_factory=factory)
    result = generate(provider, context())
    assert result.reason == 'provider_not_configured' and result.generator == 'backend'
    assert factory.calls == []


def test_sdk_missing_is_sanitized_fallback(monkeypatch):
    import builtins
    original = builtins.__import__
    def no_sdk(name, *args, **kwargs):
        if name == 'google':
            raise ImportError('synthetic unavailable SDK')
        return original(name, *args, **kwargs)
    provider = create_provider(settings(), client_factory=Factory())
    monkeypatch.setattr(builtins, '__import__', no_sdk)
    assert generate(provider, context()).reason == 'provider_sdk_unavailable'


def test_success_keeps_interface_and_shared_output_validation():
    factory = Factory()
    provider = create_provider(settings(), client_factory=factory)
    result = generate(provider, context())
    assert result.generator == 'gemini' and result.delivered and not result.is_fallback
    assert result.output.text_display == 'Fixture reply'
    assert factory.client.closed and len(factory.calls) == len(factory.client.calls) == 1
    options = factory.calls[0]['http_options']
    assert factory.calls[0]['vertexai'] is False
    assert options.timeout == 60000 and options.retry_options.attempts == 1
    config = factory.client.calls[0]['config']
    assert config.response_mime_type == 'application/json'
    assert config.automatic_function_calling.disable
    assert config.tools is None
    assert config.response_json_schema == ProviderOutput.model_json_schema()


@pytest.mark.parametrize('mode,action,fields', [
    ('lesson', 'observe', {}),
    ('practice', 'request_hint', {}),
    ('practice', 'reveal_answer', {'practice_disclosure': 'solution_authorized',
        'solution_display': {'answer_text': 'PRIVATE', 'explanation': 'PRIVATE'}}),
    ('free_chat', 'set_context', {}),
])
def test_non_chat_modes_and_actions_cannot_create_client(mode, action, fields):
    factory = Factory()
    provider = create_provider(settings(), client_factory=factory)
    supplied = ProviderInput(mode=mode, action=action, scope=Scope(grade_level=3), **fields)
    result = generate(provider, supplied)
    assert result.generator == 'backend' and factory.calls == []
    if supplied.provider_allowed:
        assert result.reason == 'provider_mode_disabled'


def test_only_safe_freechat_fields_are_sent():
    factory = Factory()
    provider = create_provider(settings(), client_factory=factory)
    supplied = context(
        history=[SafeTurn(role='user', content='Earlier fixture')],
        knowledge=[Evidence(chunk_id='k1', text='Knowledge fixture')],
        student_answer={'kind': 'boolean', 'value': True}, is_correct=True,
        hint_text='PRIVATE_HINT',
        solution_display={'answer_text': 'PRIVATE_ANSWER', 'explanation': 'PRIVATE_EXPLANATION'})
    assert not generate(provider, supplied).is_fallback
    payload = json.loads(factory.client.calls[0]['contents'])
    assert set(payload) == {'prompt_provenance', 'mode', 'action', 'scope', 'user_text', 'knowledge', 'history'}
    assert payload['prompt_provenance'] == 'nhan_socratic_free_chat'
    assert payload['history'][0]['content'] == 'Earlier fixture'
    assert 'PRIVATE_' not in json.dumps(payload)


@pytest.mark.parametrize('code,reason', [
    (400, 'provider_unavailable'), (401, 'provider_unavailable'), (403, 'provider_unavailable'),
    (429, 'provider_quota'), (500, 'provider_unavailable'),
    (408, 'provider_timeout'), (504, 'provider_timeout'),
])
def test_api_errors_use_safe_fallback_no_retry_or_key_output(code, reason, capsys, caplog):
    factory = Factory(ClientDouble(error=errors.APIError(code, {'error': {'message': TEST_KEY}})))
    result = generate(create_provider(settings(), client_factory=factory), context())
    assert result.reason == reason and result.generator == 'backend'
    assert factory.client.closed and len(factory.client.calls) == 1
    assert TEST_KEY not in repr(result)
    captured = capsys.readouterr()
    assert TEST_KEY not in captured.out + captured.err + caplog.text


@pytest.mark.parametrize('error,reason', [
    (httpx.ReadTimeout('synthetic timeout'), 'provider_timeout'),
    (TimeoutError('synthetic timeout'), 'provider_timeout'),
    (httpx.ConnectError('synthetic connection error'), 'provider_unavailable'),
    (OSError('synthetic OS error'), 'provider_unavailable'),
])
def test_transport_failure_is_fallback(error, reason):
    factory = Factory(ClientDouble(error=error))
    result = generate(create_provider(settings(), client_factory=factory), context())
    assert result.reason == reason and factory.client.closed


@pytest.mark.parametrize('raw,forbidden', [
    ('not JSON', ()),
    (output(generator='backend'), ()),
    (output(show_answer=True), ()),
    (output(used_evidence_ids=['unknown']), ()),
    (output(text_display='PRIVATE_ANSWER'), ('PRIVATE_ANSWER',)),
    (output(tts_text='PRIVATE_ANSWER'), ('PRIVATE_ANSWER',)),
    (output(text_display='   '), ()),
])
def test_shared_validator_rejects_untrusted_model_output(raw, forbidden):
    factory = Factory(ClientDouble(result=response(raw)))
    result = generate(create_provider(settings(), client_factory=factory), context(), forbidden)
    assert result.reason == 'provider_invalid_output' and result.generator == 'backend'
    assert 'PRIVATE_ANSWER' not in result.output.model_dump_json()


@pytest.mark.parametrize('finish,reason', [
    ('SAFETY', 'provider_blocked'), ('BLOCKLIST', 'provider_blocked'),
    ('RECITATION', 'provider_blocked'), ('MAX_TOKENS', 'provider_invalid_output'),
    ('MALFORMED_FUNCTION_CALL', 'provider_invalid_output'),
])
def test_candidate_finish_reason_cannot_bypass_validation(finish, reason):
    factory = Factory(ClientDouble(result=response(finish=finish)))
    assert generate(create_provider(settings(), client_factory=factory), context()).reason == reason


def test_prompt_block_and_empty_response_are_fallbacks():
    for value, reason in [
        (types.GenerateContentResponse(prompt_feedback=types.GenerateContentResponsePromptFeedback(
            block_reason='SAFETY')), 'provider_blocked'),
        (types.GenerateContentResponse(), 'provider_invalid_output'),
        (response(''), 'provider_invalid_output'),
        (SimpleNamespace(), 'provider_invalid_output'),
    ]:
        factory = Factory(ClientDouble(result=value))
        assert generate(create_provider(settings(), client_factory=factory), context()).reason == reason


def test_provider_wall_time_over_budget_discards_response(monkeypatch):
    times = iter([10.0, 71.0])
    monkeypatch.setattr(module, 'monotonic', lambda: next(times))
    factory = Factory()
    assert generate(create_provider(settings(), client_factory=factory), context()).reason == 'provider_timeout'


def test_free_chat_response_after_fifteen_seconds_is_preserved(monkeypatch):
    times = iter([10.0, 30.0])
    monkeypatch.setattr(module, 'monotonic', lambda: next(times))
    result = generate(create_provider(settings(), client_factory=Factory()), context())
    assert result.generator == 'gemini' and result.reason is None


def test_lesson_keeps_its_existing_fifteen_second_budget(monkeypatch):
    from uuid import uuid4
    times = iter([10.0, 26.0])
    monkeypatch.setattr(module, 'monotonic', lambda: next(times))
    factory = Factory()
    provider = create_provider(settings(), client_factory=factory, curriculum_modes=True)
    supplied = ProviderInput(mode='lesson', action='observe',
        scope=Scope(grade_level=3, lesson_id=uuid4()),
        knowledge=[Evidence(chunk_id='k1', text='Fixture knowledge')])
    assert generate(provider, supplied).reason == 'provider_timeout'
    assert factory.calls[0]['http_options'].timeout == 15000


@pytest.mark.parametrize('elapsed,reply_mode', [(20, 'gemini'), (61, 'fallback')])
def test_slow_freechat_event_keeps_lease_and_replays_without_regeneration(asgi_client, elapsed, reply_mode):
    factory = Factory()
    app = create_mock_app(builder([hit()]), provider_settings=settings(), gemini_client_factory=factory)
    app.dependency_overrides[mock_owner] = lambda: OWNER
    original = factory.client.generate_content

    def slow_response(**kwargs):
        app.state.tutor_mock.clock.advance(elapsed)
        return original(**kwargs)

    factory.client.generate_content = slow_response
    with asgi_client(app) as client:
        sid = client.post(PREFIX, json=session_body()).json()['session_id']
        body = chat_body()
        result = client.post(f'{PREFIX}/{sid}/events', json=body)
        assert result.status_code == 200
        data = result.json()
        assert data['reply_mode'] == reply_mode
        replay = client.post(f'{PREFIX}/{sid}/events', json=body)
        assert replay.json()['messages'] == data['messages']
        assert replay.json()['event']['replayed']
        assert len(factory.client.calls) == 1


@pytest.mark.parametrize('code,reason', [(429, 'provider_quota'), (503, 'provider_unavailable')])
def test_freechat_gemini_errors_have_specific_feedback(code, reason):
    factory = Factory(ClientDouble(error=errors.APIError(code, {'error': {'message': TEST_KEY}})))
    result = generate(create_provider(settings(), client_factory=factory), context())
    assert result.reason == reason
    assert 'Backend' not in result.output.text_display
    assert TEST_KEY not in result.output.text_display


class ModelClient(ClientDouble):
    """Fails with the given API error codes per model name; any other model answers."""
    def __init__(self, failures):
        super().__init__()
        self.failures = failures

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        code = self.failures.get(kwargs['model'])
        if code:
            raise errors.APIError(code, {'error': {'message': 'fixture'}})
        return self.result


def fallback_provider(client, models=('fallback-a', 'fallback-b')):
    return create_provider(settings(gemini_fallback_models=models), client_factory=Factory(client))


@pytest.mark.parametrize('code', [429, 503, 404])
def test_rate_limited_model_falls_back_to_next_model(code):
    client = ModelClient({TEST_MODEL: code})
    result = generate(fallback_provider(client), context())
    assert result.generator == 'gemini' and result.reason is None
    assert [call['model'] for call in client.calls] == [TEST_MODEL, 'fallback-a']


def test_all_models_rate_limited_reports_quota():
    client = ModelClient({TEST_MODEL: 429, 'fallback-a': 429, 'fallback-b': 429})
    assert generate(fallback_provider(client), context()).reason == 'provider_quota'
    assert len(client.calls) == 3


def test_sdk_returning_none_is_unavailable_fallback():
    client = ModelClient({})
    client.result = None
    assert generate(fallback_provider(client), context()).reason == 'provider_unavailable'
    assert len(client.calls) == 1


@pytest.mark.parametrize('code,reason', [(400, 'provider_unavailable'), (403, 'provider_unavailable')])
def test_request_or_key_errors_do_not_try_other_models(code, reason):
    client = ModelClient({TEST_MODEL: code})
    assert generate(fallback_provider(client), context()).reason == reason
    assert len(client.calls) == 1


def test_fallback_stops_when_budget_is_nearly_spent(monkeypatch):
    times = iter([0.0, 58.0])
    monkeypatch.setattr(module, 'monotonic', lambda: next(times))
    client = ModelClient({TEST_MODEL: 429})
    assert generate(fallback_provider(client), context()).reason == 'provider_quota'
    assert len(client.calls) == 1


def test_fallback_gets_only_the_remaining_budget(monkeypatch):
    times = iter([0.0, 20.0, 25.0])
    monkeypatch.setattr(module, 'monotonic', lambda: next(times))
    factory = Factory(ModelClient({TEST_MODEL: 429}))
    provider = create_provider(settings(gemini_fallback_models=('fallback-a',)), client_factory=factory)
    assert generate(provider, context()).reason is None
    assert [call['http_options'].timeout for call in factory.calls] == [60000, 40000]


def test_fallback_models_setting_is_parsed(monkeypatch):
    monkeypatch.setenv('GEMINI_FALLBACK_MODELS', ' a , b,,a ')
    assert get_settings().gemini_fallback_models == ('a', 'b', 'a')
    provider = GeminiProvider(api_key=TEST_KEY, model='a', fallback_models=('a', 'b', 'a'))
    assert provider._models == ['a', 'b']


@pytest.mark.parametrize('status', [200, 429])
def test_real_sdk_serializes_through_mock_http_transport_only(status):
    calls = []
    transports = []
    def handler(req):
        calls.append(req)
        if status == 429:
            return httpx.Response(429, json={'error': {'code': 429, 'message': 'synthetic quota'}})
        return httpx.Response(200, json={'candidates': [{'finishReason': 'STOP',
            'content': {'role': 'model', 'parts': [{'text': output()}]}}]})
    @contextmanager
    def sdk_factory(**kwargs):
        # The SDK does not own injected HTTP clients; this test factory must close its own.
        with httpx.Client(transport=httpx.MockTransport(handler), trust_env=False) as transport_client:
            transports.append(transport_client)
            kwargs['http_options'] = kwargs['http_options'].model_copy(update={'httpx_client': transport_client})
            with genai.Client(**kwargs) as client:
                yield client
    result = generate(create_provider(settings(), client_factory=sdk_factory), context())
    assert len(calls) == 1 and transports[0].is_closed
    assert result.reason == ('provider_quota' if status == 429 else None)
    payload = json.loads(calls[0].content)
    assert payload['generationConfig']['responseMimeType'] == 'application/json'
    assert payload['generationConfig']['responseJsonSchema'] == ProviderOutput.model_json_schema()
    assert payload['systemInstruction']
    assert TEST_KEY not in calls[0].url.query.decode()


@pytest.mark.parametrize('failure', [False, True])
def test_week6_api_freechat_selects_gemini_and_replays_once(asgi_client, failure):
    factory = Factory(ClientDouble(error=errors.APIError(503, {'error': {'message': 'synthetic'}})
                                   if failure else None))
    app = create_mock_app(builder([hit()]), provider_settings=settings(), gemini_client_factory=factory)
    app.dependency_overrides[mock_owner] = lambda: OWNER
    with asgi_client(app) as client:
        created = client.post(PREFIX, json=session_body())
        assert created.status_code == 201
        sid = created.json()['session_id']
        body = chat_body()
        result = client.post(f'{PREFIX}/{sid}/events', json=body)
        assert result.status_code == 200
        data = result.json()
        assert data['reply_mode'] == ('fallback' if failure else 'gemini')
        message = data['messages'][-1]
        assert message['tutor']['generator'] == ('backend' if failure else 'gemini')
        assert message['is_demo'] is failure
        assert not {'score', 'attempt_no', 'show_answer'} & message['tutor']['metadata'].keys()
        replay = client.post(f'{PREFIX}/{sid}/events', json=body)
        assert replay.json()['event']['replayed']
        assert replay.json()['messages'] == data['messages']
        assert len(factory.client.calls) == 1
