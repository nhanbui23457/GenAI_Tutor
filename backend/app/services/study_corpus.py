"""Local SGK summaries checked against supplied books, separate from Week 5 approval.

Adds only textual study summaries, never workbook questions, solutions or UUID
lesson bindings. Enabled for retrieval only by the local Week 6 test gate.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from app.core.errors import APIError
from app.services.retrieval_catalog import ApprovedCorpus

DATA = Path(__file__).with_name('data')
PINS = {
    'study_notes.json': 'a0586843fc3db67c7e8d46f21d504a27dd4e4a1135dd63a778e8df57d7f6e3e4',
    'textbook_catalog.json': '2cff4f45c39870be10b989b9835d1df486a6b0a1fc51f794be06c4296e1400cb',
}


def source_digest(blob: bytes) -> str:
    """Pin JSON content consistently after Git checks it out on either OS."""
    return sha256(blob.replace(b'\r\n', b'\n')).hexdigest()


class LocalStudyCorpus:
    def __init__(self):
        self.base = ApprovedCorpus()
        try:
            inputs = {}
            for name, digest in PINS.items():
                blob = (DATA / name).read_bytes()
                if source_digest(blob) != digest:
                    raise ValueError('Study source requires review')
                inputs[name] = json.loads(blob)
            document = inputs['study_notes.json']
            if document['review_status'] != 'source_checked_local' or len(document['notes']) != 76:
                raise ValueError('Unexpected study review scope')
            self.notes = {}
            consumed = set()
            for book in inputs['textbook_catalog.json']['books']:
                grade, series = book['grade_level'], book['series_code']
                for lesson in book['lessons']:
                    key = f"{grade}/{series}/{lesson['lesson_code']}"
                    if key not in document['notes']:
                        continue
                    text = document['notes'][key]
                    if not isinstance(text, str) or not 1 <= len(text) <= 4000:
                        raise ValueError('Invalid study text')
                    consumed.add(key)
                    cid = str(uuid5(NAMESPACE_URL, 'genai:local-sgk-note:v1:' + key))
                    self.notes[cid] = dict(chunk_id=cid, title='Tóm tắt SGK · ' + lesson['title'], content=text,
                        content_type='summary', content_sha256=sha256(text.encode('utf-8')).hexdigest(),
                        grade_level=grade, series_code=series, knowledge_units=[], context=[],
                        source=dict(id=str(uuid5(NAMESPACE_URL, 'genai:sgk:' + book['sha256'])),
                            title=f'SGK Tin học {grade} {series}', file_name=book['file_name'],
                            file_checksum=book['sha256'], page_start=lesson['page_start'],
                            page_end=lesson['page_end'], page_numbering='printed'),
                        metadata=dict(grade_level=grade, series_code=series, topic_code=lesson['topic_code'],
                            lesson_code=lesson['lesson_code'], corpus_id='local-reviewed-sgk-notes.v1',
                            review_status='source_checked_local'),
                        parent_question_id=None, context_chunk_ids=[], images=[], requires_visual_context=False)
            if consumed != set(document['notes']):
                raise ValueError('Study notes do not match textbook catalog')
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise APIError(503, 'study_catalog_unavailable', 'Kiến thức SGK cần được đối chiếu lại.') from exc
        self.approved_ids = self.base.approved_ids | self.notes.keys()
        self.warning_ids = self.base.warning_ids
        self._chunks = {**self.base._chunks, **{cid: dict(content_type=p['content_type'], metadata=p['metadata'])
                                               for cid, p in self.notes.items()}}

    def allowed(self, grade, series):
        return {**self.base.allowed(grade, series), **{cid: p['content_sha256'] for cid, p in self.notes.items()
            if (grade is None or p['grade_level'] == grade) and (series is None or p['series_code'] == series)}}

    def bundle(self, cid):
        return deepcopy(self.notes[cid]) if cid in self.notes else self.base.bundle(cid)

    def matches_candidate(self, row):
        p = self.notes.get(str(row.get('chunk_id')))
        if p is None:
            return self.base.matches_candidate(row)
        return (row.get('content') == p['content'] and row.get('content_hash') == p['content_sha256']
            and str(row.get('source_document_id')) == p['source']['id']
            and row.get('source_checksum') == p['source']['file_checksum'])
