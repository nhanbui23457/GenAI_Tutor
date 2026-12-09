"""Approved six-record resolver, file-only corpus and fake retrieval/provider."""
from copy import deepcopy
from dataclasses import replace
import json
from uuid import UUID, uuid4

import pytest

from app.core.config import Settings
from app.schemas.retrieval import RetrievalResult
from app.services.retrieval_catalog import ApprovedCorpus
from app.tutor_mock.lesson_bindings import ApprovedLessonResolver, APPROVAL_PATH, configured_context
from app.tutor_mock.curriculum_context import Week6ContextBuilder
from app.tutor_mock.provider import FakeGeminiProvider, generate
from app.tutor_mock.reducer import reduce
from fixtures import state, request, POLICY

RECORD = json.loads(APPROVAL_PATH.read_bytes())
ROWS = RECORD['bindings']
L1, L2 = UUID(ROWS[0]['lesson_id']), UUID(ROWS[3]['lesson_id'])
IDS = [r['chunk_id'] for r in ROWS]


def catalog(_ids):
    return {r['lesson_id']: dict(id=UUID(r['lesson_id']), code=r['lesson_code'],
        topic_code=r['topic_code'], textbook_edition_id=UUID(RECORD['scope']['textbook_edition_id']),
        grade_level=3, subject_code='TIN_HOC', series_code='CD', is_active=True) for r in ROWS}


class CorpusDouble:
    def __init__(self, case=None):
        self.real = ApprovedCorpus()
        self.approved_ids = set(self.real.approved_ids)
        self.warning_ids = set(self.real.warning_ids)
        self.case = case
        if case == 'revoked': self.approved_ids.remove(IDS[-1])
        if case == 'warning': self.warning_ids.add(IDS[-1])

    def allowed(self, *args):
        result = self.real.allowed(*args)
        if self.case == 'missing': result.pop(IDS[-1])
        return result

    def bundle(self, cid):
        item = self.real.bundle(cid)
        if cid != IDS[-1]: return item
        if self.case == 'hash': item['content_sha256'] = '0'*64
        if self.case == 'text': item['content'] = 'PRIVATE_ANSWER_KEY'
        if self.case == 'key': item['knowledge_units'][0]['proposal_key'] = 'wrong'
        if self.case == 'role': item['knowledge_units'][0]['role'] = 'supporting'
        if self.case == 'question': item['content_type'] = 'question'
        if self.case == 'solution': item['content_type'] = 'solution'
        if self.case == 'source': item['source']['id'] = str(uuid4())
        if self.case == 'context': item['context_chunk_ids'] = ['private-solution']
        return item


class ApprovedRag:
    def __init__(self, ids=IDS):
        self.corpus = ApprovedCorpus()
        self.ids = list(ids)
        self.queries = []
        self.items = None

    def factory(self): return self

    def retrieve(self, query):
        self.queries.append(query)
        items = self.items if self.items is not None else [dict(self.corpus.bundle(cid), score=.99) for cid in self.ids]
        return RetrievalResult(status='ok' if items else 'no_match', query=query.question,
            grade_level=query.grade_level, series_code=query.series_code, items=items)


def build(lid=L1, ids=IDS, resolver=None):
    resolver = resolver or ApprovedLessonResolver(catalog_loader=catalog)
    rag = ApprovedRag(ids)
    current = state('lesson')
    current = replace(current, context=current.context.model_copy(update={'lesson_id': lid}))
    req = request(current, 'observe')
    effect = reduce(current, req, POLICY, message_id=uuid4(), attempt_id=uuid4())
    builder = Week6ContextBuilder(rag.factory, lesson_binding_loader=resolver,
        lesson_loader=lambda value: dict(id=value, grade_level=3, series_code='CD', title='Lesson'))
    return builder.build(current, req, effect), rag


@pytest.mark.parametrize('lid,expected', [(L1, IDS[:3]), (L2, IDS[3:])])
def test_exact_six_records_and_context_isolated_by_lesson(lid, expected):
    resolver = ApprovedLessonResolver(catalog_loader=catalog)
    bindings = resolver(lid)
    assert {b.chunk_id for b in bindings} == set(expected)
    assert all(b.role == 'primary' for b in bindings)
    result, rag = build(lid, resolver=resolver)
    assert result.reason is None and len(rag.queries) == 1
    assert {e.chunk_id for e in result.provider_input.knowledge} == set(expected)
    assert result.provider_input.knowledge[0].chunk_id != IDS[0]
    assert set(result.provider_input.lesson_core_evidence_ids) == set(expected) - {IDS[0]}
    assert not {'question', 'student_answer', 'answer_key', 'rubric'} & {
        k for k,v in result.provider_input.model_dump().items() if v is not None and v != []}


