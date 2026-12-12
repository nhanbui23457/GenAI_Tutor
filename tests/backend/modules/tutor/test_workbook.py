"""Source display, grading boundaries and public/private separation, offline."""
from copy import deepcopy
from uuid import uuid4

import pytest
from fastapi import FastAPI

from app.api.dependencies import current_student
from app.core.errors import APIError, install_error_handlers
from app.services.workbook_catalog import workbook_catalog
from app.services.workbook_service import WorkbookEvent, initial, transition, eligible, view
from test_api import asgi_client


def row(prefix):
    return next((qid, r) for qid, r in workbook_catalog().questions.items() if qid.startswith(prefix))


def event(r, state, action='submit', **kwargs):
    return WorkbookEvent(event_id=uuid4(), revision=r['revision'], expected_version=state['version'], action=action, **kwargs)


def test_source_bank_never_exposes_keys_or_solution_context():
    catalog = workbook_catalog()
    scopes, lessons = set(), set()
    for qid, r in catalog.questions.items():
        public = catalog.public(qid)
        assert set(public) == {'id', 'title', 'prompt', 'revision', 'context', 'images', 'source_title',
                               'source_locator', 'response_mode', 'options', 'has_solution', 'source_kind', 'source_note'}
        assert public['prompt'] == r['question']['content']
        assert all(c['content_type'] in {'question', 'theory', 'summary'} for c in r['question']['context'])
        assert view(qid, initial())['solution'] is None
        m = r['question']['metadata']
        scopes.add((m['grade_level'], m['series_code']))
        lessons.add((m['grade_level'], m['series_code'], m['lesson_code']))
        assert qid in catalog.lesson(m['grade_level'], m['series_code'], m['lesson_code'])
    assert scopes == {(3, 'CD'), (3, 'CTST'), (3, 'KNTT'), (4, 'CD'), (5, 'CD')}
    assert len(catalog.questions) == 662 and len(lessons) == 131
    assert sum(r['rule'] is not None for r in catalog.questions.values()) == 251
    assert sum(r['question']['metadata'].get('corpus_id') == 'week3-five-books-review'
               for r in catalog.questions.values()) == 189


