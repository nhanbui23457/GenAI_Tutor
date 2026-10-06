from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from app.schemas.lesson import KnowledgeUnitSummary, LessonDetail, LessonSummary
from app.services.lesson_service import (
    get_lesson,
    get_lesson_knowledge_units,
    list_lessons,
)


router = APIRouter(prefix="/api/v1/lessons", tags=["lessons"])


@router.get("", response_model=list[LessonSummary])
def lessons(
    grade_level: int | None = Query(default=None, ge=1, le=5),
    series_code: str | None = Query(default=None, min_length=1),
) -> list[dict]:
    return list_lessons(grade_level=grade_level, series_code=series_code)


@router.get("/{lesson_id}", response_model=LessonDetail)
def lesson_detail(lesson_id: UUID) -> dict:
    lesson = get_lesson(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return lesson


@router.get(
    "/{lesson_id}/knowledge-units",
    response_model=list[KnowledgeUnitSummary],
)
def lesson_knowledge_units(lesson_id: UUID) -> list[dict]:
    lesson = get_lesson(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not found")

    return get_lesson_knowledge_units(lesson_id)
