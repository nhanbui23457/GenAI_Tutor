"""Offline import preflight. Reads inputs, emits JSON; no DB or embedding execution.

Exit 0: local checks passed (still NOT import authorization); 2: blocked/incomplete.
Catalog rows from a supplied snapshot or the existing SQL seed are not live DB proof.
"""
from collections import Counter
from copy import deepcopy
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from uuid import UUID

ROOT = Path(__file__).resolve().parents[2]
os.environ['PYTHON_DOTENV_DISABLED'] = '1'
sys.path.insert(0, str(ROOT/'backend'))
from app.core.errors import APIError
from app.services.local_embedding import document_input_sha, inspect_bundle
from app.services.query_embedding import checked_vector
from app.services.retrieval_catalog import ApprovedCorpus, ContextUnavailable, DATASET, DECISIONS, PACKET, sha
from audit_rag_mapping import read_schema, read_seed

# The owner explicitly approved the ten source references and delegated missing
# catalog UUID allocation in Stage 3. Stage-2 mapping approval alone is still
# insufficient. Neither --bindings nor --catalog-snapshot can register authority.
TRUSTED_BINDING_RECORD_SHA256: dict[str, str] = {
    'backend/rag/week5/stage3_catalog_owner_decisions.json':
        '9b1633669e62b65c2955f914673d0242813ac5de3957f1a7c1988101d4e03d01',
}
BINDING_FIELDS = {
    'source_edition': ('source_document_id', 'textbook_edition_id', 'source_sha256', 'evidence_ref'),
    'ku_uuid': ('proposal_key', 'knowledge_unit_id', 'objective_sha256'),
}
MODES = ('retrieval_core', 'full_catalog')


def read(path):
    return json.loads(path.read_bytes())


def load_binding_authorizations(root):
    result = {}
    for relative, expected in TRUSTED_BINDING_RECORD_SHA256.items():
        path = (root/relative).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError('Trusted binding record escapes workspace')
        blob = path.read_bytes()
        if sha(blob) != expected:
            raise ValueError('Trusted binding decision checksum changed')
        record = json.loads(blob)
        if record['kind'] != 'OWNER_CATALOG_BINDING_DECISIONS' or record['version'] != 1:
            raise ValueError('Not a catalog binding decision; mapping/policy approval is insufficient')
        for decision in record['decisions']:
            ref = record['record_id'] + '#' + decision['decision_id']
            if ref in result or decision['scope'] not in BINDING_FIELDS:
                raise ValueError('Duplicate or unknown binding authorization scope')
            payload = {key: decision[key] for key in BINDING_FIELDS[decision['scope']]}
            result[ref] = {'scope': decision['scope'], 'status': decision['status'], 'binding': payload,
                           'record_sha256': expected}
    return result


def load(root=ROOT):
    corpus = ApprovedCorpus(root)
    return {'root': root, 'dataset': read(root/DATASET), 'decisions': read(root/DECISIONS),
            'packet': read(root/PACKET), 'approved_ids': corpus.approved_ids,
            'binding_authorizations': load_binding_authorizations(root),
            'schema': read_schema((root/'backend/db/migrations/001_initial_schema.sql').read_text(encoding='utf-8')),
            'catalog': read_seed((root/'backend/db/seeds/001_vertical_slice.sql').read_text(encoding='utf-8'))}


