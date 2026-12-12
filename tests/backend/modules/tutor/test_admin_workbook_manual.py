"""Admin-authored workbook questions use the same private grading contract as source questions."""
from copy import deepcopy
import unittest
from uuid import uuid4

from app.services.workbook_catalog import (WorkbookCatalog, manual_workbook_entry,
    manual_workbook_rule, merge_workbook_rows, source_override_id)
from app.services.workbook_service import WorkbookEvent, initial, transition


def row(kind, payload, answer):
    return dict(id=uuid4(), grade_level=3, series_code='CD', lesson_code='A1-B1',
                source_locator='admin_workbook', question_type=kind,
                prompt_text='Câu hỏi thử nghiệm', question_payload={'catalog': 'workbook.v1', **payload},
                answer_key=answer, explanation='Giải thích đúng')


class ManualWorkbookTest(unittest.TestCase):
    def test_uploaded_choice_image_is_public_without_exposing_answer(self):
        url = '/api/v1/curriculum/images/123.png'
        source = row('image', {'image_options': [
            {'id': 'A', 'label': 'Hình A', 'media_ref': url},
            {'id': 'B', 'label': 'Bàn phím', 'media_ref': '⌨️'},
        ]}, {'kind': 'single_choice', 'option_id': 'A'})
        catalog = object.__new__(WorkbookCatalog)
        catalog.questions = {str(source['id']): manual_workbook_entry(source)}
        public = catalog.public(str(source['id']))
        self.assertEqual(public['options'][0]['image_url'], url)
        self.assertNotIn('image_url', public['options'][1])
        self.assertNotIn('answer', public)

    def test_choice_answer_stays_private_and_is_graded(self):
        source = row('multiple_choice', {'options': [{'id': 'A', 'text': 'Sai'},
            {'id': 'B', 'text': 'Đúng'}]}, {'kind': 'single_choice', 'option_id': 'B'})
        entry = manual_workbook_entry(source)
        self.assertEqual(entry['rule']['answer'], ['B'])
        catalog = object.__new__(WorkbookCatalog)
        catalog.questions = {str(source['id']): entry}
        public = catalog.public(str(source['id']))
        self.assertNotIn('answer', public)
        self.assertNotIn('solution', public)
        event = WorkbookEvent(event_id=uuid4(), revision=entry['revision'], expected_version=0,
                              action='submit', selected=['B'])
        self.assertTrue(transition(entry, initial(), event)['is_correct'])

    def test_edit_changes_revision_and_missing_explanation_is_rejected(self):
        source = row('true_false', {}, {'kind': 'boolean', 'value': True})
        first = manual_workbook_entry(source)
        edited = deepcopy(source)
        edited['explanation'] = 'Lời giải mới'
        self.assertNotEqual(first['revision'], manual_workbook_entry(edited)['revision'])
        edited['explanation'] = None
        with self.assertRaises(ValueError):
            manual_workbook_rule(edited)

    def test_matching_and_fill_rules(self):
        matching = row('matching', {'left_items': [{'id': 'L1', 'text': 'A'}, {'id': 'L2', 'text': 'B'}],
            'right_items': [{'id': 'R2', 'text': '2'}, {'id': 'R1', 'text': '1'}]},
            {'kind': 'matching', 'pairs': [{'left_id': 'L1', 'right_id': 'R1'},
                                          {'left_id': 'L2', 'right_id': 'R2'}]})
        self.assertEqual(manual_workbook_rule(matching)['answer'], ['L1:R1', 'L2:R2'])
        fill = row('fill_answer', {}, {'kind': 'short_text', 'text': 'Máy tính'})
        self.assertEqual(manual_workbook_rule(fill)['answer'], ['answer:Máy tính'])

    def test_source_edit_and_delete_preserve_original_catalog(self):
        source = row('true_false', {}, {'kind': 'boolean', 'value': True})
        qid = str(source['id'])
        base = object.__new__(WorkbookCatalog)
        base.questions = {qid: manual_workbook_entry(source)}
        base.questions[qid]['question']['metadata']['unit_key'] = 'source-question'
        override = dict(id=source_override_id(qid), source_locator='admin_workbook_source_override',
            question_payload={'catalog': 'workbook.source_override.v1', 'target_question_id': qid, 'hidden': False},
            prompt_text='Đề đã sửa', grade_level=3, series_code='CD', lesson_code='A1-B1')
        merged = merge_workbook_rows(base, [override])
        self.assertEqual(merged.get(qid)['question']['content'], 'Đề đã sửa')
        self.assertEqual(base.get(qid)['question']['content'], 'Câu hỏi thử nghiệm')
        self.assertEqual(merged.get(qid)['rule'], base.get(qid)['rule'])
        self.assertNotEqual(merged.get(qid)['revision'], base.get(qid)['revision'])
        corrected = merge_workbook_rows(base, [{**override, 'question_payload': {
            **override['question_payload'], 'rule': {**base.get(qid)['rule'], 'answer': ['false']},
            'solution_text': 'Lời giải đã sửa'}}])
        self.assertEqual(corrected.get(qid)['rule']['answer'], ['false'])
        self.assertEqual(corrected.get(qid)['solution']['content'], 'Lời giải đã sửa')
        self.assertEqual(base.get(qid)['rule']['answer'], ['true'])
        solution_only = merge_workbook_rows(base, [{**override,
            'prompt_text': base.get(qid)['question']['content'],
            'question_payload': {**override['question_payload'], 'preserve_source_revision': True,
                'solution_text': 'Lời giải bổ sung'}}])
        self.assertEqual(solution_only.get(qid)['revision'], base.get(qid)['revision'])
        self.assertEqual(solution_only.get(qid)['solution']['content'], 'Lời giải bổ sung')
        changed_prompt = merge_workbook_rows(base, [{**override,
            'question_payload': {**override['question_payload'], 'preserve_source_revision': True,
                'solution_text': 'Lời giải bổ sung'}}])
        self.assertNotEqual(changed_prompt.get(qid)['revision'], base.get(qid)['revision'])
        hidden = merge_workbook_rows(base, [{**override, 'question_payload': {
            **override['question_payload'], 'hidden': True}}])
        self.assertNotIn(qid, hidden.questions)


if __name__ == '__main__':
    unittest.main()
