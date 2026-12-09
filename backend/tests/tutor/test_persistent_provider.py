"""Persistent Week 6 API provider selection; no DB connection or network."""
import pytest
from google import genai

from app.core.config import get_settings
from app.tutor_mock.persistent_api import FreeChatService
from app.tutor_mock.provider import FakeGeminiProvider, generate
from app.tutor_mock.gemini_provider import GeminiProvider
from test_b7 import Factory, TEST_KEY, TEST_MODEL, context


@pytest.fixture(autouse=True)
def config(monkeypatch):
    monkeypatch.delenv('TUTOR_PROVIDER', raising=False)
    monkeypatch.setenv('GEMINI_API_KEY', TEST_KEY)
    monkeypatch.setenv('GEMINI_MODEL', TEST_MODEL)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.parametrize('selected', [None, 'fake', 'gemini'])
def test_api_service_uses_configured_provider_without_eager_client(monkeypatch, selected):
    if selected:
        monkeypatch.setenv('TUTOR_PROVIDER', selected)
    factory = Factory()
    monkeypatch.setattr(genai, 'Client', factory)
    provider = FreeChatService().orchestrator.provider
    assert isinstance(provider, GeminiProvider if selected == 'gemini' else FakeGeminiProvider)
    assert factory.calls == []
    result = generate(provider, context())
    assert result.generator == ('gemini' if selected == 'gemini' else 'mock')
    assert not result.is_fallback
    assert len(factory.client.calls) == int(selected == 'gemini')


@pytest.mark.parametrize('missing', ['GEMINI_API_KEY', 'GEMINI_MODEL'])
def test_api_gemini_missing_config_does_not_create_client(monkeypatch, missing):
    monkeypatch.setenv('TUTOR_PROVIDER', 'gemini')
    monkeypatch.setenv(missing, '  ')
    factory = Factory()
    monkeypatch.setattr(genai, 'Client', factory)
    result = generate(FreeChatService().orchestrator.provider, context())
    assert result.reason == 'provider_not_configured' and result.generator == 'backend'
    assert not factory.calls


def test_unknown_provider_configuration_is_rejected(monkeypatch):
    monkeypatch.setenv('TUTOR_PROVIDER', 'typo')
    with pytest.raises(ValueError, match='TUTOR_PROVIDER must be fake, gemini, freellmapi or ollama'):
        FreeChatService()
