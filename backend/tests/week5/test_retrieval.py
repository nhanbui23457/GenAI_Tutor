"""Offline retrieval contracts with controlled vectors, fake SQL and API handlers.

These tests do not measure real semantic relevance or execute PostgreSQL SQL.
"""
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'backend'))
# Never read the developer's .env or use a real DSN in this test process.
os.environ['PYTHON_DOTENV_DISABLED'] = '1'
os.environ['DATABASE_URL'] = ''
os.environ['APP_ENV'] = 'test'
os.environ['JWT_SECRET'] = 'offline-retrieval-tests-only-not-a-real-secret'
os.environ['DEMO_REPLIES'] = 'false'

from pydantic import ValidationError
from app.api.dependencies import current_student
from app.api.routes.retrieval import get_retrieval_service, retrieve as retrieve_endpoint
from app.core.config import Settings
from app.core.errors import APIError
from app.db.retrieval_repository import PgVectorRepository, SEARCH_SQL
from app.main import app
from app.schemas.retrieval import RetrievalQuery
from app.services.query_embedding import EmbeddingProfile, UnavailableQueryEmbedder, checked_vector
from app.services.retrieval_catalog import ACCEPTED_SHA256, ApprovedCorpus, ContextUnavailable, DECISIONS
from app.services.retrieval_service import RetrievalService

PROFILE = EmbeddingProfile('offline-controlled-vectors', 3, 'test-v1')


class FakeEmbedder:
    profile = PROFILE

    def __init__(self, vector=(1.0, 0.0, 0.0), error=None):
        self.vector, self.error, self.calls = vector, error, []

    def embed_query(self, text):
        self.calls.append(text)
        if self.error:
            raise self.error
        return self.vector


class FakeRepository:
    def __init__(self, records=(), *, unfiltered=False, error=None):
        self.records, self.calls, self.unfiltered, self.error = list(records), [], unfiltered, error

    def search(self, **query):
        self.calls.append(query)
        if self.error:
            raise self.error
        if self.unfiltered:
            return deepcopy(self.records)
        result = []
        for item in self.records:
            if item['chunk_id'] not in query['allowed']:
                continue
            v, q = item['fake_vector'], query['vector']
            score = sum(a*b for a, b in zip(v, q)) / math.sqrt(sum(a*a for a in v)*sum(b*b for b in q))
            if score >= query['min_score']:
                result.append({**item, 'score': score})
        return sorted(result, key=lambda r: (-r['score'], r['chunk_id']))[:query['limit']]


class RetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = ApprovedCorpus()
        cls.decisions = json.loads((ROOT/DECISIONS).read_bytes())

    def setUp(self):
        self.corpus = deepcopy(self.original)
        self.embedder = FakeEmbedder()
        self.mouse = next(cid for cid in self.corpus.approved_ids
                          if self.corpus._chunks[cid]['metadata']['unit_key'] == 'kntt3-b4-mouse-actions')
        self.keyboard = next(cid for cid in sorted(self.corpus.approved_ids)
                             if any(l['proposal_key'] == 'g3-keyboard' for l in self.corpus._roles[cid]))
        self.socket_guard = patch('socket.create_connection', side_effect=AssertionError('Network forbidden'))
        self.db_guard = patch('psycopg.connect', side_effect=AssertionError('Real DB forbidden'))
        self.socket_guard.start(); self.db_guard.start()
        self.addCleanup(self.socket_guard.stop); self.addCleanup(self.db_guard.stop)

    def row(self, cid, vector=(1., 0., 0.), score=.9):
        c = self.corpus._chunks[cid]
        return {'chunk_id': cid, 'content': c['content'], 'content_hash': c['content_hash'],
                'source_document_id': c['source_document_id'],
                'source_checksum': self.corpus._sources[c['source_document_id']]['file_checksum'],
                'fake_vector': vector, 'score': score}

    def service(self, repository, embedder=None):
        return RetrievalService(self.corpus, repository, embedder or self.embedder)

    def test_controlled_vectors_rank_relevant_mouse_content_above_keyboard(self):
        repo = FakeRepository([self.row(self.keyboard, (.4, .9, 0)), self.row(self.mouse)])
        result = self.service(repo).retrieve(RetrievalQuery(question='Các thao tác với chuột là gì?', limit=2))
        self.assertEqual(result.status, 'ok')
        self.assertEqual([i.chunk_id for i in result.items], [self.mouse, self.keyboard])
        self.assertIn('Nháy đúp', result.items[0].content)
        self.assertAlmostEqual(result.items[0].score, 1)

    def test_normalized_vietnamese_query_is_sent_to_embedder_without_grade_guessing(self):
        repo = FakeRepository()
        result = self.service(repo).retrieve(RetrievalQuery(question='  Ca\u0301c\n thao tác\tchuột?  '))
        self.assertEqual(self.embedder.calls, ['Các thao tác chuột?'])
        self.assertIsNone(result.grade_level)
        self.assertIsNone(result.series_code)
        self.assertEqual(len(repo.calls[0]['allowed']), 449)

    def test_grade_and_series_are_intersected_before_ranking_and_rechecked(self):
        # A deliberately disobedient repository cannot return a different grade/series.
        repo = FakeRepository([self.row(cid) for cid in self.corpus.approved_ids], unfiltered=True)
        result = self.service(repo).retrieve(RetrievalQuery(question='máy tính', grade_level=4, series_code=' cd ', limit=20))
        self.assertEqual(result.series_code, 'CD')
        self.assertTrue(result.items)
        self.assertTrue(all(i.grade_level == 4 and i.series_code == 'CD' for i in result.items))
        self.assertTrue(all(self.corpus._chunks[cid]['metadata']['grade_level'] == 4 for cid in repo.calls[0]['allowed']))

    def test_grade_only_and_series_only_filters(self):
        for options in ({'grade_level': 5}, {'series_code': 'CTST'}):
            with self.subTest(options=options):
                repo = FakeRepository([self.row(cid) for cid in self.corpus.approved_ids], unfiltered=True)
                result = self.service(repo).retrieve(RetrievalQuery(question='Tin học', **options))
                self.assertTrue(result.items)
                for item in result.items:
                    for key, value in options.items(): self.assertEqual(getattr(item, key), value)

    def test_selected_lesson_filters_before_ranking_even_with_disobedient_repository(self):
        chunk = self.corpus._chunks[self.mouse]
        meta = chunk['metadata']
        repo = FakeRepository([self.row(cid) for cid in self.corpus.approved_ids], unfiltered=True)
        result = self.service(repo).retrieve(RetrievalQuery(question='Thao tác chuột',
            grade_level=meta['grade_level'], series_code=meta['series_code'], lesson_code=meta['lesson_code']))
        self.assertTrue(result.items)
        self.assertTrue(all(item.metadata['lesson_code'] == meta['lesson_code'] for item in result.items))
        self.assertTrue(all(self.corpus._chunks[cid]['metadata']['lesson_code'] == meta['lesson_code']
                            for cid in repo.calls[0]['allowed']))

    def test_outside_mvp_combination_returns_no_match_without_db_or_embedding(self):
        repo = FakeRepository()
        result = self.service(repo).retrieve(RetrievalQuery(question='Máy tính', grade_level=4, series_code='CTST'))
        self.assertEqual((result.status, result.items), ('no_match', []))
        self.assertEqual((repo.calls, self.embedder.calls), ([], []))

    def test_every_204_pending_chunk_and_all_78_warnings_are_excluded(self):
        pending = {cid for g in self.decisions['pending_groups'].values() for cid in g['chunk_ids']}
        self.assertEqual(len(pending), 204)
        self.assertEqual(len(self.corpus.warning_ids), 78)
        self.assertLessEqual(self.corpus.warning_ids, pending)
        result = self.service(FakeRepository([self.row(cid) for cid in pending], unfiltered=True)).retrieve(RetrievalQuery(question='máy tính'))
        self.assertEqual((result.status, result.items), ('no_match', []))

    def test_all_11_supporting_links_preserve_their_own_ku_and_role(self):
        for link in self.decisions['link_decisions']:
            if link['selected_role'] != 'supporting': continue
            cid = link['chunk_id']
            result = self.service(FakeRepository([self.row(cid)], unfiltered=True)).retrieve(RetrievalQuery(question='Các bước'))
            self.assertEqual(len(result.items), 1, cid)
            roles = result.items[0].knowledge_units
            self.assertEqual(sum(r.role == 'primary' for r in roles), 1)
            self.assertIn((link['proposal_key'], 'supporting'), [(r.proposal_key, r.role) for r in roles])

    def test_unapproved_g3_types_link_is_not_returned_with_approved_primary(self):
        cid = 'e2ab7527-d94e-58cd-8dbb-3920742c9bf9'
        result = self.service(FakeRepository([self.row(cid)], unfiltered=True)).retrieve(RetrievalQuery(question='Thông tin'))
        self.assertEqual(len(result.items), 1)
        self.assertNotIn('g3-types', [r.proposal_key for r in result.items[0].knowledge_units])

    def test_unapproved_sgk_anchor_is_not_expanded_as_returned_content(self):
        unapproved = next(cid for cid, c in self.corpus._chunks.items()
                          if cid not in self.corpus.approved_ids and c['content_type'] == 'theory')
        result = self.service(FakeRepository([self.row(unapproved), self.row(self.mouse)], unfiltered=True)).retrieve(RetrievalQuery(question='Chuột'))
        returned = {item.chunk_id for item in result.items} | {c.chunk_id for item in result.items for c in item.context}
        self.assertNotIn(unapproved, returned)
        self.assertNotIn('sgk_evidence', result.model_dump_json())

    def test_missing_or_altered_dataset_packet_or_owner_record_fails_closed(self):
        original = Path.read_bytes
        for name in ACCEPTED_SHA256:
            with self.subTest(name=name), patch.object(Path, 'read_bytes', lambda p: original(p)+b' ' if p == ROOT/name else original(p)):
                with self.assertRaises(APIError) as error: ApprovedCorpus()
                self.assertEqual(error.exception.code, 'retrieval_catalog_unavailable')
        with patch.object(Path, 'read_bytes', side_effect=FileNotFoundError('no packet')):
            with self.assertRaises(APIError): ApprovedCorpus()

    def test_solution_keeps_parent_and_images_with_owner_ids(self):
        cid = next(cid for cid in sorted(self.corpus.approved_ids) if self.corpus._entries[cid]['parent_question_id']
                   and self.corpus._entries[cid]['requires_visual_context'])
        result = self.service(FakeRepository([self.row(cid)], unfiltered=True)).retrieve(RetrievalQuery(question='Giải thích hình'))
        hit = result.items[0]
        self.assertIn(hit.parent_question_id, [c.chunk_id for c in hit.context])
        self.assertTrue(hit.images)
        self.assertEqual({i['sha256'] for i in hit.images}, set(self.corpus._entries[cid]['images_sha256']))
        self.assertTrue(all(c.usage == 'linked_context_only' and c.chunk_id in self.corpus.approved_ids for c in hit.context))
        self.assertTrue(all(i['owner_chunk_id'] in {hit.chunk_id, *[c.chunk_id for c in hit.context]} for i in hit.images))

    def test_required_unapproved_context_does_not_leak_and_root_is_omitted(self):
        cid = self.mouse
        held = self.decisions['scope']['held_software_ids'][0]
        self.corpus._entries[cid]['context_chunk_ids'] = [held]
        result = self.service(FakeRepository([self.row(cid)], unfiltered=True)).retrieve(RetrievalQuery(question='chuột'))
        self.assertEqual(result.items, [])

    def test_context_cycle_is_omitted(self):
        self.corpus._entries[self.mouse]['context_chunk_ids'] = [self.mouse]
        result = self.service(FakeRepository([self.row(self.mouse)], unfiltered=True)).retrieve(RetrievalQuery(question='chuột'))
        self.assertEqual(result.items, [])

    def test_corrupt_or_missing_image_cannot_be_returned_as_text_only(self):
        cid = self.keyboard
        with patch.object(Path, 'read_bytes', side_effect=FileNotFoundError('missing image')):
            result = self.service(FakeRepository([self.row(cid)], unfiltered=True)).retrieve(RetrievalQuery(question='bàn phím'))
        self.assertEqual(result.items, [])
        with patch.object(Path, 'read_bytes', return_value=b'wrong image'):
            with self.assertRaises(ContextUnavailable): self.corpus.bundle(cid)

    def test_all_449_approved_chunks_have_complete_safe_context_bundles(self):
        for cid in self.corpus.approved_ids:
            bundle = self.corpus.bundle(cid)
            self.assertTrue(all(c['chunk_id'] in self.corpus.approved_ids for c in bundle['context']), cid)
            self.assertEqual(sum(k['role'] == 'primary' for k in bundle['knowledge_units']), 1)

    def test_metadata_source_and_content_hash_are_preserved_without_mutating_catalog(self):
        c = deepcopy(self.corpus._chunks[self.mouse])
        result = self.service(FakeRepository([self.row(self.mouse)])).retrieve(RetrievalQuery(question='chuột'))
        hit = result.items[0]
        self.assertEqual(hit.metadata, c['metadata'])
        self.assertEqual(hit.content_sha256, hashlib.sha256(hit.content.encode()).hexdigest())
        self.assertEqual(hit.source['id'], c['source_document_id'])
        self.assertEqual(hit.source['source_locator'], c['source_locator'])
        self.assertEqual(hit.source['file_checksum'], self.corpus._sources[c['source_document_id']]['file_checksum'])
        hit.metadata['ready_for_import'] = True
        self.assertEqual(self.corpus._chunks[self.mouse], c)

    def test_database_content_hash_source_id_or_source_checksum_drift_is_rejected(self):
        for key, value in [('content', 'unapproved text'), ('content_hash', '0'*64), ('source_document_id', 'unknown'), ('source_checksum', '0'*64)]:
            row = self.row(self.mouse); row[key] = value
            with self.subTest(key=key):
                result = self.service(FakeRepository([row], unfiltered=True)).retrieve(RetrievalQuery(question='chuột'))
                self.assertEqual(result.items, [])

    def test_no_results_or_low_similarity_is_explicit_no_match(self):
        for rows in ([], [self.row(self.mouse, (0., 1., 0.))]):
            result = self.service(FakeRepository(rows)).retrieve(RetrievalQuery(question='unrelated'))
            self.assertEqual((result.status, result.items), ('no_match', []))

    def test_duplicate_ids_bad_scores_and_limit_are_handled(self):
        for score in [float('nan'), float('inf'), -1, 2, '0.9', True]:
            result = self.service(FakeRepository([self.row(self.mouse, score=score)], unfiltered=True)).retrieve(RetrievalQuery(question='chuột'))
            self.assertEqual(result.items, [], score)
        rows = [self.row(self.mouse, score=.8), self.row(self.mouse, score=.9), self.row(self.keyboard, score=.7)]
        result = self.service(FakeRepository(rows, unfiltered=True)).retrieve(RetrievalQuery(question='chuột', limit=1))
        self.assertEqual([(i.chunk_id, i.score) for i in result.items], [(self.mouse, .9)])

    def test_empty_invalid_queries_are_rejected(self):
        for question in ['', ' \n\t ', 'a\x00b', '\ud800', 'x'*4001]:
            with self.subTest(question=repr(question[:20])), self.assertRaises(ValidationError):
                RetrievalQuery(question=question)
        for options in [{'grade_level': 2}, {'grade_level': 6}, {'grade_level': '3'}, {'series_code': 'BAD'}, {'limit': 0}, {'limit': 21}, {'approved_ids': []}]:
            with self.subTest(options=options), self.assertRaises(ValidationError):
                RetrievalQuery(question='Tin học', **options)

    def test_wrong_dimension_nan_infinity_boolean_and_zero_vectors_fail_before_db(self):
        for vector in [[], [1, 0], [0, 0, 0], [float('nan'), 0, 1], [float('inf'), 0, 1], [1e39, 0, 1], [True, 0, 1], ['1', 0, 1]]:
            repo = FakeRepository()
            with self.subTest(vector=vector), self.assertRaises(APIError) as error:
                self.service(repo, FakeEmbedder(vector)).retrieve(RetrievalQuery(question='chuột'))
            self.assertEqual(error.exception.code, 'embedding_invalid')
            self.assertEqual(repo.calls, [])

    def test_embedding_and_database_failures_are_not_no_match_or_leaked_diagnostics(self):
        for repo, embedder, code in [(FakeRepository(), FakeEmbedder(error=RuntimeError('secret-token')), 'embedding_unavailable'),
                                    (FakeRepository(error=RuntimeError('postgresql://secret')), FakeEmbedder(), 'retrieval_unavailable')]:
            with self.subTest(code=code), self.assertRaises(APIError) as error:
                self.service(repo, embedder).retrieve(RetrievalQuery(question='chuột'))
            self.assertEqual(error.exception.code, code)
            self.assertNotIn('secret', error.exception.message)

    def test_unconfigured_provider_never_silently_uses_a_fake_embedding(self):
        repo = FakeRepository()
        with self.assertRaises(APIError) as error:
            self.service(repo, UnavailableQueryEmbedder(PROFILE)).retrieve(RetrievalQuery(question='chuột'))
        self.assertEqual(error.exception.code, 'embedding_unavailable')
        self.assertEqual(repo.calls, [])

    def test_profile_and_threshold_config_validation(self):
        for profile in [EmbeddingProfile('', 3, 'v'), EmbeddingProfile('m', 0, 'v'), EmbeddingProfile('m', 3, '')]:
            with self.assertRaises(APIError): profile.validate()
        for threshold in [float('nan'), -1, 2]:
            with self.assertRaises(ValueError): Settings(retrieval_min_score=threshold)

    def test_pgvector_query_uses_existing_connection_and_bound_schema_correct_filters(self):
        calls = []
        row = self.row(self.mouse)

        class Cursor:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def execute(self, sql, params): calls.append((sql, params))
            def fetchall(self): return [row]

        class Connection:
            def cursor(self, **kwargs): return Cursor()

        @contextmanager
        def connect(): yield Connection()

        with patch('app.db.retrieval_repository.get_connection', connect):
            repository = PgVectorRepository()
            result = repository.search(vector=(1., 0., 0.), profile=PROFILE,
                allowed={self.mouse: row['content_hash']}, grade_level=3, series_code='KNTT', limit=5, min_score=.3)
        self.assertEqual(result, [row])
        self.assertEqual(len(calls), 1)
        sql, params = calls[0]
        self.assertIn('public.rag_chunks', sql)
        self.assertIn('public.source_documents', sql)
        self.assertIn('AS MATERIALIZED', sql)
        self.assertIn('OPERATOR(extensions.<=>)', sql)
        self.assertIn('extensions.vector_dims', sql)
        self.assertIn("embedding_status = 'ready'", sql)
        self.assertIn('c.content_hash = allowed.content_hash', sql)
        self.assertNotRegex(sql.upper(), r'\b(INSERT|UPDATE|DELETE|CREATE|ALTER|DROP)\b')
        self.assertEqual([str(cid) for cid in params[0]], [self.mouse])
        self.assertEqual(params[1], [row['content_hash']])
        self.assertEqual(params[2:6], (PROFILE.model, 3, PROFILE.version, 3))
        self.assertEqual(params[6:10], ('3', '3', 'KNTT', 'KNTT'))
        self.assertEqual(json.loads(params[10]), [1., 0., 0.])
        self.assertEqual(params[-2:], (.3, 5))
        self.assertNotIn(self.mouse, sql)

    def test_pgvector_does_not_open_db_for_empty_scope_or_invalid_vector(self):
        def forbidden(): raise AssertionError('DB must not open')
        repo = PgVectorRepository(forbidden)
        kwargs = dict(profile=PROFILE, grade_level=None, series_code=None, limit=5, min_score=.3)
        self.assertEqual(repo.search(vector=(1., 0., 0.), allowed={}, **kwargs), [])
        with self.assertRaises(APIError): repo.search(vector=(1., 0.), allowed={self.mouse: 'hash'}, **kwargs)

    def test_api_handler_schema_auth_and_metadata_without_answer_generation(self):
        repo = FakeRepository([self.row(self.mouse)])
        body = RetrievalQuery(question='Các thao tác chuột?', grade_level=3, series_code='KNTT')
        result = retrieve_endpoint(body, {'id': 'fake-student'}, self.service(repo))
        self.assertEqual(result.items[0].chunk_id, self.mouse)
        self.assertNotIn('answer', result.model_dump())
        contract = app.openapi()['paths']['/api/v1/retrieval']['post']
        self.assertIn({'HTTPBearer': []}, contract['security'])
        self.assertIn('422', contract['responses'])
        with self.assertRaises(APIError) as error: current_student(None)
        self.assertEqual(error.exception.status, 401)

    def test_api_retrieval_failure_uses_existing_safe_503_handler(self):
        with self.assertRaises(APIError) as error:
            retrieve_endpoint(RetrievalQuery(question='chuột'), {'id': 'fake-student'},
                              self.service(FakeRepository(error=RuntimeError('postgresql://secret'))))
        # The registered error handler completes without awaiting I/O; drive it
        # directly, without a Windows event loop's loopback socketpair.
        handler = app.exception_handlers[APIError](None, error.exception)
        try:
            with self.assertRaises(StopIteration) as returned: handler.send(None)
            response = returned.exception.value
        finally:
            handler.close()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(json.loads(response.body)['detail']['code'], 'retrieval_unavailable')
        self.assertNotIn(b'secret', response.body)


if __name__ == '__main__':
    unittest.main()
