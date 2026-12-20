"""FreeLLMAPI boundary tests: local HTTP double only, never a real provider."""
import json

import httpx
import pytest

from app.core.config import Settings
from app.tutor_mock.freellm_provider import FreeLLMProvider
from app.tutor_mock.gemini_provider import create_provider
from app.tutor_mock.provider import Evidence, ProviderInput, generate
from app.tutor_mock.schemas import Scope
from app.tutor_mock.api import PREFIX, create_mock_app, mock_owner
from fixtures import OWNER
from test_api import asgi_client, chat_body, session_body
from test_b3 import builder, hit


def context():
    return ProviderInput(mode='free_chat', action='chat', scope=Scope(grade_level=3, series_code='CD'),
        user_text='Explain the Internet.', knowledge=[Evidence(chunk_id='source-1', text='Public textbook text')])


def provider(handler):
    return FreeLLMProvider(base_url='http://127.0.0.1:3001/v1', api_key='synthetic-local-key',
        model='fixture-free-model', client_factory=lambda **kw: httpx.Client(transport=httpx.MockTransport(handler), **kw))


def answer(**changes):
    values = dict(text_display='Public reply', tts_text='Public reply', emotion='neutral', used_evidence_ids=['source-1'])
    values.update(changes)
    return json.dumps(values)


def test_safe_payload_and_real_identity_without_a_gemini_label():
    calls = []
    def handler(request):
        calls.append(request)
        body = json.loads(request.content)
        assert request.url == 'http://127.0.0.1:3001/v1/chat/completions'
        assert request.headers['authorization'] == 'Bearer synthetic-local-key'
        assert 'response_format' not in body  # Free routes can reject this option.
        payload = json.loads(body['messages'][1]['content'])
        assert set(payload) == {'prompt_provenance', 'mode', 'action', 'scope', 'user_text', 'knowledge', 'history'}
        assert 'synthetic-local-key' not in json.dumps(body)
        assert 'used_evidence_ids' in body['messages'][0]['content']
        return httpx.Response(200, json={'choices': [{'message': {'content': answer()}}]})
    result = generate(provider(handler), context())
    assert result.generator == 'freellmapi' and result.delivered and not result.is_fallback
    assert result.output.used_evidence_ids == ['source-1'] and len(calls) == 1


@pytest.mark.parametrize('status,reason', [(429, 'provider_quota'), (402, 'provider_quota'),
    (401, 'provider_not_configured'), (403, 'provider_not_configured'),
    (408, 'provider_timeout'), (504, 'provider_timeout'), (500, 'provider_unavailable')])
def test_http_failure_never_retries_or_discloses_gateway_details(status, reason):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(status, json={'error': 'PRIVATE_GATEWAY_DETAILS'})
    result = generate(provider(handler), context())
    assert result.reason == reason and result.generator == 'backend' and not result.delivered
    assert len(calls) == 1 and 'PRIVATE_GATEWAY_DETAILS' not in repr(result)


@pytest.mark.parametrize('raw', ['not json', '{"text_display":"missing required fields"}',
    json.dumps(dict(text_display='Reply', tts_text='Reply', emotion='neutral', used_evidence_ids=['unapproved'])),
    json.dumps(dict(text_display='Reply', tts_text='Reply', emotion='neutral', used_evidence_ids=[], is_correct=True))])
def test_text_json_route_still_rejects_invalid_output_or_invented_permissions(raw):
    result = generate(provider(lambda _: httpx.Response(200,
        json={'choices': [{'message': {'content': raw}}]})), context())
    assert result.reason == 'provider_invalid_output' and not result.delivered


def test_network_timeout_maps_to_fallback_without_client_details():
    def handler(request):
        raise httpx.ReadTimeout('PRIVATE_TIMEOUT_DETAILS', request=request)
    result = generate(provider(handler), context())
    assert result.reason == 'provider_timeout' and 'PRIVATE_TIMEOUT_DETAILS' not in repr(result)


def test_restricted_practice_never_contacts_gateway():
    def denied(_):
        raise AssertionError('Restricted practice must be handled locally')
    restricted = ProviderInput(mode='practice', action='observe', scope=Scope(), hint_text='Public hint')
    result = generate(provider(denied), restricted)
    assert result.generator == 'backend' and result.output.text_display == 'Public hint'


@pytest.mark.parametrize('base', ['https://remote.example/v1', 'http://127.0.0.1:3001/other',
    'http://secret@localhost:3001/v1', 'http://localhost:3001/v1?secret=value'])
def test_only_explicit_local_gateway_is_accepted(base):
    with pytest.raises(ValueError):
        FreeLLMProvider(base_url=base, api_key='test', model='test')


def test_factory_is_explicit_and_keeps_secrets_out_of_settings_repr():
    settings = Settings(app_env='test', tutor_provider='freellmapi', freellm_api_key='PRIVATE_TEST_KEY', freellm_model='fixture')
    assert 'PRIVATE_TEST_KEY' not in repr(settings)
    assert isinstance(create_provider(settings), FreeLLMProvider)
    with pytest.raises(ValueError, match='APP_ENV=test'):
        Settings(app_env='production', tutor_provider='freellmapi')


def test_api_preserves_real_provider_identity_and_replay_calls_only_once(asgi_client):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={'choices': [{'message': {'content': answer(used_evidence_ids=['k1'])}}]})
    settings = Settings(app_env='test', tutor_provider='freellmapi', freellm_api_key='test-key', freellm_model='fixture')
    app = create_mock_app(builder([hit()]), provider_settings=settings,
        gemini_client_factory=lambda **kw: httpx.Client(transport=httpx.MockTransport(handler), **kw))
    app.dependency_overrides[mock_owner] = lambda: OWNER
    with asgi_client(app) as client:
        created = client.post(PREFIX, json=session_body())
        assert created.status_code == 201
        url = f"{PREFIX}/{created.json()['session_id']}/events"
        body = chat_body()
        response = client.post(url, json=body)
        assert response.status_code == 200
        result = response.json()
        assert result['reply_mode'] == 'freellmapi'
        assert result['messages'][-1]['is_demo'] is False
        assert result['messages'][-1]['tutor']['generator'] == 'freellmapi'
        replay = client.post(url, json=body)
        assert replay.status_code == 200 and replay.json()['messages'] == result['messages']
        assert len(calls) == 1


def test_history_projection_preserves_citations_and_strips_private_metadata():
    from datetime import datetime, timezone
    from uuid import uuid4
    from app.schemas.session import MessageView
    row = dict(id=uuid4(), session_id=uuid4(), role='assistant', content='Public reply',
        created_at=datetime.now(timezone.utc), is_demo=False, tutor=dict(generator='freellmapi',
        source_refs=[dict(chunk_id='source-1', title='Public source', series_code='CD', page_start=7, page_end=8)],
        metadata={'grading_rubric': 'PRIVATE_RUBRIC'}, answer_key='PRIVATE_KEY'))
    public = MessageView.model_validate(row).model_dump(mode='json')
    # Tin nhắn lưu trước khi có tên sách/số trang in: vẫn đọc được, các trường đó để trống.
    expected = [{**row['tutor']['source_refs'][0], 'book_title': None, 'book_page_start': None, 'book_page_end': None}]
    assert public['tutor'] == dict(generator='freellmapi', source_refs=expected)
    assert 'PRIVATE_' not in json.dumps(public)
