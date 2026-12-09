"""Local Ollama contract and free-chat behavior without a running model."""
import json
from uuid import uuid4

import httpx

from app.core.errors import APIError
from app.tutor_mock.ollama_provider import OllamaProvider
from app.tutor_mock.provider import ProviderInput, ProviderOutput, generate
from app.tutor_mock.reducer import reduce
from app.tutor_mock.retrieval_context import FreeChatContextBuilder
from app.tutor_mock.schemas import Scope
from fixtures import POLICY, request, state


def question():
    return ProviderInput(mode='free_chat', action='chat', scope=Scope(grade_level=3),
                         user_text='Máy tính gồm những bộ phận nào?')


def test_ollama_uses_local_chat_api_and_validates_structured_answer():
    calls = []
    answer = ProviderOutput(text_display='Máy tính có màn hình, thân máy, bàn phím và chuột.',
                            tts_text='Máy tính có màn hình, thân máy, bàn phím và chuột.',
                            emotion='happy', used_evidence_ids=[])

    def handler(req):
        calls.append(req)
        return httpx.Response(200, json={'done': True,
            'message': {'role': 'assistant', 'content': answer.model_dump_json()}})

    def client_factory(**kwargs):
        return httpx.Client(transport=httpx.MockTransport(handler), **kwargs)

    provider = OllamaProvider(base_url='http://127.0.0.1:11434', model='qwen2.5:3b',
                              client_factory=client_factory)
    result = generate(provider, question())
    assert result.generator == 'ollama' and not result.is_fallback
    assert result.output.text_display == answer.text_display
    assert len(calls) == 1 and str(calls[0].url) == 'http://127.0.0.1:11434/api/chat'
    body = json.loads(calls[0].content)
    assert body['stream'] is False and body['format'] == ProviderOutput.model_json_schema()
    assert body['messages'][0]['role'] == 'system'
    assert json.loads(body['messages'][1]['content'])['user_text'] == question().user_text
    assert 'authorization' not in calls[0].headers


def test_missing_model_is_reported_without_exposing_ollama_details():
    def client_factory(**kwargs):
        return httpx.Client(transport=httpx.MockTransport(
            lambda _req: httpx.Response(404, json={'error': 'private model path'})), **kwargs)

    result = generate(OllamaProvider(base_url='http://localhost:11434', model='missing',
                                     client_factory=client_factory), question())
    assert result.reason == 'ollama_model_missing'
    assert 'private model path' not in result.output.text_display


def test_general_chat_can_answer_when_embedding_is_unavailable():
    class Corpus:
        def allowed(self, _grade, _series):
            return {'approved': 'digest'}

    class Retrieval:
        corpus = Corpus()

        def retrieve(self, _query):
            raise APIError(503, 'embedding_unavailable', 'Private embedding details')

    current = state('free_chat')
    current.context = Scope(grade_level=3)
    sent = request(current, 'chat', content='Máy tính gồm những bộ phận nào?')
    effect = reduce(current, sent, POLICY, message_id=uuid4(), attempt_id=uuid4())
    service = lambda: Retrieval()
    blocked = FreeChatContextBuilder(service).build(current, sent, effect)
    allowed = FreeChatContextBuilder(service, allow_general_chat=True).build(current, sent, effect)
    assert blocked.reason == 'embedding_unavailable'
    assert allowed.reason is None and not allowed.provider_input.knowledge
    assert allowed.provider_input.user_text == sent.content


def test_ollama_rejects_remote_server_urls():
    for url in ('https://ollama.com', 'http://example.com:11434',
                'http://127.0.0.1:11434/other'):
        try:
            OllamaProvider(base_url=url, model='qwen2.5:3b')
        except ValueError:
            continue
        raise AssertionError(f'Remote or non-root Ollama URL accepted: {url}')