@pytest.mark.parametrize('key,correct,wrong', [
    ('vbt-cd3-A1-B1-A5', ['4'], ['1']),
    ('vbt-cd3-D-B1-D1', ['1', '2', '3'], ['1']),
    ('vbt-cd5-A-B1-1', ['E'], ['A']),
    ('vbt-cd3-D-B1-D5', ['2'], ['1']),
    ('vbt-cd3-A1-B2-A11', ['3'], ['4']),
    ('vbt-cd3-C2-B2-C16', ['1', '3', '4'], ['2']),
    ('vbt-cd4-E2-B4-32', ['2', '3'], ['1']),
    ('vbt-cd4-E2-B4-34', ['D'], ['C']),
    ('vbt-cd4-E2-B4-35', ['D'], ['B']),
    ('vbt-cd4-F-B3-11', ['D'], ['A']),
    ('vbt-cd4-F-B3-14', ['D'], ['B']),
    ('vbt-cd4-F-B4-16', ['C'], ['A']),
    ('vbt-cd4-F-B4-17', ['B'], ['C']),
    ('vbt-kntt3-B4-9', ['2', '1', '3'], ['1', '2', '3']),
    ('vbt-kntt3-B4-10', ['3', '2', '1'], ['1', '2', '3']),
    ('vbt-cd4-D-B1-3', ['3', '4'], ['1']),
    ('vbt-kntt3-B1-2', ['2'], ['1']),
    ('vbt-ctst3-B9-2', ['b-D', 'a-E'], ['a-A', 'b-D']),
    ('vbt-ctst3-B14-1', ['a1-neu', 'a2-thi', 'b1-neu', 'b2-thi', 'c1-neu', 'c2-thi'],
     ['a1-thi', 'a2-neu', 'b1-neu', 'b2-thi', 'c1-neu', 'c2-thi']),
    ('vbt-ctst3-B10-2', list('BEDCA'), list('ABCDE')),
    ('vbt-ctst3-B10-3', list('DBCA'), list('ABCD')),
    ('vbt-ctst3-B11B-1', list('BCA'), list('ABC')),
    ('vbt-ctst3-B12-4', list('CAB'), list('ABC')),
    ('vbt-ctst3-B12-5', list('BADC'), list('ABCD')),
    ('vbt-cd4-E2-B6-40', list('13245'), list('12345')),
    ('vbt-cd5-B-B2-7', list('136452'), list('123456')),
    ('vbt-cd5-E2-B1-35', list('132'), list('123')),
    ('vbt-cd3-A1-B1-A4', ['1-c', '2-d', '3-b', '4-a'], ['1-a', '2-d', '3-b', '4-a']),
    ('vbt-cd3-D-B1-D2', ['1-d', '2-c', '3-b', '4-a'], ['1-a', '2-c', '3-b', '4-a']),
    ('vbt-kntt3-B2-4', ['1-c', '2-a', '3-b'], ['1-a', '2-a', '3-b']),
    ('vbt-kntt3-B4-5', ['1-b', '2-a', '3-e', '4-d', '5-c'], ['1-a', '2-a', '3-e', '4-d', '5-c']),
])
def test_new_source_choices_grade_and_keep_answers_locked(key, correct, wrong):
    qid, r = next((qid, r) for qid, r in workbook_catalog().questions.items()
                  if r['question']['metadata']['unit_key'] == key)
    # Mỗi câu chỉ được nộp một lần (nộp cả bài); đúng/sai chấm trên trạng thái mới.
    p = transition(r, initial(), event(r, initial(), selected=wrong))
    assert p['is_correct'] is False and not eligible(r, p)
    assert view(qid, p)['solution'] is None
    p = transition(r, initial(), event(r, initial(), selected=correct))
    assert p['is_correct'] is True and not eligible(r, p)  # chưa nộp cả bài
    assert eligible(r, p, lesson_submitted=True)
    assert view(qid, p)['solution'] is None


def test_missing_vbt_uses_labelled_sgk_and_ambiguous_sources_never_auto_grade():
    catalog = workbook_catalog()
    for code, count in [('A3-B3', 5), ('B-B2', 7)]:
        ids = catalog.lesson(3, 'CD', code)
        assert len(ids) == count
        for qid in ids:
            q = catalog.public(qid)
            assert q['source_kind'] == 'SGK' and q['response_mode'] == 'written'
            r = catalog.get(qid)
            p = transition(r, initial(), event(r, initial(), text='Em đã thử thực hiện theo hướng dẫn.'))
            assert p['is_correct'] is None and p['status'] == 'needs_review'
    notes = [r for r in catalog.questions.values() if r['question']['metadata'].get('source_note')]
    assert len(notes) == 12
    assert all(r['rule'] is None and r['solution'] is None for r in notes)


def test_source_index_rejects_public_region_overlapping_any_solution(tmp_path, monkeypatch):
    import json
    from app.services import workbook_sources as sources
    data = json.loads(sources.INDEX.read_text(encoding='utf-8'))
    q = next(q for q in data['questions'] if q['solution_regions'])
    q['question_regions'] = q['solution_regions']
    path = tmp_path / 'index.json'
    path.write_text(json.dumps(data), encoding='utf-8')
    monkeypatch.setattr(sources, 'INDEX', path)
    with pytest.raises(ValueError, match='overlaps'):
        list(sources.load_source_questions(set()))


