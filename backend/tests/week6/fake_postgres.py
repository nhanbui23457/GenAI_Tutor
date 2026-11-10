"""Connection double for B5 tests. Models atomic commits, NOT PostgreSQL SQL/MVCC/RLS."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import json
import re
from threading import RLock
from types import SimpleNamespace
from uuid import uuid4

from app.tutor_mock.postgres_store import _plain


class FakeDatabase:
    def __init__(self):
        self.tables = {name: {} for name in ('parents', 'states', 'events', 'messages', 'attempts', 'assignments')}
        self.lock = RLock()
        self.sql = []
        self.fail_at = None
        self.lose_ack = False
        self.commits = self.rollbacks = 0
        self.in_transaction = False

    def seed_parent(self, state):
        self.tables['parents'][state.session_id] = dict(id=state.session_id, student_id=state.owner_id,
            current_lesson_id=state.context.lesson_id, mode=state.mode, status='active', active_owner=True)
        for index, exercise in enumerate(state.plan):
            eid = uuid4()
            self.tables['assignments'][exercise.public.session_exercise_id] = dict(
                session_id=state.session_id, assignment_id=exercise.public.session_exercise_id,
                exercise_id=eid, sequence_no=index + 1, exercise=dict(
                    id=str(eid), lesson_id=str(exercise.lesson_id), review_status='approved',
                    is_active=True, question_type=exercise.public.question_type,
                    response_mode=exercise.public.response_mode, prompt_text=exercise.public.prompt_text,
                    question_payload=_plain(exercise.public.question_payload),
                    answer_key=_plain(exercise.answer_key), cognitive_level=exercise.cognition),
                hints=[dict(exercise_id=eid, hint_level=i + 1, hint_text=hint, review_status='approved')
                       for i, hint in enumerate(exercise.hints)])
        # "approved" above is synthetic fixture metadata, not an approval of product seed data.

    @contextmanager
    def connect(self):
        with self.lock:
            working = deepcopy(self.tables)
            self.in_transaction = True
            try:
                yield FakeConnection(self, working)
                if self.fail_at == 'commit':
                    self.fail_at = None
                    raise RuntimeError('injected commit failure')
                self.tables = working
                self.commits += 1
            except BaseException:
                self.rollbacks += 1
                raise
            finally:
                self.in_transaction = False
            if self.lose_ack:
                self.lose_ack = False
                raise RuntimeError('lost commit acknowledgement')


class FakeConnection:
    def __init__(self, db, tables):
        self.db, self.tables = db, tables

    def cursor(self, *, row_factory):
        return FakeCursor(self.db, self.tables, row_factory)


class FakeCursor:
    def __init__(self, db, tables, row_factory):
        self.db, self.tables, self.row_factory = db, tables, row_factory
        self.description, self.result, self.rowcount = [], [], 0

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def fetchall(self):
        factory = self.row_factory(self)
        return [factory(tuple(row.values())) for row in self.result]

    def fetchone(self):
        rows = self.fetchall()
        return rows[0] if rows else None

    def execute(self, sql, params=()):
        assert sql.count('%s') == len(params), 'SQL bind count'
        self.db.sql.append((sql, deepcopy(params)))
        match = re.search(r'/\* b5:(\w+) \*/', sql)
        tag = match[1] if match else 'settings'
        if self.db.fail_at == tag:
            self.db.fail_at = None
            raise RuntimeError('injected ' + tag)
        t, rows = self.tables, []
        self.rowcount = 0
        if tag == 'settings':
            assert sql.startswith('SET ')
        elif tag == 'parent':
            rows = [t['parents'][params[0]]] if params[0] in t['parents'] else []
        elif tag == 'state':
            rows = [t['states'][params[0]]] if params[0] in t['states'] else []
        elif tag == 'catalog':
            rows = [{k: v for k, v in row.items() if k not in {'session_id', 'hints'}}
                    for row in t['assignments'].values() if row['session_id'] == params[0]]
            rows.sort(key=lambda row: row['sequence_no'])
        elif tag == 'hints':
            rows = next((r['hints'] for r in t['assignments'].values() if r['exercise_id'] == params[0]), [])
        elif tag == 'attempts':
            rows = [r for r in t['attempts'].values()
                    if t['assignments'][r['session_exercise_id']]['session_id'] == params[0]]
            rows.sort(key=lambda r: (t['assignments'][r['session_exercise_id']]['sequence_no'], r['attempt_no']))
        elif tag == 'events':
            rows = sorted([r for r in t['events'].values() if r['session_id'] == params[0]],
                          key=lambda r: r['accepted_version'])
        elif tag == 'messages':
            ids = {e[key] for e in t['events'].values() if e['session_id'] == params[0]
                   for key in ('user_message_id', 'assistant_message_id')}
            rows = sorted([r for r in t['messages'].values() if r['session_id'] == params[0] and r['id'] in ids],
                          key=lambda r: (r['created_at'], r['id']))
        elif tag == 'assignment':
            rows = [dict(session_id=t['assignments'][params[0]]['session_id'])] if params[0] in t['assignments'] else []
        elif tag == 'attempt_id':
            if params[0] in t['attempts']:
                row = t['attempts'][params[0]]
                rows = [dict(id=row['id'], session_id=t['assignments'][row['session_exercise_id']]['session_id'])]
        elif tag == 'message_id':
            if params[0] in t['messages']:
                row = t['messages'][params[0]]
                rows = [dict(session_id=row['session_id'], role=row['role'])]
        elif tag in {'init', 'insert_message', 'insert_attempt', 'insert_event'}:
            columns = re.search(r'INSERT INTO public\.\w+\s*\((.*?)\)\s*VALUES', sql, re.S)[1]
            row = dict(zip([c.strip() for c in columns.split(',')], params, strict=True))
            for key in ('learning_state', 'policy_snapshot', 'catalog_revisions', 'metadata', 'student_answer',
                        'request_payload', 'execution_snapshot', 'result_payload'):
                if key in row and row[key] is not None:
                    row[key] = json.loads(row[key])
            table, key = {'init': ('states', row.get('session_id')),
                          'insert_message': ('messages', row.get('id')),
                          'insert_attempt': ('attempts', row.get('id')),
                          'insert_event': ('events', (row.get('session_id'), row.get('client_event_id')))}[tag]
            assert key not in t[table], 'UNIQUE id'
            if tag == 'init':
                assert not any(r['creation_key'] == row['creation_key'] for r in t[table].values())
                row['contract_version'] = 'week6.v1'
            if tag == 'insert_event':
                assert not any(r['session_id'] == row['session_id'] and r['status'] in {'queued', 'running'}
                               for r in t[table].values()), 'UNIQUE active event'
            if tag == 'insert_attempt':
                assert not any((r['session_exercise_id'], r['attempt_no']) ==
                               (row['session_exercise_id'], row['attempt_no']) for r in t[table].values())
            t[table][key] = row
            self.rowcount = 1
        elif tag == 'update_event':
            columns = re.search(r' SET (.*?) WHERE ', sql, re.S)[1]
            columns = [item.split('=')[0].strip() for item in columns.split(',')]
            row = dict(zip(columns, params[:-3], strict=True))
            for key in ('request_payload', 'execution_snapshot', 'result_payload'):
                if row[key] is not None:
                    row[key] = json.loads(row[key])
            key = (params[-3], params[-2])
            if key in t['events'] and t['events'][key]['status'] == params[-1]:
                t['events'][key] = row
                self.rowcount = 1
        elif tag == 'update_state':
            data, version, sid, previous = params
            if t['states'][sid]['state_version'] == previous:
                t['states'][sid].update(learning_state=json.loads(data), state_version=version)
                self.rowcount = 1
        elif tag == 'update_parent':
            status, _, sid, owner = params
            if t['parents'][sid]['student_id'] == owner:
                t['parents'][sid]['status'] = status
                self.rowcount = 1
        else:
            raise AssertionError('Unexpected SQL: ' + sql)
        self.result = deepcopy(rows)
        self.description = [SimpleNamespace(name=key) for key in rows[0]] if rows else []
