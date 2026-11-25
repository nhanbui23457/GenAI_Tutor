"""Own-account profile preferences; no password, email or role mutation."""
from typing import Annotated

from fastapi import APIRouter
from psycopg.rows import dict_row
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator

from app.api.dependencies import CurrentStudent
from app.db.client import get_connection
from app.schemas.validation import database_text

router = APIRouter(prefix='/api/v1/profile', tags=['profile'])


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Annotated[str, AfterValidator(database_text)] = Field(min_length=1, max_length=80)
    grade_level: int = Field(strict=True, ge=3, le=5)
    school: Annotated[str, AfterValidator(database_text)] = Field(default='', max_length=160)

    @field_validator('name', 'school', mode='before')
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value


@router.get('')
def read_profile(student: CurrentStudent):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute('SELECT grade_level, school FROM public.student_profiles WHERE student_id=%s', (student['id'],))
        row = cur.fetchone()
    return dict(name=student['name'], grade_level=row['grade_level'] if row else None,
                school=row['school'] if row else '')


@router.patch('')
def update_profile(body: ProfileUpdate, student: CurrentStudent):
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute('UPDATE public.students SET nickname=%s, updated_at=now() WHERE id=%s',
                    (body.name, student['id']))
        cur.execute('INSERT INTO public.student_profiles(student_id, grade_level, school) VALUES (%s,%s,%s) '
                    'ON CONFLICT(student_id) DO UPDATE SET grade_level=EXCLUDED.grade_level, '
                    'school=EXCLUDED.school, updated_at=now() RETURNING grade_level, school',
                    (student['id'], body.grade_level, body.school))
        row = cur.fetchone()
    return dict(name=body.name, **row)
