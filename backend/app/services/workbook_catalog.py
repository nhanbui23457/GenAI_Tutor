"""Existing source questions, with separately reviewed deterministic answer keys.

Retrieval approval permits source display, not automatic grading. Only entries
in workbook_grading.json have deterministic grading; all others require review.
Never expose solution bundles as question context or serve arbitrary asset paths.
"""
from base64 import b64encode
from copy import copy
from functools import lru_cache
import json
from pathlib import Path
import re
from uuid import NAMESPACE_URL, UUID, uuid5

from psycopg.rows import dict_row

from app.core.errors import APIError
from app.db.client import get_connection
from app.services.retrieval_catalog import ApprovedCorpus, ContextUnavailable, sha
from app.services.textbook_catalog import textbook
from app.services.workbook_rules import valid_option_groups, valid_rule

GRADING = Path(__file__).with_name('data') / 'workbook_grading.json'
# Ghi chú cũ trong dữ liệu nguồn nói câu tự luận "không tự chấm"; nay Tí Bot chấm sau khi nộp.
# Chỉ đổi chữ khi hiển thị: sửa dữ liệu sẽ đổi phiên bản câu hỏi và bắt học sinh làm lại.
OLD_REVIEW_NOTE = 'Em lưu bài làm để thầy cô kiểm tra; câu này không tự chấm.'
NEW_REVIEW_NOTE = 'Tí Bot sẽ chấm theo các cách trả lời hợp lý; thầy cô có thể xem lại.'


def shown_note(note: str | None) -> str | None:
    return note.replace(OLD_REVIEW_NOTE, NEW_REVIEW_NOTE) if note else note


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
                    source_kind=q['metadata'].get('source_kind', 'VBT'), source_note=shown_note(q['metadata'].get('source_note')))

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


def manual_workbook_rule(row: dict) -> dict:
    """Convert an admin workbook exercise into the existing private grading format."""
    payload, answer = row['question_payload'], row['answer_key']
    kind = row['question_type']
    if payload.get('catalog') != 'workbook.v1' or row.get('source_locator') != 'admin_workbook':
        raise ValueError('Not an admin workbook question')
    if kind in {'multiple_choice', 'scenario', 'image'}:
        if answer.get('kind') != 'single_choice' or not isinstance(answer.get('option_id'), str):
            raise ValueError('Invalid choice answer')
        source = payload.get('image_options' if kind == 'image' else 'options', [])
        options = [{'id': item['id'], 'text': item.get('text') or item.get('label'),
                    **({'image_url': item['media_ref']} if kind == 'image' and isinstance(item.get('media_ref'), str)
                       and item['media_ref'].startswith(('/api/v1/', 'https://', 'http://')) else {})}
                   for item in source]
        rule = {'mode': 'single_choice', 'options': options, 'answer': [answer['option_id']]}
    elif kind == 'true_false':
        if answer.get('kind') != 'boolean' or not isinstance(answer.get('value'), bool):
            raise ValueError('Invalid boolean answer')
        rule = {'mode': 'single_choice', 'options': [
            {'id': 'true', 'text': 'Đúng'}, {'id': 'false', 'text': 'Sai'}],
            'answer': ['true' if answer['value'] else 'false']}
    elif kind in {'ordering', 'drag_drop'}:
        if answer.get('kind') != 'ordering' or not isinstance(answer.get('item_ids'), list):
            raise ValueError('Invalid ordering answer')
        rule = {'mode': 'ordering', 'options': payload['items'], 'answer': answer['item_ids']}
    elif kind == 'matching':
        if answer.get('kind') != 'matching' or not isinstance(answer.get('pairs'), list):
            raise ValueError('Invalid matching answer')
        rights = payload['right_items']
        options = [{'id': f"{left['id']}:{right['id']}", 'text': right['text'],
                    'group': left['text']}
                   for left in payload['left_items'] for right in rights]
        rule = {'mode': 'matching', 'options': options,
                'answer': [f"{pair['left_id']}:{pair['right_id']}" for pair in answer['pairs']]}
    elif kind == 'fill_answer':
        if answer.get('kind') != 'short_text' or not isinstance(answer.get('text'), str):
            raise ValueError('Invalid fill answer')
        rule = {'mode': 'fill', 'options': [{'id': 'answer', 'text': 'Đáp án'}],
                'answer': [f"answer:{answer['text']}"]}
    else:
        raise ValueError('Unsupported admin workbook question type')
    if not valid_rule(rule) or not (row.get('explanation') or '').strip():
        raise ValueError('Incomplete admin workbook question')
    return rule


