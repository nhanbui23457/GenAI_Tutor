"""Atomic-copy fake store. This is NOT persistence, SQL locking or a DB migration."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from threading import RLock
from typing import Callable, Protocol, TypeVar
from uuid import UUID

from .domain import FixturePolicy, LearningState, TutorError
from .reducer import Effect
from .responses import MockMessage, TerminalResult
from .schemas import TutorRequest

T = TypeVar('T')


class InjectedCrash(RuntimeError):
    """Before commit simulates rollback; after commit simulates a lost acknowledgement."""


@dataclass
class FakeClock:
    now: float = 1_800_000_000.0

    def advance(self, seconds: float) -> None:
        if seconds < 0:
            raise ValueError('Clock cannot move backwards')
        self.now += seconds


@dataclass
class Event:
    request: TutorRequest
    fingerprint: str
    snapshot: LearningState
    policy: FixturePolicy
    accepted_version: int
    deadline: float
    user_id: UUID
    assistant_id: UUID
    attempt_id: UUID
    status: str = 'queued'
    token: UUID | None = None
    lease_until: float | None = None
    provider_started_at: float | None = None
    prepared_effect: Effect | None = None
    result: TerminalResult | None = None
    error_code: str | None = None


@dataclass
class SessionRecord:
    state: LearningState
    policy: FixturePolicy
    events: dict[UUID, Event] = field(default_factory=dict)
    messages: list[MockMessage] = field(default_factory=list)
    active_owner: bool = True
    catalog_valid: bool = True


class EventStore(Protocol):
    def read(self, session_id: UUID) -> SessionRecord: ...
    def transaction(self, session_id: UUID, stage: str, operation: Callable[[SessionRecord], T]) -> T: ...


class InMemoryStore:
    def __init__(self):
        self._records: dict[UUID, SessionRecord] = {}
        self._lock = RLock()
        self._faults: set[str] = set()

    def add_fixture(self, state: LearningState, policy: FixturePolicy) -> None:
        with self._lock:
            if state.session_id in self._records:
                raise TutorError('session_exists')
            self._records[state.session_id] = SessionRecord(deepcopy(state), deepcopy(policy))

    def arm_fault(self, point: str) -> None:
        with self._lock:
            self._faults.add(point)

    def _fault(self, point: str) -> None:
        if point in self._faults:
            self._faults.remove(point)
            raise InjectedCrash(point)

    def read(self, session_id: UUID) -> SessionRecord:
        with self._lock:
            if session_id not in self._records:
                raise TutorError('not_found', 404)
            return deepcopy(self._records[session_id])

    def transaction(self, session_id: UUID, stage: str, operation: Callable[[SessionRecord], T]) -> T:
        with self._lock:
            if session_id not in self._records:
                raise TutorError('not_found', 404)
            candidate = deepcopy(self._records[session_id])
            result = operation(candidate)
            self._fault(stage + '.before_commit')
            self._records[session_id] = candidate
            self._fault(stage + '.after_commit')
            return deepcopy(result)
