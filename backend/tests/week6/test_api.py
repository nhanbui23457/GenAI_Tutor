"""B6 HTTP contract tests; ASGI transport only, with the existing no-network guard."""
from contextlib import contextmanager
from uuid import UUID, uuid4
import socket

import pytest
from anyio.from_thread import start_blocking_portal
from httpx import ASGITransport, AsyncClient

from app.tutor_mock.api import PREFIX, create_mock_app, mock_owner
from app.tutor_mock.responses import ReplayResult
from app.tutor_mock.schemas import TutorRequest, TutorStateView
from fixtures import LESSON, OWNER, state
from test_b3 import builder, hit


def session_body(mode='free_chat'):
    result = {'mode': mode, 'tutor_config': {'contract_version': 'week6.v1',
                                          'client_session_id': str(uuid4())}}
    if mode == 'free_chat':
        result['tutor_config']['context'] = {'grade_level': 3, 'series_code': 'CD'}
    else:
        result['current_lesson_id'] = str(LESSON)
    return result


def chat_body(version=0):
    return {'contract_version': 'week6.v1', 'client_event_id': str(uuid4()),
            'expected_state_version': version, 'action': 'chat', 'content': 'Explain this fixture.'}


@pytest.fixture(scope='module')
def asgi_client():
    # Windows asyncio creates an internal wakeup socketpair at loop startup.
    # Start the loop before the function-scoped no_network guard. Every ASGI
    # request still runs under that unchanged guard; no HTTP socket is opened.
    with start_blocking_portal() as portal:
        @contextmanager
        def client_for(app):
            class Client:
                def request(self, method, path, **kwargs):
                    async def send():
                        async with AsyncClient(transport=ASGITransport(app=app),
                                               base_url='http://mock.test') as client:
                            return await client.request(method, path, **kwargs)
                    return portal.call(send)

                def post(self, path, **kwargs):
                    return self.request('POST', path, **kwargs)

                def get(self, path, **kwargs):
                    return self.request('GET', path, **kwargs)
            yield Client()
        yield client_for


@pytest.fixture
def api(asgi_client):
    app = create_mock_app(builder([hit()]), lesson_fixtures={LESSON: state()})
    principal = [OWNER]
    app.dependency_overrides[mock_owner] = lambda: principal[0]
    with asgi_client(app) as client:
        yield client, app.state.tutor_mock, principal


def create(client, mode='free_chat'):
    response = client.post(PREFIX, json=session_body(mode))
    assert response.status_code == 201, response.text
    TutorStateView.model_validate(response.json())
    return response.json()['session_id']


def test_free_chat_create_send_and_replay(api):
    client, service, _ = api
    sid = create(client)
    body = chat_body()
    response = client.post(f'{PREFIX}/{sid}/events', json=body)
    assert response.status_code == 200, response.text
    result = ReplayResult.model_validate(response.json())
    assert result.event.status == 'completed' and not result.event.replayed
    assert result.reply_mode == 'mock' and result.state_after.state_version == 2
    assert [m.role for m in result.messages] == ['user', 'assistant']
    assert result.messages[-1].is_demo and result.messages[-1].tutor.generator == 'mock'
    assert result.messages[-1].tutor.mode == 'free_chat'
    assert service.provider.calls == 1
    assert service.store.read(UUID(sid)).state.owner_id == OWNER
    replay = client.post(f'{PREFIX}/{sid}/events', json=body)
    assert replay.status_code == 200 and replay.json()['event']['replayed']
    assert replay.json()['messages'] == response.json()['messages']
    assert len(service.get_history(UUID(sid), OWNER)) == 2 and service.provider.calls == 1
    for private in ('owner_id', 'answer_key', 'grading_rubric', 'lease_until', 'provider_started_at'):
        assert private not in response.text


