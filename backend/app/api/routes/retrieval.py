from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import CurrentStudent
from app.core.config import get_settings
from app.db.retrieval_repository import PgVectorRepository
from app.schemas.retrieval import RetrievalQuery, RetrievalResult
from app.services.local_embedding import get_query_embedder
from app.services.retrieval_catalog import ApprovedCorpus
from app.services.retrieval_service import RetrievalService

router = APIRouter(prefix='/api/v1/retrieval', tags=['retrieval'])


def get_retrieval_service() -> RetrievalService:
    settings = get_settings()
    return RetrievalService(ApprovedCorpus(), PgVectorRepository(), get_query_embedder(settings),
                            min_score=settings.retrieval_min_score)


@router.post('', response_model=RetrievalResult)
def retrieve(body: RetrievalQuery, student: CurrentStudent,
             service: Annotated[RetrievalService, Depends(get_retrieval_service)]) -> RetrievalResult:
    return service.retrieve(body)