def test_source_crop_verifies_hash_bounds_and_path_without_exposing_answer(tmp_path, monkeypatch):
    from hashlib import sha256
    from io import BytesIO
    from types import SimpleNamespace
    from PIL import Image
    import pymupdf
    from app.services import workbook_sources as sources
    doc = pymupdf.open()
    page = doc.new_page(width=200, height=200)
    page.draw_rect(pymupdf.Rect(0, 0, 200, 90), color=(1, 0, 0), fill=(1, 0, 0))
    page.draw_rect(pymupdf.Rect(0, 110, 200, 200), color=(0, 0, 1), fill=(0, 0, 1))
    blob = doc.tobytes(); doc.close()
    path = tmp_path / 'source.pdf'; path.write_bytes(blob)
    monkeypatch.setattr(sources, 'get_settings', lambda: SimpleNamespace(curriculum_source_dir=str(tmp_path)))
    asset = dict(pdf_source=dict(path='source.pdf', sha256=sha256(blob).hexdigest()), region=[0, 5, 5, 195, 85])
    image = Image.open(BytesIO(sources.source_image(asset))).convert('RGB')
    assert all(red > 250 and green < 5 and blue < 5 for red, green, blue in image.getdata())
    with pytest.raises(APIError) as denied:
        sources.source_image({**asset, 'region': [0, 0, 0, 300, 300]})
    assert denied.value.code == 'workbook_source_changed'
    with pytest.raises(APIError) as denied:
        sources.source_image({**asset, 'pdf_source': {**asset['pdf_source'], 'path': '../source.pdf'}})
    assert denied.value.status == 404
    path.write_bytes(blob + b'changed')
    with pytest.raises(APIError) as changed:
        sources.source_image(asset)
    assert changed.value.code == 'workbook_source_changed'


@pytest.mark.parametrize('prefix,right,wrong', [
    ('1433dc26', ['2'], ['1']),                 # F and J, not A and F
    ('00defde4', ['4', '2', '3'], ['2', '3']),  # all benefits; selection order irrelevant
    ('514b6f31', ['2', '3', '1', '4'], ['1', '2', '3', '4']),  # select, cut, cursor, paste
    ('05679273', ['4'], ['2']),               # cooking pot, not TV
])
def test_source_answer_grading_single_attempt_and_reveal(prefix, right, wrong):
    qid, r = row(prefix)
    state = transition(r, initial(), event(r, initial(), selected=wrong))
    assert state['is_correct'] is False and not eligible(r, state)
    with pytest.raises(APIError) as denied:  # không được làm lại câu đã nộp
        transition(r, state, event(r, state, selected=right))
    assert denied.value.code == 'workbook_already_answered'
    state = transition(r, initial(), event(r, initial(), selected=right))
    assert state['is_correct'] is True and state['attempts'] == 1
    assert view(qid, state)['solution'] is None  # vẫn phải bấm xem lời giải
    state = transition(r, state, event(r, state, action='reveal'), lesson_submitted=True)
    assert view(qid, state, lesson_submitted=True)['solution']['text'] == r['solution']['content']


def test_reveal_needs_attempt_and_submitted_lesson():
    qid, r = row('1433dc26')
    with pytest.raises(APIError) as denied:  # chưa làm
        transition(r, initial(), event(r, initial(), action='reveal'), lesson_submitted=True)
    assert denied.value.code == 'workbook_reveal_locked'
    state = transition(r, initial(), event(r, initial(), selected=['1']))
    with pytest.raises(APIError) as denied:  # đã làm nhưng bài chưa nộp
        transition(r, state, event(r, state, action='reveal'))
    assert denied.value.code == 'workbook_reveal_locked'
    assert view(qid, state)['solution'] is None
    assert eligible(r, state, lesson_submitted=True)


def test_written_response_does_not_claim_correctness_or_grade_real_practical_work():
    qid, r = row('e6c708ef')
    state = transition(r, initial(), event(r, initial(), text='Em đã thử tạo tệp Word.'))
    assert state['is_correct'] is None and state['status'] == 'needs_review'
    assert eligible(r, state, lesson_submitted=True) and view(qid, state)['solution'] is None
    no_solution = next(r for r in workbook_catalog().questions.values() if r['solution'] is None)
    state = transition(no_solution, initial(), event(no_solution, initial(), text='Bài làm của em'))
    assert not eligible(no_solution, state, lesson_submitted=True)