@pytest.mark.parametrize('target', ['other_owner', 'unknown_session'])
def test_owner_check_hides_session_and_does_not_write(api, target):
    client, service, principal = api
    sid = create(client)
    before = service.store.read(UUID(sid))
    if target == 'other_owner':
        principal[0] = uuid4()
    path_id = sid if target == 'other_owner' else str(uuid4())
    response = client.post(f'{PREFIX}/{path_id}/events', json=chat_body(),
                           headers={'X-Owner-ID': str(OWNER)})
    assert response.status_code == 404 and response.json()['detail']['code'] == 'not_found'
    assert service.store.read(UUID(sid)) == before and service.provider.calls == 0


@pytest.mark.parametrize('endpoint', ['create', 'event'])
def test_identity_is_required_and_headers_do_not_authenticate(endpoint, asgi_client):
    app = create_mock_app(builder([hit()]))
    with asgi_client(app) as client:
        path = PREFIX if endpoint == 'create' else f'{PREFIX}/{uuid4()}/events'
        body = session_body() if endpoint == 'create' else chat_body()
        response = client.post(path, json=body,
            headers={'Authorization': 'Bearer fake', 'X-Owner-ID': str(OWNER)})
    assert response.status_code == 401
    assert response.json()['detail']['code'] == 'mock_authentication_required'
    assert app.state.tutor_mock.provider.calls == 0


@pytest.mark.parametrize('case', ['contract', 'client_id', 'grade', 'mode', 'extra_owner', 'lesson_id'])
def test_invalid_session_requests_are_422(api, case):
    client, service, _ = api
    body = session_body()
    if case == 'contract':
        body['tutor_config']['contract_version'] = 'week4'
    elif case == 'client_id':
        body['tutor_config']['client_session_id'] = 'not-a-uuid'
    elif case == 'grade':
        body['tutor_config']['context']['grade_level'] = 6
    elif case == 'mode':
        body['mode'] = 'quiz'
    elif case == 'extra_owner':
        body['owner_id'] = str(uuid4())
    else:
        body['mode'] = 'lesson'
        body['tutor_config'].pop('context')
    response = client.post(PREFIX, json=body)
    assert response.status_code == 422 and service.provider.calls == 0


@pytest.mark.parametrize('case', ['missing_content', 'blank_content', 'missing_event', 'bad_version',
                                 'extra_field', 'bad_contract', 'bad_action', 'bad_session_id'])
def test_invalid_actions_are_422_without_side_effects(api, case):
    client, service, _ = api
    sid = create(client)
    before = service.store.read(UUID(sid))
    body = chat_body()
    if case == 'missing_content':
        body.pop('content')
    elif case == 'blank_content':
        body['content'] = '   '
    elif case == 'missing_event':
        body.pop('client_event_id')
    elif case == 'bad_version':
        body['expected_state_version'] = True
    elif case == 'extra_field':
        body['show_answer'] = True
    elif case == 'bad_contract':
        body['contract_version'] = 'week7'
    elif case == 'bad_action':
        body['action'] = 'invented'
    path_id = 'bad-id' if case == 'bad_session_id' else sid
    response = client.post(f'{PREFIX}/{path_id}/events', json=body)
    assert response.status_code == 422
    assert service.store.read(UUID(sid)) == before and service.provider.calls == 0


def test_state_and_idempotency_errors_are_409(api):
    client, service, _ = api
    sid = create(client)
    body = chat_body()
    assert client.post(f'{PREFIX}/{sid}/events', json=body).status_code == 200
    before = service.store.read(UUID(sid))
    cases = [(chat_body(), 'stale_state'),
             ({**body, 'content': 'Changed content'}, 'idempotency_conflict'),
             ({'contract_version': 'week6.v1', 'client_event_id': str(uuid4()),
               'expected_state_version': 2, 'action': 'observe'}, 'action_wrong_mode')]
    for bad, code in cases:
        response = client.post(f'{PREFIX}/{sid}/events', json=bad)
        assert response.status_code == 409 and response.json()['detail']['code'] == code
        assert service.store.read(UUID(sid)) == before
    assert service.provider.calls == 1


