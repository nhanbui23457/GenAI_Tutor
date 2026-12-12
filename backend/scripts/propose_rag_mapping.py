"""Stage 2 proposal supplement. Offline; no approval, SQL generation or database access.

Reuses prepare_rag_mapping's audit, schema parser and content/context checks. The
curated annotations are proposals based on reading, never a runtime classifier.
Default is read-only. --write-reports writes only Stage 2 supplement reports.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
import io
from pathlib import Path
import sys
import tempfile
from xml.etree import ElementTree
from zipfile import ZipFile

import prepare_rag_mapping as legacy
import review_rag_quality as quality_review
from verify_rag_evidence import DEFAULT_SOURCE_ROOT, load_local_sources

ROOT, FOLDER = legacy.ROOT, legacy.FOLDER
ANNOTATIONS = FOLDER + 'proposal_annotations.json'
OBSERVATIONS = FOLDER + 'proposal_source_observations.json'
OUTPUTS = ('mapping_proposals.json', 'mapping_proposals.md', 'proposal_review.md', 'mapping_quality_report.md')
MANIFEST = 'proposal_handoff_manifest.json'
SUPPLEMENT_FILES = ('backend/scripts/propose_rag_mapping.py',
                    'backend/scripts/test_week5_offline.py',
                    'tests/backend/modules/retrieval/test_propose_rag_mapping.py',
                    FOLDER + 'PROPOSAL_REPRODUCIBILITY.md',
                    FOLDER + 'MVP_SCOPE.md',
                    'backend/scripts/review_rag_quality.py',
                    'tests/backend/modules/retrieval/test_review_rag_quality.py',
                    quality_review.QUALITY_INPUT,
                    quality_review.DECISIONS_INPUT,
                    ANNOTATIONS, OBSERVATIONS) + tuple(FOLDER + p for p in OUTPUTS)
require, sha = legacy.require, legacy.stage1.sha256

# Week 3 selection, reconfirmed by the user on 2026-10-24. This is a Stage 2
# boundary, not a limit on the database model or an authorization to resample.
MVP_DATASET = 'backend/rag/week3/output/Dataset_MVP_Cleaned.json'
MVP_DATASET_SHA256 = '4cb281c200b219defddf6de1b4bb220982aeb85dea45f30862214cfc4f655924'
MVP_GROUPS = ((3, 'CD', 'cd3', 33), (3, 'CTST', 'ctst3', 53),
              (3, 'KNTT', 'kntt3', 22), (4, 'CD', 'cd4', 23), (5, 'CD', 'cd5', 22))
SERIES_NAMES = {'CD': 'Cánh Diều', 'CTST': 'Chân trời sáng tạo', 'KNTT': 'Kết nối tri thức'}


def read_json(path):
    return json.loads(path.read_bytes())


def unique(rows, key, label):
    return legacy.stage1.unique(rows, key, label)


def check_pins(root, pins):
    for path, digest in pins.items():
        target = (root / path).resolve()
        require(target.is_relative_to(root.resolve()), 'Evidence path escapes repository')
        require(sha(target.read_bytes()) == digest, f'Stale evidence checksum: {path}')


def check_secondary_sources(observations, secondary_root=None):
    """Check the cited DOCX snapshots, without treating NotebookLM as authority."""
    results=[]
    for source in observations['secondary_sources']:
        path=Path(source['path'])
        if secondary_root is not None:
            path=secondary_root/path.name
        if not path.is_file():
            results.append({'path':str(path),'status':'missing_local_source'})
            continue
        blob=path.read_bytes()
        require(sha(blob)==source['sha256'], f'Secondary source checksum mismatch: {path.name}')
        with ZipFile(io.BytesIO(blob)) as archive:
            xml=ElementTree.fromstring(archive.read('word/document.xml'))
        ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        # Text nodes only; style metadata is not paragraph content.
        paragraphs=[''.join(t.text or '' for t in p.findall('.//w:t',ns)) for p in xml.findall('.//w:p',ns)]
        for item in source['paragraphs']:
            index=item['paragraph']-1
            require(0<=index<len(paragraphs) and paragraphs[index]==item['text'],
                    f'Secondary paragraph snapshot mismatch: {path.name}:{index+1}')
        results.append({'path':str(path),'sha256':source['sha256'],'status':'bytes_and_snapshot_verified'})
    return results


def load(root):
    data = legacy.load_inputs(root)
    require(data['input_sha256'][MVP_DATASET] == MVP_DATASET_SHA256,
            'MVP dataset changed: resampling, cleaning or chunking is outside Stage 2')
    annotations, observations = read_json(root / ANNOTATIONS), read_json(root / OBSERVATIONS)
    require(annotations['pinned_input_sha256'] == data['input_sha256'], 'Pinned inputs changed')
    plan = legacy.prepare(data)
    # Validate persisted Stage 2 reports against the existing implementation.
    for name, expected in legacy.output_payloads(plan).items():
        require((root / FOLDER / name).read_text(encoding='utf-8') == expected,
                f'Stale Stage 2 artifact: {name}')
    handoff = read_json(root / FOLDER / 'handoff_manifest.json')
    check_pins(root, {p: r['sha256'] for p, r in handoff['files'].items()})
    recheck = read_json(root / FOLDER / 'evidence_recheck.json')
    check_pins(root, recheck['input_sha256'])
    require(recheck['integrity_status'] == 'passed', 'Base local evidence recheck is not passed')
    quality = read_json(root / quality_review.QUALITY_INPUT)
    check_pins(root, quality['pinned_input_sha256'])
    # Transient input only: never rewrite the original editorial annotations.
    annotations['_quality_review'] = quality
    annotations['_owner_decisions'] = read_json(root / quality_review.DECISIONS_INPUT)
    check_pins(root, {FOLDER+'content_review_findings.json':
                     annotations['_owner_decisions']['content_handling']['legacy_findings_sha256']})
    return data, plan, annotations, observations, recheck


def validate_mvp_scope(data):
    """Reject scope drift even if the expanded annotations are internally valid."""
    chunks = data['dataset']['rag_chunks']
    docs = unique(data['manifest']['documents'], 'key', 'source')
    sources = unique(data['dataset']['source_documents'], 'id', 'dataset source')
    allowed = {(grade, series) for grade, series, _, _ in MVP_GROUPS}
    expected_sources = {docs[f'{kind}-{suffix}']['sha256']: (grade, series, kind)
                        for grade, series, suffix, _ in MVP_GROUPS for kind in ('sgk', 'vbt')}
    require(len(sources) == 10 and {s['file_checksum'] for s in sources.values()} == set(expected_sources),
            'MVP source inventory must remain the selected five SGK and five VBT compilations')
    counts = Counter()
    for c in chunks:
        m = c['metadata']
        group = (m['grade_level'], m['series_code'])
        require(group in allowed, f'Outside confirmed MVP grade/series: {group}')
        kind = c['content_type'] if c['content_type'] in ('question', 'solution') else 'sgk'
        source = sources[c['source_document_id']]
        require(expected_sources[source['file_checksum']] == (*group, 'sgk' if kind == 'sgk' else 'vbt'),
                'MVP chunk source differs from selected grade/series/type')
        for ref in m['reference_checks']:
            document = docs[ref['document_key']]
            require((document['grade_level'], document['series_code']) in allowed,
                    'Reference outside confirmed MVP grade/series')
        counts[(*group, kind)] += 1
    expected = {(grade, series, kind): count for grade, series, _, sgk in MVP_GROUPS
                for kind, count in (('question', 50), ('solution', 50), ('sgk', sgk))}
    require(counts == expected, 'MVP counts must remain 50 questions + 50 solutions per group and 153 selected SGK chunks')


def validate_annotations(data, annotations, observations):
    validate_mvp_scope(data)
    require(annotations['version'] == observations['version'] == 1, 'Unsupported proposal version')
    chunks = unique(data['dataset']['rag_chunks'], 'id', 'chunk')
    anns = unique(annotations['annotations'], 'chunk_id', 'annotation')
    definitions = unique(annotations['definitions'], 'proposal_key', 'KU definition')
    require(set(anns) == set(chunks), 'Annotation coverage differs from dataset')
    seed = unique(data['catalog']['knowledge_units'], 'code', 'seed KU')
    docs = unique(data['manifest']['documents'], 'key', 'source')
    books = unique(observations['books'], 'document_key', 'book observation')
    units = defaultdict(list)
    for chunk in chunks.values():
        units[chunk['metadata']['unit_key']].append(chunk)
    for d in definitions.values():
        require(d['status'] == 'needs_review', 'Definition cannot approve a KU')
        if 'existing_catalog_record' in d:
            row = d['existing_catalog_record']
            require(seed.get(d['proposal_key']) == row, 'Existing KU differs from seed')
            require(d['learning_objective'] == row['learning_objective'] and
                    d['grade_level'] == row['grade_level'], 'Existing objective or grade changed')
        else:
            require(all(d[k] is None for k in ('database_id', 'database_code', 'concept_id', 'scope')),
                    'New definition cannot invent DB identifiers or approved scope')
            require(d['title'].strip() and d['learning_objective'].strip(), 'Empty new objective')
        require(d['anchor_unit_keys'] and len(set(d['anchor_unit_keys'])) == len(d['anchor_unit_keys']),
                'Definition needs unique content anchors')
        for key in d['anchor_unit_keys']:
            require(len(units.get(key, [])) == 1, 'Definition anchor must be a unique SGK chunk')
            chunk = units[key][0]
            require(chunk['content_type'] not in ('question', 'solution') and
                    chunk['metadata']['grade_level'] == d['grade_level'], 'Anchor grade/type mismatch')
            require(all(ref['document_key'] in books for ref in chunk['metadata']['reference_checks']),
                    'Definition anchor must refer to observed textbooks')
    for cid, a in anns.items():
        c = chunks[cid]
        require(a['unit_key'] == c['metadata']['unit_key'] and a['content_type'] == c['content_type'],
                'Annotation identity mismatch')
        require(a['content_sha256'] == sha(c['content'].encode()), 'Annotation content checksum mismatch')
        require(a['decision'] == 'needs_review' and a['selected_ku_id'] is None and a['selected_role'] is None,
                'Annotation cannot approve mapping')
        require(len(set(a['proposed_keys'])) == len(a['proposed_keys']), 'Duplicate targets')
        if not a['proposed_keys']:
            require(bool(a.get('no_ku_reason')), 'Missing KU needs a reason')
        if c['content_type'] in ('question', 'solution'):
            review = a.get('independent_review', {})
            require(review.get('reviewed_content_sha256') == a['content_sha256'] and
                    review.get('reviewed_proposed_keys') == a['proposed_keys'] and
                    review.get('inherited_from_pair') is False and
                    review.get('decision') == 'needs_review' and bool(review.get('focus', '').strip()),
                    'Question/solution needs its own current content review')
        for key in a['proposed_keys']:
            require(key in definitions and definitions[key]['grade_level'] == c['metadata']['grade_level'],
                    'Unknown KU or wrong grade')
    used_keys = {key for a in anns.values() for key in a['proposed_keys']}
    require(set(definitions) == used_keys,
            'KU definition has no selected MVP chunk; do not expand to cover unsampled textbooks')
    for b in books.values():
        doc = docs[b['document_key']]
        require((b['grade_level'], b['series_code'], b['source_sha256']) ==
                (doc['grade_level'], doc['series_code'], doc['sha256']), 'Book grade/series/checksum mismatch')
        require(b['edition_year'] is None and b['decision'] == 'needs_review', 'Unverified edition year/approval')
        for page in b['identity_pages'] + b['semantic_pages_visually_checked']:
            require(1 <= page <= doc['page_count'], 'Observed PDF page outside source')
    require(set(books) == {f'sgk-{suffix}' for _, _, suffix, _ in MVP_GROUPS},
            'Observed textbooks must be exactly the five selected MVP books')
    lesson_keys = [legacy.key_of(l) for l in observations['lessons']]
    require(len(set(lesson_keys)) == len(lesson_keys), 'Duplicate scoped lesson key')
    expected = {legacy.key_of(c['metadata']) for c in chunks.values()}
    require(set(lesson_keys) == expected, 'Lesson coverage differs from MVP')
    for l in observations['lessons']:
        book = books[l['document_key']]
        require((l['grade_level'], l['series_code'], l['source_sha256'], l['toc_pdf_page']) ==
                (book['grade_level'], book['series_code'], book['source_sha256'], book['toc_pdf_page']),
                'Lesson edition evidence mismatch')
        require(l['decision'] == 'needs_review', 'Lesson cannot approve mapping')
    unique(observations['warning_assessments'], 'document_key', 'warning assessment')
    for w in observations['warning_assessments']:
        require(w['source_sha256'] == docs[w['document_key']]['sha256'] and
                w['sgk_sha256'] == docs[w['sgk_document_key']]['sha256'], 'Warning source checksum mismatch')
        require(w['decision'] == 'needs_review', 'Warning cannot be removed by a proposal')
        for field, key in [('web_pdf_pages_visually_checked', w['document_key']),
                           ('sgk_pdf_pages_visually_checked', w['sgk_document_key'])]:
            require(all(1 <= p <= docs[key]['page_count'] for p in w[field]), 'Warning page outside source')
    solution_sources = unique(observations['solution_source_observations'], 'source_document_key', 'solution source observation')
    source_keys = {d['sha256']:d['key'] for d in docs.values()}
    require(set(solution_sources) == {source_keys[c['metadata']['source_sha256']] for c in chunks.values()
                                     if c['content_type'] == 'solution'}, 'Solution source coverage mismatch')
    for key, w in solution_sources.items():
        source, ref = docs[key], docs[w['document_key']]
        require((source['grade_level'], source['series_code']) == (ref['grade_level'], ref['series_code']) and
                w['source_sha256'] == ref['sha256'], 'Solution edition/source checksum mismatch')
        require(w['decision'] == 'needs_review' and w['source_type'] == 'printed_web_solution_page',
                'Web solution observation cannot approve official workbook identity')
        require(w['pdf_pages_visually_checked'] and all(1 <= p <= ref['page_count'] for p in w['pdf_pages_visually_checked']),
                'Solution observation page outside source')
        require(any(c['metadata']['source_sha256'] == source['sha256'] and
                    any(r['document_key'] == w['document_key'] for r in c['metadata']['reference_checks'])
                    for c in chunks.values()), 'Unrelated solution source evidence')
    parent_keys = [(h['grade_level'], h['series_code'], h['topic_code']) for h in observations['hierarchy_supplement']]
    require(len(set(parent_keys)) == len(parent_keys), 'Duplicate parent topic proposal')
    for h in observations['hierarchy_supplement']:
        b = books[h['document_key']]
        require((h['grade_level'], h['series_code'], h['source_sha256'], h['toc_pdf_page']) ==
                (b['grade_level'], b['series_code'], b['source_sha256'], b['toc_pdf_page']), 'Parent topic evidence mismatch')
        require(h['proposed_id'] is None and h['decision'] == 'needs_review' and h['database_presence'] == 'not_checked',
                'Parent topic cannot invent ID or database presence')
        require(h['child_topic_codes'] and all(any((l['grade_level'], l['series_code'], l['topic_code']) ==
                (h['grade_level'], h['series_code'], child) for l in observations['lessons']) for child in h['child_topic_codes']),
                'Parent topic child scope mismatch')
    return chunks, anns, definitions, docs, books


def build(data, plan, annotations, observations, recheck):
    chunks, anns, definitions, docs, books = validate_annotations(data, annotations, observations)
    plan_chunks = {r['chunk_id']: r for r in plan['chunks']}
    units = defaultdict(list)
    for c in chunks.values():
        units[c['metadata']['unit_key']].append(c)
    rows = []
    for cid, a in sorted(anns.items()):
        c = chunks[cid]
        context = set(c['metadata'].get('context_question_ids', []))
        if c['parent_question_id']:
            context.add(c['parent_question_id'])
        pending = list(context)
        while pending:
            ctx = chunks[pending.pop()]
            require(ctx['content_type'] == 'question', 'Context must point to question')
            require(ctx['source_document_id'] == c['source_document_id'], 'Context source differs')
            for child in ctx['metadata'].get('context_question_ids', []):
                if child not in context:
                    context.add(child); pending.append(child)
        own_refs = [dict(ref, source_sha256=docs[ref['document_key']]['sha256'])
                    for ref in c['metadata']['reference_checks']]
        images = [dict(im, owner_chunk_id=x['id']) for x in [c] + [chunks[k] for k in sorted(context)]
                  for im in x['metadata']['images']]
        rows.append(dict(a, grade_level=c['metadata']['grade_level'], series_code=c['metadata']['series_code'],
                         topic_code=c['metadata']['topic_code'], lesson_code=c['metadata']['lesson_code'],
                         source_document_id=c['source_document_id'], full_content=c['content'],
                         parent_question_id=c['parent_question_id'], context_chunk_ids=sorted(context),
                         reference_checks=own_refs, images_including_context=images,
                         requires_visual_context=bool(images),
                         image_provenance_scope='Reuses passed evidence_recheck asset verification; not semantic KU approval',
                         original_mapping=deepcopy(plan_chunks[cid]), ready_for_import=False,
                         role_proposal=None,
                         role_review_reason='Await explicit evidence for each chunk-KU link.'))
    # Parent FK selects context only. It never supplies or overwrites a KU target.
    by_id = {r['chunk_id']: r for r in rows}
    pairs = []
    for s in rows:
        if s['content_type'] != 'solution':
            continue
        q = by_id[s['parent_question_id']]
        require(q['content_type'] == 'question' and q['unit_key'] == s['unit_key'] and
                legacy.key_of(q) == legacy.key_of(s), 'Solution parent identity/scope mismatch')
        pairs.append({'question_chunk_id':q['chunk_id'], 'solution_chunk_id':s['chunk_id'],
                      'question_proposed_keys':q['proposed_keys'], 'solution_proposed_keys':s['proposed_keys'],
                      'same_proposals_after_independent_reading':set(q['proposed_keys']) == set(s['proposed_keys']),
                      'question_review':q['independent_review'], 'solution_review':s['independent_review'],
                      'decision':'needs_review', 'propagated_by_unit_key':False})
    groups = []
    for key, definition in sorted(definitions.items()):
        members = [r for r in rows if key in r['proposed_keys']]
        anchor_rows = [units[u][0] for u in definition['anchor_unit_keys']]
        type_counts = Counter(r['content_type'] if r['content_type'] in ('question', 'solution') else 'sgk'
                              for r in members)
        subsets = defaultdict(list)
        for r in members:
            subsets[legacy.key_of(r)].append(r['chunk_id'])
        groups.append(dict(definition, applies_to_chunk_ids=[r['chunk_id'] for r in members],
                           mvp_relevance={'status':'represented_in_selected_mvp',
                                          'chunk_counts':{kind:type_counts[kind] for kind in ('question','solution','sgk')},
                                          'sgk_only':not (type_counts['question'] or type_counts['solution']),
                                          'mapping_approval':'needs_review'},
                           anchors=[{'chunk_id':r['id'], 'unit_key':r['metadata']['unit_key'],
                                     'full_content':r['content'], 'content_sha256':sha(r['content'].encode()),
                                     'reference_checks':r['metadata']['reference_checks']} for r in anchor_rows],
                           scoped_subsets=[{'group_id':legacy.group_id(k),'chunk_ids':ids} for k,ids in sorted(subsets.items())],
                           reviewer=None, reviewed_at=None, selected_role=None,
                           pending_fields=[] if 'existing_catalog_record' in definition else
                           ['canonical KU code','concept definition/code and FK','domain_code','scope','grade/objective boundary'],
                           shared_basis='Explicit full-content annotations only. Subsets do not include other chunks of a lesson.'))
    quality = quality_review.apply_review(rows, groups, annotations.get('_quality_review'), data,
                                         annotations.get('_owner_decisions'))
    editions = []
    for s in plan['sources']:
        if s['edition']['status'] == 'confirmed':
            continue
        book = next(b for b in books.values() if (b['grade_level'], b['series_code']) ==
                    (s['grade_level'], s['series_code']))
        ids = [r['chunk_id'] for r in rows if r['source_document_id'] == s['source_document_id']]
        existing = s['edition']['candidate_ids']
        editions.append(dict(source_document_id=s['source_document_id'], document_key=s['document_key'],
                             applies_to_chunk_ids=ids, proposed_book=book, existing_edition_candidates=existing,
                             proposed_edition_id=None, edition_year=None, document_lesson_id=None,
                             source_kind='sgk_pdf' if s['document_key'].startswith('sgk-') else 'cleaned_docx_compiling_web_solutions',
                             source_manifest_evidence=docs[s['document_key']],
                             representative_web_evidence=[w for w in observations['solution_source_observations']
                                                          if w['source_document_key'] == s['document_key']],
                             lesson_scopes=sorted({r['lesson_code'] for r in rows if r['chunk_id'] in ids}),
                             content_reference_documents=sorted({ref['document_key'] for r in rows if r['chunk_id'] in ids for ref in r['reference_checks']}),
                             confidence='high_book_family_not_exact_printing' if s['document_key'].startswith('sgk-') else 'content_aligned_publisher_identity_unverified',
                             pending_decision='Accept reference book version; resolve seed FK / exact printing. Web solution compilation is not an official workbook.',
                             decision='needs_review'))
    warnings = []
    original_warning_ids = {r['chunk_id'] for r in plan['chunks'] if r['issues']}
    for observation in observations['warning_assessments']:
        ids = [r['chunk_id'] for r in rows if r['chunk_id'] in original_warning_ids and
               any(ref['document_key'] == observation['document_key'] for ref in r['reference_checks'])]
        require(ids, 'Warning assessment has no affected chunks')
        require(all(r['lesson_code'] == observation['lesson_code'] for r in rows if r['chunk_id'] in ids),
                'Warning lesson scope differs')
        warnings.append(dict(observation, applies_to_chunk_ids=ids))
    require({i for w in warnings for i in w['applies_to_chunk_ids']} == original_warning_ids,
            'Warning coverage differs from original plan')
    catalog = []
    lessons = {legacy.key_of(l): l for l in observations['lessons']}
    for p in plan['catalog_proposals']:
        row = deepcopy(p); nk = p['natural_key']; table = p['table']
        row['database_presence'] = 'not_checked'
        row['review_status'] = 'needs_review'
        if table == 'lessons':
            row['proposed_values_with_evidence'] = lessons[legacy.key_of(nk)]
        elif table in ('curriculum_topics', 'textbook_editions'):
            book = next(b for b in books.values() if (b['grade_level'],b['series_code']) == (nk['grade_level'],nk['series_code']))
            row['proposed_values_with_evidence'] = {'book':book}
            if table == 'curriculum_topics':
                row['proposed_values_with_evidence']['title'] = observations['topic_titles'][f"{nk['grade_level']}-{nk['series_code']}"][nk['topic_code']]
                row['hierarchy_review'] = 'Resolve parent topic FK from textbook TOC; observed subtopic codes are scoped to edition.'
        elif table == 'book_series':
            row['proposed_values_with_evidence'] = next(b for b in books.values() if b['series_code'] == nk['series_code'])
        else:
            require(table == 'source_documents', 'Unexpected catalog table')
            row['proposed_values_with_evidence'] = docs[nk['document_key']]
            row['document_lesson_id'] = None
            row['unresolved_fields'] = sorted(set(row['unresolved_fields'] + ['textbook_edition_id FK / approval','storage_path for deployment']))
        row['required_before_import'] = p['required_schema_columns']
        row['applies_to_chunk_ids'] = [r['chunk_id'] for r in rows if
            (table == 'source_documents' and r['source_document_id'] == p['proposed_id']) or
            (table != 'source_documents' and r['original_mapping']['review_group_id'] in p.get('affected_groups', []))]
        catalog.append(row)
    hierarchy = []
    for h in observations['hierarchy_supplement']:
        ids = [r['chunk_id'] for r in rows if (r['grade_level'],r['series_code']) == (h['grade_level'],h['series_code'])
               and r['topic_code'] in h['child_topic_codes']]
        require(ids, 'Parent topic has no affected chunks')
        hierarchy.append(dict(h, applies_to_chunk_ids=ids,
                              required_before_import=['textbook_edition_id FK','code','title'],
                              policy_decision='Parent FK is nullable. Review whether to retain the seeded parent-child hierarchy.'))
    existing_codes = {d['proposal_key'] for d in groups if 'existing_catalog_record' in d}
    existing_ids = {r['chunk_id'] for r in rows if set(r['proposed_keys']) & existing_codes}
    new_ids = {r['chunk_id'] for r in rows if set(r['proposed_keys']) - existing_codes}
    summary = {'chunks':len(rows), 'source_edition_proposals':len(editions), 'lesson_scopes':len(lessons),
               'warning_chunks_retained':len(original_warning_ids), 'warning_pdf_groups':len(warnings),
               'existing_ku_candidate_chunks':len(existing_ids), 'new_definition_candidate_chunks':len(new_ids),
               'overlap_existing_and_new':len(existing_ids & new_ids), 'without_ku_proposal':sum(not r['proposed_keys'] for r in rows),
               'existing_ku_counts':{key:sum(key in r['proposed_keys'] for r in rows) for key in sorted(existing_codes)},
               'new_ku_definitions':len(groups)-len(existing_codes), 'ku_review_groups':len(groups),
               'multi_objective_chunks':sum(len(r['proposed_keys'])>1 for r in rows),
               'catalog_rechecked':len(catalog), 'catalog_by_table':dict(Counter(p['table'] for p in catalog)),
               'additional_parent_topic_proposals':len(hierarchy),
               'independently_reviewed_question_solution_chunks':sum('independent_review' in r for r in rows),
               'question_solution_pairs':len(pairs),
               'pairs_with_different_proposals':sum(not p['same_proposals_after_independent_reading'] for p in pairs),
               'new_approved_mappings':0, 'new_confirmed_mappings':0}
    scope_audit = {
        'scope_reconfirmed_on':'2026-10-24', 'integrity_status':'passed',
        'dataset_path':MVP_DATASET, 'dataset_sha256':data['input_sha256'][MVP_DATASET],
        'purpose':'Review only knowledge represented in the fixed MVP, with SGK evidence; not whole-textbook coverage.',
        'groups':[{'grade_level':grade, 'series_code':series,
                   'counts':{'question':50, 'solution':50, 'sgk':sgk, 'total':100+sgk}}
                  for grade,series,_,sgk in MVP_GROUPS],
        'totals':{'question':250, 'solution':250, 'sgk':153, 'total':len(rows)},
        'new_ku_definitions_checked':summary['new_ku_definitions'],
        'new_ku_by_grade':{str(grade):sum(g['grade_level']==grade and 'existing_catalog_record' not in g for g in groups)
                           for grade in (3,4,5)},
        'sgk_only_new_ku_keys':[g['proposal_key'] for g in groups
                                if 'existing_catalog_record' not in g and g['mvp_relevance']['sgk_only']],
        'definitions_without_mvp_chunks':[], 'out_of_scope_chunk_ids':[],
        'resampling_allowed':False, 'data_expansion_allowed':False, 'stage3_authorized':False,
        'mapping_status':'needs_review', 'ready_for_import':False,
        'limitation':'Membership and SGK anchors establish MVP relevance, not approval of objective granularity or every chunk-KU link.'}
    return {'stage':'week5_stage2_proposal_supplement', 'integrity_status':'passed', 'status':'needs_review',
            'ready_for_import':False,'database_accessed':False,'import_performed':False,
            'method':annotations['method'], 'summary':summary, 'mvp_scope_audit':scope_audit,
            'artifact_version':3, 'quality_review':quality,
            'legacy_summary_unchanged':plan['summary'],
            'edition_proposals':editions,'warning_assessments':warnings,'ku_review_groups':groups,
            'chunks':rows,'catalog_review':catalog,'lesson_identity_proposals':observations['lessons'],
            'question_solution_review':pairs,'hierarchy_supplement':hierarchy,
            'without_ku_proposal':[{'chunk_id':r['chunk_id'],'unit_key':r['unit_key'],'content_type':r['content_type'],
                                  'reason':r['no_ku_reason'],'review':r.get('independent_review')}
                                 for r in rows if not r['proposed_keys']],
            'catalog_conflicts':observations['catalog_conflicts'], 'secondary_sources':observations['secondary_sources'],
            'secondary_sources_usage':'historical_only_not_loaded_or_used_for_quality',
            'limitations':observations['limitations'], 'base_recheck_checks':recheck['checks']}


def scope_markdown(report):
    audit = report['mvp_scope_audit']
    lines = ['## Phạm vi MVP đã chốt', '',
             'Quyết định Tuần 3 được người dùng xác nhận lại ngày 24/10/2026; xem [MVP_SCOPE.md](MVP_SCOPE.md).',
             'Tập trung kiến thức lớp 3; lớp 4–5 chỉ chọn Cánh Diều để giới hạn dữ liệu và độ phức tạp.', '',
             '| Nhóm dữ liệu | Câu hỏi | Lời giải | Chunk SGK | Tổng |', '|---|---:|---:|---:|---:|']
    for group in audit['groups']:
        c = group['counts']
        lines.append(f"| Lớp {group['grade_level']} {SERIES_NAMES[group['series_code']]} | {c['question']} | {c['solution']} | {c['sgk']} | {c['total']} |")
    lines += ['| **Tổng** | **250** | **250** | **153** | **653** |', '',
              'Giữ nguyên mẫu/clean/chunking Tuần 3. Lớp 4–5 CTST/KNTT nằm ngoài lượt này dù có tài liệu.',
              'KU chỉ phục vụ kiến thức có trong 653 chunk; không bổ sung để bao phủ toàn bộ SGK. Chưa thực hiện Chặng 3.', '',
              '### Rà phạm vi từng KU mới đề xuất', '',
              f"{audit['new_ku_definitions_checked']}/{audit['new_ku_definitions_checked']} định nghĩa có chunk MVP và căn cứ SGK thuộc tập đã chọn; "
              'không có KU rỗng hoặc chunk ngoài 5 nhóm. Các con số là phạm vi đề xuất, chưa phải duyệt chuyên môn.',
              '24 KU lớp 3, 14 KU lớp 4 Cánh Diều, 18 KU lớp 5 Cánh Diều. Ba KU seed được rà riêng trong danh sách duyệt.',
              'Hai KU `g3-benefits` và `g3-slides` chỉ phục vụ chunk SGK đã chọn, vẫn hợp lệ về phạm vi MVP. '
              'Không yêu cầu mỗi KU phải có cả câu hỏi và lời giải.', '',
              '| KU đề xuất | Nội dung | Hỏi | Giải | SGK | Lớp / bộ có chunk áp dụng |',
              '|---|---|---:|---:|---:|---|']
    by_id = {c['chunk_id']:c for c in report['chunks']}
    for g in report['ku_review_groups']:
        if 'existing_catalog_record' in g:
            continue
        counts = g['mvp_relevance']['chunk_counts']
        groups = sorted({(by_id[cid]['grade_level'],by_id[cid]['series_code']) for cid in g['applies_to_chunk_ids']})
        labels = ', '.join(f'{grade}-{series}' for grade,series in groups)
        lines.append(f"| `{g['proposal_key']}` | {g['title']} | {counts['question']} | {counts['solution']} | {counts['sgk']} | {labels} |")
    lines += ['', 'Một chunk có thể là ứng viên của nhiều KU nên không cộng các hàng để tính số chunk duy nhất. '
              'ID/hash, mục tiêu và căn cứ SGK theo từng KU nằm ở [proposal_review.md](proposal_review.md) và '
              '`mapping_proposals.json#/ku_review_groups`; kiểm kê phạm vi ở `#/mvp_scope_audit`.', '']
    return lines


def markdown(report):
    lines = ['# Tuần 5 – Chặng 2: bộ đề xuất mapping có bằng chứng', '',
             'Đây là đề xuất để duyệt; không phê duyệt, không thay dataset, không nhập DB.',
             f"Kiểm tra bằng chứng: **{report['integrity_status']}**. `ready_for_import=false`.", '']
    if 'summary' not in report:
        return '\n'.join(lines + [str(report.get('error','Thiếu bằng chứng.'))]) + '\n'
    lines += scope_markdown(report)
    lines += ['## Chất lượng vai trò và ranh giới KU', '',
              'Xem [mapping_quality_report.md](mapping_quality_report.md) để duyệt theo vấn đề. '
              'Vai trò được ghi riêng cho từng KU tại `chunks[].knowledge_unit_roles`; không suy primary từ số ứng viên. '
              'Mọi `selected_role` vẫn null. Quyết định chính sách/định nghĩa nằm trong `stage2_review_decisions.json`. '
              'Cặp Caps Lock/Shift giữ chưa có KU: objective đã được đồng ý về nội dung nhưng chưa cho phép tạo KU/mapping. '
              'Shift có chứng cứ SGK CTST3 PDF 44 và lời giải web lớp 4; không xuất hiện trong hai trang SGK CD4 PDF 31–32 đã xem.', '']
    s = report['summary']
    lines += [f"Đã rà 653 chunk: {s['existing_ku_candidate_chunks']} chunk liên quan KU seed; "
              f"{s['new_definition_candidate_chunks']} chunk liên quan {s['new_ku_definitions']} định nghĩa mới đề xuất "
              f"(giao nhau {s['overlap_existing_and_new']}). Không đồng nghĩa mapping đã đúng/được duyệt.",
              f"{s['without_ku_proposal']} chunk chưa đề xuất KU: không ép đủ 653 mapping. Đã đọc riêng 500 question/solution; "
              f"{s['pairs_with_different_proposals']} cặp có đề xuất khác nhau giữa câu hỏi và lời giải.",
              'Số confirmed cũ giữ nguyên: nguồn 653, edition 33, lesson 6, KU 0, full-chain 0.',
              'Định danh đã có: edition Tin học 3 Cánh Diều `3e929b83-486d-5d12-b7fa-52059993ba86`; hai bài A1-B1 (Các thành phần của máy tính) và A2-B1 (Thông tin và quyết định) tương ứng 6 chunk SGK. Không xác nhận mới edition/lesson cho nguồn lời giải.',
              'Ba KU seed đã xác định được ID/code/objective là G3_A_01, G3_A_04 và G3_F_01; 37/26/24 chunk lần lượt có đề xuất nội dung tương ứng. Đây là nhận diện bản ghi KU, chưa phải phê duyệt liên kết chunk–KU.',
              '5 ứng viên cũ là kết quả logic định danh; số ứng viên nội dung dưới đây là lớp đề xuất bổ sung, không thay thế nó.', '',
              '## 9 nhóm source–edition', '', '| Nguồn | Chunk | Sách đề xuất | Căn cứ | Mức độ căn cứ | Còn cần duyệt |','|---|---:|---|---|---|---|']
    for e in report['edition_proposals']:
        b=e['proposed_book']; target=', '.join(e['existing_edition_candidates']) or 'edition thiếu trong seed'
        confidence='Rõ lớp/bộ sách; chưa chốt lần in' if e['source_kind']=='sgk_pdf' else 'Nội dung phù hợp; chưa chứng minh VBT xuất bản chính thức'
        lines.append(f"| {e['document_key']} | {len(e['applies_to_chunk_ids'])} | {b['title']} – {b['series_name']}; {target} | {b['document_key']} PDF {b['identity_pages']}; nội dung/trang theo từng chunk trong JSON | {confidence} | Chấp nhận bản tham chiếu; xác nhận FK và danh tính bản xuất bản. |")
    lines += ['', 'Tất cả năm edition đề xuất để null. Mỗi DOCX tổng hợp giữ source_documents.lesson_id=null; mapping bài nằm ở từng chunk.', '']
    for e in report['edition_proposals']:
        for w in e['representative_web_evidence']:
            lines.append(f"- {e['document_key']} — đối chiếu đại diện {w['document_key']} PDF {w['pdf_pages_visually_checked']}: {w['observation']}")
    lines += [f"- {b['document_key']}: {b['publication_note']}" for b in {e['proposed_book']['document_key']:e['proposed_book'] for e in report['edition_proposals']}.values()]
    lines += ['', '## 78 cảnh báo – 7 nguồn, 39 cặp', '', 'Có căn cứ nội dung phù hợp Cánh Diều và dấu hiệu lỗi mẫu nhãn website. Chưa xác thực VBT xuất bản chính thức; giữ nguyên cả 78 cảnh báo. Không có kết luận tự loại chunk.', '']
    for w in report['warning_assessments']:
        lines += [f"- **{w['document_key']}** ({len(w['applies_to_chunk_ids'])} chunk), PDF {w['web_pdf_pages_visually_checked']} ↔ SGK CD3 PDF {w['sgk_pdf_pages_visually_checked']}: {w['content_alignment']}"]
    lines += ['', '## Catalog và quyết định cần người phụ trách', '',
              '95 mục đã rà lại: 2 bộ sách, 4 edition, 21 chủ đề, 58 bài, 10 nguồn. Đây là thiếu so với seed; DB thật chưa được kiểm tra.',
              '60 tổ hợp bài có tiêu đề/trang đề xuất từ mục lục SGK. Không nối chỉ bằng B1/B2. Mã D-B1 là mã dataset cho bài không đánh số trong SGK, cần duyệt quy ước mã.',
              'NotebookLM CD4 A2 xếp gõ hàng số bài 3; file PDF tên B3 nhưng header PDF trang 2 và SGK PDF trang 10 đều ghi Bài 1. Đề xuất A2-B1; không tạo edition mới từ khác biệt tên file.',
              'Các FK bắt buộc và trường còn thiếu được ghi cho từng CAT trong mapping_proposals.json. Ngoài 95 mục, có 4 đề xuất chủ đề cha: CD4 A/C/E và CD5 C; cần duyệt có giữ cấu trúc cha–con như seed hay không, parent_id là nullable.',
              'Các KU mới chưa có mã chuẩn/UUID/concept FK/scope. Người phụ trách nội dung duyệt định nghĩa, ranh giới KU và phạm vi chunk; Backend đối chiếu catalog snapshot khi được phép.', '',
              '## Duyệt theo nhóm', '',
              'Mở [proposal_review.md](proposal_review.md). Mỗi nhóm có objective, bằng chứng SGK và danh sách ID áp dụng tách theo lớp/bộ/bài. Toàn văn, hash, parent/context, trang và ảnh nằm ở JSON.',
              f"{s['multi_objective_chunks']} chunk có nhiều mục tiêu: một số đã có vai trò đề xuất theo từng KU; phần chưa đủ căn cứ giữ null. Mỗi chunk tối đa một primary theo schema; chưa có vai trò được phê duyệt.",
              'Cách phản hồi: proposal_key + scoped group hoặc danh sách chunk ID + KU chuẩn/định nghĩa cần sửa + vai trò + người duyệt/ngày. Không dùng câu “duyệt cả bài” để gán KU.', '',
              '## Điều kiện trước Chặng 3', '',
              '1. Duyệt bản sách tham chiếu và cách sử dụng nguồn lời giải web; bổ sung chứng cứ VBT nếu yêu cầu nguồn xuất bản chính thức.',
              '2. Chốt mã/định nghĩa/concept/scope KU, primary/supporting và đúng danh sách chunk; duyệt riêng các chunk đa mục tiêu/ảnh/ngữ cảnh.',
              '3. Có catalog snapshot hoặc DB thử nghiệm được cho phép; đối chiếu ID/FK, chủ đề cha và chống trùng edition có năm null trước khi tạo catalog.',
              '4. Chốt nơi lưu ảnh/tài liệu và chính sách chỉ dùng dữ liệu đã duyệt. Chạy kiểm tra checksum/context/FK lại khi dữ liệu thay đổi.',
              '5. Có sự đồng ý của người dùng mới triển khai import thử nghiệm. Bộ công cụ này không thực hiện import.', '',
              '## Tái chạy và bàn giao', '',
              '`python -B -X utf8 backend/scripts/propose_rag_mapping.py` kiểm tra, không ghi. Thêm `--write-reports` để xuất riêng phần bổ sung.',
              '`python -B -X utf8 backend/scripts/test_week5_offline.py` chạy toàn bộ unittest offline, đặt thư mục tạm bên trong workspace, không nạp pytest conftest DB.',
              'Xem [PROPOSAL_REPRODUCIBILITY.md](PROPOSAL_REPRODUCIBILITY.md): annotations và observations là đầu vào biên tập đã lưu trong repo; không chạy lại build_annotations.py/build_observations.py trong Windows Temp.',
              '`proposal_handoff_manifest.json` liệt kê và băm cả bộ cũ lẫn phần bổ sung. Manifest cũ giữ nguyên để verifier cũ tiếp tục kiểm chứng.',
              'Git đang để các file Tuần 5 untracked. View changes có thể không hiển thị đủ file chưa theo dõi/ignored; không dùng số file trong giao diện để đếm bàn giao. Không stage file nào.', '',
              '## Giới hạn bằng chứng', ''] + ['- '+x for x in report['limitations']]
    return '\n'.join(lines)+'\n'


def review_markdown(report):
    if 'ku_review_groups' not in report:
        return markdown(report)
    lines=['# Danh sách duyệt KU theo nội dung', '', 'Tất cả needs_review. ID g… là khoá đề xuất Backend, không phải mã KU chuẩn hoặc UUID.',
           'Mỗi subset chỉ áp dụng đúng các chunk ID được liệt kê. Câu hỏi và lời giải là các ID riêng. Toàn văn nằm trong mapping_proposals.json#/chunks.',
           'Phạm vi cố định: 3-CD, 3-CTST, 3-KNTT, 4-CD, 5-CD; 250 câu hỏi + 250 lời giải + 153 chunk SGK. '
           'Xem [MVP_SCOPE.md](MVP_SCOPE.md) và bảng rà 56 KU trong [mapping_proposals.md](mapping_proposals.md). '
           'Không thêm KU để bao phủ phần SGK chưa lấy mẫu.', '']
    lines += ['Chất lượng và vai trò hiện hành: [mapping_quality_report.md](mapping_quality_report.md). '
              'Các nhận định trước đây về thiếu bằng chứng Caps Lock được bổ sung bằng đối chiếu PDF 31–32; '
              'annotation cũ được giữ như lịch sử, xem `quality_resolution` cho phương án hiện tại.', '']
    lines += ['## Các chunk chưa đề xuất KU', '']
    for r in report['without_ku_proposal']:
        case = next(c for c in report['quality_review']['unmapped_chunk_cases'] if c['chunk_id']==r['chunk_id'])
        lines += [f"- `{r['chunk_id']}` — {r['unit_key']} / {r['content_type']}: {case['proposed_resolution']}"]
    lines += ['', '## Các cặp có đề xuất khác nhau sau đọc riêng', '']
    for p in report['question_solution_review']:
        if not p['same_proposals_after_independent_reading']:
            lines += [f"- Question `{p['question_chunk_id']}`: {', '.join(p['question_proposed_keys']) or 'chưa có'}; "
                      f"solution `{p['solution_chunk_id']}`: {', '.join(p['solution_proposed_keys']) or 'chưa có'}.",
                      '  '+p['question_review']['focus']+' '+p['solution_review']['focus']]
    lines += ['', '## Các lưu ý nội dung cần duyệt', '']
    watch = {'vbt-cd3-A2-B1-A36','vbt-ctst3-B8-3','vbt-ctst3-B13-5','vbt-kntt3-B3-6'}
    for r in report['chunks']:
        if r['unit_key'] in watch and r['content_type'] == 'solution':
            lines.append(f"- `{r['chunk_id']}` — {r['unit_key']}: {r['independent_review']['focus']}")
    lines.append('')
    for g in report['ku_review_groups']:
        counts = g['mvp_relevance']['chunk_counts']
        lines += [f"## {g['proposal_key']} — {g['title']}", '', g['learning_objective'], '',
                  f"{len(g['applies_to_chunk_ids'])} chunk; {'KU đã có trong seed' if 'existing_catalog_record' in g else 'định nghĩa mới đề xuất, cần duyệt catalog'}. Vai trò chưa được chọn.",
                  f"Phục vụ MVP: {counts['question']} câu hỏi, {counts['solution']} lời giải, {counts['sgk']} chunk SGK. "
                  + ('Chỉ có chunk SGK đã chọn; vẫn thuộc MVP.' if g['mvp_relevance']['sgk_only'] else 'Chỉ áp dụng các ID bên dưới.'), '']
        roles=g['role_proposal_counts']
        lines += [f"Vai trò đề xuất: primary {roles['primary']}, supporting {roles['supporting']}, chưa đủ căn cứ {roles['unresolved']}. "
                  f"Trạng thái định nghĩa trong hồ sơ: {g['quality_recommendation']['action_proposal']}; catalog và mapping chưa được phê duyệt/áp dụng.", '']
        for a in g['anchors']:
            refs='; '.join(f"{r['document_key']} PDF {r['pdf_pages']} / trang in {r['printed_pages']}" for r in a['reference_checks'])
            lines += [f"- Căn cứ {a['unit_key']} ({refs}), SHA nội dung `{a['content_sha256']}`: {a['full_content'].replace(chr(10),' ')}"]
        lines += ['', '| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |', '|---|---|']
        for subset in g['scoped_subsets']:
            lines.append(f"| {subset['group_id']} | "+'<br>'.join(subset['chunk_ids'])+' |')
        lines.append('')
    return '\n'.join(lines)+'\n'


def write_reports(root, report):
    folder=root/FOLDER
    require(folder.resolve().is_relative_to(root.resolve()), 'Output path escapes repository')
    payloads={'mapping_proposals.json':json.dumps(report,ensure_ascii=False,indent=2)+'\n',
              'mapping_proposals.md':markdown(report), 'proposal_review.md':review_markdown(report),
              'mapping_quality_report.md':quality_review.markdown(report)}
    base=read_json(folder/'handoff_manifest.json')
    files=set(base['files']) | {FOLDER+'handoff_manifest.json'} | set(SUPPLEMENT_FILES)
    hashes={}
    for path in sorted(files):
        name=path.removeprefix(FOLDER)
        blob=payloads[name].encode() if path.startswith(FOLDER) and name in payloads else (root/path).read_bytes()
        hashes[path]={'sha256':sha(blob),'bytes':len(blob)}
    payloads[MANIFEST]=json.dumps({'stage':report['stage'],'artifact_version':3,'integrity_status':report['integrity_status'],
                                  'ready_for_import':False,'artifact_count_excluding_this_manifest':len(hashes),
                                  'files':hashes,'note':'Extension manifest includes immutable base handoff; hash integrity is not approval.'},ensure_ascii=False,indent=2)+'\n'
    for name,content in payloads.items():
        with tempfile.NamedTemporaryFile(dir=folder,prefix='.proposal-',suffix='.tmp',delete=False) as handle:
            temporary=Path(handle.name);handle.write(content.encode())
        try:
            temporary.replace(folder/name)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--source-root',type=Path,default=DEFAULT_SOURCE_ROOT)
    parser.add_argument('--secondary-root',type=Path,help='Legacy option; ignored. Archived NotebookLM/DOCX sources are not loaded.')
    parser.add_argument('--write-reports',action='store_true')
    args=parser.parse_args(argv)
    try:
        data,plan,a,o,recheck=load(args.root)
        pins={p:sha((args.root/p).read_bytes()) for p in (ANNOTATIONS,OBSERVATIONS,quality_review.QUALITY_INPUT,quality_review.DECISIONS_INPUT,FOLDER+'handoff_manifest.json',FOLDER+'evidence_recheck.json')}
        report=build(data,plan,a,o,recheck)
        locations,_=load_local_sources(args.source_root,data['manifest']['documents'])
        report['local_source_checks']=locations
        report['input_sha256']=data['input_sha256'] | pins
        missing=[r['document_key'] for r in locations if r['status']!='bytes_verified']
        report['missing_local_sources']=missing
        report['secondary_source_checks']=[]
        report['missing_secondary_sources']=[]
        if missing:
            report['integrity_status']='incomplete'
        check_pins(args.root,report['input_sha256'])
    except (legacy.stage1.AuditError,KeyError,TypeError,ValueError,OSError,StopIteration) as exc:
        report={'stage':'week5_stage2_proposal_supplement','integrity_status':'failed','status':'needs_review',
                'ready_for_import':False,'database_accessed':False,'import_performed':False,'error':str(exc)}
    if args.write_reports:
        write_reports(args.root,report)
    print(json.dumps({k:report.get(k) for k in ('integrity_status','status','ready_for_import','summary','missing_local_sources','missing_secondary_sources','error')},ensure_ascii=False,indent=2))
    return {'passed':0,'incomplete':2,'failed':1}[report['integrity_status']]


if __name__=='__main__':
    sys.exit(main())
