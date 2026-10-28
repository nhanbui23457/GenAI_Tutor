"""Real CPU model verification and token-only audit of approved chunks.

No downloads, DB, mapping edits, or 449-document embedding generation. Only
short, authored Vietnamese test texts and one boundary text enter the model.
"""
import argparse
import ctypes
import json
import math
import os
from pathlib import Path
import statistics
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
os.environ['PYTHON_DOTENV_DISABLED'] = '1'
sys.path.insert(0, str(ROOT/'backend'))
from app.core.errors import APIError
from app.services.local_embedding import LocalE5Embedder, inspect_bundle, prepare_text, document_input_sha
from app.services.retrieval_catalog import ApprovedCorpus, DATASET, sha


class MemoryStatus(ctypes.Structure):
    _fields_ = [('length',ctypes.c_ulong),('load',ctypes.c_ulong),
        *[(name,ctypes.c_ulonglong) for name in ('total_phys','avail_phys','total_page','avail_page',
                                               'total_virtual','avail_virtual','avail_extended')]]


class ProcessMemory(ctypes.Structure):
    _fields_ = [('cb',ctypes.c_ulong),('page_faults',ctypes.c_ulong),
        *[(name,ctypes.c_size_t) for name in ('peak_working_set','working_set','quota_peak_paged',
            'quota_paged','quota_peak_nonpaged','quota_nonpaged','pagefile','peak_pagefile','private_usage')]]


def memory_sample():
    """Windows counters; no extra dependency or system-wide process inspection."""
    state = MemoryStatus(); state.length = ctypes.sizeof(state)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state)):
        raise OSError('Cannot read system memory')
    get_process = ctypes.windll.kernel32.GetCurrentProcess
    get_process.restype = ctypes.c_void_p
    measure = ctypes.windll.psapi.GetProcessMemoryInfo
    measure.argtypes = (ctypes.c_void_p, ctypes.POINTER(ProcessMemory), ctypes.c_ulong)
    counters = ProcessMemory(); counters.cb = ctypes.sizeof(counters)
    if not measure(get_process(), ctypes.byref(counters), counters.cb):
        raise OSError('Cannot read process memory')
    return {'working_set_mib':counters.working_set/2**20,
            'peak_working_set_mib':counters.peak_working_set/2**20,
            'private_usage_mib':counters.private_usage/2**20,
            'system_available_mib':state.avail_phys/2**20}


