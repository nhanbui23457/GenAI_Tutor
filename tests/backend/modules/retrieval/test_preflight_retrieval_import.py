"""Offline preflight tests. Synthetic catalog bindings/vectors exist only in memory."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import NAMESPACE_URL, uuid5

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'backend'))
sys.path.insert(0, str(ROOT/'backend/scripts'))
os.environ['PYTHON_DOTENV_DISABLED'] = '1'
os.environ['DATABASE_URL'] = ''
import preflight_retrieval_import as preflight
from app.services.local_embedding import MODEL_ID, document_input_sha, LocalE5Embedder
from app.services.query_embedding import EmbeddingProfile


def fake_uuid(label):
    return str(uuid5(NAMESPACE_URL, 'unit-test-only:' + label))


def complete_fixture(data):
    """This is not a source resolution tool or a runtime embedding provider."""
    catalog = deepcopy(data['catalog'])
    bindings = {'sources': [], 'knowledge_units': []}
    chunks = {c['id']: c for c in data['dataset']['rag_chunks'] if c['id'] in data['approved_ids']}
    sources = {s['id']: s for s in data['dataset']['source_documents']}
    for sid in sorted({c['source_document_id'] for c in chunks.values()}):
        chunk = next(c for c in chunks.values() if c['source_document_id'] == sid)
        grade, series = chunk['metadata']['grade_level'], chunk['metadata']['series_code']
        book = next((b for b in catalog['book_series'] if b['code'] == series), None)
        if not book:
            book = {'id': fake_uuid(series), 'code': series, 'name': series, 'is_reference': False, 'is_active': True}
            catalog['book_series'].append(book)
        edition = next((e for e in catalog['textbook_editions'] if e['book_series_id'] == book['id'] and e['grade_level'] == grade), None)
        if not edition:
            edition = {'id': fake_uuid(series+str(grade)), 'book_series_id': book['id'], 'grade_level': grade,
                       'subject_code': 'TIN_HOC', 'title': 'Synthetic catalog fixture', 'edition_year': None}
            catalog['textbook_editions'].append(edition)
        bindings['sources'].append({'source_document_id': sid, 'textbook_edition_id': edition['id'],
            'source_sha256': sources[sid]['file_checksum'], 'approved_by_owner': True,
            'decision_ref': 'TEST-ONLY not an actual owner decision', 'evidence_ref': 'TEST-ONLY evidence'})
    definitions = {k['proposal_key']: k for k in data['packet']['by_primary_ku']}
    keys = {d['proposal_key'] for d in data['decisions']['link_decisions'] if d['review_status'] == 'approved'}
    for key in sorted(keys):
        definition = definitions[key]
        ku = next((k for k in catalog['knowledge_units'] if k['code'] == key), None)
        if not ku:
            ku = {'id': fake_uuid(key), 'code': key, 'grade_level': definition['grade_level'], 'domain_code': 'A',
                  'concept_id': catalog['knowledge_concepts'][0]['id'], 'title': 'Synthetic catalog fixture',
                  'learning_objective': definition['learning_objective'], 'scope': 'core', 'confidence': 'high', 'is_active': True}
            catalog['knowledge_units'].append(ku)
        bindings['knowledge_units'].append({'proposal_key': key, 'knowledge_unit_id': ku['id'],
            'objective_sha256': preflight.sha(definition['learning_objective'].encode()),
            'approved_by_owner': True, 'decision_ref': 'TEST-ONLY not an actual owner decision'})
    bundle = SimpleNamespace(profile=EmbeddingProfile(MODEL_ID, 384, 'e5-local-v1-'+'1'*64))
    vectors = {'profile': vars(bundle.profile), 'records': [
        {'chunk_id': c['id'], 'content_hash': c['content_hash'], 'input_sha256': document_input_sha(c['content']),
         'embedding': [1.] + [0.]*383} for c in chunks.values()]}
    # Simulate already authenticated decisions in memory only. Production load
    # obtains these exclusively from the code-pinned owner record allowlist.
    data['binding_authorizations'] = {}
    for section, scope in [('sources', 'source_edition'), ('knowledge_units', 'ku_uuid')]:
        for i, binding in enumerate(bindings[section]):
            ref = 'test-only-authority#'+section+str(i)
            binding['decision_ref'] = ref
            data['binding_authorizations'][ref] = {'scope': scope, 'status': 'approved',
                'binding': {k: binding[k] for k in preflight.BINDING_FIELDS[scope]}, 'record_sha256': 'test-only'}
    return dict(catalog=catalog, bindings=bindings, bundle=bundle, vectors=vectors)


class ImportPreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.original = preflight.load(ROOT)

    def setUp(self):
        self.data = deepcopy(self.original)
        self.kwargs = complete_fixture(self.data)

    def blocked(self, code):
        report = preflight.evaluate(self.data, **self.kwargs)
        self.assertEqual(report['status'], 'blocked')
        self.assertIn(code, report['issue_counts'])
        self.assertFalse(report['ready_for_import'])
        return report

    def test_current_workspace_detects_real_missing_inputs_without_autofill(self):
        self.assertEqual(len(self.original['binding_authorizations']), 10)
        self.assertTrue(all(d['scope'] == 'source_edition' and d['status'] == 'approved'
                            for d in self.original['binding_authorizations'].values()))
        report = preflight.evaluate(self.data)
        self.assertEqual(report['summary'], {'approved_chunks': 449, 'excluded_chunks': 204,
            'approved_primary_links': 449, 'approved_supporting_links': 11, 'sources': 10, 'knowledge_unit_keys': 58,
            'ku_keys_with_existing_catalog_uuid': 3, 'ku_keys_without_catalog_uuid': 55, 'source_warnings_preserved': 78})
        self.assertEqual(report['issue_counts']['source_edition_unresolved'], 10)
        self.assertEqual(report['issue_counts']['ku_uuid_unresolved'], 58)
        self.assertEqual(report['issue_counts']['vector_missing'], 449)
        self.assertTrue(all(k['resolved_knowledge_unit_id'] is None for k in report['ku_checks']))
        self.assertTrue(all(s['resolved_edition_id'] is None for s in report['source_checks']))

    def test_complete_synthetic_fixture_passes_local_checks_but_never_authorizes_import(self):
        original = deepcopy((self.data, self.kwargs))
        report = preflight.evaluate(self.data, **self.kwargs)
        self.assertEqual(report['status'], 'local_checks_passed', report['issue_counts'])
        self.assertEqual(report['issues'], [])
        self.assertFalse(report['ready_for_import'])
        self.assertFalse(report['database_state_verified'])
        self.assertFalse(report['embeddings_generated'])
        self.assertEqual((self.data, self.kwargs), original)

    def test_missing_owner_confirmation_cannot_be_replaced_by_matching_seed(self):
        self.kwargs['bindings']['sources'][0]['approved_by_owner'] = False
        self.blocked('invalid_or_unapproved_source_binding')
        self.kwargs = complete_fixture(self.data)
        self.kwargs['bindings']['knowledge_units'][0]['approved_by_owner'] = False
        self.blocked('invalid_or_unapproved_ku_binding')

    def test_self_declared_flags_and_nonempty_references_are_not_authority(self):
        self.data['binding_authorizations'] = {}
        report = self.blocked('invalid_or_unapproved_source_binding')
        self.assertIn('invalid_or_unapproved_ku_binding', report['issue_counts'])
        self.assertTrue(all(s['resolved_edition_id'] is None for s in report['source_checks']))
        self.assertTrue(all(k['resolved_knowledge_unit_id'] is None for k in report['ku_checks']))

    def test_reference_cannot_be_borrowed_for_another_scope_or_id(self):
        a, b = self.kwargs['bindings']['sources'][:2]
        a['decision_ref'] = b['decision_ref']
        self.blocked('invalid_or_unapproved_source_binding')
        a['decision_ref'] = self.kwargs['bindings']['knowledge_units'][0]['decision_ref']
        self.blocked('invalid_or_unapproved_source_binding')

    def test_known_but_unapproved_binding_decision_does_not_authorize(self):
        binding = self.kwargs['bindings']['knowledge_units'][0]
        self.data['binding_authorizations'][binding['decision_ref']]['status'] = 'needs_review'
        self.blocked('invalid_or_unapproved_ku_binding')

    def test_only_pinned_binding_records_can_be_loaded_and_tampering_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='binding-authority-test-', dir=Path(__file__).parent) as name:
            root = Path(name)
            binding = self.kwargs['bindings']['knowledge_units'][0]
            record = {'kind': 'OWNER_CATALOG_BINDING_DECISIONS', 'version': 1, 'record_id': 'test-only',
                'decisions': [{'decision_id': 'ku-1', 'scope': 'ku_uuid', 'status': 'approved',
                               **{k: binding[k] for k in preflight.BINDING_FIELDS['ku_uuid']}}]}
            path = root/'decision.json'
            path.write_text(json.dumps(record), encoding='utf-8')
            with patch.object(preflight, 'TRUSTED_BINDING_RECORD_SHA256', {}):
                self.assertEqual(preflight.load_binding_authorizations(root), {})
            with patch.object(preflight, 'TRUSTED_BINDING_RECORD_SHA256', {'decision.json': preflight.sha(path.read_bytes())}):
                self.assertIn('test-only#ku-1', preflight.load_binding_authorizations(root))
                path.write_bytes(path.read_bytes()+b' ')
                with self.assertRaisesRegex(ValueError, 'checksum changed'): preflight.load_binding_authorizations(root)

    def test_existing_mapping_approval_cannot_be_promoted_to_catalog_binding_approval(self):
        path = ROOT/preflight.DECISIONS
        with patch.object(preflight, 'TRUSTED_BINDING_RECORD_SHA256', {preflight.DECISIONS: preflight.sha(path.read_bytes())}):
            with self.assertRaisesRegex(ValueError, 'Not a catalog binding decision'):
                preflight.load_binding_authorizations(ROOT)

    def test_source_checksum_and_evidence_are_required(self):
        self.kwargs['bindings']['sources'][0]['source_sha256'] = '0'*64
        self.blocked('invalid_or_unapproved_source_binding')
        self.kwargs = complete_fixture(self.data)
        self.kwargs['bindings']['sources'][0]['evidence_ref'] = ''
        self.blocked('invalid_or_unapproved_source_binding')

    def test_wrong_edition_grade_or_series_is_not_accepted(self):
        binding = self.kwargs['bindings']['sources'][0]
        edition = next(e for e in self.kwargs['catalog']['textbook_editions'] if e['id'] == binding['textbook_edition_id'])
        edition['grade_level'] = 1
        self.blocked('invalid_or_unapproved_source_binding')

    def test_invalid_ku_uuid_grade_objective_or_concept_fk_is_detected(self):
        for field, value in [('id', 'not-a-uuid'), ('grade_level', 1), ('learning_objective', 'Changed objective'), ('concept_id', fake_uuid('missing concept'))]:
            with self.subTest(field=field):
                self.kwargs = complete_fixture(self.data)
                binding = self.kwargs['bindings']['knowledge_units'][0]
                ku = next(k for k in self.kwargs['catalog']['knowledge_units'] if k['id'] == binding['knowledge_unit_id'])
                ku[field] = value
                self.blocked('invalid_or_unapproved_ku_binding')

    def test_out_of_scope_ku_binding_is_rejected(self):
        binding = deepcopy(self.kwargs['bindings']['knowledge_units'][0])
        binding['proposal_key'] = 'g5-organize'
        self.kwargs['bindings']['knowledge_units'].append(binding)
        self.blocked('out_of_scope_ku_binding')

    def test_duplicate_bindings_and_catalog_rows_are_rejected(self):
        self.kwargs['bindings']['sources'].append(deepcopy(self.kwargs['bindings']['sources'][0]))
        self.blocked('duplicate_source_bindings')
        self.kwargs['catalog']['knowledge_units'].append(deepcopy(self.kwargs['catalog']['knowledge_units'][0]))
        self.blocked('duplicate_knowledge_units')

    def test_sequence_conflict_and_missing_source_fk_are_detected(self):
        rows = [c for c in self.data['dataset']['rag_chunks'] if c['id'] in self.data['approved_ids']]
        first = rows[0]; other = next(c for c in rows[1:] if c['source_document_id'] == first['source_document_id'])
        other['sequence_no'] = first['sequence_no']
        self.blocked('duplicate_source_sequence')
        first['source_document_id'] = fake_uuid('missing source')
        self.blocked('missing_source_fk')

    def test_parent_fk_cannot_expand_scope_to_unapproved_chunk(self):
        row = next(c for c in self.data['dataset']['rag_chunks'] if c['id'] in self.data['approved_ids'] and c['content_type'] == 'solution')
        row['parent_question_id'] = self.data['decisions']['scope']['held_software_ids'][0]
        self.blocked('context_outside_approved_scope')

    def test_target_id_and_sequence_collisions_are_reported(self):
        row = next(c for c in self.data['dataset']['rag_chunks'] if c['id'] in self.data['approved_ids'])
        self.kwargs['catalog']['rag_chunks'].append({**row, 'content_hash': '0'*64})
        self.blocked('target_chunk_identity_conflict')
        self.kwargs['catalog']['rag_chunks'][-1]['id'] = fake_uuid('different target id')
        self.blocked('target_sequence_conflict')

    def test_vector_model_dimension_or_version_profile_mismatch_is_reported(self):
        for key, value in [('model', 'wrong model'), ('dimensions', 768), ('version', 'stale version')]:
            with self.subTest(key=key):
                self.kwargs = complete_fixture(self.data)
                self.kwargs['vectors']['profile'] = {**self.kwargs['vectors']['profile'], key: value}
                self.blocked('embedding_profile_mismatch')

    def test_vectors_must_cover_exactly_449_with_no_duplicate_or_204_extra(self):
        self.kwargs['vectors']['records'].pop()
        self.blocked('vector_missing')
        self.kwargs = complete_fixture(self.data)
        self.kwargs['vectors']['records'].append(deepcopy(self.kwargs['vectors']['records'][0]))
        self.blocked('duplicate_vector_chunks')
        self.kwargs['vectors']['records'][-1]['chunk_id'] = self.data['decisions']['scope']['held_software_ids'][0]
        self.blocked('vector_outside_approved_scope')

    def test_vectors_bind_content_hash_and_passage_preprocessing(self):
        self.kwargs['vectors']['records'][0]['input_sha256'] = '0'*64
        self.blocked('vector_content_or_preprocessing_mismatch')
        self.kwargs = complete_fixture(self.data)
        self.kwargs['vectors']['records'][0]['content_hash'] = '0'*64
        self.blocked('vector_content_or_preprocessing_mismatch')

    def test_invalid_dimension_values_and_normalization_are_detected(self):
        for vector in [[1, 0], [float('nan')]*384, [0]*384]:
            self.kwargs['vectors']['records'][0]['embedding'] = vector
            self.blocked('invalid_vector')
        self.kwargs['vectors']['records'][0]['embedding'] = [2.] + [0.]*383
        self.blocked('vector_not_normalized')

    def test_schema_enum_and_changed_content_are_detected(self):
        row = next(c for c in self.data['dataset']['rag_chunks'] if c['id'] in self.data['approved_ids'])
        row['content_type'] = 'invalid'
        self.blocked('invalid_enum_content_type')
        row['content'] = 'Not the accepted content'
        self.blocked('content_hash_mismatch')

    def test_cli_cannot_access_db_network_or_generate_embeddings(self):
        with patch('psycopg.connect', side_effect=AssertionError('DB forbidden')), \
             patch('socket.create_connection', side_effect=AssertionError('Network forbidden')), \
             patch.object(LocalE5Embedder, '_open_runtime', side_effect=AssertionError('Inference forbidden')), \
             redirect_stdout(io.StringIO()) as output:
            code = preflight.main([])
        self.assertEqual(code, 2)
        result = json.loads(output.getvalue())
        self.assertEqual(result['status'], 'blocked')
        self.assertFalse(result['ready_for_import'])
        self.assertFalse(result['database_accessed'])
        self.assertFalse(result['embeddings_generated'])

    def core_fixture(self):
        self.kwargs['bindings']['knowledge_units'] = []
        for table in ('knowledge_units', 'knowledge_concepts', 'chunk_knowledge_map'):
            self.kwargs['catalog'].pop(table, None)
        self.data['binding_authorizations'] = {ref: decision for ref, decision in
            self.data['binding_authorizations'].items() if decision['scope'] == 'source_edition'}

    def test_core_can_pass_without_database_ku_catalog_or_map_but_never_authorizes_import(self):
        self.core_fixture()
        report = preflight.evaluate(self.data, mode='retrieval_core', **self.kwargs)
        self.assertEqual(report['status'], 'local_checks_passed', report['issue_counts'])
        self.assertFalse(report['ready_for_import'])
        self.assertEqual(report['context_bundles_checked'], 449)
        self.assertEqual(report['summary']['approved_primary_links'], 449)
        self.assertEqual(report['summary']['approved_supporting_links'], 11)
        self.assertEqual(report['summary']['excluded_chunks'], 204)
        checks = report['catalog_mapping_checks']
        self.assertEqual(checks['status'], 'deferred_to_full_catalog')
        self.assertEqual(checks['resolved_link_count'], 0)
        self.assertEqual(len(checks['deferred_ku_keys']), 58)
        self.assertEqual(checks['deferred_link_count'], 460)
        self.assertTrue(all(k['resolved_knowledge_unit_id'] is None for k in report['ku_checks']))

    def test_full_catalog_remains_default_and_requires_ku_bindings(self):
        core = preflight.evaluate(self.original, mode='retrieval_core')
        full = preflight.evaluate(self.original)
        self.assertEqual(full['mode'], 'full_catalog')
        self.assertNotIn('ku_uuid_unresolved', core['issue_counts'])
        self.assertEqual(full['issue_counts']['ku_uuid_unresolved'], 58)
        self.assertEqual({k:v for k,v in full['issue_counts'].items() if k != 'ku_uuid_unresolved'}, core['issue_counts'])
        for report in (core, full):
            self.assertEqual(report['issue_counts']['source_edition_unresolved'], 10)
            self.assertEqual(report['issue_counts']['vector_missing'], 449)
            self.assertFalse(report['ready_for_import'])

    def test_core_does_not_accept_self_declared_source_approval(self):
        self.core_fixture()
        self.data['binding_authorizations'] = {}
        report = preflight.evaluate(self.data, mode='retrieval_core', **self.kwargs)
        self.assertEqual(report['issue_counts']['invalid_or_unapproved_source_binding'], 10)
        self.assertEqual(report['status'], 'blocked')

    def test_core_still_rejects_invalid_vectors_wrong_profile_and_out_of_scope_chunks(self):
        self.core_fixture()
        records = self.kwargs['vectors']['records']
        records[0]['embedding'] = [0.]*384
        records[1]['chunk_id'] = self.data['decisions']['scope']['held_software_ids'][0]
        self.kwargs['vectors']['profile'] = {**self.kwargs['vectors']['profile'], 'version': 'wrong'}
        report = preflight.evaluate(self.data, mode='retrieval_core', **self.kwargs)
        for code in ('invalid_vector', 'embedding_profile_mismatch', 'vector_outside_approved_scope', 'vector_missing'):
            self.assertIn(code, report['issue_counts'])
        self.assertEqual(report['status'], 'blocked')

    def test_both_modes_reuse_runtime_context_cycles_and_image_hash_guards(self):
        corpus = preflight.ApprovedCorpus(ROOT)
        cid = next(iter(corpus.approved_ids))
        corpus._entries[cid]['context_chunk_ids'] = [cid]
        visual = next(k for k in corpus.approved_ids if k != cid and corpus._chunks[k]['metadata']['images'])
        corpus._chunks[visual]['metadata']['images'][0]['sha256'] = '0'*64
        with patch.object(preflight, 'ApprovedCorpus', return_value=corpus):
            for mode in preflight.MODES:
                report = preflight.evaluate(self.data, mode=mode, **self.kwargs)
                bad = {i['id'] for i in report['issues'] if i['code'] == 'retrieval_context_unavailable'}
                self.assertTrue({cid, visual} <= bad)
                self.assertEqual(report['status'], 'blocked')

    def target_links(self):
        ku_ids = {b['proposal_key']: b['knowledge_unit_id'] for b in self.kwargs['bindings']['knowledge_units']}
        return [{'chunk_id': d['chunk_id'], 'knowledge_unit_id': ku_ids[d['proposal_key']], 'role': d['selected_role']}
                for d in self.data['decisions']['link_decisions'] if d['review_status'] == 'approved']

    def test_full_catalog_checks_exact_links_and_rejects_conflicting_target_role(self):
        rows = self.target_links()
        self.kwargs['catalog']['chunk_knowledge_map'] = rows
        report = preflight.evaluate(self.data, **self.kwargs)
        self.assertEqual(report['status'], 'local_checks_passed', report['issue_counts'])
        self.assertEqual(report['catalog_mapping_checks']['resolved_link_count'], 460)
        self.assertFalse(report['ready_for_import'])
        rows[0]['role'] = 'supporting' if rows[0]['role'] == 'primary' else 'primary'
        self.blocked('target_chunk_mapping_conflict')

    def test_full_catalog_rejects_duplicate_map_fk_and_second_primary(self):
        row = next(r for r in self.target_links() if r['role'] == 'primary')
        self.kwargs['catalog']['chunk_knowledge_map'] = [row, deepcopy(row)]
        self.blocked('duplicate_target_chunk_mapping')
        self.blocked('multiple_target_primary_mappings')
        self.kwargs['catalog']['chunk_knowledge_map'][-1]['knowledge_unit_id'] = fake_uuid('missing target KU')
        self.blocked('missing_chunk_mapping_fk')

    def test_full_catalog_does_not_promote_the_explicitly_unapproved_null_link(self):
        ku_id = next(b['knowledge_unit_id'] for b in self.kwargs['bindings']['knowledge_units'] if b['proposal_key'] == 'g3-types')
        self.kwargs['catalog']['chunk_knowledge_map'] = [{'chunk_id': 'e2ab7527-d94e-58cd-8dbb-3920742c9bf9',
            'knowledge_unit_id': ku_id, 'role': 'supporting'}]
        self.blocked('target_chunk_mapping_conflict')

    def test_core_reports_ku_checks_deferred_even_if_full_catalog_inputs_are_supplied(self):
        self.kwargs['bindings']['knowledge_units'][0]['approved_by_owner'] = False
        report = preflight.evaluate(self.data, mode='retrieval_core', **self.kwargs)
        self.assertEqual(report['status'], 'local_checks_passed')
        self.assertEqual(report['catalog_mapping_checks']['ignored_ku_binding_count'], 58)
        self.assertTrue(all(k['resolved_knowledge_unit_id'] is None for k in report['ku_checks']))
        self.blocked('invalid_or_unapproved_ku_binding')

    def test_cli_mode_switch_is_offline_and_unknown_mode_is_rejected(self):
        with patch('psycopg.connect', side_effect=AssertionError('DB forbidden')), \
             patch('socket.create_connection', side_effect=AssertionError('Network forbidden')), \
             patch.object(LocalE5Embedder, '_open_runtime', side_effect=AssertionError('Inference forbidden')), \
             redirect_stdout(io.StringIO()) as output:
            code = preflight.main(['--mode', 'retrieval_core'])
        report = json.loads(output.getvalue())
        self.assertEqual(code, 2)
        self.assertEqual(report['mode'], 'retrieval_core')
        self.assertNotIn('ku_uuid_unresolved', report['issue_counts'])
        self.assertFalse(report['ready_for_import'])
        with self.assertRaisesRegex(ValueError, 'Unknown preflight mode'):
            preflight.evaluate(self.data, mode='skip_approval')

    def test_core_dependency_contract_matches_existing_pgvector_sql_and_schema(self):
        from app.db.retrieval_repository import SEARCH_SQL
        tables = set(re.findall(r'(?:FROM|JOIN) public\.(\w+)', SEARCH_SQL))
        self.assertEqual(tables, {'rag_chunks', 'source_documents'})
        self.assertNotIn('knowledge_unit_id', self.original['schema']['rag_chunks'])
        self.assertIn('knowledge_unit_id', self.original['schema']['chunk_knowledge_map'])
        self.assertFalse(self.original['schema']['source_documents']['textbook_edition_id']['nullable'])


if __name__ == '__main__': unittest.main()
