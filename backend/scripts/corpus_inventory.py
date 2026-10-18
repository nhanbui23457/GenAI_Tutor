"""Index question headings in the five DOCX inputs without approving their content."""
from __future__ import annotations

from bisect import bisect_right
import re


def question_inventory(documents: dict, manifest: dict, units: list[dict]) -> dict:
    books = []
    all_questions = []
    for source in manifest['documents']:
        if source['role'] != 'clean_input':
            continue
        key = source['key']
        headings = []
        topic, lesson = '', ''
        for p in documents[key]:
            text = p['text'].strip()
            if re.match(r'CHỦ ĐỀ\b', text, re.IGNORECASE):
                topic, lesson = text, ''
            elif re.match(r'(?:Bài\s+(?:\d+|học)|B\d+\s*:)', text, re.IGNORECASE):
                lesson = text
            match = re.fullmatch(r'Câu\s+([A-Z]*\d+)\s*[:.]?', text)
            if match:
                headings.append(dict(document_key=key, heading_paragraph=p['paragraph'],
                    question_code=match.group(1), topic_heading=topic, lesson_heading=lesson,
                    heading_metadata_status='not_verified', review_status='not_reviewed', unit_key=None))
        starts = [h['heading_paragraph'] for h in headings]
        for u in (u for u in units if u['document_key'] == key):
            index = bisect_right(starts, min(u['question']['paragraphs'])) - 1
            if index < 0 or headings[index]['question_code'] != u['question_code']:
                raise ValueError(f"Reviewed question has no matching source heading: {u['key']}")
            row = headings[index]
            if row['unit_key'] is not None:
                raise ValueError(f"Two reviewed units claim the same question: {u['key']}")
            row.update(unit_key=u['key'], review_status=u['review_status'],
                       topic_code=u['topic_code'], lesson_code=u['lesson_code'])
        for index, row in enumerate(headings):
            row['end_paragraph'] = starts[index+1]-1 if index+1<len(starts) else len(documents[key])
        checked = sum(h['review_status'] == 'source_checked' for h in headings)
        pending = sum(h['review_status'] == 'needs_review' for h in headings)
        books.append(dict(document_key=key, grade_level=source['grade_level'], series_code=source['series_code'],
            source_sha256=source['sha256'], question_headings=len(headings), selected_questions=checked+pending,
            source_checked_questions=checked, needs_review_questions=pending,
            not_reviewed_questions=len(headings)-checked-pending, complete_book=False))
        all_questions.extend(headings)
    return dict(corpus_id=manifest['corpus_id'], purpose='review_queue_only',
        note='Heading inventory is not a content review. Raw topic/lesson labels may contain OCR or source errors. '
             'End paragraphs are scan boundaries, not approved question/solution locators.',
        books=books, questions=all_questions)