def test_session_creation_replay_conflict_and_owner_scoping(api):
    client, service, principal = api
    body = session_body()
    original = client.post(PREFIX, json=body)
    replay = client.post(PREFIX, json=body)
    assert original.status_code == 201 and replay.status_code == 200
    assert original.json() == replay.json()
    conflict = client.post(PREFIX, json={**body, 'title': 'Different title'})
    assert conflict.status_code == 409 and conflict.json()['detail']['code'] == 'idempotency_conflict'
    principal[0] = uuid4()
    other = client.post(PREFIX, json=body)
    assert other.status_code == 201 and other.json()['session_id'] != original.json()['session_id']
    assert service.store.read(UUID(other.json()['session_id'])).state.owner_id == principal[0]


@pytest.mark.parametrize('mode,action', [('lesson', 'observe'), ('practice', 'practice_start')])
def test_lesson_and_practice_use_explicit_synthetic_catalog(api, mode, action):
    client, service, _ = api
    sid = create(client, mode)
    body = {'contract_version': 'week6.v1', 'client_event_id': str(uuid4()),
            'expected_state_version': 0, 'action': action}
    response = client.post(f'{PREFIX}/{sid}/events', json=body)
    assert response.status_code == 200 and response.json()['event']['status'] == 'completed'
    result = ReplayResult.model_validate(response.json())
    assert result.state_after.mode == mode
    assert service.provider.calls == (1 if mode == 'lesson' else 0)
    if mode == 'practice':
        assert result.state_after.learning.current_question is not None
        assert result.state_after.learning.solution_display is None
        assert not result.state_after.learning.show_answer
        assert 'PRIVATE_' not in response.text and 'answer_key' not in response.text


@pytest.mark.parametrize('mode', ['lesson', 'practice'])
def test_missing_catalog_does_not_invent_product_data(mode, asgi_client):
    app = create_mock_app(builder())
    app.dependency_overrides[mock_owner] = lambda: OWNER
    with asgi_client(app) as client:
        response = client.post(PREFIX, json=session_body(mode))
    assert response.status_code == 404 and response.json()['detail']['code'] == 'lesson_fixture_not_found'


def test_pending_replay_is_202_and_does_not_dispatch_again(api):
    client, service, _ = api
    sid = create(client)
    body = chat_body()
    service.accept(UUID(sid), OWNER, TutorRequest.model_validate(body))
    before = service.store.read(UUID(sid))
    response = client.post(f'{PREFIX}/{sid}/events', json=body)
    assert response.status_code == 202 and response.json()['event']['replayed']
    assert response.json()['event']['status'] == 'queued'
    assert service.store.read(UUID(sid)) == before and service.provider.calls == 0


def test_missing_context_is_a_safe_fallback(api):
    client, service, _ = api
    body = session_body()
    body['tutor_config'].pop('context')
    created = client.post(PREFIX, json=body)
    sid = created.json()['session_id']
    result = client.post(f'{PREFIX}/{sid}/events', json=chat_body())
    assert result.status_code == 200
    assert result.json()['reply_mode'] == 'fallback'
    assert result.json()['messages'][-1]['tutor']['reason_code'] == 'insufficient_context'
    assert service.provider.calls == 0


def test_app_isolation_and_no_week4_routes(api, asgi_client):
    client, _, _ = api
    body = session_body()
    sid = client.post(PREFIX, json=body).json()['session_id']
    app2 = create_mock_app(builder())
    app2.dependency_overrides[mock_owner] = lambda: OWNER
    with asgi_client(app2) as other:
        assert other.post(f'{PREFIX}/{sid}/events', json=chat_body()).status_code == 404
    assert client.post('/api/v1/learning-sessions', json={'mode': 'free_chat'}).status_code == 404
    paths = client.get('/openapi.json').json()['paths']
    assert set(paths) == {PREFIX, PREFIX + '/{session_id}/events'}


def test_asgi_handler_is_still_subject_to_no_network_guard(asgi_client):
    app = create_mock_app(builder())

    @app.get('/test-network-guard')
    def probe():
        socket.create_connection(('127.0.0.1', 9))

    with asgi_client(app) as client:
        with pytest.raises(AssertionError, match='must not open network connections'):
            client.get('/test-network-guard')
