"""Pinned question/solution regions from user-supplied PDFs, kept out of RAG.

Only catalogued question regions may be served publicly. Answer regions are
rendered by WorkbookCatalog.answer_display after the existing reveal checks.
"""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from app.core.config import get_settings
from app.core.errors import APIError
from app.services.textbook_catalog import ROOT, textbook

INDEX = Path(__file__).with_name('data') / 'workbook_sources.json'


def _overlap(a, b):
    return a[0] == b[0] and max(a[1], b[1]) < min(a[3], b[3]) and max(a[2], b[2]) < min(a[4], b[4])


def load_source_questions(existing_keys):
    data = json.loads(INDEX.read_text(encoding='utf-8'))
    sources = {s['id']: s for s in data['sources']}
    private = {}
    for q in data['questions']:
        private.setdefault(q['source_id'], []).extend(q['solution_regions'])
    seen = set()
    for entry in data['questions']:
        source = sources[entry['source_id']]
        grade, series, code = source['grade_level'], source['series_code'], source['lesson_code']
        book = textbook(grade, series)
        if not book or code not in {l['lesson_code'] for l in book['lessons']}:
            raise ValueError('Workbook source does not belong to the selected curriculum')
        key = f"vbt-{series.lower()}{grade}-{code}-{entry['number']}"
        if key in seen:
            raise ValueError('Duplicate workbook source question')
        seen.add(key)
        question_regions = entry['question_regions'] + entry.get('context_regions', [])
        for region in question_regions + entry['solution_regions']:
            page, x0, y0, x1, y1 = region
            if not (isinstance(page, int) and 0 <= page < source['pages']
                    and 0 <= x0 < x1 <= 2000 and 0 <= y0 < y1 <= 2000):
                raise ValueError('Invalid workbook source region')
        if not entry['question_regions'] or any(_overlap(a, b) for a in question_regions for b in private[source['id']]):
            raise ValueError('Public question overlaps an answer region')
        if key in existing_keys and not entry.get('reviewed_question_sha256'):
            continue  # Keep every previously published question/revision/history.
        qid = str(uuid5(NAMESPACE_URL, 'source-workbook:' + key))
        def assets(regions, owner):
            return [dict(pdf_source={k: source[k] for k in ('path', 'sha256')}, region=r,
                         owner_chunk_id=owner) for r in regions]
        prompt = entry.get('prompt') or 'Em đọc đề và các hình dưới đây rồi làm bài.'
        question = dict(chunk_id=qid, title=f"{source['kind']} · {code} · Câu {entry['number']}",
                        content=prompt, content_type='question', content_sha256=sha256(prompt.encode()).hexdigest(),
                        context=[], images=assets(question_regions, qid),
                        source=dict(title=source['title'], source_locator=source['path']),
                        metadata=dict(grade_level=grade, series_code=series, lesson_code=code,
                                      unit_key=key, question_number=entry['number'], source_kind=source['kind'],
                                      source_note=entry.get('source_note') or entry.get('solution_withheld_reason'),
                                      docx_paragraphs=[100000]))
        if entry.get('reviewed_question_sha256'):
            question['metadata']['reviewed_question_sha256'] = entry['reviewed_question_sha256']
        sid = str(uuid5(NAMESPACE_URL, 'source-workbook-solution:' + key))
        solution = (dict(chunk_id=sid, content=entry.get('solution_text') or 'Lời giải tham khảo từ tài liệu gốc.',
                         images=assets(entry['solution_regions'], sid))
                    if not entry.get('solution_withheld_reason') and
                    (entry['solution_regions'] or entry.get('solution_text')) else None)
        rule = entry.get('rule')
        if rule:
            from app.services.workbook_rules import valid_rule
            if not solution or not valid_rule(rule):
                raise ValueError('Invalid source answer key')
        revision = sha256(json.dumps([question, solution, rule, 'source-workbook.v1'],
                                    ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        yield qid, dict(question=question, solution=solution, rule=rule, revision=revision)


@lru_cache(maxsize=8)
def _verified(path: str, modified: int, size: int, expected: str):
    blob = Path(path).read_bytes()
    if len(blob) != size or sha256(blob).hexdigest() != expected:
        raise APIError(503, 'workbook_source_changed', 'Tài liệu bài tập đã thay đổi; cần kiểm tra lại.')
    return blob


@lru_cache(maxsize=64)
def _render(blob: bytes, region: tuple):
    import pymupdf
    with pymupdf.open(stream=blob, filetype='pdf') as doc:
        page, *coordinates = region
        if not 0 <= page < len(doc) or not doc[page].rect.contains(pymupdf.Rect(coordinates)):
            raise APIError(503, 'workbook_source_changed', 'Vùng đề bài chưa khớp tài liệu gốc.')
        return doc[page].get_pixmap(matrix=pymupdf.Matrix(2.5, 2.5),
                                   clip=pymupdf.Rect(coordinates), alpha=False).tobytes('png')


def source_image(asset):
    try:
        return _source_image(asset)
    except APIError as error:
        # Without the PDF on this computer, use the crop pre-rendered into the database.
        from app.services.source_images import MISSING_SOURCE, get, region_key
        stored = (get(region_key(asset['pdf_source']['sha256'], asset['region']))
                  if error.code in MISSING_SOURCE else None)
        if stored is None:
            raise
        return stored


def source_pdf(source: dict) -> bytes:
    """Verified bytes of one VBT PDF from the local source folder."""
    root = Path(get_settings().curriculum_source_dir or ROOT / 'tài liệu gốc sgk, vbt').resolve()
    path = (root / source['path']).resolve()
    if not path.is_relative_to(root) or not path.suffix.lower() == '.pdf':
        raise APIError(404, 'workbook_image_missing', 'Không tìm thấy hình của câu hỏi.')
    try:
        stat = path.stat()
        return _verified(str(path), stat.st_mtime_ns, stat.st_size, source['sha256'])
    except OSError as exc:
        raise APIError(503, 'workbook_source_unavailable', 'Chưa đọc được tài liệu bài tập gốc.') from exc


def _source_image(asset):
    source = asset['pdf_source']
    root = Path(get_settings().curriculum_source_dir or ROOT / 'tài liệu gốc sgk, vbt').resolve()
    path = (root / source['path']).resolve()
    if not path.is_relative_to(root) or not path.suffix.lower() == '.pdf':
        raise APIError(404, 'workbook_image_missing', 'Không tìm thấy hình của câu hỏi.')
    try:
        stat = path.stat()
        blob = _verified(str(path), stat.st_mtime_ns, stat.st_size, source['sha256'])
        return _render(blob, tuple(asset['region']))
    except OSError as exc:
        raise APIError(503, 'workbook_source_unavailable', 'Chưa đọc được tài liệu bài tập gốc.') from exc
