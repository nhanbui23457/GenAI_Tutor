"""Approved Nhan prompts at the SDK boundary; client double, no network/DB."""
import json
from pathlib import Path

import pytest

from app.tutor_mock import gemini_provider as module
from app.tutor_mock.gemini_provider import create_provider
from app.tutor_mock.provider import FakeGeminiProvider, ProviderOutput, generate
from test_b7 import ClientDouble, Factory, context, output, response, settings

ROOT = Path(__file__).resolve().parents[4]
APPROVED = (
    ROOT/'data_pipeline/Prompt_Socratic/prompt_socratic_tq.md',
    ROOT/'data_pipeline/Prompt_Socratic/ai_chatbot.md',
)


def test_both_approved_files_are_sent_verbatim_in_system_instruction(monkeypatch, tmp_path):
    general, free_chat = [p.read_bytes().decode('utf-8') for p in APPROVED]
    monkeypatch.chdir(tmp_path)  # The runtime must not depend on the server's working directory.
    factory = Factory()
    supplied = context()
    result = generate(create_provider(settings(), client_factory=factory), supplied)
    assert result.generator == 'gemini' and not result.is_fallback
    config = factory.client.calls[0]['config']
    assert config.system_instruction == general + '\n\n' + free_chat + '\n\n' + module.FREE_CHAT_TRANSPORT_INSTRUCTIONS
    assert config.system_instruction.count(general) == config.system_instruction.count(free_chat) == 1
    assert config.response_json_schema == ProviderOutput.model_json_schema()
    payload = json.loads(factory.client.calls[0]['contents'])
    assert payload['prompt_provenance'] == 'nhan_socratic_free_chat'
    assert supplied.prompt_provenance == 'not_nhan_runtime'  # Mock DTO unchanged; transport owns provenance.
    assert set(payload) == {'prompt_provenance', 'mode', 'action', 'scope', 'user_text', 'knowledge', 'history'}
    assert payload['scope']['lesson_id'] is None and payload['knowledge'] == []
    assert not {'system_state', 'step', 'answer_key', 'rubric', 'solution', 'is_correct'} & payload.keys()
    assert factory.client.closed


@pytest.mark.parametrize('index', [0, 1])
@pytest.mark.parametrize('problem', ['missing', 'invalid_utf8', 'empty'])
def test_unreadable_or_empty_prompt_falls_back_without_client(monkeypatch, index, problem):
    original = Path.read_bytes
    def read(path):
        if path == APPROVED[index]:
            if problem == 'missing':
                raise FileNotFoundError('PRIVATE_DEPLOYMENT_PATH')
            return b'\xff' if problem == 'invalid_utf8' else b' \r\n '
        return original(path)
    monkeypatch.setattr(Path, 'read_bytes', read)
    factory = Factory()
    result = generate(create_provider(settings(), client_factory=factory), context())
    assert result.generator == 'backend' and result.reason == 'provider_not_configured'
    assert not factory.calls and not factory.client.calls
    assert 'PRIVATE_' not in repr(result)


def test_fake_provider_does_not_read_approved_prompts(monkeypatch):
    def deny(path):
        raise AssertionError('Fake must not load runtime prompt files')
    monkeypatch.setattr(Path, 'read_bytes', deny)
    factory = Factory()
    provider = create_provider(settings(tutor_provider='fake'), client_factory=factory)
    assert isinstance(provider, FakeGeminiProvider)
    assert generate(provider, context()).generator == 'mock'
    assert not factory.calls


def test_approved_prompt_does_not_allow_model_permission_fields():
    factory = Factory(ClientDouble(result=response(output(show_answer=True))))
    result = generate(create_provider(settings(), client_factory=factory), context())
    assert result.generator == 'backend' and result.reason == 'provider_invalid_output'
    assert APPROVED[1].read_bytes().decode('utf-8') in factory.client.calls[0]['config'].system_instruction
    assert factory.client.closed and len(factory.client.calls) == 1