def evaluate(data, *, bindings=None, catalog=None, bundle=None, vectors=None, mode='full_catalog'):
    """No mutation of dataset, bindings, vector records or decision artifacts."""
    if mode not in MODES:
        raise ValueError('Unknown preflight mode')
    full_catalog = mode == 'full_catalog'
    issues = []
    def issue(code, identity): issues.append({'code': code, 'id': str(identity)})
    def uuid(value):
        try: return isinstance(value, str) and str(UUID(value)) == value
        except (ValueError, TypeError, AttributeError): return False
    def index(rows, key, table):
        result = {}
        for row in rows:
            if row[key] in result: issue('duplicate_'+table, row[key])
            result[row[key]] = row
        return result
    def scalars(row, table):
        enums = {
            'source_documents': {'document_type': {'sgk', 'vbt', 'vbt_solution', 'other'},
                'source_origin': {'official', 'online_extract', 'user_provided', 'unknown'},
                'verification_status': {'verified', 'needs_review', 'rejected'}},
            'rag_chunks': {'content_type': {'theory', 'example', 'question', 'solution', 'summary'},
                'solution_type': {'answer_only', 'worked_solution', 'step_by_step', 'rubric'},
                'verification_status': {'verified', 'needs_review', 'rejected'},
                'mapping_status': {'mapped', 'unmapped_context', 'needs_review'},
                'embedding_status': {'pending', 'ready', 'stale', 'failed', 'not_required'}},
            'knowledge_units': {'scope': {'core', 'extension', 'elective'}, 'confidence': {'high', 'medium', 'needs_review'}},
            'chunk_knowledge_map': {'role': {'primary', 'supporting'}, 'confidence': {'high', 'medium', 'needs_review'}}}
        for name, choices in enums.get(table, {}).items():
            if row.get(name) is not None and row[name] not in choices: issue('invalid_enum_'+name, row.get('id'))
        for name, spec in data['schema'][table].items():
            value = row.get(name)
            if value is None:
                if not spec['nullable'] and not spec['has_default']: issue('required_'+table+'_'+name, row.get('id'))
            elif spec['type'] == 'UUID' and not uuid(value): issue('invalid_uuid', row.get('id'))
            elif spec['type'] == 'TEXT' and not isinstance(value, str): issue('invalid_text', row.get('id'))
            elif spec['type'] in ('INTEGER', 'SMALLINT') and (not isinstance(value, int) or isinstance(value, bool)):
                issue('invalid_integer', row.get('id'))
    def owner_binding(item, scope):
        # User-editable flags/references are claims, not proof of authority.
        ref = item.get('decision_ref')
        authorization = data.get('binding_authorizations', {}).get(ref) if isinstance(ref, str) else None
        return (item.get('approved_by_owner') is True and authorization is not None
                and authorization['status'] == 'approved' and authorization['scope'] == scope
                and authorization['binding'] == {key: item.get(key) for key in BINDING_FIELDS[scope]})

    supplied_catalog = catalog is not None
    catalog = deepcopy(catalog if supplied_catalog else data['catalog'])
    bindings = bindings or {'sources': [], 'knowledge_units': []}
    if set(bindings) != {'sources', 'knowledge_units'}: issue('unexpected_binding_sections', 'bindings')
    table_names = ('book_series', 'textbook_editions', 'source_documents', 'rag_chunks', 'lessons')
    if full_catalog:
        table_names += ('knowledge_concepts', 'knowledge_units')
    tables = {name: index(catalog.get(name, []), 'id', name) for name in table_names}
    rows = index(data['dataset']['rag_chunks'], 'id', 'dataset_chunks')
    sources = index(data['dataset']['source_documents'], 'id', 'dataset_sources')
    allowed = data['approved_ids']
    primary_ids = {d['chunk_id'] for d in data['decisions']['link_decisions'] if d['selected_role'] == 'primary' and d['review_status'] == 'approved'}
    links = [d for d in data['decisions']['link_decisions'] if d['review_status'] == 'approved']
    if (len(allowed) != 449 or primary_ids != allowed or len(links) != 460
            or Counter(d['selected_role'] for d in links) != {'primary': 449, 'supporting': 11}
            or len({(d['chunk_id'], d['proposal_key']) for d in links}) != 460):
        issue('approval_scope_mismatch', '449/460')
    if set(rows) != {e['chunk_id'] for e in data['packet']['entries']} | {
            cid for ids in data['packet']['exclusions'].values() for cid in ids}:
        issue('dataset_scope_mismatch', '653')
    selected = [rows[cid] for cid in sorted(allowed) if cid in rows]
    used_sources = {c['source_document_id'] for c in selected}
    used_keys = {l['proposal_key'] for l in links}
    definitions = {k['proposal_key']: k for k in data['packet']['by_primary_ku']}
    source_bindings = index(bindings.get('sources', []), 'source_document_id', 'source_bindings')
    ku_bindings = index(bindings.get('knowledge_units', []), 'proposal_key', 'ku_bindings') if full_catalog else {}
    for key in set(source_bindings)-used_sources: issue('out_of_scope_source_binding', key)
    for key in set(ku_bindings)-used_keys: issue('out_of_scope_ku_binding', key)
    source_checks = []
    for sid in sorted(used_sources):
        if sid not in sources:
            issue('missing_source_fk', sid)
            continue
        source = deepcopy(sources[sid])
        member_ids = [c['id'] for c in selected if c['source_document_id'] == sid]
        scopes = {(rows[cid]['metadata']['grade_level'], rows[cid]['metadata']['series_code']) for cid in member_ids}
        if len(scopes) != 1: issue('mixed_source_grade_series', sid)
        binding = source_bindings.get(sid)
        resolved = None
        if binding:
            target = tables['textbook_editions'].get(binding.get('textbook_edition_id'))
            series = tables['book_series'].get(target.get('book_series_id')) if target else None
            valid = (owner_binding(binding, 'source_edition') and binding.get('source_sha256') == source['file_checksum']
                     and isinstance(binding.get('evidence_ref'), str) and bool(binding['evidence_ref'].strip())
                     and target and uuid(target['id']) and series and series.get('is_active') is True
                     and target.get('subject_code', 'TIN_HOC') == 'TIN_HOC'
                     and (target['grade_level'], series['code']) in scopes)
            if valid:
                scalars(target, 'textbook_editions')
                scalars(series, 'book_series')
                resolved = target['id']
            else: issue('invalid_or_unapproved_source_binding', sid)
        if resolved is None: issue('source_edition_unresolved', sid)
        source['textbook_edition_id'] = resolved
        scalars(source, 'source_documents')
        if source.get('lesson_id') is not None and source['lesson_id'] not in tables['lessons']: issue('missing_source_lesson_fk', sid)
        if source['verification_status'] == 'rejected': issue('rejected_source', sid)
        old = tables['source_documents'].get(sid)
        if old and (old.get('file_checksum') != source['file_checksum'] or old.get('textbook_edition_id') != resolved):
            issue('target_source_identity_conflict', sid)
        source_checks.append({'source_document_id': sid, 'file_checksum': source['file_checksum'],
                              'chunk_count': len(member_ids), 'resolved_edition_id': resolved})

    ku_checks, resolved_ku_ids = [], set()
    for key in sorted(used_keys):
        definition = definitions[key]
        objective_hash = sha(definition['learning_objective'].encode('utf-8'))
        candidates = [k['id'] for k in catalog.get('knowledge_units', []) if k.get('code') == key]
        if not full_catalog:
            ku_checks.append({'proposal_key': key, 'resolved_knowledge_unit_id': None,
                              'available_catalog_uuid_candidates': candidates, 'objective_sha256': objective_hash,
                              'check_status': 'deferred_to_full_catalog'})
            continue
        binding = ku_bindings.get(key)
        resolved = None
        if binding:
            target = tables['knowledge_units'].get(binding.get('knowledge_unit_id'))
            valid = (owner_binding(binding, 'ku_uuid') and binding.get('objective_sha256') == objective_hash and target
                     and uuid(target['id']) and target.get('grade_level') == definition['grade_level']
                     and target.get('learning_objective') == definition['learning_objective'] and target.get('is_active') is True
                     and target.get('concept_id') in tables['knowledge_concepts']
                     and tables['knowledge_concepts'][target['concept_id']].get('is_active') is True)
            if valid:
                scalars(target, 'knowledge_units')
                scalars(tables['knowledge_concepts'][target['concept_id']], 'knowledge_concepts')
                resolved = target['id']
                if resolved in resolved_ku_ids: issue('ku_uuid_alias_requires_separate_owner_decision', key)
                resolved_ku_ids.add(resolved)
            else: issue('invalid_or_unapproved_ku_binding', key)
        if resolved is None: issue('ku_uuid_unresolved', key)
        ku_checks.append({'proposal_key': key, 'resolved_knowledge_unit_id': resolved,
                          'available_catalog_uuid_candidates': candidates, 'objective_sha256': objective_hash})

    # No DB mapping is needed by SEARCH_SQL. In full mode, check the separate
    # map table's FK/composite PK/one-primary constraints and target conflicts.
    planned_links = []
    if full_catalog:
        resolved_by_key = {k['proposal_key']: k['resolved_knowledge_unit_id'] for k in ku_checks}
        for link in links:
            ku_id = resolved_by_key[link['proposal_key']]
            if ku_id is not None:
                row = {'chunk_id': link['chunk_id'], 'knowledge_unit_id': ku_id, 'role': link['selected_role']}
                scalars(row, 'chunk_knowledge_map')
                if row['chunk_id'] not in allowed or ku_id not in tables['knowledge_units']:
                    issue('missing_chunk_mapping_fk', row['chunk_id'])
                planned_links.append(row)
        planned = {(r['chunk_id'], r['knowledge_unit_id']): r['role'] for r in planned_links}
        if len(planned) != len(planned_links): issue('duplicate_planned_chunk_mapping', 'chunk_knowledge_map')
        seen, primaries = set(), set()
        for row in catalog.get('chunk_knowledge_map', []):
            if row.get('chunk_id') not in allowed:
                continue  # Other target data is outside this dry-run's scope.
            cid, ku_id = row['chunk_id'], row.get('knowledge_unit_id')
            scalars(row, 'chunk_knowledge_map')
            if (cid, ku_id) in seen: issue('duplicate_target_chunk_mapping', cid)
            seen.add((cid, ku_id))
            if row.get('role') == 'primary':
                if cid in primaries: issue('multiple_target_primary_mappings', cid)
                primaries.add(cid)
            if ku_id not in tables['knowledge_units']: issue('missing_chunk_mapping_fk', cid)
            if planned.get((cid, ku_id)) != row.get('role'):
                issue('target_chunk_mapping_conflict', cid)

    seen_sequence = set()
    for c in selected:
        cid = c['id']
        scalars(c, 'rag_chunks')
        if c['source_document_id'] not in sources: issue('missing_source_fk', cid)
        if c['content_hash'] != sha(c['content'].encode('utf-8')): issue('content_hash_mismatch', cid)
        if c['sequence_no'] < 0: issue('negative_sequence', cid)
        pair = (c['source_document_id'], c['sequence_no'])
        if pair in seen_sequence: issue('duplicate_source_sequence', cid)
        seen_sequence.add(pair)
        for old in tables['rag_chunks'].values():
            if (old.get('source_document_id'), old.get('sequence_no')) == pair and old['id'] != cid:
                issue('target_sequence_conflict', cid)
        old = tables['rag_chunks'].get(cid)
        if old and (old.get('content_hash') != c['content_hash'] or old.get('source_document_id') != c['source_document_id']):
            issue('target_chunk_identity_conflict', cid)
        if c['lesson_id'] is not None and c['lesson_id'] not in tables['lessons']: issue('missing_lesson_fk', cid)
        for page in ('page_start', 'page_end'):
            if c[page] is not None and c[page] <= 0: issue('invalid_page', cid)
        if c['page_start'] is not None and c['page_end'] is not None and c['page_end'] < c['page_start']: issue('invalid_page_range', cid)
        if c['content_type'] != 'solution' and c['solution_type'] is not None: issue('invalid_solution_type', cid)
        parent = c['parent_question_id']
        context_ids = set(c['metadata'].get('context_question_ids', [])) | ({parent} if parent else set())
        for target in context_ids:
            if target not in allowed or target == cid: issue('context_outside_approved_scope', cid)
        if parent in rows and (rows[parent]['content_type'] != 'question' or rows[parent]['source_document_id'] != c['source_document_id']):
            issue('invalid_parent_question_fk', cid)

    # Reuse the accepted runtime rules for recursive context, image containment
    # and hashes. Never repair missing context or expand the approval boundary.
    corpus = ApprovedCorpus(data['root'])
    context_bundles_checked = 0
    for cid in sorted(allowed):
        try:
            corpus.bundle(cid)
            context_bundles_checked += 1
        except ContextUnavailable:
            issue('retrieval_context_unavailable', cid)

    if bundle is None: issue('local_model_bundle_missing', 'model')
    vector_rows = []
    if vectors is not None:
        if bundle is None or vectors.get('profile') != vars(bundle.profile): issue('embedding_profile_mismatch', 'vectors')
        vector_rows = vectors.get('records', [])
    indexed_vectors = index(vector_rows, 'chunk_id', 'vector_chunks')
    for cid in set(indexed_vectors)-allowed: issue('vector_outside_approved_scope', cid)
    for c in selected:
        cid = c['id']
        v = indexed_vectors.get(cid)
        if v is None:
            issue('vector_missing', cid)
            continue
        if (set(v) != {'chunk_id', 'content_hash', 'input_sha256', 'embedding'} or
                v.get('content_hash') != c['content_hash'] or v.get('input_sha256') != document_input_sha(c['content'])):
            issue('vector_content_or_preprocessing_mismatch', cid)
        if bundle:
            try:
                values = checked_vector(v['embedding'], bundle.profile)
                if abs(math.sqrt(sum(x*x for x in values))-1) > 1e-4: issue('vector_not_normalized', cid)
            except (APIError, KeyError): issue('invalid_vector', cid)

    counts = dict(Counter(i['code'] for i in issues))
    return {'mode': mode, 'status': 'blocked' if issues else 'local_checks_passed', 'ready_for_import': False,
            'database_accessed': False, 'database_state_verified': False, 'embeddings_generated': False,
            'catalog_basis': 'supplied_offline_snapshot' if supplied_catalog else 'repository_seed_not_live_database',
            'trusted_binding_decision_count': len(data.get('binding_authorizations', {})),
            'summary': {'approved_chunks': len(selected), 'excluded_chunks': len(rows)-len(selected),
                        'approved_primary_links': sum(d['selected_role'] == 'primary' for d in links),
                        'approved_supporting_links': sum(d['selected_role'] == 'supporting' for d in links),
                        'sources': len(used_sources), 'knowledge_unit_keys': len(used_keys),
                        'ku_keys_with_existing_catalog_uuid': sum(bool(k['available_catalog_uuid_candidates']) for k in ku_checks),
                        'ku_keys_without_catalog_uuid': sum(not k['available_catalog_uuid_candidates'] for k in ku_checks),
                        'source_warnings_preserved': len(data['decisions']['source_warnings']['chunk_ids'])},
            'expected_embedding_profile': vars(bundle.profile) if bundle else None,
            'context_bundles_checked': context_bundles_checked,
            'catalog_mapping_checks': {
                'status': 'checked' if full_catalog else 'deferred_to_full_catalog',
                'resolved_link_count': len(planned_links),
                'deferred_ku_keys': [] if full_catalog else sorted(used_keys),
                'deferred_link_count': 0 if full_catalog else len(links),
                'ignored_ku_binding_count': 0 if full_catalog else len(bindings.get('knowledge_units', []))},
            'issue_counts': counts, 'issues': issues, 'source_checks': source_checks, 'ku_checks': ku_checks,
            'chunk_ids': [c['id'] for c in selected],
            'future_import_order': (['owner-confirmed series/editions/concepts/KU catalog'] if full_catalog else
                                    ['owner-confirmed series/editions catalog']) + ['source_documents',
                                    'approved question/theory chunks', 'approved dependent chunks'] +
                                    (['449 primary and 11 supporting links'] if full_catalog else []) +
                                    ['matching content/profile vectors'],
            'remaining_execution_gates': ['Owner permission to obtain/verify model package and generate real embeddings.',
                                         'Owner-confirmed source/edition bindings with evidence.',
                                         'Separately authorized target DB verification, collision checks and transactional import.'] +
                                         (['Owner-confirmed KU UUID bindings with evidence.'] if full_catalog else []),
            'limits': ['Local structural checks do not prove target DB contents or vector semantic correctness.',
                       'Null lesson/storage_path fields are permitted by schema; no synthetic replacements.',
                       'Model token lengths are enforced by the adapter before each inference batch; this dry-run performs no tokenization/inference.']}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=MODES, default='full_catalog',
                   help='retrieval_core defers KU UUID/map-table checks; neither mode authorizes import')
    p.add_argument('--bindings', type=Path)
    p.add_argument('--catalog-snapshot', type=Path)
    p.add_argument('--vectors', type=Path)
    p.add_argument('--model-dir', type=Path)
    args = p.parse_args(argv)
    try:
        report = evaluate(load(), mode=args.mode, bindings=read(args.bindings) if args.bindings else None,
            catalog=read(args.catalog_snapshot) if args.catalog_snapshot else None,
            vectors=read(args.vectors) if args.vectors else None,
            bundle=inspect_bundle(args.model_dir) if args.model_dir else None)
    except (APIError, OSError, ValueError, KeyError, TypeError) as exc:
        report = {'mode': args.mode, 'status': 'invalid_input', 'ready_for_import': False, 'database_accessed': False,
                  'embeddings_generated': False, 'error': exc.code if isinstance(exc, APIError) else str(exc)}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['status'] == 'local_checks_passed' else 2


if __name__ == '__main__':
    sys.exit(main())
