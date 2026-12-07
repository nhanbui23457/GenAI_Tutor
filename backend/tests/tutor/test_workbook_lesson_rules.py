"""Pure rules for a single whole-lesson workbook submission."""
from unittest import TestCase
from uuid import uuid4

from app.core.errors import APIError
from app.services.workbook_service import WorkbookEvent, eligible, initial, transition, view


QUESTION_ID = str(uuid4())
REVISION = 'a' * 64
ROW = {'revision': REVISION, 'solution': {'content': 'answer'}, 'rule': None}


class Catalog:
    questions = {QUESTION_ID: ROW}

    def get(self, qid):
        return self.questions[qid]

    def answer_display(self, _qid):
        return {'text': 'answer', 'images': []}


class WorkbookLessonRules(TestCase):
    def event(self, action, version, text=''):
        return WorkbookEvent(event_id=uuid4(), revision=REVISION, expected_version=version,
                             action=action, text=text)

    def test_written_answer_once_then_reveal_after_whole_lesson(self):
        answered = transition(ROW, initial(), self.event('submit', 0, 'my answer'))
        self.assertEqual(answered['attempts'], 1)
        self.assertFalse(eligible(ROW, answered))
        self.assertFalse(view(QUESTION_ID, answered, Catalog())['reveal_eligible'])
        with self.assertRaises(APIError):
            transition(ROW, answered, self.event('reveal', 1))
        self.assertTrue(view(QUESTION_ID, answered, Catalog(), True)['reveal_eligible'])
        revealed = transition(ROW, answered, self.event('reveal', 1), True)
        self.assertEqual(view(QUESTION_ID, revealed, Catalog(), True)['solution']['text'], 'answer')
        self.assertIsNone(view(QUESTION_ID, revealed, Catalog())['solution'])

    def test_second_answer_is_rejected(self):
        answered = transition(ROW, initial(), self.event('submit', 0, 'first answer'))
        with self.assertRaises(APIError):
            transition(ROW, answered, self.event('submit', 1, 'changed answer'))

    def test_empty_written_answer_is_rejected(self):
        with self.assertRaises(APIError):
            transition(ROW, initial(), self.event('submit', 0, '  '))
