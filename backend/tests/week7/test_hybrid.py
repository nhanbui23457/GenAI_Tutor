"""Week 7 hybrid ranking contracts; native PostgreSQL is checked separately."""
from contextlib import contextmanager
import math

import pytest

from app.db.retrieval_repository import HYBRID_SEARCH_SQL, PgHybridRepository, lexical_query
from app.schemas.retrieval import RetrievalQuery
from app.services.query_embedding import EmbeddingProfile
from app.services.retrieval_catalog import ApprovedCorpus
from app.services.retrieval_service import RetrievalService


PROFILE = EmbeddingProfile('controlled', 3, 'v1')


def test_lexical_terms_are_bounded_unique_and_safe():
    assert lexical_query('Em hỏi: máy tính, máy tính & chuột!') == 'hỏi | máy | tính | chuột'
    assert len(lexical_query(' '.join(f'word{i}' for i in range(100))).split(' | ')) == 24
    assert lexical_query('em là gì?') == ''


def test_sql_binds_question_and_preserves_approved_scope():
    calls = []
    class Cursor:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def execute(self, sql, params): calls.append((sql, params))
        def fetchall(self): return []
    class Connection:
        def cursor(self, **kwargs): return Cursor()
    @contextmanager
    def connect(): yield Connection()
    repo = PgHybridRepository(connect)
    cid = '00000000-0000-0000-0000-000000000001'
    assert repo.search(vector=(1.,0.,0.), profile=PROFILE, allowed={cid:'hash'},
        grade_level=3, series_code='CD', limit=5, min_score=.3,
        question='máy tính | chuột') == []
    assert len(calls) == 1
    sql, params = calls[0]
    assert sql == HYBRID_SEARCH_SQL
    assert 'c.content_hash = allowed.content_hash' in sql
    assert "c.verification_status <> 'rejected'" in sql
    assert "sd.verification_status <> 'rejected'" in sql
    assert 'ranking_score' in sql and 'OPERATOR(extensions.<=>)' in sql
    assert all(word not in sql.upper() for word in ('INSERT', 'UPDATE', 'DELETE', 'DROP'))
    assert params[0][0].hex == cid.replace('-', '') and params[1] == ['hash']
    assert params[6:10] == ('3','3','CD','CD')
    assert params[11] == 'máy | tính | chuột'
    assert params[-5:] == (.3, 5, .3, 5, 5)
    assert cid not in sql


def test_hybrid_rank_overrides_cosine_order_but_hit_score_stays_cosine():
    corpus = ApprovedCorpus()
    ids = sorted(corpus.approved_ids)[:2]
    def row(cid, cosine, ranking):
        chunk = corpus._chunks[cid]
        return dict(chunk_id=cid, content=chunk['content'], content_hash=chunk['content_hash'],
            source_document_id=chunk['source_document_id'],
            source_checksum=corpus._sources[chunk['source_document_id']]['file_checksum'],
            score=cosine, ranking_score=ranking)
    class Embedder:
        profile = PROFILE
        def embed_query(self, question): return (1.,0.,0.)
    class Repo:
        ranking_kind = 'hybrid_rrf'
        def search(self, **kwargs): return [row(ids[0],.91,.01),row(ids[1],.80,.02)]
    result = RetrievalService(corpus,Repo(),Embedder()).retrieve(
        RetrievalQuery(question='máy tính',limit=2))
    assert result.ranking_kind == 'hybrid_rrf'
    assert [r.chunk_id for r in result.items] == ids[::-1]
    assert [r.score for r in result.items] == [.80,.91]
    class BadRepo(Repo):
        def search(self, **kwargs): return [row(ids[0],.91,math.nan),row(ids[1],.80,.02)]
    result = RetrievalService(corpus,BadRepo(),Embedder()).retrieve(
        RetrievalQuery(question='máy tính',limit=2))
    assert [r.chunk_id for r in result.items] == [ids[1]]
