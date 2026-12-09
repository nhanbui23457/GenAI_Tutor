"""Editing a practice question can attach or replace its primary knowledge unit."""
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.api.routes import admin
from app.core.errors import APIError


class Cursor:
    def __init__(self, exercise, mapped=None, unit_grade=3):
        self.exercise = exercise
        self.mapped = mapped
        self.unit_grade = unit_grade
        self.result = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, statement, params):
        query = str(statement)
        if 'SELECT * FROM public.exercises' in query:
            self.result = self.exercise.copy()
        elif 'SELECT knowledge_unit_id FROM public.exercise_knowledge_map' in query:
            self.result = {'knowledge_unit_id': self.mapped} if self.mapped else None
        elif 'SELECT e.grade_level FROM public.lessons' in query:
            self.result = {'grade_level': 3}
        elif 'SELECT grade_level FROM public.knowledge_units' in query:
            self.result = {'grade_level': self.unit_grade}
        elif 'DELETE FROM public.exercise_knowledge_map' in query:
            self.mapped = None
        elif 'INSERT INTO public.exercise_knowledge_map' in query:
            self.mapped = params[1]
        else:
            raise AssertionError(f'Unexpected query: {query}')

    def fetchone(self):
        return self.result


class Connection:
    def __init__(self, cursor):
        self.current = cursor

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def cursor(self, **_):
        return self.current


class AdminKnowledgeEditTest(unittest.TestCase):
    def setUp(self):
        self.question_id = uuid4()
        self.unit_id = uuid4()
        self.exercise = {'id': self.question_id, 'lesson_id': uuid4(),
                         'review_status': 'draft', 'is_reusable': False}
        self.cursor = Cursor(self.exercise)
        self.connection = patch.object(admin, 'get_connection', return_value=Connection(self.cursor))
        self.update = patch.object(admin, '_update', side_effect=self.fake_update)
        self.connection.start()
        self.update.start()
        self.addCleanup(self.connection.stop)
        self.addCleanup(self.update.stop)

    def fake_update(self, _cur, _table, _id, fields, _allowed):
        self.exercise.update(fields)
        return self.exercise.copy()

    def test_attach_knowledge_to_existing_draft(self):
        result = admin.update_exercise(self.question_id,
            admin.ExercisePatch(primary_knowledge_unit_id=self.unit_id), None)
        self.assertEqual(self.cursor.mapped, self.unit_id)
        self.assertEqual(result['primary_knowledge_unit_id'], self.unit_id)
        self.assertEqual(result['review_status'], 'draft')

    def test_changing_approved_mapping_requires_review_again(self):
        self.exercise.update(review_status='approved', is_reusable=True)
        self.cursor.mapped = uuid4()
        result = admin.update_exercise(self.question_id,
            admin.ExercisePatch(primary_knowledge_unit_id=self.unit_id), None)
        self.assertEqual(self.cursor.mapped, self.unit_id)
        self.assertEqual(result['review_status'], 'draft')
        self.assertFalse(result['is_reusable'])

    def test_rejects_knowledge_from_another_grade(self):
        self.cursor.unit_grade = 4
        with self.assertRaises(APIError):
            admin.update_exercise(self.question_id,
                admin.ExercisePatch(primary_knowledge_unit_id=self.unit_id), None)
        self.assertIsNone(self.cursor.mapped)


if __name__ == '__main__':
    unittest.main()
