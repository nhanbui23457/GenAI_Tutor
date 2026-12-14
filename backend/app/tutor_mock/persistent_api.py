"""Opt-in week6.v1 API: Week 4 auth/session + B5 PostgreSQL.

Fake by default; the existing Gemini factory requires explicit provider configuration.
Practice has no default catalog/policy authority and fails closed until supplied.
"""
from contextlib import contextmanager
from hashlib import sha256
import json
import time
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, Query, Response
from fastapi.responses import JSONResponse
from psycopg.rows import dict_row
from pydantic import ValidationError

from app.api.dependencies import CurrentStudent
from app.db.client import get_connection
from app.services.session_service import create_session
from app.services.session_service import list_sessions as list_owned_sessions
from app.schemas.session import Page, SessionView

from .domain import FixturePolicy, LearningState, TutorError, validate_plan
from .orchestration import MockOrchestrator
from .postgres_store import PostgresStore
from .gemini_provider import create_provider
from .responses import Acceptance, MockMessage, ReplayResult
from .lesson_bindings import configured_context
from .approved_practice import configured_practice_catalog
from .schemas import Scope, TutorRequest, TutorSessionCreate, TutorStateView

PREFIX = '/api/v1/week6/sessions'
router = APIRouter(prefix=PREFIX, tags=['week6-tutor'])


class FreeChatCreate(TutorSessionCreate):
    mode: Literal['free_chat']
    current_lesson_id: None = None


class CurriculumCreate(TutorSessionCreate):
    mode: Literal['lesson', 'practice']


class FreeChatAction(TutorRequest):
    action: Literal['chat', 'set_context']


class WallClock:
    @property
    def now(self):
        return time.time()