def require(condition, label):
    if not condition: raise AssertionError(label)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, default=ROOT/'tmp/week5_real_embedding')
    args = parser.parse_args(argv)
    output = args.output_dir.resolve()
    require(output.is_relative_to(ROOT/'tmp'), 'reports_must_stay_in_workspace_tmp')
    output.mkdir(parents=True,exist_ok=True)
    report = {'real_model_inference':False,'provider':'CPUExecutionProvider','cpu_threads':2,
              'dataset_vectors_generated':0,'database_accessed':False,'ready_for_import':False,
              'checks':[],'timings_ms':{},'semantic_pairs':[]}
    def check(name, condition):
        require(condition,name)
        report['checks'].append({'name':name,'status':'PASS'})
        print(json.dumps({'check':name,'status':'PASS'}),flush=True)
    def timed(name, fn):
        started = time.perf_counter(); value = fn()
        report['timings_ms'][name] = round((time.perf_counter()-started)*1000,3)
        return value
    baseline_memory = memory_sample()
    samples = [baseline_memory]; stop = threading.Event()
    def monitor():
        while not stop.wait(.05): samples.append(memory_sample())
    thread = threading.Thread(target=monitor,daemon=True); thread.start()
    try:
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        bundle = timed('bundle_hash_verification',lambda:inspect_bundle(args.model_dir))
        report['profile'] = vars(bundle.profile)
        report['revision'] = bundle.manifest['source_revision']
        report['artifact_sha256'] = bundle.manifest['files']
        report['dependencies'] = {'onnxruntime':ort.__version__,'numpy':np.__version__,
                                  'tokenizers':__import__('tokenizers').__version__}
        check('pinned_bundle_integrity',bundle.profile.dimensions==384)
        require(memory_sample()['system_available_mib']>1700,'insufficient_free_ram_before_model_load')
        encoder = LocalE5Embedder(bundle,bundle.profile,cpu_threads=2)
        cold_text = 'Chuột máy tính giúp em di chuyển con trỏ và chọn biểu tượng.'
        cold = timed('cold_query_including_model_load',lambda:encoder.embed_query(cold_text))
        tokenizer, session, _, input_names = encoder._runtime
        report['real_model_inference'] = isinstance(session,ort.InferenceSession)
        report['graph'] = {'providers':session.get_providers(),
            'inputs':[{'name':i.name,'type':i.type,'shape':i.shape} for i in session.get_inputs()],
            'outputs':[{'name':o.name,'type':o.type,'shape':o.shape} for o in session.get_outputs()]}
        check('real_cpu_session',report['real_model_inference'] and session.get_providers()==['CPUExecutionProvider'])
        check('dynamic_batch_and_sequence_int64_inputs',all(i.type=='tensor(int64)' and len(i.shape)==2
              and not isinstance(i.shape[0],int) and not isinstance(i.shape[1],int) for i in session.get_inputs()))
        check('graph_hidden_dimension_384',any(o.name=='last_hidden_state' and o.shape[-1]==384 for o in session.get_outputs()))
        documents = [
            'Chuột máy tính dùng để di chuyển con trỏ và nháy chọn biểu tượng trên màn hình.',
            'Em tưới nước cho cây và nhổ cỏ trong vườn.',
            'Không chia sẻ mật khẩu tài khoản cho người lạ; đặt mật khẩu khó đoán để bảo vệ thông tin cá nhân.',
            'Để đổi màu chữ trên trang chiếu, chọn văn bản rồi chọn màu chữ.',
            'Dùng khối lặp trong Scratch để nhân vật thực hiện lại các lệnh nhiều lần.',
            'Bàn phím có các phím chữ, phím số và phím cách dùng để nhập văn bản.',
            'Máy tính có thể giúp em tìm kiếm thông tin phục vụ học tập.',
            'Em cần nghỉ ngơi và ngồi đúng tư thế khi sử dụng máy tính lâu.'
        ]
        batch = timed('passage_batch_8',lambda:encoder.embed_documents(documents))
        single = timed('eight_separate_passage_batches_1',lambda:[encoder.embed_documents([t])[0] for t in documents])
        report['timings_ms']['mean_passage_batch_1'] = round(report['timings_ms']['eight_separate_passage_batches_1']/8,3)
        check('batch_1_and_8_agree',np.allclose(batch,single,rtol=1e-4,atol=2e-5))
        questions = [
            'Em cần dùng thiết bị nào để di chuyển con trỏ và nháy chọn biểu tượng?',
            'Em nên giữ bí mật mật khẩu tài khoản trên Internet như thế nào?',
            'Làm thế nào để nhân vật trong Scratch thực hiện một hành động nhiều lần?'
        ]
        queries = timed('three_warm_queries',lambda:[encoder.embed_query(q) for q in questions])
        all_vectors = [cold,*batch,*single,*queries]
        norms = [float(np.linalg.norm(v)) for v in all_vectors]
        check('vectors_finite_384_l2',all(len(v)==384 and np.isfinite(v).all() for v in all_vectors)
              and all(abs(n-1)<1e-5 for n in norms))
        report['norm_range'] = [min(norms),max(norms)]
        report['tested_vectors_count_before_boundary'] = len(all_vectors)
        for i,q in enumerate(queries):
            related = float(np.dot(q,batch[2*i])); unrelated = float(np.dot(q,batch[2*i+1]))
            report['semantic_pairs'].append({'query':questions[i],'related_passage':documents[2*i],
                'unrelated_passage':documents[2*i+1],'related_cosine':related,'unrelated_cosine':unrelated,
                'margin':related-unrelated})
            check('vietnamese_topic_order_'+str(i+1),related>unrelated)
        # Independent explicit prefix inputs through the same real ONNX graph.
        def reference(prefixed):
            encoded = tokenizer.encode_batch([prefixed],add_special_tokens=True)
            feed = {'input_ids':np.asarray([e.ids for e in encoded],dtype=np.int64),
                    'attention_mask':np.asarray([e.attention_mask for e in encoded],dtype=np.int64)}
            if 'token_type_ids' in input_names:
                feed['token_type_ids'] = np.asarray([e.type_ids for e in encoded],dtype=np.int64)
            hidden = session.run(['last_hidden_state'],feed)[0]
            mask = feed['attention_mask'][...,None]
            pooled = (hidden*mask).sum(1)/mask.sum(1)
            return (pooled/np.linalg.norm(pooled,axis=1,keepdims=True))[0]
        check('query_prefix_matches_real_graph',np.allclose(queries[0],reference('query: '+questions[0]),atol=1e-5))
        check('passage_prefix_matches_real_graph',np.allclose(batch[0],reference('passage: '+documents[0]),atol=1e-5))
        check('prefixes_have_distinct_token_inputs',tokenizer.encode('query: '+cold_text).ids != tokenizer.encode('passage: '+cold_text).ids)

        raw_tokenizer = Tokenizer.from_file(str(bundle.directory/'tokenizer.json'))
        raw_tokenizer.no_padding(); raw_tokenizer.no_truncation()
        lengths = lambda text,kind:len(raw_tokenizer.encode(prepare_text(text,kind),add_special_tokens=True).ids)
        boundary = next((' '.join(['a']*n) for n in range(490,513) if lengths(' '.join(['a']*n),'query')==512),None)
        check('exact_512_token_input_constructed',boundary is not None)
        require(memory_sample()['system_available_mib']>512,'insufficient_free_ram_for_boundary_test')
        boundary_vector = timed('query_exactly_512_tokens',lambda:encoder.embed_query(boundary))
        check('exact_512_token_inference',len(boundary_vector)==384 and abs(np.linalg.norm(boundary_vector)-1)<1e-5)
        too_long = 'máy tính '*600
        report['overlength_test_token_count'] = lengths(too_long,'query')
        check('overlength_fixture_exceeds_512',report['overlength_test_token_count']>512)
        # Spy only counts invocations and delegates to the actual ORT run; no fake outputs.
        actual_run, calls = session.run, []
        def counted_run(*a,**kw):
            calls.append(1); return actual_run(*a,**kw)
        session.run = counted_run
        try:
            for name,fn in [('query',lambda:encoder.embed_query(too_long)),
                            ('passage_batch',lambda:encoder.embed_documents([documents[0],too_long]))]:
                try: fn()
                except APIError as exc: check('reject_overlength_'+name,exc.status==422 and exc.code=='embedding_input_too_long')
                else: raise AssertionError('overlength_not_rejected')
            check('overlength_rejected_before_onnx_run',calls==[])
        finally: session.run = actual_run

        # Only tokenization of dataset content. Never call embed_documents(chunks).
        corpus = ApprovedCorpus(ROOT)
        dataset = json.loads((ROOT/DATASET).read_bytes())
        rows = []
        started = time.perf_counter()
        for chunk in dataset['rag_chunks']:
            if chunk['id'] in corpus.approved_ids:
                count = lengths(chunk['content'],'passage')
                rows.append({'chunk_id':chunk['id'],'source_document_id':chunk['source_document_id'],
                    'content_type':chunk['content_type'],'content_sha256':chunk['content_hash'],
                    'input_sha256':document_input_sha(chunk['content']),'tokens_with_prefix_and_specials':count,
                    'over_512':count>512})
        report['timings_ms']['tokenize_449_chunks_only'] = round((time.perf_counter()-started)*1000,3)
        check('tokenized_exact_approved_449',len(rows)==449 and {r['chunk_id'] for r in rows}==corpus.approved_ids)
        counts = sorted(r['tokens_with_prefix_and_specials'] for r in rows)
        oversized = [r for r in rows if r['over_512']]
        token_report = {'revision':report['revision'],'profile':report['profile'],
            'dataset_sha256':sha((ROOT/DATASET).read_bytes()),'embedding_vectors_generated':0,
            'scope_count':449,'max_tokens':512,'prefix':'passage: ','special_tokens_included':True,
            'over_limit_count':len(oversized),'over_limit_chunks':oversized,'chunks':rows}
        (output/'approved_chunk_token_lengths.json').write_text(json.dumps(token_report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        report['token_audit'] = {'count':449,'over_limit_count':len(oversized),'min':counts[0],
            'median':statistics.median(counts),'p95':counts[math.ceil(.95*len(counts))-1],'max':counts[-1],
            'report':'approved_chunk_token_lengths.json','embedding_vectors_generated':0}
    except Exception as exc:
        report['failure'] = {'type':type(exc).__name__,'code':exc.code if isinstance(exc,APIError)
                             else str(exc) if isinstance(exc,AssertionError) else 'local_model_test_failed'}
    finally:
        stop.set(); thread.join(timeout=2); samples.append(memory_sample())
        report['memory_mib'] = {'before':baseline_memory,'after':samples[-1],
            'peak_working_set':max(s['peak_working_set_mib'] for s in samples),
            'peak_sampled_private_usage':max(s['private_usage_mib'] for s in samples),
            'minimum_system_available':min(s['system_available_mib'] for s in samples)}
    report['passed'] = len(report['checks'])
    report['failed'] = int('failure' in report)
    report['status'] = 'FAIL' if report['failed'] else 'PASS'
    (output/'real_embedding_result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
    return int(bool(report['failed']))


if __name__ == '__main__': sys.exit(main())
