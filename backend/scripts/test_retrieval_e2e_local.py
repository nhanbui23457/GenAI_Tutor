"""Real HTTP/JWT + E5 query inference + pgvector over 449 cached embeddings.

Owner-authorized evaluation only. Creates its own PGlite RAM process, never
accepts a DSN, never uses the official importer and never generates document
vectors. Fixture edition UUIDs exist only in memory. No external service/model.
"""
import argparse
from collections import Counter
from copy import deepcopy
import ctypes
import json
import os
from pathlib import Path
import secrets
import statistics
import subprocess
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[2]
os.environ.update(PYTHON_DOTENV_DISABLED='1',TOKENIZERS_PARALLELISM='false',
                  OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2')
sys.path.insert(0,str(ROOT/'backend/scripts'))
sys.path.insert(0,str(ROOT/'backend'))
import test_retrieval_core as base
import evaluate_retrieval_semantics as semantic
from test_local_e5_real import memory_sample, ProcessMemory
from app.services.local_embedding import inspect_bundle
from app.services.retrieval_catalog import ApprovedCorpus, ACCEPTED_SHA256, DATASET, sha
from app.schemas.retrieval import RetrievalResult

require=base.require
INPUT=ROOT/'tmp/week5_semantic_eval'


def load_inputs():
    import numpy as np
    manifest=semantic.read(INPUT/'evaluation_artifact_manifest.json')
    expected={'vectors.npy','vector_artifact.json','query_vectors.npy','evaluation_cases_frozen.json',
              'semantic_results.json','semantic_report.md'}
    require(set(manifest['files'])==expected,'unexpected_artifact_manifest_files')
    for name,entry in manifest['files'].items():
        blob=(INPUT/name).read_bytes()
        require(sha(blob)==entry['sha256'] and len(blob)==entry['bytes'],'artifact_checksum_'+name)
    corpus=ApprovedCorpus(ROOT)
    rows=[corpus._view(cid) for cid in sorted(corpus.approved_ids)]
    meta=semantic.read(INPUT/'vector_artifact.json')
    model=inspect_bundle(ROOT/'backend/models/multilingual-e5-small'/semantic.REVISION)
    require(model.manifest['source_revision']==semantic.REVISION and model.profile.version==semantic.PROFILE_VERSION,
            'verified_model_revision_profile')
    require(meta['input_sha256']==ACCEPTED_SHA256 and meta['revision']==semantic.REVISION,'cached_input_revision')
    require(meta['kind']=='LOCAL_EVALUATION_ONLY_NOT_IMPORT_DATA' and not meta['ready_for_import'], 'evaluation_only_artifact')
    require(sha((INPUT/'vectors.npy').read_bytes())==meta['vector_file_sha256'],'vector_checksum')
    vectors=np.load(INPUT/'vectors.npy',allow_pickle=False)
    semantic.validate_vectors(vectors,meta['records'],rows,meta['profile'],vars(model.profile))
    frozen=semantic.read(INPUT/'evaluation_cases_frozen.json')
    require(frozen['spec_sha256']==sha(semantic.CASES.read_bytes()) and frozen['spec']==semantic.read(semantic.CASES),
            'frozen_cases_changed')
    semantic.validate_cases(frozen['spec'],rows)
    offline=semantic.read(INPUT/'semantic_results.json')
    require(offline['profile']==vars(model.profile) and offline['case_spec_sha256']==frozen['spec_sha256'],
            'offline_profile_or_cases_differ')
    return corpus,model,vectors,offline


def ram_tables(corpus,profile,vectors):
    """No catalog/binding files are written; FK fixtures are not decisions."""
    dataset=semantic.read(ROOT/DATASET)
    groups=[(3,'CD'),(3,'CTST'),(3,'KNTT'),(4,'CD'),(5,'CD')]
    series_ids={code:base.fixture_uuid(500+i) for i,code in enumerate(('CD','CTST','KNTT'))}
    editions={group:base.fixture_uuid(600+i) for i,group in enumerate(groups)}
    sources=deepcopy(dataset['source_documents'])
    require(len(sources)==10 and len(corpus.approved_ids)==449,'fixture_scope_counts')
    selected=[corpus._chunks[cid] for cid in sorted(corpus.approved_ids)]
    for source in sources:
        matches={(c['metadata']['grade_level'],c['metadata']['series_code']) for c in selected if c['source_document_id']==source['id']}
        require(len(matches)==1 and source['lesson_id'] is None,'source_group_or_lesson_unsupported')
        source['textbook_edition_id']=editions[next(iter(matches))]
        require(source['verification_status']=='needs_review','do_not_elevate_source_status')
    chunks=[]
    for c,v in zip(selected,vectors,strict=True):
        require(c['lesson_id'] is None and (c['parent_question_id'] is None or c['parent_question_id'] in corpus.approved_ids),
                'unapproved_parent_or_missing_lesson')
        chunks.append(dict(deepcopy(c),embedding=v.tolist(),embedding_model=profile.model,
                           embedding_dimensions=384,embedding_version=profile.version,embedding_status='ready'))
    pending={r['id']:r for r in chunks}; ordered=[]
    while pending:
        ready=[r for r in pending.values() if r['parent_question_id'] not in pending]
        require(bool(ready),'fixture_parent_cycle')
        ordered.extend(ready)
        for r in ready:del pending[r['id']]
    return {'book_series':[{'id':sid,'code':code,'name':'TEST ONLY '+code} for code,sid in series_ids.items()],
            'textbook_editions':[{'id':eid,'book_series_id':series_ids[code],'grade_level':grade,
                                  'title':f'TEST ONLY {code}{grade} - no official edition binding'} for (grade,code),eid in editions.items()],
            'source_documents':sources,'rag_chunks':ordered}


def process_memory(pid):
    """Read only the runner's own process family; no psutil dependency."""
    open_process=ctypes.windll.kernel32.OpenProcess
    open_process.argtypes=(ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong)
    open_process.restype=ctypes.c_void_p
    handle=open_process(0x0400|0x0010,False,pid)
    if not handle:return None
    try:
        info=ProcessMemory();info.cb=ctypes.sizeof(info)
        fn=ctypes.windll.psapi.GetProcessMemoryInfo
        fn.argtypes=(ctypes.c_void_p,ctypes.POINTER(ProcessMemory),ctypes.c_ulong)
        if not fn(handle,ctypes.byref(info),info.cb):return None
        return {'rss':info.working_set/2**20,'peak_rss':info.peak_working_set/2**20,'private':info.private_usage/2**20}
    finally:
        close=ctypes.windll.kernel32.CloseHandle;close.argtypes=(ctypes.c_void_p,);close(handle)


class MemoryMonitor:
    def __init__(self):
        self.children=[];self.worker_pids={};self.samples=[];self.stop=threading.Event()
        self.thread=threading.Thread(target=self.poll,daemon=True);self.thread.start()
    def poll(self):
        while not self.stop.is_set():
            live=[p.pid for p in list(self.children) if p.poll() is None]
            pids={os.getpid(),*live,*[self.worker_pids[p] for p in live if p in self.worker_pids]}
            family={str(pid):m for pid in pids
                    if (m:=process_memory(pid)) is not None}
            self.samples.append({'processes':family,'total_rss':sum(m['rss'] for m in family.values()),
                                 'available':memory_sample()['system_available_mib']})
            self.stop.wait(.1)
    def finish(self):
        self.stop.set();self.thread.join(timeout=2)
        return {'peak_sampled_family_working_set_mib':max(s['total_rss'] for s in self.samples),
                'max_single_process_peak_working_set_mib':max(m['peak_rss'] for s in self.samples for m in s['processes'].values()),
                'minimum_system_available_mib':min(s['available'] for s in self.samples),
                'sampling_interval_seconds':.1}


def check_response(response,status=200,code=None):
    base.assert_response(response,status,code)
    require(response.headers.get('cache-control')=='no-store','response_not_private')
    text=response.text.lower()
    require(not any(s in text for s in ('local-fixture-only','postgresql://','pin_hash','recovery_code_hash',
                                      'traceback (most recent','database_url','jwt_secret')),'response_secret_leak')


def validate_items(payload,corpus,grade=None,series=None):
    require(len({i['chunk_id'] for i in payload['items']})==len(payload['items']),'duplicate_response_chunk')
    for item in payload['items']:
        require(item['chunk_id'] in corpus.allowed(grade,series),'unapproved_or_wrong_scope_chunk')
        expected=corpus.bundle(item['chunk_id'])
        # Run the actual response schema to include its explicit default fields.
        canonical=RetrievalResult(status='ok',query=payload['query'],grade_level=grade,series_code=series,
                                  items=[dict(expected,score=item['score'])]).model_dump()['items'][0]
        require(item==canonical,'response_differs_from_immutable_bundle')
        require(item['source']['verification_status']=='needs_review','source_status_elevated')
        require(item['source']['textbook_edition_id'] is None,'test_edition_uuid_leaked_as_official')
        for linked in item['context']:
            require(linked['chunk_id'] in corpus.approved_ids,'unapproved_context')


def fault(database,table,field,cid,value):
    require(database.info['in_memory'] and database.info['evaluation_fixture'],'owned_ram_only')
    return database.command('fault',instance=database.info['instance'],table=table,field=field,id=cid,value=value)


class APIProcess:
    def __init__(self,database,model,threshold,monitor,missing_model=False):
        import httpx
        require(database.process.poll() is None and database.info['evaluation_fixture'],'live_owned_database_required')
        env=base.safe_environment()
        env.update(DATABASE_URL=f"postgresql://postgres:local-fixture-only@127.0.0.1:{database.info['port']}/postgres?sslmode=disable",
                   WEEK5_OWNED_FIXTURE='1',WEEK5_FIXTURE_INSTANCE=secrets.token_hex(16),
                   WEEK5_DB_FIXTURE_INSTANCE=database.info['instance'],JWT_SECRET=secrets.token_urlsafe(48),
                   EMBEDDING_PROVIDER='onnx_e5',EMBEDDING_MODEL=model.profile.model,EMBEDDING_DIMENSIONS='384',
                   EMBEDDING_VERSION=model.profile.version,EMBEDDING_CPU_THREADS='2',RETRIEVAL_MIN_SCORE=str(threshold),
                   EMBEDDING_LOCAL_MODEL_DIR=str(model.directory/'missing-test-bundle' if missing_model else model.directory),
                   OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2',TOKENIZERS_PARALLELISM='false')
        self.server=base.Child([sys.executable,'-B','-X','utf8',str(base.HTTP_FIXTURE)],env)
        monitor.children.append(self.server.process)
        try:
            info=self.server.receive(timeout=30)
            # Windows venv python.exe may be a redirector; measure the worker
            # reporting startup, not only the tiny launcher process.
            monitor.worker_pids[self.server.process.pid]=info['pid']
            self.port=info['port']
            self.control=env['WEEK5_FIXTURE_INSTANCE']
            self.client=httpx.Client(base_url='http://127.0.0.1:'+str(info['port']),trust_env=False,timeout=60)
            require(self.client.get('/_week5_fixture_identity').json()=={'instance':env['WEEK5_FIXTURE_INSTANCE']},'owned_api_identity')
        except Exception:
            self.server.close();raise
    def close(self):
        try:
            if self.server.process.poll() is None and hasattr(self,'client'):
                self.client.post('/_week5_fixture_shutdown',headers={'X-Fixture-Control':self.control},timeout=3)
                self.server.process.wait(timeout=10)
        finally:
            if hasattr(self,'client'):self.client.close()
            self.server.close()


def authenticate(client,label,check):
    credentials={'name':'Local E2E test','email':f'{label}.fixture@example.com','password':secrets.token_urlsafe(24)}
    response=client.post('/api/v1/auth/register',json=credentials)
    check_response(response,201);check('register_'+label)
    login=client.post('/api/v1/auth/login',json={k:v for k,v in credentials.items() if k!='name'})
    check_response(login);require(bool(login.json()['access_token']),'missing_jwt')
    client.headers['Authorization']='Bearer '+login.json()['access_token'];check('login_jwt_'+label)


def compare_case(case,items,offline,threshold):
    expected=[row for row in offline['full_ranking'] if row['score']>=threshold][:20]
    require([i['chunk_id'] for i in items]==[i['chunk_id'] for i in expected], 'http_offline_rank_'+case['id'])
    require(all(abs(a['score']-b['score'])<2e-5 for a,b in zip(items,expected,strict=True)), 'http_offline_score_'+case['id'])
    return max((abs(a['score']-b['score']) for a,b in zip(items,expected)),default=0)


def quality_run(api,threshold,corpus,offline,check):
    results=[];latencies=[];max_error=0
    for n,case in enumerate(offline['positive_results']+offline['negative_results']):
        require(memory_sample()['system_available_mib']>400,'insufficient_available_memory')
        body={'question':case['question'],'grade_level':case['grade'],'series_code':case['series'],'limit':20}
        tick=time.perf_counter();response=api.client.post('/api/v1/retrieval',json=body)
        elapsed=time.perf_counter()-tick
        check_response(response);payload=response.json();validate_items(payload,corpus,case['grade'],case['series'])
        items=payload['items']
        require(payload['status']==('ok' if items else 'no_match'),'retrieval_status')
        max_error=max(max_error,compare_case(case,items,case,threshold))
        rank=next((i+1 for i,item in enumerate(items) if any(l['role']=='primary' and l['proposal_key']==case.get('expected_primary')
                                                          for l in item['knowledge_units'])),None)
        anchor=next((i+1 for i,item in enumerate(items) if item['chunk_id'] in case.get('anchor_ids',[])),None)
        results.append({'id':case['id'],'question':case['question'],'expected_primary':case.get('expected_primary'),
                        'primary_rank':rank,'anchor_rank':anchor,'seconds':elapsed,'response':payload})
        latencies.append(elapsed);check(f'http_model_pgvector_{threshold}_{case["id"]}')
    runtime=api.client.get('/_week5_fixture_runtime').json()
    api_memory=runtime.pop('memory_mib')
    operation_events=runtime.pop('operation_events')
    require(sum(e['stage']=='real_query_embedding' and e['event']=='done' for e in operation_events)==40
            and sum(e['stage']=='real_pgvector_search' and e['event']=='done' for e in operation_events)==40,
            'real_operation_counts')
    require(runtime=={'real_onnx_session_loaded':True,'providers':['CPUExecutionProvider'],'cpu_threads':2,
                      'profile':offline['profile'],'min_score':threshold,'dependency_overrides':0},'real_runtime_configuration')
    check('actual_onnx_cpu_no_dependency_overrides_'+str(threshold))
    positives=results[:30];negative=results[30:]
    warm=latencies[1:]
    return {'threshold':threshold,'cases':results,'metrics_primary':semantic.metrics(positives),
            'metrics_original_six':semantic.metrics(positives[:6]),'metrics_answer_anchor':semantic.metrics(positives,'anchor_rank'),
            'negative_rejected':sum(not x['response']['items'] for x in negative),'negative_count':10,
            'positive_no_match_ids':[x['id'] for x in positives if not x['response']['items']],
            'all_40_orderings_match_offline':True,'max_cosine_absolute_error':max_error,
            'actual_api_process_memory_mib':api_memory,
            'actual_operation_events':operation_events,
            'latency_seconds':{'first_request_including_model_load':latencies[0],'warm_median':statistics.median(warm),
                               'warm_p95':sorted(warm)[int(.95*(len(warm)-1))],'max':max(latencies)},
            'mrr_note':'API limit=20: MRR censored at 20. At 0.3 all expected primary ranks are <=7, so it also matches full offline MRR. Anchor MRR is censored; compare Hit@5 instead.'}


def exercise_faults(api,database,corpus,check):
    client=api.client
    body={'question':'Phần cứng máy tính gồm những thiết bị nào?','grade_level':4,'series_code':'CD','limit':20}
    for label,headers in [('missing_jwt',{'Authorization':''}),('invalid_jwt',{'Authorization':'Bearer invalid.fixture.token'})]:
        check_response(client.post('/api/v1/retrieval',json=body,headers=headers),401);check(label)
    for label,bad in [('empty_query',{'question':'   '}),('invalid_grade',dict(body,grade_level=6)),
                      ('injection_series',dict(body,series_code="CD' OR 1=1 --")),
                      ('overlength_model_input',dict(body,question='máy tính '*600))]:
        check_response(client.post('/api/v1/retrieval',json=bad),422);check(label)
    for grade in (3,4,5):
        for series in ('CD','CTST','KNTT'):
            response=client.post('/api/v1/retrieval',json=dict(body,grade_level=grade,series_code=series))
            check_response(response);validate_items(response.json(),corpus,grade,series)
            if not corpus.allowed(grade,series):require(response.json()['items']==[],'unsupported_group_not_empty')
            check(f'http_grade_series_{grade}_{series}')
    for label,scope in [('grade_only',{'grade_level':3}),('series_only',{'series_code':'KNTT'}),('unfiltered',{})]:
        response=client.post('/api/v1/retrieval',json={'question':body['question'],**scope,'limit':20})
        check_response(response);validate_items(response.json(),corpus,scope.get('grade_level'),scope.get('series_code'));check(label)
    # Dedicated positive probes exercise supporting links, images/context and S02.
    source_packet=semantic.read(semantic.SOURCE_PACKET)
    s02=next(s['source_document_id'] for s in source_packet['source_decision_requests'] if s['decision_id']=='S02')
    supporting=next(cid for cid in sorted(corpus.approved_ids) if any(l['role']=='supporting' for l in corpus._roles[cid]))
    s02_id=next(cid for cid in sorted(corpus.approved_ids) if corpus._chunks[cid]['source_document_id']==s02)
    targets=[('supporting_links_separate',supporting),('s02_remains_needs_review',s02_id),
             ('explicit_null_link_not_promoted','e2ab7527-d94e-58cd-8dbb-3920742c9bf9')]
    for label,cid in targets:
        chunk=corpus._chunks[cid]
        response=client.post('/api/v1/retrieval',json={'question':chunk['content'],'grade_level':chunk['metadata']['grade_level'],
                             'series_code':chunk['metadata']['series_code'],'limit':20})
        check_response(response);validate_items(response.json(),corpus,chunk['metadata']['grade_level'],chunk['metadata']['series_code'])
        hit=next((x for x in response.json()['items'] if x['chunk_id']==cid),None)
        require(hit is not None,'dedicated_probe_target_not_retrieved_'+label)
        if label=='supporting_links_separate':require(any(l['role']=='supporting' for l in hit['knowledge_units']),'missing_supporting')
        if label=='explicit_null_link_not_promoted':require(not any(l['proposal_key']=='g3-types' for l in hit['knowledge_units']),'null_link_approved')
        check(label)
    baseline=client.post('/api/v1/retrieval',json=body).json()
    target=baseline['items'][0];cid=target['chunk_id'];sid=target['source']['id']
    changes=[('source_documents','verification_status',sid,'rejected',corpus._sources[sid]['verification_status'],'rejected_source'),
             ('rag_chunks','verification_status',cid,'rejected',corpus._chunks[cid]['verification_status'],'rejected_chunk'),
             ('source_documents','file_checksum',sid,'fixture-corrupted-checksum',corpus._sources[sid]['file_checksum'],'source_checksum'),
             ('rag_chunks','content_hash',cid,'0'*64,corpus._chunks[cid]['content_hash'],'content_hash'),
             ('rag_chunks','content',cid,'FIXTURE CORRUPTED CONTENT',corpus._chunks[cid]['content'],'actual_content'),
             ('rag_chunks','embedding_version',cid,'fixture-stale-profile',semantic.PROFILE_VERSION,'stale_profile')]
    for table,field,key,value,original,label in changes:
        fault(database,table,field,key,value)
        try:
            response=client.post('/api/v1/retrieval',json=body);check_response(response)
            items=response.json()['items'];validate_items(response.json(),corpus,4,'CD')
            blocked={k for k in corpus.approved_ids if corpus._chunks[k]['source_document_id']==sid} if table=='source_documents' else {cid}
            require(not any(x['chunk_id'] in blocked for item in items for x in [item,*item['context']]),'fault_data_returned_'+label)
            check('fixture_excludes_'+label)
        finally:fault(database,table,field,key,original)
    restored=client.post('/api/v1/retrieval',json=body);check_response(restored)
    require([x['chunk_id'] for x in restored.json()['items']]==[x['chunk_id'] for x in baseline['items']],'fault_restore_failed')
    check('fixture_faults_restored')


def verify_database(database,corpus,vectors,profile,check):
    import numpy as np
    counts=database.query('SELECT (SELECT count(*)::int FROM book_series) AS series, (SELECT count(*)::int FROM textbook_editions) AS editions, '
                          '(SELECT count(*)::int FROM source_documents) AS sources, (SELECT count(*)::int FROM rag_chunks) AS chunks, '
                          '(SELECT count(*)::int FROM rag_chunks WHERE embedding IS NOT NULL) AS vectors')[0]
    require(counts=={'series':3,'editions':5,'sources':10,'chunks':449,'vectors':449},'ram_fixture_counts');check('ram_exact_counts')
    records=database.query('SELECT id::text,content,content_hash,metadata,embedding::text,embedding_model,embedding_version,embedding_dimensions FROM rag_chunks ORDER BY id')
    require({r['id'] for r in records}==corpus.approved_ids,'db_contains_unapproved_chunks')
    for i,row in enumerate(records):
        chunk=corpus._chunks[row['id']]
        require(row['content']==chunk['content'] and row['content_hash']==chunk['content_hash'] and row['metadata']==chunk['metadata'],'db_content_metadata_differs')
        require(row['embedding_model']==profile.model and row['embedding_version']==profile.version and row['embedding_dimensions']==384,'db_profile_differs')
        require(np.array_equal(np.asarray(json.loads(row['embedding']),dtype=np.float32),vectors[i]),'db_vector_roundtrip_differs')
    check('all_449_db_vectors_content_hash_metadata_profile_roundtrip')
    statuses=database.query('SELECT id::text,verification_status,file_checksum FROM source_documents')
    require(all(r['verification_status']==corpus._sources[r['id']]['verification_status'] and r['file_checksum']==corpus._sources[r['id']]['file_checksum'] for r in statuses),'source_elevated_or_changed')
    require(database.query("SELECT to_regclass('public.chunk_knowledge_map') AS map")[0]['map'] is None,'unexpected_official_ku_mapping')
    check('source_statuses_preserved_and_core_without_ku_table')
    return counts


def render(report):
    lines=['# Retrieval end-to-end local — PGlite RAM', '',
           f"Integration: {report['status']}; {report['passed']} PASS / {report['failed']} FAIL.",
           'Không phải PostgreSQL native/Supabase; không phê duyệt import hoặc binding. ready_for_import=false.', '',
           '| Ngưỡng fixture | Hit@1 | Hit@3 | Hit@5 | MRR@20 | Anchor Hit@5 | Từ chối câu ngoài phạm vi |',
           '|---:|---:|---:|---:|---:|---:|---:|']
    for run in report['quality_runs']:
        m=run['metrics_primary'];a=run['metrics_answer_anchor']
        lines.append(f"| {run['threshold']} | {m['hit_at_1']:.2%} | {m['hit_at_3']:.2%} | {m['hit_at_5']:.2%} | {m['mrr']:.4f} | {a['hit_at_5']:.2%} | {run['negative_rejected']}/10 |")
    for run in report['quality_runs']:
        lines+=['',f"## Từng câu qua HTTP — ngưỡng {run['threshold']}", '',
                '| ID | Câu hỏi | Rank primary / anchor | Top 3: KU, loại, cosine |', '|---|---|---:|---|']
        for case in run['cases']:
            top='<br>'.join(f"{x['knowledge_units'][0]['proposal_key']} / {x['content_type']} / {x['score']:.4f} / `{x['chunk_id']}`" for x in case['response']['items'][:3])
            lines.append(f"| {case['id']} | {case['question']} | {case['primary_rank']} / {case['anchor_rank']} | {top or 'no_match'} |")
    lines+=['','## Tài nguyên và tính toàn vẹn','','```json',json.dumps({k:report.get(k) for k in ('counts','memory','elapsed_seconds','integrity','failure')},ensure_ascii=False,indent=2),'```','',
            'MRR API chỉ quan sát tối đa 20 kết quả. Ở 0.3, primary rank tối đa 7 nên khớp MRR đầy đủ offline; anchor rank 41 không quan sát được qua API. Không suy hit KU thành chất lượng câu trả lời.',
            '0.86 là cấu hình fixture, chưa đổi production. Nó lọc từng chunk, có thể bỏ cả chứng cứ hữu ích dù top 1 được chấp nhận.',
            'B02 giữ nguyên nhãn g3-keyboard của benchmark; model tìm hướng dẫn g3-typing. Các lỗi chất lượng P01/P17/P18/P19 không được sửa bằng đổi mapping.', '']
    return '\n'.join(lines)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'tmp/week5_e2e')
    args=parser.parse_args(argv);output=args.output_dir.resolve()
    require(output.is_relative_to(ROOT/'tmp'),'output_outside_workspace_tmp')
    output.mkdir(parents=True,exist_ok=True)
    require(subprocess.run(['git','check-ignore','-q',str(output/'result.json')],cwd=ROOT).returncode==0,'output_not_git_ignored')
    require(not (output/'result.json').exists(),'result_already_exists')
    report={'status':'RUNNING','checks':[],'quality_runs':[],'ready_for_import':False,
            'supabase_tested':False,'native_postgres_tested':False,'official_import_authorized':False,
            'document_vectors_generated':0,'edition_ids_fixture_only':True}
    database=api=None;monitor=MemoryMonitor();start=time.perf_counter()
    baseline={name:sha((ROOT/name).read_bytes()) for name in ('backend/scripts/preflight_retrieval_import.py',
              'docs/WEEK5_CORE_OWNER_DECISION_PACKET.json','docs/WEEK5_CORE_OWNER_SOURCE_POLICY.json','backend/app/core/config.py')}
    baseline.update({str(p.relative_to(ROOT)).replace('\\','/'):sha(p.read_bytes()) for folder in ('backend/rag/week3','backend/rag/week5','tmp/week5_semantic_eval')
                     for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p)})
    def check(name):
        report['checks'].append({'name':name,'status':'PASS'});print(json.dumps({'check':name,'status':'PASS'}),flush=True)
    try:
        require(base.loopback_available(),'loopback_permission_required')
        node=base.node_path();require(node is not None,'existing_node_required')
        require(memory_sample()['system_available_mib']>2200,'insufficient_free_ram')
        corpus,model,vectors,offline=load_inputs();check('cached_vectors_and_frozen_inputs_verified')
        database=base.LocalDatabase(node,socket_mode=True,evaluation_fixture=True)
        monitor.children.append(database.process)
        require(database.info['evaluation_fixture'] and database.info['instance'],'owned_ram_identity')
        report['engine']=database.info['versions']
        tables=ram_tables(corpus,model.profile,vectors)
        database.command('load',instance=database.info['instance'],tables=tables)
        del tables
        report['counts']=verify_database(database,corpus,vectors,model.profile,check)
        for threshold in (.3,.86):
            api=APIProcess(database,model,threshold,monitor)
            authenticate(api.client,'base' if threshold==.3 else 'threshold',check)
            run=quality_run(api,threshold,corpus,offline,check);report['quality_runs'].append(run)
            if threshold==.3:exercise_faults(api,database,corpus,check)
            api.close();api=None
        api=APIProcess(database,model,.3,monitor,missing_model=True)
        authenticate(api.client,'missingmodel',check)
        response=api.client.post('/api/v1/retrieval',json={'question':'Chuột máy tính'})
        check_response(response,503,'embedding_bundle_invalid');check('real_missing_model_safe_503')
        # Auth touches the real database; its termination must produce a safe 503.
        database.close()
        response=api.client.post('/api/v1/retrieval',json={'question':'Chuột máy tính'})
        check_response(response,503,'database_unavailable');check('terminated_ram_db_safe_503')
        api.close();api=None
        report['integrity']=semantic.immutable_checks(baseline);check('immutable_inputs_and_48_checksums')
        report['status']='PASS'
    except Exception as exc:
        report['status']='FAIL'
        report['failure']={'type':type(exc).__name__,'reason':str(exc) if isinstance(exc,(AssertionError,RuntimeError)) else getattr(exc,'code','local_integration_failed')}
        if api:
            report['failure']['observed_trace']=[]
            while not api.server.lines.empty():
                event=api.server.lines.get_nowait()
                if 'trace' in event:report['failure']['observed_trace'].append(event['trace'])
            try:report['failure']['operation_events']=api.client.get('/_week5_fixture_runtime',timeout=3).json().get('operation_events',[])[-6:]
            except Exception:report['failure']['diagnostic_status']='unavailable'
    finally:
        if api:api.close()
        if database:database.close()
        report['memory']=monitor.finish()
        report['elapsed_seconds']=round(time.perf_counter()-start,3)
    report['passed']=len(report['checks']);report['failed']=int(report['status']=='FAIL')
    semantic.write(output/'result.json',report)
    (output/'report.md').write_text(render(report),encoding='utf-8')
    semantic.write(output/'artifact_manifest.json',{'ready_for_import':False,'files':{name:{'sha256':sha((output/name).read_bytes()),'bytes':(output/name).stat().st_size}
                   for name in ('result.json','report.md')}})
    print(json.dumps({k:report.get(k) for k in ('status','passed','failed','failure','counts','memory','elapsed_seconds')},ensure_ascii=False),flush=True)
    return report['failed']


if __name__=='__main__':sys.exit(main())
