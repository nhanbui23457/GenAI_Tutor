"""Post-import native Supabase + real local ONNX retrieval, read-only, no auth writes.

Exercises the production service/repository/provider with the frozen 40 questions.
This is a native service integration check, not an HTTP/JWT deployment test.
"""
from contextlib import contextmanager
from dataclasses import replace
import json
import statistics
import time

import import_retrieval_development as deployment
from app.core.config import Settings
from app.db.retrieval_repository import PgVectorRepository
from app.schemas.retrieval import RetrievalQuery
from app.services.local_embedding import get_query_embedder
from app.services.retrieval_service import RetrievalService
from evaluate_retrieval_semantics import metrics
from test_retrieval_e2e_local import compare_case, validate_items
from test_local_e5_real import memory_sample

require=deployment.require

def main():
    require(deployment.read(deployment.OUT/'postcommit_verification.json')['status']=='PASS','postcommit_readback_required')
    require(not (deployment.OUT/'native_retrieval.json').exists(),'existing_native_result_preserved')
    plan=deployment.load_plan()
    require(memory_sample()['system_available_mib']>700,'insufficient_available_ram')
    profile=plan['bundle'].profile
    settings=replace(Settings(),embedding_provider='onnx_e5',embedding_local_model_dir=str(plan['bundle'].directory),
        embedding_model=profile.model,embedding_dimensions=profile.dimensions,embedding_version=profile.version,
        embedding_cpu_threads=2)
    embedder=get_query_embedder(settings)
    conn=None;calls=0;results=[];latencies=[];max_error=0;start=time.monotonic()
    report={'status':'FAIL','project_reference':deployment.PROJECT,'integration':'production_service_real_onnx_native_pgvector',
            'http_jwt_tested':False,'new_document_vectors_generated':0,'database_writes':0,'ready_for_import':False,
            'runtime_dotenv_modified':False,'min_score':settings.retrieval_min_score,'profile':vars(profile)}
    try:
        conn=deployment.connect(readonly=True)
        require(deployment.query(conn,"SELECT current_setting('transaction_read_only') AS ro")[0]['ro']=='on','native_test_not_readonly')
        @contextmanager
        def connection_factory():
            nonlocal calls
            calls+=1
            yield conn  # No connection context manager or implicit commit.
        service=RetrievalService(plan['corpus'],PgVectorRepository(connection_factory),embedder,settings.retrieval_min_score)
        for case in plan['offline']['positive_results']+plan['offline']['negative_results']:
            require(memory_sample()['system_available_mib']>400,'insufficient_available_ram')
            tick=time.perf_counter()
            response=service.retrieve(RetrievalQuery(question=case['question'],grade_level=case['grade'],series_code=case['series'],limit=20))
            elapsed=time.perf_counter()-tick;latencies.append(elapsed)
            payload=response.model_dump()
            validate_items(payload,plan['corpus'],case['grade'],case['series'])
            max_error=max(max_error,compare_case(case,payload['items'],case,settings.retrieval_min_score))
            rank=next((i+1 for i,item in enumerate(payload['items']) if any(l['role']=='primary' and
                l['proposal_key']==case.get('expected_primary') for l in item['knowledge_units'])),None)
            results.append({'id':case['id'],'primary_rank':rank,'expected_primary':case.get('expected_primary'),
                            'seconds':elapsed,'response':payload})
        require(calls==40,'native_queries_missing')
        count_before=calls
        outside=service.retrieve(RetrievalQuery(question='Tập gõ bàn phím',grade_level=4,series_code='CTST'))
        require(outside.status=='no_match' and calls==count_before,'outside_mvp_called_database')
        s02='a4a6600f-40f2-548e-979e-2329f0ae8403'
        rows=[r for r in plan['payload']['rag_chunks'] if r['source_document_id']==s02]
        probe=next(r for r in rows if r['content_type']=='question' and not r['has_image'])
        response=service.retrieve(RetrievalQuery(question=probe['content'],grade_level=3,series_code='CD',limit=20))
        payload=response.model_dump();validate_items(payload,plan['corpus'],3,'CD')
        s02_hits=[i for i in payload['items'] if i['chunk_id'] in {r['id'] for r in rows}]
        require(s02_hits and all(i['source']['verification_status']=='needs_review' for i in s02_hits),'s02_status_or_retrieval_changed')
        require(embedder._runtime is not None and embedder._runtime[1].get_providers()==['CPUExecutionProvider'],'real_cpu_session_missing')
        require(deployment.query(conn,"SELECT current_setting('transaction_read_only') AS ro")[0]['ro']=='on','readonly_changed')
        report.update(status='PASS',frozen_cases_passed=40,native_pgvector_searches=calls,
            all_frozen_orderings_match_offline=True,max_cosine_absolute_error=max_error,
            metrics_primary=metrics(results[:30]),negative_rejected=sum(not r['response']['items'] for r in results[30:]),
            negative_count=10,outside_mvp_no_database_call=True,s02_needs_review_preserved=True,
            s02_probe_chunk_id=probe['id'],s02_hit_ids=[i['chunk_id'] for i in s02_hits],
            providers=embedder._runtime[1].get_providers(),cpu_threads=2,cases=results,
            peak_working_set_mib=memory_sample()['peak_working_set_mib'],seconds=time.monotonic()-start,
            latency_seconds={'first_including_model_load':latencies[0],'warm_median':statistics.median(latencies[1:]),
                             'warm_p95':sorted(latencies[1:])[int(.95*(len(latencies)-2))]},
            deployment_note='Provider configured in this process only; .env unchanged. No HTTP/JWT or user-table queries in this check.')
    except Exception as error:
        report['error']={'type':type(error).__name__,'code':getattr(error,'code',None),'raw_message_saved':False}
    finally:
        if conn is not None:
            conn.rollback();conn.close()
        deployment.write('native_retrieval.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in {'cases','s02_hit_ids'}},ensure_ascii=False))
    return 0 if report['status']=='PASS' else 2

if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps({'status':'BLOCKED','error_type':type(error).__name__,'details_suppressed':True}))
        raise SystemExit(2)
