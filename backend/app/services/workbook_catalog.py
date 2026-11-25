"""Existing source questions, with separately reviewed deterministic answer keys.

Retrieval approval permits source display, not automatic grading. Only entries
in workbook_grading.json have deterministic grading; all others require review.
Never expose solution bundles as question context or serve arbitrary asset paths.
"""
from base64 import b64encode
from functools import lru_cache
import json
from pathlib import Path
import re

from app.core.errors import APIError
from app.services.retrieval_catalog import ApprovedCorpus, ContextUnavailable, sha
from app.services.textbook_catalog import textbook
from app.services.workbook_rules import valid_option_groups, valid_rule

GRADING = Path(__file__).with_name('data') / 'workbook_grading.json'


class WorkbookCatalog:
    def __init__(self):
        corpus = ApprovedCorpus()
        grading = json.loads(GRADING.read_text(encoding='utf-8'))['questions']
        self.questions = {}
        solutions = {c['parent_question_id']: c for cid, c in corpus._chunks.items()
                     if cid in corpus.approved_ids and c['content_type'] == 'solution'}
        for cid in sorted(corpus.approved_ids):
            raw = corpus._chunks[cid]
            if raw['content_type'] != 'question':
                continue
            try:
                question = corpus.bundle(cid)
            except ContextUnavailable:
                continue
            meta = question['metadata']
            book = textbook(meta['grade_level'], meta['series_code'])
            if not book or meta['lesson_code'] not in {l['lesson_code'] for l in book['lessons']}:
                continue
            if any(c['content_type'] not in {'question', 'theory', 'summary'} for c in question['context']):
                continue
            solution = None
            if cid in solutions:
                try:
                    solution = corpus.bundle(solutions[cid]['id'])
                except ContextUnavailable:
                    pass
            rule = grading.get(cid)
            if rule:
                if (not solution or rule['question_sha256'] != question['content_sha256']
                        or rule['solution_sha256'] != solution['content_sha256']):
                    raise APIError(503, 'workbook_revision_changed', 'Câu hỏi cần được kiểm tra lại.')
                if not valid_rule(rule):
                    raise APIError(503, 'workbook_rule_invalid', 'Cách chấm câu hỏi chưa hợp lệ.')
            revision = sha(json.dumps([question, solution, rule, 'workbook.v1'], sort_keys=True,
                                      ensure_ascii=False).encode())
            self.questions[cid] = dict(question=question, solution=solution, rule=rule, revision=revision)
        if set(grading) - set(self.questions):
            raise APIError(503, 'workbook_rule_orphan', 'Câu hỏi chấm điểm không có nguồn hợp lệ.')
        from app.services.workbook_sources import load_source_questions
        keys = {r['question']['metadata']['unit_key'] for r in self.questions.values()}
        by_unit = {r['question']['metadata']['unit_key']: qid for qid, r in self.questions.items()}
        for qid, row in load_source_questions(keys):
            unit = row['question']['metadata']['unit_key']
            if unit in by_unit:
                original = self.questions[by_unit[unit]]
                if (original['rule'] or not row['rule'] or not row['solution'] or
                        row['question']['metadata'].get('reviewed_question_sha256') != original['question']['content_sha256']):
                    raise APIError(503, 'workbook_revision_changed', 'Câu hỏi cần được kiểm tra lại.')
                # Keep the original public question and ID, and retain old attempts by revision.
                original.update(solution=row['solution'], rule=row['rule'])
                original['revision'] = sha(json.dumps([original['question'], row['solution'], row['rule'],
                    'source-supplement.v1'], sort_keys=True, ensure_ascii=False).encode())
            else:
                self.questions[qid] = row

    def get(self, question_id: str):
        if question_id not in self.questions:
            raise APIError(404, 'workbook_question_not_found', 'Không tìm thấy câu hỏi.')
        return self.questions[question_id]

    def lesson(self, grade: int, series: str, code: str):
        def order(qid):
            meta = self.questions[qid]['question']['metadata']
            number = meta.get('question_number') or meta['unit_key'].rsplit('-', 1)[-1]
            match = re.fullmatch(r'([A-Z]*)(\d+)', number)
            return (int(match[2]) if match else 100000, number, qid)
        return sorted([qid for qid, row in self.questions.items()
                       if (row['question']['metadata']['grade_level'], row['question']['metadata']['series_code'],
                           row['question']['metadata']['lesson_code']) == (grade, series, code)],
                      key=order)

    def public(self, qid: str):
        row = self.get(qid)
        q, rule = row['question'], row['rule']
        return dict(id=qid, title=q['title'], prompt=q['content'], revision=row['revision'],
                    context=[dict(title=c['title'], content=c['content']) for c in q['context']],
                    images=[f'/api/v1/workbook/questions/{qid}/images/{i}' for i in range(len(q['images']))],
                    source_title=q['source']['title'], source_locator=q['source']['source_locator'],
                    response_mode=rule['mode'] if rule else 'written',
                    options=rule['options'] if rule else [], has_solution=row['solution'] is not None,
                    source_kind=q['metadata'].get('source_kind', 'VBT'), source_note=q['metadata'].get('source_note'))

    @staticmethod
    def asset(image: dict) -> bytes:
        if 'pdf_source' in image:
            from app.services.workbook_sources import source_image
            return source_image(image)
        root = Path(__file__).resolve().parents[3] / 'backend/rag/week3/output'
        path = (root / image['path']).resolve()
        if not path.is_relative_to((root / 'assets').resolve()):
            raise APIError(404, 'workbook_image_missing', 'Không tìm thấy hình của câu hỏi.')
        blob = path.read_bytes()
        if sha(blob) != image['sha256']:
            raise APIError(503, 'workbook_image_changed', 'Hình của câu hỏi cần kiểm tra lại.')
        return blob

    def answer_display(self, qid: str):
        solution = self.get(qid)['solution']
        if not solution:
            return None
        # A solution bundle also includes the question; don't repeat its images.
        images = [im for im in solution['images'] if im['owner_chunk_id'] == solution['chunk_id']]
        return dict(text=solution['content'], images=[
            'data:image/png;base64,' + b64encode(self.asset(im)).decode('ascii') for im in images])


@lru_cache(maxsize=1)
def workbook_catalog():
    return WorkbookCatalog()
