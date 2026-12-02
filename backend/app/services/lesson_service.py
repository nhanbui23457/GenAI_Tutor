from __future__ import annotations

from uuid import UUID

from psycopg.rows import dict_row

from app.db.client import get_connection


def list_lessons(
    grade_level: int | None = None,
    series_code: str | None = None,
) -> list[dict]:
    conditions: list[str] = []
    params: list[object] = []

    if grade_level is not None:
        conditions.append("te.grade_level = %s")
        params.append(grade_level)

    if series_code is not None:
        conditions.append("bs.code = %s")
        params.append(series_code)

    conditions.extend(["l.is_active = TRUE", "ct.is_active = TRUE"])
    where_clause = "WHERE " + " AND ".join(conditions)

    query = f'''
        SELECT
            l.id,
            l.code,
            l.title,
            l.lesson_number,
            l.content_md,
            l.cover_image_path,
            te.grade_level,
            bs.code AS series_code,
            bs.name AS series_name,
            ct.code AS topic_code,
            ct.title AS topic_title
        FROM public.lessons AS l
        JOIN public.curriculum_topics AS ct
            ON ct.id = l.curriculum_topic_id
        JOIN public.textbook_editions AS te
            ON te.id = ct.textbook_edition_id
        JOIN public.book_series AS bs
            ON bs.id = te.book_series_id
        {where_clause}
        ORDER BY te.grade_level, bs.code, ct.sort_order, l.sort_order, l.code
    '''

    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, params)
            return list(cursor.fetchall())


def get_lesson(lesson_id: UUID) -> dict | None:
    query = '''
        SELECT
            l.id,
            l.code,
            l.title,
            l.lesson_number,
            l.sort_order,
            l.content_md,
            l.cover_image_path,
            te.grade_level,
            bs.code AS series_code,
            bs.name AS series_name,
            ct.code AS topic_code,
            ct.title AS topic_title
        FROM public.lessons AS l
        JOIN public.curriculum_topics AS ct
            ON ct.id = l.curriculum_topic_id
        JOIN public.textbook_editions AS te
            ON te.id = ct.textbook_edition_id
        JOIN public.book_series AS bs
            ON bs.id = te.book_series_id
        WHERE l.id = %s AND l.is_active = TRUE AND ct.is_active = TRUE
    '''

    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, (lesson_id,))
            return cursor.fetchone()


def get_lesson_knowledge_units(lesson_id: UUID) -> list[dict]:
    query = '''
        SELECT
            ku.id,
            ku.code,
            ku.grade_level,
            ku.domain_code,
            ku.title,
            ku.learning_objective,
            ku.scope,
            ku.confidence,
            lkm.coverage_role,
            lkm.match_level,
            lkm.confidence AS mapping_confidence,
            lkm.notes
        FROM public.lesson_knowledge_map AS lkm
        JOIN public.knowledge_units AS ku
            ON ku.id = lkm.knowledge_unit_id
        WHERE lkm.lesson_id = %s
          AND ku.is_active = TRUE
        ORDER BY
            CASE lkm.coverage_role
                WHEN 'introduced' THEN 1
                WHEN 'reinforced' THEN 2
                WHEN 'assessed' THEN 3
                ELSE 4
            END,
            ku.code
    '''

    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, (lesson_id,))
            return list(cursor.fetchall())
