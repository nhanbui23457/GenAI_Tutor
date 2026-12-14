"""Opt-in PostgreSQL EventStore for B5; no API registration or connection on import.

Uses the Week 4 connection context (commit/rollback/close). initialize() attaches
to an EXISTING owned learning_session; it never creates curriculum or exercises.
Practice requires an explicit trusted, immutable catalog resolver. The resolver
must return the pinned PrivateExercise tuple without network/DB I/O. No draft
catalog or product policy is invented here; B1-B4 still accept fixture policy only.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Callable
from uuid import UUID

from pydantic import BaseModel

from .domain import FixturePolicy, LearningState, QuestionState, TutorError
from .orchestration import fingerprint
from .reducer import reduce
from .responses import MockMessage, TerminalResult
from .schemas import LastAttempt, Scope, TutorRequest
from .store import Event, SessionRecord

ACTIVE = {'queued', 'running'}


def _default_connection():
    # Lazy import permits offline connection-double tests without psycopg installed.
    from app.db.client import get_connection
    return get_connection()


def _json(value):
    def encode(item):
        if isinstance(item, BaseModel):
            return item.model_dump(mode='json')
        if is_dataclass(item):
            return asdict(item)
        if isinstance(item, (UUID, datetime)):
            return str(item)
        raise TypeError(type(item).__name__)
    return json.dumps(value, default=encode, sort_keys=True, ensure_ascii=False,
                      separators=(',', ':'), allow_nan=False)


def _plain(value):
    return json.loads(_json(value))


def _digest(value):
    return sha256(_json(value).encode('utf-8')).hexdigest()


def _rows(cursor):
    # psycopg also invokes row_factory for commands without a result set (SET/INSERT).
    names = [column.name for column in cursor.description or ()]
    return lambda values: dict(zip(names, values, strict=True))


def _time(value):
    return datetime.fromtimestamp(value, timezone.utc) if value is not None else None


def _seconds(value):
    return value.timestamp() if value is not None else None


def _learning(state, *, historical=False):
    questions = []
    for question in state.questions:
        item = asdict(question)
        item.pop('attempts')
        if historical:
            item['attempt_count'] = len(question.attempts)
        questions.append(item)
    value = dict(context=state.context.model_dump(exclude={'lesson_id'}),
                 questions=questions, current_index=state.current_index, step=state.step,
                 hint_level=state.hint_level, last_hint_message_id=state.last_hint_message_id,
                 context_revision=state.context_revision,
                 last_context_message_id=state.last_context_message_id)
    if historical:
        # These values describe T0, not the current parent row.
        value.update(version=state.version, session_status=state.session_status,
                     lesson_id=state.context.lesson_id)
    return _plain(value)


def _restore(data, parent, plan, attempts, version, *, historical=False):
    data = deepcopy(data)
    lesson = data.pop('lesson_id') if historical else parent['current_lesson_id']
    status = data.pop('session_status') if historical else parent['status']
    version = data.pop('version') if historical else version
    questions = []
    for index, item in enumerate(data.pop('questions')):
        assignment = plan[index].public.session_exercise_id
        values = attempts.get(assignment, [])
        count = item.pop('attempt_count') if historical else len(values)
        if count > len(values):
            raise TutorError('stored_attempt_missing')
        if item['last_hint_message_id']:
            item['last_hint_message_id'] = UUID(item['last_hint_message_id'])
        questions.append(QuestionState(**item, attempts=deepcopy(values[:count])))
    for key in ('last_hint_message_id', 'last_context_message_id'):
        if data[key]:
            data[key] = UUID(data[key])
    context = Scope(**data.pop('context'), lesson_id=lesson)
    return LearningState(session_id=parent['id'], owner_id=parent['student_id'],
                         mode=parent['mode'], session_status=status, version=version,
                         context=context, plan=plan, questions=questions, **data)


class PostgresStore:
    def __init__(self, connect: Callable = _default_connection, *, catalog_loader=None):
        self.connect = connect
        self.catalog_loader = catalog_loader

    @staticmethod
    def _parent(cursor, sid, *, lock):
        cursor.execute(
            """/* b5:parent */ SELECT s.*, st.is_active AS active_owner
               FROM public.learning_sessions s JOIN public.students st ON st.id = s.student_id
               WHERE s.id = %s""" + (" FOR UPDATE OF s FOR SHARE OF st" if lock else ""), (sid,))
        parent = cursor.fetchone()
        if parent is None:
            raise TutorError('not_found', 404)
        return parent

    @staticmethod
    def _catalog(cursor, sid, *, lock):
        cursor.execute(
            """/* b5:catalog */ SELECT se.id AS assignment_id, se.exercise_id, se.sequence_no,
                      to_jsonb(e) AS exercise
               FROM public.session_exercises se JOIN public.exercises e ON e.id = se.exercise_id
               WHERE se.session_id = %s ORDER BY se.sequence_no"""
            + (" FOR SHARE OF se, e" if lock else ""), (sid,))
        rows = cursor.fetchall()
        for row in rows:
            cursor.execute(
                "/* b5:hints */ SELECT * FROM public.exercise_hints WHERE exercise_id = %s "
                "ORDER BY hint_level" + (" FOR SHARE" if lock else ""), (row['exercise_id'],))
            row['hints'] = cursor.fetchall()
        return rows

    @staticmethod
    def _catalog_matches(plan, rows):
        if len(plan) != len(rows):
            return False
        for index, (exercise, row) in enumerate(zip(plan, rows)):
            source = row['exercise']
            hints = row['hints']
            if (row['assignment_id'] != exercise.public.session_exercise_id
                    or row['sequence_no'] != index + 1
                    or str(source['lesson_id']) != str(exercise.lesson_id)
                    or source['review_status'] != 'approved' or not source['is_active']
                    or source['question_type'] != exercise.public.question_type
                    or source['response_mode'] != exercise.public.response_mode
                    or source['prompt_text'] != exercise.public.prompt_text
                    or source['question_payload'] != _plain(exercise.public.question_payload)
                    or source['answer_key'] != _plain(exercise.answer_key)
                    or source['cognitive_level'] != exercise.cognition
                    or len(hints) != len(exercise.hints)
                    or any(h['review_status'] != 'approved' or h['hint_level'] != i + 1
                           or h['hint_text'] != exercise.hints[i] for i, h in enumerate(hints))):
                return False
            if exercise.provenance == 'owner_approved_ai_a1b1_v1':
                if (source.get('source_type') != 'ai' or source.get('cognitive_level_source') != 'human_reviewed'
                        or source.get('is_reusable') is not True
                        or source.get('explanation') != exercise.solution.explanation
                        or any(h.get('source') != 'ai' for h in hints)):
                    return False
            if exercise.provenance == 'db_approved_v1':
                if (source.get('cognitive_level_source') != 'human_reviewed'
                        or source.get('is_reusable') is not True
                        or source.get('auto_gradable') is not True
                        or source.get('explanation') != exercise.solution.explanation
                        or len(hints) != 3):
                    return False
        return True

    def initialize(self, state, policy, client_session_id: UUID, *, creation_fingerprint: str | None = None):
        """Attach clean state to an existing session. Does not seed or create a parent."""
        if (state.version != 0 or state.questions or state.current_index is not None
                or state.session_status != 'active'):
            raise TutorError('initial_state_required')
        with self.connect() as connection, connection.cursor(row_factory=_rows) as cursor:
            self._limits(cursor)
            parent = self._parent(cursor, state.session_id, lock=True)
            if (parent['student_id'] != state.owner_id or parent['mode'] != state.mode
                    or parent['current_lesson_id'] != state.context.lesson_id):
                raise TutorError('not_found', 404)
            if not parent['active_owner'] or parent['status'] != 'active':
                raise TutorError('session_closed')
            catalog = self._catalog(cursor, state.session_id, lock=True)
            if not self._catalog_matches(state.plan, catalog):
                raise TutorError('practice_catalog_not_ready')
            revisions = {'plan_hash': _digest(state.plan), 'rows_hash': _digest(catalog)}
            if state.mode == 'practice' and self.catalog_loader is not None:
                adapter = getattr(self.catalog_loader, '__self__', None)
                if adapter is not None and callable(getattr(adapter, 'revision_fields', None)):
                    revisions.update(adapter.revision_fields())
            if state.mode == 'practice':
                if self.catalog_loader is None or self.catalog_loader(state.session_id, revisions) != state.plan:
                    raise TutorError('practice_catalog_not_ready')
            key = sha256(f'{state.owner_id}:{client_session_id}'.encode('utf-8')).hexdigest()
            # The HTTP creator can pin its complete normalized request, including title.
            # Existing B5 callers retain the original state-derived fingerprint.
            digest = creation_fingerprint if creation_fingerprint is not None else _digest(
                [state.mode, state.context, policy, revisions, _learning(state)])
            cursor.execute("/* b5:state */ SELECT * FROM public.session_tutor_state WHERE session_id = %s",
                           (state.session_id,))
            existing = cursor.fetchone()
            if existing:
                if existing['creation_key'] != key or existing['creation_fingerprint'] != digest:
                    raise TutorError('idempotency_conflict')
                return
            cursor.execute(
                """/* b5:init */ INSERT INTO public.session_tutor_state
                   (session_id, creation_key, creation_fingerprint, state_version,
                    learning_state, policy_snapshot, catalog_revisions)
                   VALUES (%s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb)""",
                (state.session_id, key, digest, 0, _json(_learning(state)), _json(policy), _json(revisions)))

    @staticmethod
    def _limits(cursor):
        cursor.execute("SET LOCAL lock_timeout = '5s'")
        cursor.execute("SET LOCAL statement_timeout = '15s'")

    def read(self, session_id):
        with self.connect() as connection, connection.cursor(row_factory=_rows) as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            return self._load(cursor, session_id, lock=False)[0]

    def transaction(self, session_id, stage, operation):
        # Same parent lock as Week 4; all state/event/message/attempt writes commit together.
        # No retries of operation: a lost COMMIT acknowledgement is retried by event ID.
        with self.connect() as connection, connection.cursor(row_factory=_rows) as cursor:
            self._limits(cursor)
            before, persisted = self._load(cursor, session_id, lock=True)
            candidate = deepcopy(before)
            result = operation(candidate)
            self._save(cursor, before, candidate, persisted)
        return deepcopy(result)

    def _load(self, cursor, sid, *, lock):
        parent = self._parent(cursor, sid, lock=lock)
        cursor.execute("/* b5:state */ SELECT * FROM public.session_tutor_state WHERE session_id = %s",
                       (sid,))
        stored = cursor.fetchone()
        if stored is None:
            raise TutorError('not_found', 404)
        if stored['contract_version'] != 'week6.v1':
            raise TutorError('contract_version_unsupported')
        revisions = stored['catalog_revisions']
        plan = ()
        if parent['mode'] == 'practice':
            if self.catalog_loader is None:
                raise TutorError('practice_catalog_not_ready')
            # Phiên đang làm dở mà admin đã gỡ/sửa câu: báo để trang mở phiên mới với bộ câu hiện tại.
            outdated = getattr(getattr(self.catalog_loader, '__self__', None), 'outdated', None)
            if parent['status'] == 'active' and outdated is not None and outdated(cursor, sid):
                raise TutorError('practice_outdated')
            plan = tuple(self.catalog_loader(sid, deepcopy(revisions)))
        if _digest(plan) != revisions['plan_hash']:
            raise TutorError('data_revision_conflict')
        catalog = self._catalog(cursor, sid, lock=lock)
        cursor.execute(
            """/* b5:attempts */ SELECT a.* FROM public.attempts a
               JOIN public.session_exercises se ON se.id = a.session_exercise_id
               WHERE se.session_id = %s ORDER BY se.sequence_no, a.attempt_no""", (sid,))
        attempts = {}
        for row in cursor.fetchall():
            values = attempts.setdefault(row['session_exercise_id'], [])
            if row['attempt_no'] != len(values) + 1:
                raise TutorError('stored_attempt_sequence')
            values.append(LastAttempt(**{k: row[k] for k in
                ('id', 'attempt_no', 'is_correct', 'student_answer')}))
        state = _restore(stored['learning_state'], parent, plan, attempts, stored['state_version'])
        record = SessionRecord(state, FixturePolicy(**stored['policy_snapshot']),
                               active_owner=parent['active_owner'],
                               catalog_valid=self._catalog_matches(plan, catalog)
                               and _digest(catalog) == revisions['rows_hash'])
        cursor.execute("/* b5:events */ SELECT * FROM public.tutor_events WHERE session_id = %s "
                       "ORDER BY accepted_version", (sid,))
        persisted_events = cursor.fetchall()
        for row in persisted_events:
            snapshot = row['execution_snapshot']
            request = TutorRequest.model_validate(dict(row['request_payload'],
                client_event_id=row['client_event_id'], expected_state_version=row['accepted_version'] - 1,
                contract_version='week6.v1'))
            if fingerprint(request) != row['fingerprint'] or snapshot['catalog_revisions'] != revisions:
                raise TutorError('stored_event_invalid')
            event = Event(request, row['fingerprint'],
                _restore(snapshot['learning'], parent, plan, attempts, 0, historical=True),
                FixturePolicy(**snapshot['policy']), row['accepted_version'], _seconds(row['deadline']),
                row['user_message_id'], UUID(snapshot['assistant_id']), UUID(snapshot['attempt_id']),
                status=row['status'], token=row['lease_token'], lease_until=_seconds(row['lease_until']),
                provider_started_at=_seconds(row['provider_started_at']),
                result=TerminalResult.model_validate(row['result_payload']) if row['result_payload'] else None,
                error_code=row['error_code'])
            if event.status == 'running':
                event.prepared_effect = reduce(event.snapshot, event.request, event.policy,
                    message_id=event.assistant_id, attempt_id=event.attempt_id)
            record.events[request.client_event_id] = event
        # Only Week 6 event-linked messages enter the mock context, not arbitrary legacy metadata.
        cursor.execute(
            """/* b5:messages */ SELECT m.* FROM public.chat_messages m
               WHERE m.session_id = %s AND EXISTS
                 (SELECT 1 FROM public.tutor_events e WHERE e.session_id = m.session_id
                  AND (e.user_message_id = m.id OR e.assistant_message_id = m.id))
               ORDER BY m.created_at, m.id""", (sid,))
        for row in cursor.fetchall():
            metadata = row['metadata']
            record.messages.append(MockMessage(id=row['id'], session_id=row['session_id'],
                role='user' if row['role'] == 'student' else row['role'],
                content=row['content'], created_at=row['created_at'], is_demo=metadata['is_demo'],
                event_id=metadata['client_event_id'], tutor=metadata.get('tutor')))
        self._validate_links(record)
        # Verify persisted FKs against hydrated objects as well as the parent WHERE clauses.
        persisted_links = {row['client_event_id']: row for row in persisted_events}
        for row in self._event_rows(record, revisions):
            if any(row[key] != persisted_links[row['client_event_id']][key]
                   for key in ('user_message_id', 'assistant_message_id', 'attempt_id')):
                raise TutorError('stored_event_link_mismatch')
            original = record.events[row['client_event_id']]
            if original.result:
                expected_ids = [original.user_id]
                if original.status in {'completed', 'fallback'}:
                    expected_ids.append(original.assistant_id)
                if [m.id for m in original.result.messages] != expected_ids:
                    raise TutorError('stored_event_invalid')
        return record, stored

    @staticmethod
    def _validate_links(record):
        sid, events = record.state.session_id, record.events
        messages = {message.id: message for message in record.messages}
        if len(messages) != len(record.messages) or sum(e.status in ACTIVE for e in events.values()) > 1:
            raise TutorError('stored_event_invalid')
        for message in record.messages:
            event = events.get(message.event_id)
            if (message.session_id != sid or event is None
                    or message.id != (event.user_id if message.role == 'user' else event.assistant_id)):
                raise TutorError('message_session_mismatch')
        for eid, event in events.items():
            if (eid != event.request.client_event_id or event.snapshot.session_id != sid
                    or event.snapshot.owner_id != record.state.owner_id
                    or event.snapshot.mode != record.state.mode):
                raise TutorError('event_session_mismatch')
            user = messages.get(event.user_id)
            assistant = messages.get(event.assistant_id)
            if user is None or user.role != 'user' or user.event_id != eid:
                raise TutorError('message_session_mismatch')
            if event.status in {'completed', 'fallback'} and (
                    assistant is None or assistant.role != 'assistant' or assistant.event_id != eid):
                raise TutorError('message_session_mismatch')
            if event.result:
                if event.result.state_after.session_id != sid:
                    raise TutorError('event_session_mismatch')
                for message in event.result.messages:
                    if messages.get(message.id) != message:
                        raise TutorError('message_session_mismatch')
        for index, question in enumerate(record.state.questions):
            assignment = record.state.plan[index].public.session_exercise_id
            for attempt in question.attempts:
                matches = [e for e in events.values() if e.attempt_id == attempt.id
                           and e.status in {'completed', 'fallback'}
                           and e.request.action == 'submit_answer'
                           and e.request.session_exercise_id == assignment
                           and e.request.student_answer == attempt.student_answer]
                if len(matches) != 1:
                    raise TutorError('attempt_session_mismatch')

    @staticmethod
    def _event_rows(record, revisions):
        attempts = {a.id for q in record.state.questions for a in q.attempts}
        messages = {m.id for m in record.messages}
        rows = []
        for eid, event in record.events.items():
            payload = event.request.model_dump(mode='json', exclude_unset=True,
                exclude={'client_event_id', 'expected_state_version', 'contract_version'})
            rows.append(dict(session_id=record.state.session_id, client_event_id=eid,
                fingerprint=event.fingerprint, status=event.status, accepted_version=event.accepted_version,
                request_payload=payload, execution_snapshot=dict(learning=_learning(event.snapshot, historical=True),
                    policy=_plain(event.policy), catalog_revisions=revisions,
                    assistant_id=str(event.assistant_id), attempt_id=str(event.attempt_id)),
                deadline=_time(event.deadline), lease_token=event.token, lease_until=_time(event.lease_until),
                provider_started_at=_time(event.provider_started_at), user_message_id=event.user_id,
                assistant_message_id=event.assistant_id if event.assistant_id in messages else None,
                attempt_id=event.attempt_id if event.attempt_id in attempts else None,
                result_payload=_plain(event.result) if event.result else None, error_code=event.error_code))
        return rows

    def _save(self, cursor, before, after, persisted):
        a, b = before.state, after.state
        if (b.session_id != a.session_id or b.owner_id != a.owner_id or b.mode != a.mode
                or b.context.lesson_id != a.context.lesson_id or b.plan != a.plan
                or after.policy != before.policy or after.active_owner != before.active_owner
                or after.catalog_valid != before.catalog_valid or b.version < a.version):
            raise TutorError('state_identity_changed')
        if (after.messages[:len(before.messages)] != before.messages
                or not before.events.keys() <= after.events.keys()):
            raise TutorError('immutable_history')
        self._validate_links(after)
        if any(fingerprint(e.request) != e.fingerprint for e in after.events.values()):
            raise TutorError('stored_event_invalid')
        for index, old in enumerate(a.questions):
            if index >= len(b.questions) or b.questions[index].attempts[:len(old.attempts)] != old.attempts:
                raise TutorError('immutable_attempt')
        new_attempts = []
        for index, question in enumerate(b.questions):
            old = a.questions[index] if index < len(a.questions) else QuestionState()
            assignment = b.plan[index].public.session_exercise_id
            for attempt in question.attempts[len(old.attempts):]:
                cursor.execute("/* b5:assignment */ SELECT session_id FROM public.session_exercises "
                               "WHERE id = %s FOR SHARE", (assignment,))
                row = cursor.fetchone()
                if row is None or row['session_id'] != b.session_id:
                    raise TutorError('attempt_session_mismatch')
                cursor.execute("/* b5:attempt_id */ SELECT a.id, se.session_id FROM public.attempts a "
                    "JOIN public.session_exercises se ON se.id = a.session_exercise_id WHERE a.id = %s",
                    (attempt.id,))
                if cursor.fetchone() is not None:
                    raise TutorError('attempt_id_conflict')
                new_attempts.append((attempt, assignment, old.hint_level, question.hint_level))
        new_messages = after.messages[len(before.messages):]
        for message in new_messages:
            cursor.execute("/* b5:message_id */ SELECT session_id, role FROM public.chat_messages WHERE id = %s",
                           (message.id,))
            if cursor.fetchone() is not None:
                raise TutorError('message_id_conflict')
        revisions = persisted['catalog_revisions']
        old_events = {r['client_event_id']: r for r in self._event_rows(before, revisions)}
        event_rows = self._event_rows(after, revisions)
        immutable = ('fingerprint', 'accepted_version', 'request_payload', 'execution_snapshot',
                     'deadline', 'user_message_id')
        for row in event_rows:
            old = old_events.get(row['client_event_id'])
            if old and (any(old[key] != row[key] for key in immutable)
                        or (old['status'] not in ACTIVE and old != row)):
                raise TutorError('immutable_event')
        # No ON CONFLICT overwrite: global UUID/attempt sequence collisions abort the transaction.
        for message in new_messages:
            cursor.execute(
                """/* b5:insert_message */ INSERT INTO public.chat_messages
                   (id, session_id, role, content, created_at, metadata)
                   VALUES (%s, %s, %s, %s, %s, %s::jsonb)""",
                (message.id, b.session_id, 'student' if message.role == 'user' else 'assistant',
                 message.content, message.created_at, _json(dict(is_demo=message.is_demo,
                     client_event_id=message.event_id, tutor=message.tutor))))
        for attempt, assignment, hint_before, hint_after in new_attempts:
            cursor.execute(
                """/* b5:insert_attempt */ INSERT INTO public.attempts
                   (id, session_exercise_id, attempt_no, student_answer, is_correct,
                    hint_level_before, hint_level_after) VALUES (%s, %s, %s, %s::jsonb, %s, %s, %s)""",
                (attempt.id, assignment, attempt.attempt_no, _json(attempt.student_answer),
                 attempt.is_correct, hint_before, hint_after))
        for row in event_rows:
            eid = row['client_event_id']
            old = old_events.get(eid)
            if old == row:
                continue
            # Keys are fixed internally, never request-supplied SQL identifiers.
            columns = list(row)
            values = [_json(value) if key.endswith('_payload') or key == 'execution_snapshot'
                      else value for key, value in row.items()]
            # SQL NULL, not JSON null, is required for nonterminal result_payload.
            values[columns.index('result_payload')] = _json(row['result_payload']) if row['result_payload'] else None
            expressions = ['%s::jsonb' if key.endswith('_payload') or key == 'execution_snapshot'
                           else '%s' for key in columns]
            if old is None:
                cursor.execute("/* b5:insert_event */ INSERT INTO public.tutor_events ("
                    + ', '.join(columns) + ") VALUES (" + ', '.join(expressions) + ")", values)
            else:
                cursor.execute("/* b5:update_event */ UPDATE public.tutor_events SET "
                    + ', '.join(key + ' = ' + expression for key, expression in zip(columns, expressions))
                    + " WHERE session_id = %s AND client_event_id = %s AND status = %s",
                    [*values, b.session_id, eid, old['status']])
                if cursor.rowcount != 1:
                    raise TutorError('stale_event')
        if before.state != after.state:
            cursor.execute(
                """/* b5:update_state */ UPDATE public.session_tutor_state
                   SET learning_state = %s::jsonb, state_version = %s
                   WHERE session_id = %s AND state_version = %s""",
                (_json(_learning(b)), b.version, b.session_id, a.version))
            if cursor.rowcount != 1:
                raise TutorError('stale_state')
        if a.session_status != b.session_status:
            cursor.execute(
                """/* b5:update_parent */ UPDATE public.learning_sessions SET status = %s,
                   ended_at = CASE WHEN %s = 'active' THEN NULL ELSE clock_timestamp() END
                   WHERE id = %s AND student_id = %s""",
                (b.session_status, b.session_status, b.session_id, b.owner_id))
            if cursor.rowcount != 1:
                raise TutorError('not_found', 404)
