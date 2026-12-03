"""Local reviewed summaries do not widen the old owner-approved lesson bindings."""
from hashlib import sha256
from types import SimpleNamespace

import pytest

from app.core.errors import APIError
from app.schemas.retrieval import RetrievalQuery
from app.services.query_embedding import EmbeddingProfile
from app.services.retrieval_service import RetrievalService
from app.services.study_corpus import DATA, PINS, LocalStudyCorpus, source_digest
from app.services.textbook_catalog import textbook


def test_notes_match_all_missing_book_lessons_and_exclude_question_channels(monkeypatch):
    from app.api.routes import curriculum
    corpus = LocalStudyCorpus()
    assert len(corpus.notes) == 76 and len(corpus.approved_ids) == 525
    monkeypatch.setattr(curriculum, 'get_settings', lambda: SimpleNamespace(
        week6_api_enabled=True, app_env='test', week6_practice_approved_enabled=False, tutor_provider='fake'))
    for grade, series, count in [(3, 'CD', 33), (3, 'CTST', 16), (3, 'KNTT', 16), (4, 'CD', 33), (5, 'CD', 33)]:
        lessons = curriculum.study_catalog(grade, series)
        assert len(lessons) == count and all(row.section_count > 0 for row in lessons)
    for cid, row in corpus.notes.items():
        book = textbook(row['grade_level'], row['series_code'])
        lesson = next(l for l in book['lessons'] if l['lesson_code'] == row['metadata']['lesson_code'])
        assert row['content_type'] == 'summary' and not row['images'] and not row['context']
        assert row['parent_question_id'] is None and not row['knowledge_units']
        assert row['content_sha256'] == sha256(row['content'].encode()).hexdigest()
        assert row['source']['file_checksum'] == book['sha256']
        assert (row['source']['page_start'], row['source']['page_end']) == (lesson['page_start'], lesson['page_end'])
        candidate = dict(chunk_id=cid, content=row['content'], content_hash=row['content_sha256'],
            source_document_id=row['source']['id'], source_checksum=book['sha256'])
        assert corpus.matches_candidate(candidate)
        assert not corpus.matches_candidate({**candidate, 'content': 'unreviewed replacement'})
        assert not corpus.matches_candidate({**candidate, 'source_checksum': '0' * 64})


@pytest.mark.parametrize('name', ['study_notes.json', 'textbook_catalog.json'])
def test_changed_study_source_fails_closed(monkeypatch, name):
    from pathlib import Path
    read = Path.read_bytes
    monkeypatch.setattr(Path, 'read_bytes', lambda p: b'{}' if p == DATA / name else read(p))
    with pytest.raises(APIError) as caught:
        LocalStudyCorpus()
    assert caught.value.code == 'study_catalog_unavailable'


@pytest.mark.parametrize('name', ['study_notes.json', 'textbook_catalog.json'])
def test_source_pin_accepts_git_line_endings_but_rejects_changed_content(name):
    blob = (DATA / name).read_bytes().replace(b'\r\n', b'\n')
    assert source_digest(blob) == source_digest(blob.replace(b'\n', b'\r\n')) == PINS[name]
    assert source_digest(blob + b' ') != PINS[name]


def test_new_notes_use_real_retrieval_ranking_and_recheck_exact_selected_lesson():
    corpus = LocalStudyCorpus()
    rows = [dict(chunk_id=cid, content=p['content'], content_hash=p['content_sha256'], score=.9,
                 source_document_id=p['source']['id'], source_checksum=p['source']['file_checksum'])
            for cid, p in corpus.notes.items()]
    repository = SimpleNamespace(search=lambda **_: rows)  # Deliberately ignores the SQL allowlist.
    embedder = SimpleNamespace(profile=EmbeddingProfile('fixture', 3, 'test'), embed_query=lambda _: [1., 0., 0.])
    query = RetrievalQuery(question='Rẽ nhánh hoạt động thế nào?', grade_level=5, series_code='CD', lesson_code='F-B12')
    result = RetrievalService(corpus, repository, embedder).retrieve(query)
    assert len(result.items) == 1
    assert result.items[0].metadata['lesson_code'] == 'F-B12'
    assert result.items[0].source['page_start'] == 79 and result.items[0].source['page_end'] == 81
    assert textbook(5, 'CD')['lessons'][-1]['page_end'] == 86
    assert next(l for l in textbook(5, 'CD')['lessons'] if l['lesson_code'] == 'F-B11')['page_end'] == 78
