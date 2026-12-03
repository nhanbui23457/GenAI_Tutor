from __future__ import annotations

import math

from app.core.errors import APIError
from app.db.retrieval_repository import VectorRepository
from app.schemas.retrieval import RetrievalQuery, RetrievalResult
from app.services.query_embedding import QueryEmbedder, checked_vector
from app.services.retrieval_catalog import ApprovedCorpus, ContextUnavailable


class RetrievalService:
    def __init__(self, corpus: ApprovedCorpus, repository: VectorRepository,
                 embedder: QueryEmbedder, min_score: float = 0.3):
        if not math.isfinite(min_score) or not 0 <= min_score <= 1:
            raise ValueError('Invalid minimum cosine similarity')
        self.corpus, self.repository, self.embedder = corpus, repository, embedder
        self.min_score = min_score

    def retrieve(self, query: RetrievalQuery) -> RetrievalResult:
        query = RetrievalQuery.model_validate(query)
        allowed = self.corpus.allowed(query.grade_level, query.series_code)
        if query.lesson_code is not None:
            # Filter BEFORE ranking so other lessons cannot crowd out this lesson.
            allowed = {cid: digest for cid, digest in allowed.items()
                       if self.corpus._chunks[cid]['metadata']['lesson_code'] == query.lesson_code}
        response = dict(query=query.question, grade_level=query.grade_level,
                        series_code=query.series_code, items=[],
                        ranking_kind=getattr(self.repository, 'ranking_kind', 'cosine_similarity'))
        if not allowed:
            return RetrievalResult(status='no_match', **response)
        profile = self.embedder.profile
        profile.validate()
        try:
            vector = checked_vector(self.embedder.embed_query(query.question), profile)
        except APIError:
            raise
        except Exception as exc:
            raise APIError(503, 'embedding_unavailable', 'Không thể tạo embedding truy vấn lúc này.') from exc
        try:
            rows = self.repository.search(vector=vector, profile=profile, allowed=allowed,
                question=query.question,
                grade_level=query.grade_level, series_code=query.series_code,
                limit=min(len(allowed), max(20, query.limit * 4)), min_score=self.min_score)
        except Exception as exc:
            raise APIError(503, 'retrieval_unavailable', 'Dịch vụ truy xuất kiến thức tạm thời không khả dụng.') from exc

        ranked = {}
        for row in rows:
            cid, score = str(row.get('chunk_id')), row.get('score')
            if cid not in allowed or not self.corpus.matches_candidate(row):
                continue
            if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
                continue
            if not self.min_score <= score <= 1:
                continue
            rank_score = row.get('ranking_score', score)
            if (isinstance(rank_score, bool) or not isinstance(rank_score, (int, float))
                    or not math.isfinite(rank_score) or rank_score < 0):
                continue
            candidate = (rank_score, score)
            if cid not in ranked or candidate > ranked[cid]:
                ranked[cid] = candidate
        for cid, (_, score) in sorted(ranked.items(), key=lambda item: (-item[1][0], -item[1][1], item[0])):
            try:
                item = self.corpus.bundle(cid)
            except ContextUnavailable:
                continue
            response['items'].append({**item, 'score': score})
            if len(response['items']) == query.limit:
                break
        return RetrievalResult(status='ok' if response['items'] else 'no_match', **response)