@pytest.mark.parametrize('selected', [['bogus'], ['2', '2'], ['1', '2'], []])
def test_single_choice_rejects_invalid_and_duplicate_answers(selected):
    _, r = row('1433dc26')
    with pytest.raises(APIError) as denied:
        transition(r, initial(), event(r, initial(), selected=selected))
    assert denied.value.status == 422


@pytest.mark.parametrize('selected', [[], ['a-E'], ['b-D'], ['a-A', 'a-E'],
                                      ['a-A', 'a-E', 'b-D'], ['a-E', 'b-D', 'b-D']])
def test_grouped_choices_require_one_selection_per_subquestion(selected):
    _, r = row('83f4ca67')
    with pytest.raises(APIError) as denied:
        transition(r, initial(), event(r, initial(), selected=selected))
    assert denied.value.status == 422


def test_grouped_key_validation_rejects_mixed_or_ambiguous_groups():
    from copy import deepcopy
    from app.services.workbook_catalog import valid_option_groups
    _, r = row('83f4ca67')
    assert valid_option_groups(r['rule'])
    mixed = deepcopy(r['rule'])
    mixed['options'][0].pop('group')
    assert not valid_option_groups(mixed)
    mixed = deepcopy(r['rule'])
    mixed['answer'] = ['a-A', 'a-E', 'b-D']
    assert not valid_option_groups(mixed)


def test_matching_requires_each_row_and_keeps_answer_keys_private():
    from app.services.workbook_catalog import valid_option_groups
    qid,r=next((qid,r) for qid,r in workbook_catalog().questions.items()
               if r['question']['metadata']['unit_key']=='vbt-cd3-A1-B1-A4')
    assert r['rule']['mode']=='matching' and valid_option_groups(r['rule'])
    for selected in (['1-c'], ['1-c','1-a','2-d','3-b','4-a']):
        with pytest.raises(APIError) as denied:
            transition(r, initial(), event(r, initial(), selected=selected))
        assert denied.value.status==422
    public=workbook_catalog().public(qid)
    assert public['response_mode']=='matching' and all(o['group'] for o in public['options'])
    assert not {'answer','rule','solution'} & public.keys()
    state=transition(r,initial(),event(r,initial(),selected=['4-a','3-b','2-d','1-c']))
    assert state['is_correct'] is True


def test_ordering_requires_each_step_once_and_rejects_stale_revision():
    _, r = row('514b6f31')
    for selected in (['2', '3', '1'], ['2', '3', '1', '1']):
        with pytest.raises(APIError):
            transition(r, initial(), event(r, initial(), selected=selected))
    e = event(r, initial(), selected=['2', '3', '1', '4'])
    current = transition(r, initial(), e)
    with pytest.raises(APIError) as stale:
        transition(r, current, e)
    assert stale.value.status == 409
    e.revision = '0' * 64
    with pytest.raises(APIError):
        transition(r, initial(), e)


def test_workbook_router_requires_identity_and_never_serves_solution_images(asgi_client, monkeypatch):
    from app.api.routes import workbook
    app = FastAPI()
    install_error_handlers(app)
    app.include_router(workbook.router)
    # Route ảnh giờ gộp cả câu do admin tạo (đọc DB); test này không có DB nên chỉ dùng câu gốc.
    monkeypatch.setattr(workbook, 'workbook_catalog_with_manual', workbook_catalog)
    qid, r = row('1433dc26')
    with asgi_client(app) as client:
        assert client.get('/api/v1/workbook/lessons/3/CD/A3-B1').status_code == 401
        assert client.post(f'/api/v1/workbook/questions/{qid}/events', json=event(r, initial(), selected=['2']).model_dump(mode='json')).status_code == 401
        sid = r['solution']['chunk_id']
        assert client.get(f'/api/v1/workbook/questions/{sid}/images/0').status_code == 404
        assert client.get(f'/api/v1/workbook/questions/{qid}/images/-1').status_code == 404
        app.dependency_overrides[current_student] = lambda: {'id': uuid4()}
        assert client.get('/api/v1/workbook/lessons/5/KNTT/B1').status_code == 404
