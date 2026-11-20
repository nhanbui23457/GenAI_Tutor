"""Standalone week6.v1 mock API; never mounted by app.main.

Explicit factory only: fresh in-memory store, fake clock, fake-by-default provider, synthetic lesson
fixtures and test-only D01/D02 policy. Identity must be supplied by a trusted test
dependency override; request headers/body are not authentication. Session creation
returns TutorStateView, not the Week 4 history/title representation. No persistence.
B7 optionally enables Gemini for free_chat; other modes cannot dispatch Gemini.
"""
from copy import deepcopy
from threading import RLock
from typing import Annotated, Mapping
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .context import ContextBuilder
from .retrieval_context import FreeChatContextBuilder
from .domain import FixturePolicy, LearningState, TutorError, validate_plan
from .orchestration import MockOrchestrator
from .gemini_provider import create_provider
from .responses import Acceptance, ReplayResult
from .schemas import Scope, TutorRequest, TutorSessionCreate, TutorStateView
from .store import FakeClock, InMemoryStore

PREFIX = '/api/v1/week6-mock/sessions'


def mock_owner() -> UUID:
    """Fail closed until a test harness injects its trusted principal."""
    raise TutorError('mock_authentication_required', 401)


Owner = Annotated[UUID, Depends(mock_owner)]


def create_mock_app(context: ContextBuilder | None = None, *,
                    lesson_fixtures: Mapping[UUID, LearningState] | None = None,
                    provider_settings=None, gemini_client_factory=None,
                    retrieval_service_factory=None) -> FastAPI:
    """Fixture templates supply only scope/plan; owner, ID and state start fresh."""
    if context is None:
        context = FreeChatContextBuilder(retrieval_service_factory)
    store = InMemoryStore()
    provider = create_provider(provider_settings, client_factory=gemini_client_factory)
    service = MockOrchestrator(store, FakeClock(), provider, context)
    policy = FixturePolicy()
    catalog = deepcopy(dict(lesson_fixtures or {}))
    sessions: dict[tuple[UUID, UUID], tuple[TutorSessionCreate, UUID]] = {}
    creation_lock = RLock()
    app = FastAPI(title='Week 6 mock contract API', version='week6.v1')
    app.state.tutor_mock = service

    @app.exception_handler(TutorError)
    async def tutor_error(_request: Request, exc: TutorError):
        return JSONResponse(status_code=exc.status,
            content={'detail': {'code': exc.code, 'message': exc.code}},
            headers={'Cache-Control': 'no-store'})

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, exc: RequestValidationError):
        errors = [{'loc': list(e['loc']), 'msg': e['msg'], 'type': e['type']} for e in exc.errors()]
        return JSONResponse(status_code=422, content={'detail': errors},
                            headers={'Cache-Control': 'no-store'})

    @app.post(PREFIX, response_model=TutorStateView, status_code=201)
    def create_session(body: TutorSessionCreate, owner: Owner, response: Response):
        response.headers['Cache-Control'] = 'no-store'
        key = (owner, body.tutor_config.client_session_id)
        with creation_lock:
            if key in sessions:
                original, sid = sessions[key]
                if original != body:
                    raise TutorError('idempotency_conflict')
                response.status_code = 200
                return service.get_state(sid, owner)
            selected = body.tutor_config.context
            scope = Scope(**selected.model_dump()) if selected else Scope()
            plan = ()
            if body.current_lesson_id is not None:
                template = catalog.get(body.current_lesson_id)
                if (template is None or template.context.lesson_id != body.current_lesson_id
                        or template.context.grade_level is None):
                    raise TutorError('lesson_fixture_not_found', 404)
                scope = template.context
                if selected and (selected.grade_level != scope.grade_level
                                 or selected.series_code != scope.series_code):
                    raise TutorError('context_conflicts_with_lesson')
                if body.mode == 'practice':
                    plan = template.plan
            state = LearningState(session_id=uuid4(), owner_id=owner, mode=body.mode,
                                  context=scope, plan=plan)
            if body.mode == 'practice':
                validate_plan(state)
            store.add_fixture(state, policy)
            sessions[key] = (body, state.session_id)
            return service.get_state(state.session_id, owner)

    @app.post(PREFIX + '/{session_id}/events', response_model=ReplayResult | Acceptance)
    def send_action(session_id: UUID, body: TutorRequest, owner: Owner, response: Response):
        response.headers['Cache-Control'] = 'no-store'
        # accept performs ownership, mode validation and deduplication before mutation.
        accepted = service.accept(session_id, owner, body)
        if isinstance(accepted, ReplayResult):
            return accepted
        if accepted.event.replayed:
            response.status_code = 202
            return accepted
        completed = service.run(service.claim(session_id, body.client_event_id))
        return ReplayResult(**completed.result.model_dump(), event=completed.event)

    return app
