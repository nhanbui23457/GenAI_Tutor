"""Read-only cosine and hybrid retrieval over the approved pgvector rows."""
import json
import re
from typing import Protocol
from uuid import UUID

from psycopg.rows import dict_row

from app.db.client import get_connection
from app.services.query_embedding import EmbeddingProfile, checked_vector


class VectorRepository(Protocol):
    def search(self, *, vector: tuple[float, ...], profile: EmbeddingProfile,
               allowed: dict[str, str], grade_level: int | None, series_code: str | None,
               limit: int, min_score: float, question: str = '') -> list[dict]: ...


SEARCH_SQL = """
    WITH eligible AS MATERIALIZED (
        SELECT c.id, c.content, c.content_hash, c.source_document_id,
               sd.file_checksum AS source_checksum, c.embedding
        FROM public.rag_chunks AS c
        JOIN public.source_documents AS sd ON sd.id = c.source_document_id
        JOIN unnest(%s::uuid[], %s::text[]) AS allowed(id, content_hash)
          ON c.id = allowed.id AND c.content_hash = allowed.content_hash
        WHERE c.embedding_status = 'ready'
          AND c.embedding IS NOT NULL
          AND c.embedding_model = %s AND c.embedding_dimensions = %s
          AND c.embedding_version = %s
          AND extensions.vector_dims(c.embedding) = %s
          AND c.verification_status <> 'rejected'
          AND sd.verification_status <> 'rejected'
          AND (%s::text IS NULL OR c.metadata->>'grade_level' = %s::text)
          AND (%s::text IS NULL OR c.metadata->>'series_code' = %s::text)
    ), ranked AS (
        SELECT id::text AS chunk_id, content, content_hash,
               source_document_id::text, source_checksum,
               1.0 - (embedding OPERATOR(extensions.<=>) %s::extensions.vector) AS score
        FROM eligible
    )
    SELECT * FROM ranked
    WHERE score >= %s AND score <= 1.0
    ORDER BY score DESC, chunk_id
    LIMIT %s
"""


class PgVectorRepository:
    def __init__(self, connection_factory=None):
        self._connection = connection_factory or get_connection

    def search(self, *, vector: tuple[float, ...], profile: EmbeddingProfile,
               allowed: dict[str, str], grade_level: int | None, series_code: str | None,
               limit: int, min_score: float, question: str = '') -> list[dict]:
        if not allowed:
            return []
        vector = checked_vector(vector, profile)
        # MATERIALIZED keeps incompatible stored vectors out of the cosine
        # operation even though the existing column has no fixed dimension.
        params = ([UUID(cid) for cid in allowed], list(allowed.values()), profile.model,
                  profile.dimensions, profile.version, profile.dimensions,
                  str(grade_level) if grade_level is not None else None,
                  str(grade_level) if grade_level is not None else None,
                  series_code, series_code, json.dumps(vector, allow_nan=False), min_score, limit)
        with self._connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(SEARCH_SQL, params)
            return list(cursor.fetchall())


# Keep common conversational words out of the OR query, where they would
# otherwise lift unrelated chunks. The SQL parameter is still bound, not
# interpolated; this list only chooses the search terms.
_STOP_WORDS = frozenset('''em anh chị tôi bạn là gì nào sao như thế để cho của với được có và hoặc
    trong một các những làm muốn cần theo trên dưới hãy giúp giải thích ơi thì khi ở về biết'''.split())


def lexical_query(question: str) -> str:
    """A bounded Vietnamese-friendly OR query for PostgreSQL's simple parser."""
    terms = dict.fromkeys(word for word in re.findall(r'[^\W_]+', question.casefold())
                          if len(word) >= 2 and word not in _STOP_WORDS)
    return ' | '.join(list(terms)[:24])


HYBRID_SEARCH_SQL = """
    WITH eligible AS MATERIALIZED (
        SELECT c.id, c.content, c.content_hash, c.source_document_id,
               sd.file_checksum AS source_checksum, c.embedding
        FROM public.rag_chunks AS c
        JOIN public.source_documents AS sd ON sd.id = c.source_document_id
        JOIN unnest(%s::uuid[], %s::text[]) AS allowed(id, content_hash)
          ON c.id = allowed.id AND c.content_hash = allowed.content_hash
        WHERE c.embedding_status = 'ready'
          AND c.embedding IS NOT NULL
          AND c.embedding_model = %s AND c.embedding_dimensions = %s
          AND c.embedding_version = %s
          AND extensions.vector_dims(c.embedding) = %s
          AND c.verification_status <> 'rejected'
          AND sd.verification_status <> 'rejected'
          AND (%s::text IS NULL OR c.metadata->>'grade_level' = %s::text)
          AND (%s::text IS NULL OR c.metadata->>'series_code' = %s::text)
    ), scored AS MATERIALIZED (
        SELECT id::text AS chunk_id, content, content_hash,
               source_document_id::text, source_checksum,
               1.0 - (embedding OPERATOR(extensions.<=>) %s::extensions.vector) AS score,
               ts_rank_cd(to_tsvector('simple', content), to_tsquery('simple', %s))::float8 AS keyword_score
        FROM eligible
    ), semantic_candidates AS (
        SELECT chunk_id, row_number() OVER (ORDER BY score DESC, chunk_id) AS rank
        FROM scored WHERE score >= %s AND score <= 1.0
        ORDER BY score DESC, chunk_id LIMIT %s
    ), keyword_candidates AS (
        SELECT chunk_id, row_number() OVER (ORDER BY keyword_score DESC, score DESC, chunk_id) AS rank
        FROM scored WHERE keyword_score > 0 AND score >= %s AND score <= 1.0
        ORDER BY keyword_score DESC, score DESC, chunk_id LIMIT %s
    ), candidates AS (
        SELECT chunk_id FROM semantic_candidates UNION SELECT chunk_id FROM keyword_candidates
    )
    SELECT scored.chunk_id, scored.content, scored.content_hash,
           scored.source_document_id, scored.source_checksum, scored.score,
           (COALESCE(1.0 / (60 + sem.rank), 0) +
            COALESCE(0.8 / (60 + kw.rank), 0))::float8 AS ranking_score
    FROM candidates
    JOIN scored USING (chunk_id)
    LEFT JOIN semantic_candidates AS sem USING (chunk_id)
    LEFT JOIN keyword_candidates AS kw USING (chunk_id)
    ORDER BY ranking_score DESC, score DESC, chunk_id
    LIMIT %s
"""


class PgHybridRepository(PgVectorRepository):
    """Fuse semantic and keyword ranks while keeping cosine as the hit score."""
    ranking_kind = 'hybrid_rrf'

    def search(self, *, vector: tuple[float, ...], profile: EmbeddingProfile,
               allowed: dict[str, str], grade_level: int | None, series_code: str | None,
               limit: int, min_score: float, question: str = '') -> list[dict]:
        if not allowed:
            return []
        vector = checked_vector(vector, profile)
        scope_grade = str(grade_level) if grade_level is not None else None
        params = ([UUID(cid) for cid in allowed], list(allowed.values()), profile.model,
                  profile.dimensions, profile.version, profile.dimensions,
                  scope_grade, scope_grade, series_code, series_code,
                  json.dumps(vector, allow_nan=False), lexical_query(question),
                  min_score, limit, min_score, limit, limit)
        with self._connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(HYBRID_SEARCH_SQL, params)
            return list(cursor.fetchall())
