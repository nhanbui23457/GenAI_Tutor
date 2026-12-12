"""Owner-authorized, memory-only E5 evaluation of the exact 449 approved chunks.

No Database, import preflight, network, runtime configuration changes or binding
approval. Evidence and vectors stay in Git-ignored workspace tmp. This measures
retrieval ranking, not API/pgvector integration or answer generation.
"""
import argparse
import ast
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
os.environ.update(PYTHON_DOTENV_DISABLED='1', TOKENIZERS_PARALLELISM='false',
                  OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2', MKL_NUM_THREADS='2',
                  RAYON_NUM_THREADS='2')
sys.path.insert(0, str(ROOT/'backend'))
sys.path.insert(0, str(ROOT/'backend/scripts'))
from app.services.local_embedding import LocalE5Embedder, inspect_bundle, document_input_sha, prepare_text
from app.services.retrieval_catalog import ApprovedCorpus, ACCEPTED_SHA256, DATASET, sha
from test_local_e5_real import memory_sample

REVISION = '614241f622f53c4eeff9890bdc4f31cfecc418b3'
PROFILE_VERSION = 'e5-local-v1-6b2fce1c401f782b71ed35d3c4808b2858a0c13e2fb649affcb06577af346314'
CASES = ROOT/'tests/backend/modules/retrieval/retrieval_semantic_cases.json'
SOURCE_PACKET = ROOT/'docs/WEEK5_CORE_OWNER_DECISION_PACKET.json'


def require(condition, name):
    if not condition:
        raise AssertionError(name)


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def primary(row):
    return next(link['proposal_key'] for link in row['knowledge_units'] if link['role']=='primary')


def ranking(scores, rows, grade=None, series=None):
    """Stable cosine ordering, exact metadata filters; never infer a role."""
    candidates = [i for i, row in enumerate(rows)
                  if (grade is None or row['grade_level']==grade)
                  and (series is None or row['series_code']==series)]
    return sorted(candidates, key=lambda i: (-float(scores[i]), rows[i]['chunk_id']))


def first_rank(order, predicate):
    return next((position for position, i in enumerate(order, 1) if predicate(i)), None)


def metrics(results, rank_key='primary_rank'):
    ranks = [r[rank_key] for r in results]
    return {'count':len(ranks), **{f'hit_at_{k}':sum(r is not None and r<=k for r in ranks)/len(ranks)
            if ranks else None for k in (1,3,5)},
            'mrr':sum(1/r if r else 0 for r in ranks)/len(ranks) if ranks else None,
            'mrr_at_5':sum(1/r if r and r<=5 else 0 for r in ranks)/len(ranks) if ranks else None}


def threshold_stats(positives, negatives, threshold):
    correct = sum(r['top5'][0]['score']>=threshold and r['primary_rank']==1 for r in positives)
    wrong = sum(r['top5'][0]['score']>=threshold and r['primary_rank']!=1 for r in positives)
    rejected = len(positives)-correct-wrong
    false_accept = sum(r['top5'][0]['score']>=threshold for r in negatives)
    accepted = correct+wrong+false_accept
    return {'threshold':threshold, 'positive_count':len(positives), 'negative_count':len(negatives),
            'correct_top1_accepted':correct, 'wrong_top1_accepted':wrong,
            'positives_rejected':rejected, 'negatives_false_accepted':false_accept,
            'negatives_rejected':len(negatives)-false_accept,
            'accepted_primary_precision':correct/accepted if accepted else None,
            'correct_top1_coverage':correct/len(positives) if positives else None,
            'loss_count':wrong+rejected+false_accept}