def manual_workbook_entry(row: dict) -> dict:
    """Give an admin-created question the same public shape as a pinned source question."""
    rule = manual_workbook_rule(row)
    qid = str(row['id'])
    prompt = row['prompt_text']
    question = dict(chunk_id=qid, title=f"Câu giáo viên · {prompt.strip()[:60]}",
        content=prompt, content_type='question', content_sha256=sha(prompt.encode()),
        context=[], images=[], source=dict(title='Vở bài tập · Giáo viên biên soạn',
            source_locator='Giáo viên biên soạn'),
        metadata=dict(grade_level=row['grade_level'], series_code=row['series_code'],
            lesson_code=row['lesson_code'], unit_key=f'manual-{qid}', source_kind='VBT'))
    solution = dict(chunk_id=qid, content=row['explanation'], images=[])
    revision = sha(json.dumps([question, solution, rule, 'admin-workbook.v1'],
        sort_keys=True, ensure_ascii=False).encode())
    return dict(question=question, solution=solution, rule=rule, revision=revision)


def source_override_id(question_id: str) -> UUID:
    """One stable database row per pinned source question; no schema change needed."""
    return uuid5(NAMESPACE_URL, f'GenAI_Tutor:workbook-source-override:{question_id}')


def merge_workbook_rows(base: WorkbookCatalog, rows: list[dict]) -> WorkbookCatalog:
    if not rows:
        return base
    merged = copy(base)
    merged.questions = dict(base.questions)
    for row in rows:
        try:
            if row['source_locator'] == 'admin_workbook_source_override':
                payload = row['question_payload']
                if payload.get('catalog') != 'workbook.source_override.v1':
                    raise ValueError('Invalid source override')
                qid = payload['target_question_id']
                if (str(row['id']) != str(source_override_id(qid)) or qid not in base.questions
                        or not isinstance(payload.get('hidden'), bool)):
                    raise ValueError('Unknown source question')
                source = base.questions[qid]
                meta = source['question']['metadata']
                if (meta['grade_level'], meta['series_code'], meta['lesson_code']) != (
                        row['grade_level'], row['series_code'], row['lesson_code']):
                    raise ValueError('Source lesson mismatch')
                if payload['hidden']:
                    merged.questions.pop(qid, None)
                    continue
                prompt = row['prompt_text']
                if not isinstance(prompt, str) or not prompt.strip():
                    raise ValueError('Empty source override')
                rule = payload.get('rule', source['rule'])
                if ((source['rule'] is None) != (rule is None) or
                        (rule is not None and rule.get('mode') != source['rule']['mode'])):
                    raise ValueError('Source grading mode changed')
                if rule is not None and not valid_rule(rule):
                    raise ValueError('Invalid source grading rule')
                solution = source['solution']
                if 'solution_text' in payload:
                    content = payload['solution_text']
                    if content is not None and not isinstance(content, str):
                        raise ValueError('Invalid source solution')
                    if content is not None and (content or solution):
                        solution = dict(solution, content=content) if solution else dict(
                            chunk_id=qid, content=content, images=[])
                question = dict(source['question'], content=prompt, content_sha256=sha(prompt.encode()))
                same_question = prompt == source['question']['content'] and rule == source['rule']
                revision = (source['revision'] if payload.get('preserve_source_revision') is True and same_question
                    else sha(json.dumps([source['revision'], prompt, rule,
                        solution['content'] if solution else None, 'admin-source-override.v1'],
                        sort_keys=True, ensure_ascii=False).encode()))
                merged.questions[qid] = dict(source, question=question, rule=rule, solution=solution,
                    revision=revision)
            elif row['source_locator'] == 'admin_workbook' and row['review_status'] == 'approved' and row['is_active']:
                merged.questions[str(row['id'])] = manual_workbook_entry(row)
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            raise APIError(503, 'workbook_manual_invalid', 'Câu Vở bài tập do giáo viên chỉnh sửa chưa hợp lệ.') from exc
    return merged


def workbook_catalog_with_manual() -> WorkbookCatalog:
    """Load admin questions and source edits per request across backend workers."""
    with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("""SELECT x.*, l.code AS lesson_code, e.grade_level, s.code AS series_code
            FROM public.exercises x JOIN public.lessons l ON l.id=x.lesson_id
            JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id
            JOIN public.textbook_editions e ON e.id=t.textbook_edition_id
            JOIN public.book_series s ON s.id=e.book_series_id
            WHERE x.source_type='vbt'
              AND x.source_locator IN ('admin_workbook', 'admin_workbook_source_override')
              AND l.is_active AND t.is_active""")
        rows = cur.fetchall()
    return merge_workbook_rows(workbook_catalog(), rows)
