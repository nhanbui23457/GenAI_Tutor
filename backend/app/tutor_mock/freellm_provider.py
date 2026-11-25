"""Explicit local FreeLLMAPI transport; shared prompt and disclosure contracts."""
import json
from time import monotonic
from urllib.parse import urlsplit

import httpx

from .gemini_provider import (
    _check_curriculum_input, _curriculum_payload,
    _curriculum_system_instruction, _free_chat_system_instruction,
)
from .provider import ProviderFailure, ProviderInput, ProviderOutput


class FreeLLMProvider:
    generator = 'freellmapi'

    def __init__(self, *, base_url, api_key, model, client_factory=None, curriculum_modes=False):
        self.base_url = base_url.rstrip('/')
        self.api_key, self.model = api_key.strip(), model.strip()
        self.client_factory = client_factory or httpx.Client
        self.curriculum_modes = curriculum_modes
        url = urlsplit(self.base_url)
        # This integration talks only to the explicitly installed local gateway.
        if (url.scheme != 'http' or url.hostname not in {'127.0.0.1', 'localhost', '::1'}
                or url.username or url.password or url.query or url.fragment or url.path != '/v1'):
            raise ValueError('FreeLLMAPI requires a local HTTP /v1 gateway')

    def generate(self, context: ProviderInput) -> str:
        context = ProviderInput.model_validate(context.model_dump())
        if context.mode == 'free_chat':
            if context.action != 'chat':
                raise ProviderFailure('provider_mode_disabled')
        elif not self.curriculum_modes:
            raise ProviderFailure('provider_mode_disabled')
        else:
            _check_curriculum_input(context)
        if not self.api_key or not self.model:
            raise ProviderFailure('provider_not_configured')
        instruction = (_free_chat_system_instruction() if context.mode == 'free_chat'
                       else _curriculum_system_instruction(context.mode))
        # Some free routes reject response_format entirely. Supply the exact
        # schema as instructions; provider.generate still validates every output
        # locally and fails closed on extra fields, unknown citations or leakage.
        instruction += ('\nReturn ONLY one JSON object matching this schema, with no Markdown fences: '
                        + json.dumps(ProviderOutput.model_json_schema(), ensure_ascii=False))
        payload = context.model_dump(mode='json', include={
            'prompt_provenance', 'mode', 'action', 'scope', 'user_text', 'knowledge', 'history'})
        payload['prompt_provenance'] = 'nhan_socratic_' + context.mode
        if context.mode != 'free_chat':
            payload.update(_curriculum_payload(context))
        started = monotonic()
        try:
            with self.client_factory(timeout=httpx.Timeout(15.0, connect=5.0),
                                     follow_redirects=False, trust_env=False) as client:
                response = client.post(self.base_url + '/chat/completions',
                    headers={'Authorization': 'Bearer ' + self.api_key},
                    json={'model': self.model, 'stream': False, 'max_tokens': 2048,
                        'messages': [{'role': 'system', 'content': instruction},
                                     {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False)}]})
            if monotonic() - started > 15:
                raise ProviderFailure('provider_timeout')
            if response.status_code in {402, 429}:
                raise ProviderFailure('provider_quota')
            if response.status_code in {401, 403}:
                raise ProviderFailure('provider_not_configured')
            if response.status_code in {408, 504}:
                raise ProviderFailure('provider_timeout')
            if not response.is_success:
                raise ProviderFailure('provider_unavailable')
            if len(response.content) > 131072:
                raise ProviderFailure('provider_invalid_output')
            content = response.json()['choices'][0]['message']['content']
            if not isinstance(content, str) or not content.strip():
                raise ProviderFailure('provider_invalid_output')
            return content
        except httpx.TimeoutException:
            raise ProviderFailure('provider_timeout') from None
        except httpx.HTTPError:
            raise ProviderFailure('provider_unavailable') from None
        except (ValueError, KeyError, IndexError, TypeError):
            raise ProviderFailure('provider_invalid_output') from None