def validate_vectors(matrix, records, rows, profile, expected_profile):
    import numpy as np
    require(profile==expected_profile, 'vector_profile_mismatch')
    require(matrix.shape==(449,384) and len(records)==449, 'vector_count_or_dimensions')
    require(len({r['chunk_id'] for r in records})==449, 'duplicate_vector_ids')
    require(np.isfinite(matrix).all(), 'nonfinite_vectors')
    require(np.allclose(np.linalg.norm(matrix,axis=1),1,atol=1e-5,rtol=0), 'vector_l2_norm')
    for i, (record,row) in enumerate(zip(records,rows,strict=True)):
        require(record=={'row':i,'chunk_id':row['chunk_id'],'content_sha256':row['content_sha256'],
                          'input_sha256':document_input_sha(row['content'])}, 'vector_content_or_input_hash')
        require(sha(row['content'].encode('utf-8'))==row['content_sha256'], 'actual_content_hash')


def validate_cases(spec, rows):
    positive, negative = spec['positive_cases'], spec['negative_cases']
    require(len(positive)==30 and len(negative)==10, 'fixed_evaluation_scope')
    require(len({c['id'] for c in positive+negative})==40, 'duplicate_case_id')
    indexed = {row['chunk_id']:row for row in rows}
    normalized_documents = {prepare_text(row['content'],'query') for row in rows}
    for case in positive:
        eligible = [r for r in rows if r['grade_level']==case['grade'] and r['series_code']==case['series']]
        require(any(primary(r)==case['expected_primary'] for r in eligible), 'missing_primary_ground_truth_'+case['id'])
        require(case['anchor_ids'], 'missing_answer_anchor')
        for cid in case['anchor_ids']:
            require(cid in indexed and indexed[cid] in eligible, 'unapproved_or_out_of_scope_anchor')
            if not case.get('label_caveat'):
                require(primary(indexed[cid])==case['expected_primary'], 'anchor_primary_differs')
        require(prepare_text(case['question'],'query') not in normalized_documents, 'verbatim_chunk_query')
    # Read constants without importing the DB/HTTP runner.
    tree = ast.parse((ROOT/'backend/scripts/test_retrieval_core.py').read_text(encoding='utf-8'))
    old = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
               and any(isinstance(t,ast.Name) and t.id=='EVAL_CASES' for t in n.targets))
    require([(c['question'],c['grade'],c['series'],c['expected_primary']) for c in positive[:6]]
            ==[tuple(c[1:]) for c in old], 'original_six_changed')


def immutable_checks(baseline):
    changed = [name for name, expected in baseline.items() if sha((ROOT/name).read_bytes())!=expected]
    require(not changed, 'protected_files_changed')
    manifest = read(ROOT/'backend/rag/week5/owner_mapping_approval_manifest.json')
    require(len(manifest['files'])==48, 'stage2_manifest_count')
    for name, expected in manifest['files'].items():
        blob = (ROOT/name).read_bytes()
        require(sha(blob)==expected['sha256'] and len(blob)==expected['bytes'], 'stage2_checksum_'+name)
    return {'protected_files_unchanged':len(baseline),'stage2_checksums_passed':48,
            'source_warning_count':78,'accepted_input_sha256':ACCEPTED_SHA256}


