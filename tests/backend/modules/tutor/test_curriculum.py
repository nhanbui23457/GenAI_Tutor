"""Curriculum wiring: synthetic evidence, fake SDK only, no production approval."""
from dataclasses import replace
import json
from pathlib import Path
from uuid import uuid4

import pytest

from app.tutor_mock.context import LessonEvidenceBinding
from app.tutor_mock.curriculum_context import Week6ContextBuilder
from app.tutor_mock.gemini_provider import create_provider, CURRICULUM_TRANSPORT_INSTRUCTIONS
from app.tutor_mock.provider import ProviderInput, generate
from app.tutor_mock.reducer import reduce
from fixtures import LESSON, POLICY, state, request
from test_b7 import Factory, ClientDouble, settings, response, output
from test_b7_retrieval import ServiceDouble, theory

ROOT = Path(__file__).resolve().parents[4]


def setup(case='valid'):
    current = state('lesson')
    item = theory()
    binding = LessonEvidenceBinding(lesson_id=LESSON, chunk_id=item['chunk_id'],
        knowledge_unit_key='fixture-ku-101', content_sha256=item['content_sha256'], role='primary')
    if case == 'other_lesson':
        binding = binding.model_copy(update={'lesson_id': uuid4()})
    elif case == 'other_ku':
        binding = binding.model_copy(update={'knowledge_unit_key': 'unrelated'})
    elif case == 'hash':
        binding = binding.model_copy(update={'content_sha256': '0'*64})
    elif case == 'role':
        binding = binding.model_copy(update={'role': 'supporting'})
    elif case == 'grade':
        item['grade_level'] = 4
    elif case == 'series':
        item['series_code'] = 'CTST'
    elif case == 'private':
        item['content_type'] = 'solution'
    service = ServiceDouble([item], error=TimeoutError() if case == 'service_error' else None)
    lesson = dict(id=LESSON, grade_level=3, series_code='CD', title='Verified synthetic lesson')
    if case == 'catalog_changed':
        lesson['grade_level'] = 5
    builder = Week6ContextBuilder(service.factory,
        lesson_binding_loader=lambda _: () if case == 'missing' else (binding,),
        lesson_loader=lambda _: lesson)
    req = request(current, 'observe')
    effect = reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    return builder.build(current, req, effect), service


def test_lesson_uses_pinned_relation_and_verified_catalog_topic():
    result, service = setup()
    assert result.reason is None
    assert result.provider_input.backend_step == 'initial'
    assert result.provider_input.backend_hint_level == 1
    assert service.queries[0].question == 'Verified synthetic lesson'
    assert service.queries[0].grade_level == 3 and service.queries[0].series_code == 'CD'
    assert 'PRIVATE_' not in result.provider_input.model_dump_json()
    assert len(result.source_refs) == 1


@pytest.mark.parametrize('case', ['missing','other_lesson','other_ku','hash','role','grade',
                                  'series','private','catalog_changed'])
def test_unverified_lesson_relation_fails_closed(case):
    result, _ = setup(case)
    assert result.reason == 'insufficient_context'
    assert result.provider_input.knowledge == [] and result.source_refs == ()


def test_service_failure_is_distinct_from_missing_relation():
    assert setup('service_error')[0].reason == 'retrieval_unavailable'


def test_default_does_not_infer_a_relation_or_call_rag():
    def deny():
        raise AssertionError('Must not call RAG without bindings')
    current = state('lesson'); req = request(current, 'observe')
    effect = reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    assert Week6ContextBuilder(deny).build(current, req, effect).reason == 'insufficient_context'


@pytest.mark.parametrize('mode,filename', [('lesson','ai_goi_mo.md'), ('practice','luyen_tap_cung_co.md')])
def test_mode_prompts_sent_verbatim_with_backend_fields_only(mode, filename):
    supplied = setup()[0].provider_input
    if mode == 'practice':
        exercise = state().plan[0]
        supplied = ProviderInput(mode=mode, action='submit_answer', scope=state().context,
            practice_disclosure='solution_authorized', question=exercise.public,
            student_answer=exercise.answer_key, is_correct=True, solution_display=exercise.solution)
    factory = Factory()
    result = generate(create_provider(settings(), client_factory=factory, curriculum_modes=True), supplied)
    assert result.generator == 'gemini' and not result.is_fallback
    directory = ROOT/'data_pipeline/Prompt_Socratic'
    expected = '\n\n'.join([(directory/'prompt_socratic_tq.md').read_bytes().decode('utf-8'),
        (directory/filename).read_bytes().decode('utf-8'), CURRICULUM_TRANSPORT_INSTRUCTIONS])
    assert factory.client.calls[0]['config'].system_instruction == expected
    payload = json.loads(factory.client.calls[0]['contents'])
    assert payload['prompt_provenance'] == 'nhan_socratic_' + mode
    assert not {'answer_key','rubric','grading_rubric','accepted_texts'} & payload.keys()
    if mode == 'lesson':
        assert payload['system_state'] == dict(action='quan_sat', step='initial', hint_level=1)
        assert 'solution_display' not in payload
    else:
        assert payload['system_state']['show_answer'] is True
        assert payload['solution_display'] == supplied.solution_display.model_dump()


