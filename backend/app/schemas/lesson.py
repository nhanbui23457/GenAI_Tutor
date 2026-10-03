from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel


class LessonSummary(BaseModel):
    id: UUID
    code: str
    title: str
    lesson_number: int | None
    grade_level: int
    series_code: str
    series_name: str
    topic_code: str
    topic_title: str


class LessonDetail(LessonSummary):
    sort_order: int


class KnowledgeUnitSummary(BaseModel):
    id: UUID
    code: str
    grade_level: int
    domain_code: str
    title: str
    learning_objective: str
    scope: str
    confidence: str
    coverage_role: str
    match_level: str
    mapping_confidence: str
    notes: str | None