def render(report):
    lines = ['# Đánh giá cosine local — không phải PASS Retrieval end-to-end', '',
             'Dữ liệu đánh giá do Codex soạn trước inference; chưa phải ground truth độc lập do giáo viên nghiệm thu.',
             'Hit tính theo **primary KU** đã duyệt; supporting không được tính. Anchor là đoạn chứng cứ đã chọn trước.',
             'S02 được nghiên cứu theo quyền riêng, tiếp tục needs_review; mọi binding chưa được phê duyệt. ready_for_import=false.', '',
             f"Vector: {report['vectors']['count']}/449; CPU 2 luồng; batch tối đa 4; không Database/API.", '',
             '| Tập câu hỏi | N | Hit@1 | Hit@3 | Hit@5 | MRR |', '|---|---:|---:|---:|---:|---:|']
    for name, value in report['metrics'].items():
        lines.append(f"| {name} | {value['count']} | {value['hit_at_1']:.1%} | {value['hit_at_3']:.1%} | {value['hit_at_5']:.1%} | {value['mrr']:.4f} |")
    lines += ['', '## Từng câu hỏi', '', 'Top 3 dưới đây có rank, KU, loại tài liệu và cosine. JSON kèm top 5, toàn bộ thứ hạng, UUID và ngữ cảnh.', '',
              '| ID / câu hỏi | KU kỳ vọng | Rank KU / anchor | Top 3 |', '|---|---|---:|---|']
    for row in report['positive_results']:
        top = '<br>'.join(f"{i}. {r['primary_ku']} / {r['document_type']}:{r['content_type']} / {r['score']:.4f} / `{r['chunk_id']}`" for i,r in enumerate(row['top5'][:3],1))
        lines.append(f"| {row['id']}: {row['question']} | {row['expected_primary']} | {row['primary_rank']} / {row['anchor_rank']} | {top} |")
    lines += ['', 'B02 giữ nguyên nhãn cũ g3-keyboard; đáp án đặt tay có anchor g3-typing. Cần phân biệt lỗi nhãn benchmark với lỗi model, không sửa mapping.', '',
              '## Câu không có kiến thức trả lời trong corpus', '', '| ID / câu hỏi | Cosine cao nhất | KU gần nhất |', '|---|---:|---|']
    for row in report['negative_results']:
        top=row['top5'][0]
        lines.append(f"| {row['id']}: {row['question']} | {top['score']:.4f} | {top['primary_ku']} ({top['document_type']}:{top['content_type']}) |")
    lines += ['', '## Độ nhạy ngưỡng — không thay cấu hình production', '',
              'Bảng toàn bộ mẫu là mô tả; chọn ngưỡng thử trên calibration rồi đo riêng holdout. Hai tập đều nhỏ và cùng người soạn, chưa phải kiểm định độc lập.', '',
              '| Ngưỡng | Đúng top1 được nhận | Sai top1 được nhận | Câu đúng bị từ chối | Ngoài phạm vi được nhận |', '|---:|---:|---:|---:|---:|']
    for row in report['thresholds']['all_cases']:
        lines.append(f"| {row['threshold']:.3f} | {row['correct_top1_accepted']} | {row['wrong_top1_accepted']} | {row['positives_rejected']} | {row['negatives_false_accepted']} |")
    lines += ['', 'Ngưỡng thử chọn từ calibration: '+str(report['thresholds']['candidate'])+'.',
              'Holdout: `'+json.dumps(report['thresholds']['holdout_at_candidate'],ensure_ascii=False)+'`.', '',
              '## Tài nguyên và giới hạn', '', '```json',json.dumps({'timings_seconds':report['timings_seconds'],
              'memory_mib':report['memory_mib'],'filter_checks':report['filter_checks'],
              'source_diagnostics':report['source_diagnostics'],'integrity':report['integrity']},ensure_ascii=False,indent=2),'```', '',
              'Chưa kiểm thử API + model + pgvector với dữ liệu MVP. Cần binding nguồn–edition và quyền nạp DB riêng; S02 còn needs_review. Không tự thay mapping, chunk, ngưỡng hoặc 78 cảnh báo.', '']
    return '\n'.join(lines)


