import pytest

from app.tutor_mock.provider import (Evidence, FakeGeminiProvider, ProviderInput,
                                     ProviderOutput, generate)
from app.tutor_mock.schemas import Scope


def context(**kwargs):
    return ProviderInput(mode='lesson', action='observe', scope=Scope(grade_level=3), **kwargs)


@pytest.mark.parametrize('scenario,reason', [
    ('success', None), ('timeout', 'provider_timeout'), ('quota', 'provider_quota'),
    ('blocked', 'provider_blocked'), ('invalid_output', 'provider_invalid_output'),
    ('extra_fields', 'provider_invalid_output'), ('unknown_evidence', 'provider_invalid_output'),
    ('fallback', 'provider_unavailable')])
def test_provider_scenarios_no_network_no_retry(scenario, reason):
    fake = FakeGeminiProvider(scenario)
    result = generate(fake, context())
    assert result.reason == reason and fake.calls == 1
    assert result.generator == ('mock' if reason is None else 'backend')
    assert result.output.text_display and result.output.tts_text
    assert context().prompt_provenance == 'not_nhan_runtime'


def test_fallback_delivers_only_backend_supplied_hint():
    result = generate(FakeGeminiProvider('timeout'), context(hint_text='Quan sát biểu tượng.'))
    assert result.delivered and result.output.text_display == 'Quan sát biểu tượng.'
    result = generate(FakeGeminiProvider('timeout'), context())
    assert not result.delivered


@pytest.mark.parametrize('field', ['text_display', 'tts_text'])
def test_both_text_and_tts_validate_hidden_content(field):
    raw = ProviderOutput(text_display='Được.', tts_text='Được.', emotion='neutral', used_evidence_ids=[])
    raw = raw.model_copy(update={field: 'PRIVATE_SOLUTION_MARKER'})
    result = generate(FakeGeminiProvider(raw_output=raw.model_dump_json()), context(), ('PRIVATE_SOLUTION_MARKER',))
    assert result.reason == 'provider_invalid_output'
    assert 'PRIVATE_' not in result.output.model_dump_json()


def test_only_provided_evidence_passes():
    result = generate(FakeGeminiProvider(), context(knowledge=[Evidence(chunk_id='k1', text='Kiến thức fixture')]))
    assert result.output.used_evidence_ids == ['k1']
