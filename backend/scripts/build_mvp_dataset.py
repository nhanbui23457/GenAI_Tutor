"""Export a reviewed MVP subset without changing the corpus, schema, IDs or prior datasets."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import argparse
import re
from uuid import NAMESPACE_URL, uuid5

from prepare_corpus import digest, read_json, require, safe_local_path, write_json


def build(base: Path) -> dict:
    # Invalidate an earlier success before reading inputs or writing datasets.
    # Library callers and the CLI use the same failure-reporting path.
    report_path = base / 'output/mvp_validation_report.json'
    report_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(report_path, dict(status='running', complete=False))
    try:
        return _build(base)
    except Exception as exc:
        write_json(report_path, dict(status='failed', complete=False, error=str(exc)))
        raise


def _build(base: Path) -> dict:
    output = base / 'output'
    dataset_path = output / 'Dataset_Cleaned.json'
    base_bytes = dataset_path.read_bytes()
    dataset = read_json(dataset_path)
    selection = read_json(base / 'review_selection.json')
    manifest = read_json(base / 'mvp_selection.json')
    sources = read_json(base / 'source_manifest.json')
    docs = {d['key']: d for d in sources['documents']}
    validation = read_json(output / 'validation_report.json')
    require(validation['status'] == 'passed'
            and validation['artifact_sha256']['Dataset_Cleaned.json'] == digest(dataset_path.read_bytes()),
            'Run reviewed-corpus validation on the current dataset first')
    require(all(validation['artifact_sha256'][name] == digest((base/name).read_bytes())
                for name in ['review_selection.json', 'source_manifest.json']), 'Base validation is stale')
    require(all(digest((Path(__file__).parent/name).read_bytes()) == sha
                for name,sha in validation['script_sha256'].items()), 'Base validation code is stale')
    require(manifest['targets'] == {k:50 for k in ['vbt-cd3','vbt-ctst3','vbt-kntt3','vbt-cd4','vbt-cd5']},
            'MVP targets must be 50 questions for each of the five books')
    units = {u['key']: u for u in selection['units']}
    theories = {u['key']: u for u in selection['theory_units']}
    chosen = manifest['questions']
    keys = [r['unit_key'] for r in chosen]
    require(len(keys) == len(set(keys)), 'Duplicate MVP question')
    selected = set(keys)
    support = set()
    counts = Counter()
    for row in chosen:
        u = units[row['unit_key']]
        require(u['review_status'] == row['status'] == 'source_checked', 'Unverified MVP question')
        require(row['document_key'] == u['document_key'] and row['lesson_code'] == u['lesson_code']
                and row['question_code'] == u['question_code'] and row['document_key'] in manifest['targets'],
                'MVP source or lesson mismatch')
        require(set(u.get('context_unit_keys', [])).issubset(selected), 'Missing question context in MVP')
        require(row['support_theory_keys'], 'MVP question needs SGK support')
        for key in row['support_theory_keys']:
            theory = theories[key]
            require(theory['review_status'] == 'source_checked'
                    and theory['document_key'] == u['document_key'].replace('vbt-', 'sgk-'),
                    'Unverified or cross-book SGK support')
            support.add(key)
        counts[u['document_key']] += 1
    require(len(selected) == 250 and all(counts[k] == target for k,target in manifest['targets'].items()),
            f'MVP requires exactly 250 questions, 50 per book; actual counts: {dict(counts)}')
    keep = selected | support
    chunks = [c for c in dataset['rag_chunks'] if c['metadata']['unit_key'] in keep]
    questions = [c for c in chunks if c['content_type'] == 'question']
    solutions = [c for c in chunks if c['content_type'] == 'solution']
    qids = {c['id'] for c in questions}
    require(len(questions) == len(solutions) == len(selected), 'MVP pair missing')
    require({c['parent_question_id'] for c in solutions} == qids, 'Broken MVP answer link')
    qbykey = {c['metadata']['unit_key']:c for c in questions}
    require(set(qbykey) == selected and all(c['parent_question_id'] == qbykey[c['metadata']['unit_key']]['id']
                for c in solutions), 'MVP answers linked to a different question')
    require({c['metadata']['unit_key'] for c in chunks if c['content_type'] not in {'question','solution'}} == support,
            'Missing selected SGK excerpt')
    for c in chunks:
        meta = c['metadata']
        u = (units if c['content_type'] in {'question','solution'} else theories)[meta['unit_key']]
        doc = docs[u['document_key']]
        require(meta['grade_level'] == doc['grade_level'] and meta['series_code'] == doc['series_code']
                and meta['lesson_code'] == u['lesson_code'] and meta['topic_code'] == u['topic_code']
                and meta['source_sha256'] == doc['sha256'] and meta['text_review_status'] == 'source_checked'
                and c['source_document_id'] == str(uuid5(NAMESPACE_URL, f"{sources['corpus_id']}:source:{doc['key']}")),
                'MVP chunk metadata does not match its reviewed source')
        require(c['content_hash'] == digest(c['content'].encode('utf-8')), 'Changed MVP content hash')
        if c['content_type'] in {'question','solution'}:
            require(c['source_question_code'] == u['question_code'], 'Wrong source question number')
            require(meta['images'] == u[c['content_type']]['images'],
                    'MVP images differ from reviewed question/solution selection')
        require(meta['context_unit_keys'] == u.get('context_unit_keys', []),
                'MVP context differs from reviewed selection')
        require(meta['context_question_ids'] == [qbykey[k]['id'] for k in meta['context_unit_keys']],
                'Wrong exported context link')
        require(c['has_image'] == bool(meta['images']), 'Incorrect image flag')
    require(all(not re.search(r'(?im)^\s*(?:lời giải(?: chi tiết)?|đáp án(?: đúng)?|hướng dẫn giải)\s*:',c['content'])
                for c in questions), 'Answer section in question text')
    require(all(not ({i['path'] for i in c['metadata']['images']} &
                    {i['path'] for i in qbykey[c['metadata']['unit_key']]['metadata']['images']})
                for c in solutions), 'Answer image reused inside its question')
    require(len({c['id'] for c in chunks}) == len(chunks), 'Duplicate MVP chunk ID')
    require(len({(c['source_document_id'], c['content_hash']) for c in questions}) == len(questions),
            'Duplicate question content counted toward quota')
    referenced_assets = {i['path'] for c in chunks for i in c['metadata']['images']}
    assets = [a for a in dataset['assets'] if a['path'] in referenced_assets]
    require({a['path'] for a in assets} == referenced_assets, 'Missing MVP image')
    require(all(digest(safe_local_path(output, a['path']).read_bytes()) == a['sha256'] for a in assets),
            'MVP image bytes changed')
    ids = {c['source_document_id'] for c in chunks}
    result = deepcopy(dataset)
    result.update(purpose='Reviewed MVP subset; local demo preparation, no DB import', rag_chunks=chunks,
                  source_documents=[d for d in dataset['source_documents'] if d['id'] in ids], assets=assets)
    result['summary'] = dict(exported_chunks=len(chunks), deferred_units=0,
                            content_types=dict(Counter(c['content_type'] for c in chunks)), ready_for_import=0)
    write_json(output/'Dataset_MVP_Cleaned.json', result)
    # Separate grade-3 handoff, using the same schema and unchanged chunk records.
    grade3 = deepcopy(result)
    grade3['rag_chunks'] = [c for c in chunks if c['metadata']['grade_level'] == 3]
    gassets = {i['path'] for c in grade3['rag_chunks'] for i in c['metadata']['images']}
    gids = {c['source_document_id'] for c in grade3['rag_chunks']}
    grade3['assets'] = [a for a in assets if a['path'] in gassets]
    grade3['source_documents'] = [d for d in result['source_documents'] if d['id'] in gids]
    grade3['summary'] = dict(exported_chunks=len(grade3['rag_chunks']), deferred_units=0,
        content_types=dict(Counter(c['content_type'] for c in grade3['rag_chunks'])), ready_for_import=0)
    write_json(output/'Dataset_MVP_Grade3.json', grade3)
    require(dataset_path.read_bytes() == base_bytes, 'Source dataset modified during MVP export')
    report = dict(status='passed', scope='Selected reviewed subset and its source/answer/image/context links',
        target_questions=sum(manifest['targets'].values()), accepted_questions=len(questions),
        per_book={k:dict(accepted=counts[k], target=t, missing=t-counts[k]) for k,t in manifest['targets'].items()},
        grade3_questions=sum(counts[k] for k in manifest['targets'] if k.endswith('3')),
        sgk_chunks=len(chunks)-len(questions)-len(solutions), total_chunks=len(chunks),
        complete=all(counts[k] == t for k,t in manifest['targets'].items()),
        base_validation_checks=validation['checks_passed'],
        unchanged_base_dataset_sha256=digest(dataset_path.read_bytes()),
        mvp_sha256=digest((output/'Dataset_MVP_Cleaned.json').read_bytes()),
        selection_sha256=digest((base/'mvp_selection.json').read_bytes()),
        exporter_sha256=digest(Path(__file__).read_bytes()),
        limitations=['Selected question counts do not certify full books.',
                     'SGK support uses existing local excerpt keys, not invented database knowledge IDs.',
                     'No database, API, embedding, retrieval or exercise generation is implemented.'])
    write_json(output/'mvp_validation_report.json', report)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=Path(__file__).resolve().parents[1]/'rag/week3')
    args = parser.parse_args()
    print(build(args.base))