def run(args):
    import numpy as np
    from tokenizers import Tokenizer
    output = args.output_dir.resolve()
    require(output.is_relative_to(ROOT/'tmp'), 'output_outside_workspace_tmp')
    output.mkdir(parents=True, exist_ok=True)
    require(subprocess.run(['git','check-ignore','-q',str(output/'vectors.npy')],cwd=ROOT).returncode==0,
            'evaluation_outputs_not_ignored')
    require(not (output/'semantic_results.json').exists(), 'completed_evaluation_already_exists')
    # Deny network use even if a future dependency attempts it.
    def no_network(event, _args):
        if event in ('socket.connect','socket.getaddrinfo','socket.bind'):
            raise RuntimeError('network_forbidden_in_local_evaluation')
    sys.addaudithook(no_network)
    baseline = {str(p.relative_to(ROOT)).replace('\\','/'):sha(p.read_bytes())
                for folder in ('backend/rag/week3','backend/rag/week5')
                for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p)}
    for path in (SOURCE_PACKET, ROOT/'docs/WEEK5_CORE_OWNER_SOURCE_POLICY.json',
                 ROOT/'backend/app/services/retrieval_service.py', ROOT/'backend/app/services/local_embedding.py'):
        baseline[path.relative_to(ROOT).as_posix()] = sha(path.read_bytes())
    corpus = ApprovedCorpus(ROOT)
    # bundle retains only already-approved related context/images. Context is not
    # concatenated into embedding inputs, and SGK evidence is not added as data.
    rows = [corpus.bundle(cid) for cid in sorted(corpus.approved_ids)]
    require(len(rows)==449, 'approved_scope')
    require(len(corpus.warning_ids)==78, 'source_warnings_changed')
    sources = {x['source_document_id']:x for x in read(SOURCE_PACKET)['source_decision_requests']}
    source_status = {sid:{'source_label':v['decision_id'], 'source_binding_status':'needs_review',
                         'source_class':v['source_class']} for sid,v in sources.items()}
    spec = read(CASES); validate_cases(spec,rows)
    frozen = {'spec_sha256':sha(CASES.read_bytes()),'spec':spec,
              'split_rule':'alternating index in positive/negative lists; even=calibration, odd=holdout; B02 excluded only from threshold fitting due to predeclared label caveat',
              'input_sha256':ACCEPTED_SHA256}
    frozen_path=output/'evaluation_cases_frozen.json'
    if frozen_path.exists(): require(read(frozen_path)==frozen, 'evaluation_cases_changed_after_freeze')
    else: write(frozen_path,frozen)
    bundle=inspect_bundle(args.model_dir)
    require(bundle.manifest['source_revision']==REVISION and bundle.profile.version==PROFILE_VERSION,
            'model_revision_or_profile_not_verified')
    tokenizer=Tokenizer.from_file(str(bundle.directory/'tokenizer.json'))
    tokenizer.no_padding(); tokenizer.no_truncation()
    token_counts=[len(tokenizer.encode(prepare_text(r['content'],'passage'),add_special_tokens=True).ids) for r in rows]
    require(max(token_counts)<=512, 'unexpected_overlength_chunk')
    records=[{'row':i,'chunk_id':r['chunk_id'],'content_sha256':r['content_sha256'],
              'input_sha256':document_input_sha(r['content'])} for i,r in enumerate(rows)]
    before=memory_sample(); samples=[before]; stop=threading.Event()
    def monitor():
        while not stop.wait(.1): samples.append(memory_sample())
    thread=threading.Thread(target=monitor,daemon=True);thread.start()
    timings={}; batches=[]; started=time.perf_counter()
    try:
        require(before['system_available_mib']>1700,'insufficient_memory_before_model_load')
        encoder=LocalE5Embedder(bundle,bundle.profile,cpu_threads=2)
        if args.reuse_vectors:
            meta=read(output/'vector_artifact.json')
            require(meta['input_sha256']==ACCEPTED_SHA256 and not meta['ready_for_import'], 'cached_vector_inputs')
            require(meta['vector_file_sha256']==sha((output/'vectors.npy').read_bytes()), 'cached_vectors_corrupted')
            matrix=np.load(output/'vectors.npy',allow_pickle=False)
            validate_vectors(matrix,meta['records'],rows,meta['profile'],vars(bundle.profile))
            timings['corpus_embedding']=meta['creation_seconds']; batches=meta['batches']
        else:
            require(not (output/'vectors.npy').exists() and not (output/'vector_artifact.json').exists(), 'existing_vectors_use_explicit_reuse')
            matrix=np.empty((449,384),dtype=np.float32)
            order=sorted(range(449),key=lambda i:(token_counts[i],rows[i]['chunk_id']))
            offset=0; begin=time.perf_counter()
            while offset<len(order):
                state=memory_sample()
                require(state['system_available_mib']>600 and state['private_usage_mib']<2800,'memory_safety_stop')
                batch_size=4 if state['system_available_mib']>1100 else 1
                indices=order[offset:offset+batch_size]; tick=time.perf_counter()
                vectors=encoder.embed_documents([rows[i]['content'] for i in indices])
                require(len(vectors)==len(indices), 'embedding_batch_count')
                matrix[indices]=vectors
                batches.append({'count':len(indices),'max_tokens':max(token_counts[i] for i in indices),
                                'seconds':round(time.perf_counter()-tick,4)})
                offset+=len(indices)
                if offset%40==0 or offset==449:
                    print(json.dumps({'embedded':offset,'total':449,'memory_mib':memory_sample()}),flush=True)
            timings['corpus_embedding']=round(time.perf_counter()-begin,3)
            validate_vectors(matrix,records,rows,vars(bundle.profile),vars(bundle.profile))
            with (output/'vectors.npy').open('xb') as handle: np.save(handle,matrix,allow_pickle=False)
            write(output/'vector_artifact.json',{'kind':'LOCAL_EVALUATION_ONLY_NOT_IMPORT_DATA',
                'ready_for_import':False,'database_import_authorized':False,'profile':vars(bundle.profile),
                'revision':REVISION,'input_sha256':ACCEPTED_SHA256,'prefix':'passage: ',
                'dtype':str(matrix.dtype),'shape':list(matrix.shape),'records':records,
                'vector_file_sha256':sha((output/'vectors.npy').read_bytes()),'creation_seconds':timings['corpus_embedding'],
                'batches':batches,'source_status':source_status})
        # Verify serialized vectors before using them for evaluation.
        stored=np.load(output/'vectors.npy',allow_pickle=False)
        validate_vectors(stored,records,rows,vars(bundle.profile),vars(bundle.profile))
        require(np.array_equal(stored,matrix),'serialized_vectors_differ')
        query_results=[]; query_vectors=[]; filter_checks=0
        def detail(i,score):
            row=rows[i]; source=row['source']
            return {'chunk_id':row['chunk_id'],'score':float(score),'primary_ku':primary(row),
                    'knowledge_units':row['knowledge_units'],'grade':row['grade_level'],'series':row['series_code'],
                    'content_type':row['content_type'],'document_type':source['document_type'],
                    'title':row['title'],'content':row['content'],'content_sha256':row['content_sha256'],
                    'source':source,**source_status[source['id']],
                    'parent_question_id':row['parent_question_id'],'context_chunk_ids':row['context_chunk_ids'],
                    'linked_context_ids':[c['chunk_id'] for c in row['context']],
                    'requires_visual_context':row['requires_visual_context'],
                    'image_sha256':[image['sha256'] for image in row['images']]}
        begin=time.perf_counter()
        all_cases=spec['positive_cases']+spec['negative_cases']
        for case_index,case in enumerate(all_cases):
            require(memory_sample()['system_available_mib']>600,'memory_safety_stop_queries')
            tick=time.perf_counter(); query=np.asarray(encoder.embed_query(case['question']),dtype=np.float32)
            elapsed=time.perf_counter()-tick
            require(query.shape==(384,) and np.isfinite(query).all() and abs(np.linalg.norm(query)-1)<1e-5,'query_vector_invalid')
            query_vectors.append(query)
            scores=matrix@query
            require(np.isfinite(scores).all() and np.max(np.abs(scores))<=1+1e-5,'cosine_invalid')
            order=ranking(scores,rows,case['grade'],case['series'])
            allowed=set(corpus.allowed(case['grade'],case['series']))
            require({rows[i]['chunk_id'] for i in order}==allowed,'filter_not_matching_runtime_corpus')
            filter_checks+=1
            positive='expected_primary' in case
            variants={}
            for name,g,s in [('unfiltered',None,None),('grade_only',case['grade'],None),('series_only',None,case['series'])]:
                ranked=ranking(scores,rows,g,s)
                require({rows[i]['chunk_id'] for i in ranked}==set(corpus.allowed(g,s)),'partial_filter_mismatch')
                filter_checks+=1
                variants[name]={'top1':detail(ranked[0],scores[ranked[0]]) if ranked else None,
                                'primary_rank':first_rank(ranked,lambda i:primary(rows[i])==case['expected_primary']) if positive else None}
            ku_rank=first_rank(order,lambda i:primary(rows[i])==case['expected_primary']) if positive else None
            anchor_rank=first_rank(order,lambda i:rows[i]['chunk_id'] in case['anchor_ids']) if positive else None
            result={**case,'query_index':case_index,'query_input_sha256':sha(prepare_text(case['question'],'query').encode('utf-8')),
                    'split':'calibration' if case_index%2==0 else 'holdout','query_seconds':round(elapsed,4),
                    'candidate_count':len(order),'primary_rank':ku_rank,'anchor_rank':anchor_rank,
                    'top5':[detail(i,scores[i]) for i in order[:5]],'filter_variants':variants,
                    'full_ranking':[{'chunk_id':rows[i]['chunk_id'],'score':float(scores[i]),'primary_ku':primary(rows[i])} for i in order]}
            if positive:
                matching=[i for i in order if primary(rows[i])==case['expected_primary']]
                result['best_primary_match']=detail(matching[0],scores[matching[0]]) if matching else None
                result['expected_answer_evidence']=[detail(next(i for i,r in enumerate(rows) if r['chunk_id']==cid),
                                                         scores[next(i for i,r in enumerate(rows) if r['chunk_id']==cid)]) for cid in case['anchor_ids']]
                theory=[i for i in order if rows[i]['source']['document_type']=='sgk' and primary(rows[i])==case['expected_primary']]
                result['best_expected_sgk_rank']=first_rank(order,lambda i:i in theory)
            query_results.append(result)
            print(json.dumps({'case':case['id'],'rank':ku_rank,'anchor_rank':anchor_rank,'top_score':result['top5'][0]['score'] if order else None}),flush=True)
        timings['queries_and_ranking']=round(time.perf_counter()-begin,3)
        require(encoder._runtime[1].get_providers()==['CPUExecutionProvider'],'non_cpu_execution')
        for grade in (3,4,5):
            for series in ('CD','CTST','KNTT'):
                ranked=ranking(matrix@query_vectors[0],rows,grade,series)
                require({rows[i]['chunk_id'] for i in ranked}==set(corpus.allowed(grade,series)), 'all_scope_filter_mismatch')
                filter_checks+=1
                if grade in (4,5) and series!='CD': require(not ranked,'unsupported_mvp_scope_leak')
        with (output/'query_vectors.npy').open('wb') as handle: np.save(handle,np.asarray(query_vectors),allow_pickle=False)
        positives=query_results[:30]; negatives=query_results[30:]
        # Fit only the fixed calibration half, excluding predeclared ambiguous labels.
        fit=[r for r in positives if r['split']=='calibration' and not r.get('label_caveat')]
        fit_neg=[r for r in negatives if r['split']=='calibration']
        thresholds=[round(i/1000,3) for i in range(750,951,5)]
        fitting=[threshold_stats(fit,fit_neg,t) for t in thresholds]
        candidate=min(fitting,key=lambda r:(r['loss_count'],r['negatives_false_accepted'],r['threshold']))['threshold']
        test=[r for r in positives if r['split']=='holdout' and not r.get('label_caveat')]
        test_neg=[r for r in negatives if r['split']=='holdout']
        report={'kind':'IN_MEMORY_COSINE_REAL_MODEL_EVALUATION','ready_for_import':False,
                'database_accessed':False,'end_to_end_retrieval_passed':False,'network_accessed':False,
                'profile':vars(bundle.profile),'revision':REVISION,'case_spec_sha256':frozen['spec_sha256'],
                'vectors':{'count':449,'dimensions':384,'dtype':str(matrix.dtype),'finite':True,'unit_l2':True,
                           'all_content_and_input_hashes_verified':True,'max_tokens':max(token_counts),
                           'reused':args.reuse_vectors},'positive_results':positives,'negative_results':negatives,
                'metrics':{'original_six_primary':metrics(positives[:6]),'expanded_primary':metrics(positives[6:]),
                           'all_30_primary':metrics(positives),'all_30_answer_anchor':metrics(positives,'anchor_rank')},
                'thresholds':{'all_cases':[threshold_stats(positives,negatives,t) for t in (.3,.75,.8,.82,.84,.86,.88,.9,.92,.94)],
                              'selection_rule':'minimize calibration wrong/rejected positives plus falsely accepted negatives; ties prefer fewer false accepts then lower threshold',
                              'candidate':candidate,'calibration_grid':fitting,
                              'calibration_at_candidate':threshold_stats(fit,fit_neg,candidate),
                              'holdout_at_candidate':threshold_stats(test,test_neg,candidate),
                              'excluded_label_caveat_ids':[r['id'] for r in positives if r.get('label_caveat')]},
                'filter_checks':{'passed':filter_checks,'failed':0,'empty_grade4_5_CTST_KNTT':True},
                'source_diagnostics':{'source_chunk_counts':dict(Counter(source_status[r['source']['id']]['source_label'] for r in rows)),
                    'all_bindings_still_needs_review':True,'s02_still_needs_review':True,
                    'positive_top1_document_types':dict(Counter(r['top5'][0]['document_type'] for r in positives)),
                    'positive_top1_content_types':dict(Counter(r['top5'][0]['content_type'] for r in positives)),
                    'primary_misses_at_1':[r['id'] for r in positives if r['primary_rank']!=1],
                    'primary_misses_at_5':[r['id'] for r in positives if not r['primary_rank'] or r['primary_rank']>5],
                    'unfiltered_top1_differs_from_requested_scope':[r['id'] for r in positives if
                         (r['filter_variants']['unfiltered']['top1']['grade'],r['filter_variants']['unfiltered']['top1']['series'])!=(r['grade'],r['series'])]},
                'integrity':immutable_checks(baseline)}
        timings['total_this_run']=round(time.perf_counter()-started,3)
    finally:
        stop.set();thread.join(timeout=2);samples.append(memory_sample())
    report['timings_seconds']=timings
    report['memory_mib']={'before':before,'peak_working_set':max(s['peak_working_set_mib'] for s in samples),
                          'peak_sampled_private_usage':max(s['private_usage_mib'] for s in samples),
                          'minimum_system_available':min(s['system_available_mib'] for s in samples)}
    report['technical_status']='PASS'
    report['quality_status']='MEASURED_NOT_A_PRODUCTION_ACCEPTANCE'
    write(output/'semantic_results.json',report)
    (output/'semantic_report.md').write_text(render(report),encoding='utf-8')
    write(output/'evaluation_artifact_manifest.json',{'kind':'LOCAL_EVALUATION_ONLY','ready_for_import':False,
        'files':{name:{'sha256':sha((output/name).read_bytes()),'bytes':(output/name).stat().st_size}
                 for name in ('vectors.npy','vector_artifact.json','query_vectors.npy','evaluation_cases_frozen.json',
                              'semantic_results.json','semantic_report.md')},
        'script_sha256':sha(Path(__file__).read_bytes()),'cases_sha256':frozen['spec_sha256']})
    print(json.dumps({'technical_status':'PASS','metrics':report['metrics'],'timings_seconds':timings,
                      'memory_mib':report['memory_mib'],'threshold_candidate':candidate},ensure_ascii=False),flush=True)
    return 0


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-dir',type=Path,default=ROOT/'backend/models/multilingual-e5-small'/REVISION)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'tmp/week5_semantic_eval')
    parser.add_argument('--reuse-vectors',action='store_true',help='Only after verifying stored profile, every ID/input hash and file checksum.')
    args=parser.parse_args(argv)
    try: return run(args)
    except Exception as exc:
        # Never print environment, DSNs or dependency traceback.
        print(json.dumps({'technical_status':'FAIL','type':type(exc).__name__,
                          'reason':str(exc) if isinstance(exc,AssertionError) else getattr(exc,'code','local_evaluation_failed')}),flush=True)
        return 1


if __name__=='__main__': sys.exit(main())
