"""Read-only cosine retrieval over the existing rag_chunks/pgvector schema."""
import json
from typing import Protocol
from uuid import UUID

from psycopg.rows import dict_row

from app.db.client import get_connection
from app.services.query_embedding import EmbeddingProfile, checked_vector


class VectorRepository(Protocol):
    def search(self, *, vector: tuple[float, ...], profile: EmbeddingProfile,
               allowed: dict[str, str], grade_level: int | None, series_code: str | None,
               limit: int, min_score: float) -> list[dict]: ...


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
               limit: int, min_score: float) -> list[dict]:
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