class FreeChatService:
    def __init__(self, *, context=None, practice_catalog=None):
        # A trusted server-side port, never a request field. No product catalog is
        # supplied by default; fixtures can exercise persistence without approval.
        self.practice_catalog = practice_catalog if practice_catalog is not None else configured_practice_catalog()
        self.store = PostgresStore(catalog_loader=self.practice_catalog.load if self.practice_catalog else None)
        self.orchestrator = MockOrchestrator(self.store, WallClock(), create_provider(curriculum_modes=True),
            context if context is not None else configured_context(), practice_ai=False)

    def get_state(self, sid: UUID, owner: UUID):
        view = self.orchestrator.get_state(sid, owner)
        if view.mode == 'free_chat' and view.context.lesson_id is not None:
            raise TutorError('mode_not_enabled', 422)
        return view

    def get_messages(self, sid: UUID, owner: UUID):
        view = self.get_state(sid, owner)
        if view.mode != 'free_chat':
            raise TutorError('mode_not_enabled', 422)
        return self.orchestrator.get_history(sid, owner)

    def create(self, owner: UUID, body: TutorSessionCreate):
        body = TutorSessionCreate.model_validate(body.model_dump())
        if body.mode == 'free_chat':
            FreeChatCreate.model_validate(body.model_dump())
        key = sha256(f'{owner}:{body.tutor_config.client_session_id}'.encode()).hexdigest()
        fingerprint_body = body.model_dump(mode='json')
        selection = fingerprint_body['tutor_config']['context']
        if selection is not None and selection.get('lesson_code') is None:
            # Preserve creation fingerprints issued before lesson selection existed.
            selection.pop('lesson_code', None)
        digest = sha256(json.dumps(fingerprint_body, sort_keys=True,
            ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
        selected = body.tutor_config.context
        scope = Scope(**selected.model_dump()) if selected else Scope()
        with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute("SET LOCAL lock_timeout = '5s'")
            cursor.execute("SET LOCAL statement_timeout = '15s'")
            # Serialize creation across workers; no process-local idempotency cache.
            cursor.execute('SELECT is_active FROM public.students WHERE id=%s FOR UPDATE', (owner,))
            student = cursor.fetchone()
            if student is None or not student['is_active']:
                raise TutorError('inactive_account', 401)
            cursor.execute("""SELECT t.session_id, t.creation_fingerprint
                FROM public.session_tutor_state t JOIN public.learning_sessions s ON s.id=t.session_id
                WHERE t.creation_key=%s AND s.student_id=%s""", (key,owner))
            existing = cursor.fetchone()
            if existing:
                if existing['creation_fingerprint'] != digest:
                    raise TutorError('idempotency_conflict')
                sid, created = existing['session_id'], False
            else:
                if body.current_lesson_id is not None:
                    cursor.execute("""SELECT l.id, te.grade_level, te.subject_code, bs.code AS series_code
                        FROM public.lessons l
                        JOIN public.curriculum_topics ct ON ct.id=l.curriculum_topic_id
                        JOIN public.textbook_editions te ON te.id=ct.textbook_edition_id
                        JOIN public.book_series bs ON bs.id=te.book_series_id
                        WHERE l.id=%s FOR SHARE OF l, ct, te, bs""", (body.current_lesson_id,))
                    lesson = cursor.fetchone()
                    if lesson is None:
                        raise TutorError('lesson_not_found', 404)
                    if lesson['subject_code'] != 'TIN_HOC':
                        raise TutorError('lesson_scope_not_supported', 422)
                    try:
                        scope = Scope(lesson_id=lesson['id'], grade_level=lesson['grade_level'],
                                      series_code=lesson['series_code'])
                    except ValidationError as exc:
                        raise TutorError('lesson_scope_not_supported', 422) from exc
                if body.mode == 'practice' and self.practice_catalog is None:
                    raise TutorError('practice_content_not_approved', 503)
                parent = create_session(owner, body.mode, body.current_lesson_id, body.title, connection=connection)
                sid, created = parent['id'], True
                plan, policy = (), FixturePolicy()
                if body.mode == 'practice':
                    # The port must assign approved rows using this transaction,
                    # and resolve the same immutable plan after service recreation.
                    plan, policy = self.practice_catalog.initialize(cursor, sid, scope)
                current = LearningState(session_id=sid, owner_id=owner, mode=body.mode, context=scope, plan=plan)
                if body.mode == 'practice':
                    validate_plan(current)
                @contextmanager
                def shared_connection():
                    yield connection
                PostgresStore(shared_connection, catalog_loader=self.store.catalog_loader).initialize(current, policy,
                    body.tutor_config.client_session_id, creation_fingerprint=digest)
        return self.get_state(sid, owner), created

    def send(self, sid: UUID, owner: UUID, body: TutorRequest):
        body = TutorRequest.model_validate(body.model_dump(exclude_unset=True))
        current = self.get_state(sid, owner)
        if current.mode == 'free_chat' and body.action not in {'chat', 'set_context'}:
            raise TutorError('action_wrong_mode', 422)
        accepted = self.orchestrator.accept(sid, owner, body)
        if isinstance(accepted, ReplayResult):
            return accepted, 200
        if accepted.event.replayed:
            # Ownership and the exact fingerprint were checked by accept before recovery.
            self.orchestrator.recover(sid, body.client_event_id)
            accepted = self.orchestrator.accept(sid, owner, body)
            if isinstance(accepted, ReplayResult):
                return accepted, 200
            if accepted.event.status != 'queued':
                return accepted, 202  # An unexpired worker still owns the lease.
        try:
            # claim is transactional: only one caller can dispatch an unstarted event.
            completed = self.orchestrator.run(self.orchestrator.claim(sid, body.client_event_id))
        except TutorError as exc:
            if exc.code not in {'event_not_claimable', 'stale_worker'}:
                raise
            # A competing worker won, or this worker returned after its lease expired.
            # Never rerun the provider here; recover/replay the persisted outcome only.
            self.orchestrator.recover(sid, body.client_event_id)
            latest = self.orchestrator.accept(sid, owner, body)
            return latest, 200 if isinstance(latest, ReplayResult) else 202
        event = completed.event.model_copy(update={'replayed': accepted.event.replayed})
        return ReplayResult(**completed.result.model_dump(), event=event), 200


def get_week6_service() -> FreeChatService:
    # New service instances read the same DB; no in-memory session/event registry.
    return FreeChatService()


Service = Annotated[FreeChatService, Depends(get_week6_service)]


@router.get('', response_model=Page[SessionView])
def list_conversations(student: CurrentStudent, limit: int = Query(20, ge=1, le=100),
                       cursor: str | None = Query(None, max_length=512)):
    return list_owned_sessions(student['id'], limit, cursor, week6_free_chat=True)


@router.post('', response_model=TutorStateView, status_code=201)
def create(body: FreeChatCreate | CurriculumCreate, student: CurrentStudent, service: Service, response: Response):
    result, created = service.create(student['id'], body)
    response.status_code = 201 if created else 200
    return result


@router.get('/{session_id}', response_model=TutorStateView)
def detail(session_id: UUID, student: CurrentStudent, service: Service):
    return service.get_state(session_id, student['id'])


@router.get('/{session_id}/messages', response_model=list[MockMessage])
def messages(session_id: UUID, student: CurrentStudent, response: Response, service: Service):
    response.headers['Cache-Control'] = 'no-store'
    return service.get_messages(session_id, student['id'])


@router.post('/{session_id}/events', response_model=ReplayResult | Acceptance)
def send(session_id: UUID, body: TutorRequest, student: CurrentStudent, service: Service, response: Response):
    result, response.status_code = service.send(session_id, student['id'], body)
    return result


def install(app: FastAPI):
    @app.exception_handler(TutorError)
    async def tutor_error(_request, exc):
        return JSONResponse(status_code=exc.status,
            content={'detail': {'code': exc.code, 'message': exc.code}},
            headers={'Cache-Control': 'no-store'})
    app.include_router(router)