def test_restricted_practice_does_not_invoke_sdk_even_with_curriculum_enabled():
    factory = Factory()
    supplied = ProviderInput(mode='practice', action='request_hint', scope=state().context,
                             hint_text='Permitted synthetic hint')
    result = generate(create_provider(settings(), client_factory=factory, curriculum_modes=True), supplied)
    assert result.generator == 'backend' and not factory.calls


@pytest.mark.parametrize('mode', ['lesson','practice'])
def test_model_cannot_write_state_or_permissions(mode):
    supplied = setup()[0].provider_input
    if mode == 'practice':
        supplied = ProviderInput(mode=mode, action='reveal_answer', scope=state().context,
            practice_disclosure='solution_authorized', solution_display=state().plan[0].solution)
    factory = Factory(ClientDouble(result=response(output(show_answer=True))))
    result = generate(create_provider(settings(), client_factory=factory, curriculum_modes=True), supplied)
    assert result.reason == 'provider_invalid_output' and result.generator == 'backend'


@pytest.mark.parametrize('filename', ['ai_goi_mo.md','luyen_tap_cung_co.md'])
def test_missing_mode_prompt_falls_back_without_sdk(monkeypatch, filename):
    original = Path.read_bytes
    def read(path):
        if path.name == filename:
            raise FileNotFoundError('PRIVATE_PATH')
        return original(path)
    monkeypatch.setattr(Path, 'read_bytes', read)
    supplied = setup()[0].provider_input
    if filename.startswith('luyen'):
        supplied = ProviderInput(mode='practice', action='reveal_answer', scope=state().context,
            practice_disclosure='solution_authorized', solution_display=state().plan[0].solution)
    factory = Factory()
    result = generate(create_provider(settings(), client_factory=factory, curriculum_modes=True), supplied)
    assert result.reason == 'provider_not_configured' and not factory.calls


def test_textbook_scope_and_complete_page_ranges():
    from app.services.textbook_catalog import textbook
    for grade, series, count in [(3,'CD',33),(3,'CTST',16),(3,'KNTT',16),(4,'CD',33),(5,'CD',33)]:
        book = textbook(grade, series)
        lessons = book['lessons']
        assert len(lessons) == count == len({item['lesson_code'] for item in lessons})
        assert len(book['sha256']) == 64 and book['file_name'].startswith('SGK ')
        for index, item in enumerate(lessons):
            assert item['page_end'] >= item['page_start'] > 0 and item['title'].strip()
            if index:
                assert lessons[index-1]['page_end'] + 1 == item['page_start']
    assert textbook(4,'KNTT') is None and textbook(5,'CTST') is None


def test_textbook_pdf_is_limited_to_lesson_and_validates_source(tmp_path, monkeypatch):
    from hashlib import sha256
    from io import BytesIO
    from types import SimpleNamespace
    from pypdf import PdfReader, PdfWriter
    from app.core.errors import APIError
    from app.services import textbook_catalog as catalog
    writer = PdfWriter()
    for index in range(6):
        writer.add_blank_page(width=100 + index, height=200)
    target = tmp_path/'SGK test.pdf'
    with target.open('wb') as stream:
        writer.write(stream)
    book = dict(grade_level=3, series_code='CD', file_name=target.name,
        sha256=sha256(target.read_bytes()).hexdigest(), pdf_page_offset=1,
        lessons=[dict(lesson_code='A1-B1', title='Test lesson', page_start=2, page_end=3)])
    monkeypatch.setattr(catalog, 'textbook', lambda grade,series: book if (grade,series)==(3,'CD') else None)
    monkeypatch.setattr(catalog, 'get_settings', lambda: SimpleNamespace(curriculum_source_dir=str(tmp_path)))
    result = PdfReader(BytesIO(catalog.lesson_document(3,'CD','A1-B1')))
    assert [float(page.mediabox.width) for page in result.pages] == [102,103]
    assert catalog.lesson_page(3,'CD','A1-B1',2).startswith(b'\xff\xd8')
    for outside in (1,4):
        with pytest.raises(APIError) as missing_page:
            catalog.lesson_page(3,'CD','A1-B1',outside)
        assert missing_page.value.status == 404
    with pytest.raises(APIError) as missing:
        catalog.lesson_document(5,'KNTT','A1-B1')
    assert missing.value.status == 404
    with pytest.raises(APIError):
        catalog.lesson_document(3,'CD','../../SGK test.pdf')
    target.write_bytes(b'changed source')
    with pytest.raises(APIError) as changed:
        catalog.lesson_document(3,'CD','A1-B1')
    assert changed.value.code == 'textbook_source_changed'