def test_auxiliary_alone_falls_back_without_provider():
    result, _ = build(ids=[IDS[0]])
    assert result.reason == 'insufficient_context'
    assert result.provider_input.knowledge == [] and result.source_refs == ()


@pytest.mark.parametrize('citations', [[IDS[0]], []])
def test_output_cannot_replace_core_with_auxiliary(citations):
    result, _ = build()
    raw = json.dumps(dict(text_display='Auxiliary only', tts_text='Auxiliary only', emotion='neutral', used_evidence_ids=citations))
    generated = generate(FakeGeminiProvider(raw_output=raw), result.provider_input)
    assert generated.reason == 'provider_invalid_output'


def test_core_alone_allowed_and_auxiliary_keeps_original_role():
    result, _ = build(ids=IDS[1:3])
    assert generate(FakeGeminiProvider(), result.provider_input).reason is None
    bindings = ApprovedLessonResolver(catalog_loader=catalog)(L1)
    assert bindings[0].usage == 'auxiliary' and bindings[0].role == 'primary'


@pytest.mark.parametrize('case', ['missing','revoked','warning','hash','text','key','role','question','solution','source','context'])
def test_any_invalid_record_revokes_entire_six_record_batch(case):
    resolver = ApprovedLessonResolver(catalog_loader=catalog, corpus_factory=lambda: CorpusDouble(case))
    assert resolver(L1) == ()  # Fault is in A2-B1; even A1-B1 must fail closed.
    result, rag = build(resolver=resolver)
    assert result.reason == 'insufficient_context' and not rag.queries


@pytest.mark.parametrize('field,value', [('id',uuid4()), ('code','other'), ('topic_code','other'),
    ('textbook_edition_id',uuid4()), ('grade_level',4), ('subject_code','OTHER'), ('series_code','KNTT'), ('is_active',False)])
def test_current_catalog_must_match_full_identity(field, value):
    def bad(ids):
        data = catalog(ids); data[str(L2)][field] = value; return data
    assert ApprovedLessonResolver(catalog_loader=bad)(L1) == ()


def test_unknown_lesson_does_not_touch_catalog_or_rag():
    def deny(*_): raise AssertionError('Must not access catalog')
    resolver = ApprovedLessonResolver(catalog_loader=deny)
    result, rag = build(uuid4(), resolver=resolver)
    assert result.reason == 'insufficient_context' and not rag.queries


@pytest.mark.parametrize('case', ['hash','uuid','missing','revoked','not_found'])
def test_artifact_modification_or_missing_file_denies_all(tmp_path, case):
    data = deepcopy(RECORD); path = tmp_path/'decision.json'
    if case == 'hash': data['bindings'][0]['content_sha256'] = '0'*64
    if case == 'uuid': data['bindings'][0]['lesson_id'] = str(uuid4())
    if case == 'missing': data['bindings'].pop()
    if case == 'revoked': data['bindings'][0]['status'] = 'revoked'
    if case != 'not_found': path.write_text(json.dumps(data), encoding='utf8')
    assert ApprovedLessonResolver(artifact_path=path, catalog_loader=catalog)(L1) == ()


def test_flag_defaults_off_and_only_test_can_opt_in(monkeypatch):
    monkeypatch.delenv('WEEK6_LESSON_RAG_ENABLED', raising=False)
    assert not Settings(app_env='test').week6_lesson_rag_enabled
    for environment in ('production', 'development', 'staging'):
        with pytest.raises(ValueError, match='allowed only in test'):
            Settings(app_env=environment, week6_lesson_rag_enabled=True)
    import app.core.config as config
    monkeypatch.setattr(config, 'get_settings', lambda: Settings(app_env='test', week6_lesson_rag_enabled=True))
    assert isinstance(configured_context().lesson_binding_loader, ApprovedLessonResolver)
