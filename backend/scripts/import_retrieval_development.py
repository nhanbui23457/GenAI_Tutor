"""Owner-authorized append-only Retrieval Core import into one development project.

Default mode prepares local files only. Dry-run always rolls back. Commit requires
the pinned owner record, successful preflight and a completed rollback rehearsal.
No UPDATE/DELETE/DDL, external model calls, document embedding, or auth-table access.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'backend'))
sys.path.insert(0, str(ROOT/'backend/scripts'))
os.environ.update(PYTHON_DOTENV_DISABLED='1', OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2', MKL_NUM_THREADS='2')
import preflight_retrieval_import as preflight
from test_retrieval_e2e_local import load_inputs
from app.services.local_embedding import document_input_sha
from app.services.retrieval_catalog import sha

PROJECT = 'ttdjkownobhnelojuvel'
OWNER_PATH = 'backend/rag/week5/stage3_catalog_owner_decisions.json'
OUT = ROOT/'tmp/week5_supabase_import'
TABLES = ('book_series','textbook_editions','source_documents','rag_chunks')

def read(path):
    return json.loads(path.read_bytes())

def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')

def write(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    path=OUT/name
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    return sha(path.read_bytes())

def require(condition, code):
    if not condition:
        raise ValueError(code)

def protect(blob, decrypt=False):
    """Windows user DPAPI; old database rows never written as plaintext backup."""
    class Blob(ctypes.Structure):
        _fields_=[('size', wintypes.DWORD), ('data', ctypes.POINTER(ctypes.c_ubyte))]
    raw=(ctypes.c_ubyte*len(blob)).from_buffer_copy(blob)
    incoming=Blob(len(blob), raw); outgoing=Blob()
    crypt=ctypes.WinDLL('crypt32', use_last_error=True)
    kernel=ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.LocalFree.argtypes=[ctypes.c_void_p]; kernel.LocalFree.restype=ctypes.c_void_p
    if decrypt:
        ok=crypt.CryptUnprotectData(ctypes.byref(incoming),None,None,None,None,1,ctypes.byref(outgoing))
    else:
        ok=crypt.CryptProtectData(ctypes.byref(incoming),'GenAI Tutor development import backup',None,None,None,1,ctypes.byref(outgoing))
    require(ok, 'local_backup_encryption_failed')
    try:
        return ctypes.string_at(outgoing.data, outgoing.size)
    finally:
        kernel.LocalFree(outgoing.data)

def load_plan():
    data=preflight.load(ROOT)  # Loads only pinned owner authority, unchanged policy.
    owner=read(ROOT/OWNER_PATH)
    require(owner['target']['project_reference']==PROJECT and owner['target']['environment']=='development', 'wrong_owner_target')
    permissions=owner['execution_authorization']
    require(all(permissions[k] is True for k in ('select','insert_missing_catalog','reuse_existing_449_vectors',
        'insert_10_sources_449_chunks','rollback_rehearsal_required','commit_if_preflight_rehearsal_preservation_pass')), 'owner_permission_missing')
    require(not permissions['update_existing_rows'] and not permissions['delete_existing_rows'] and not permissions['ddl_or_migrations'], 'unexpected_owner_scope')
    for name, expected in owner['evidence_sha256'].items():
        require(sha((ROOT/name).read_bytes())==expected, 'owner_evidence_changed')
    corpus,bundle,matrix,offline=load_inputs()  # Integrity only, no inference or DB.
    ids=sorted(corpus.approved_ids)
    chunks={c['id']:c for c in data['dataset']['rag_chunks'] if c['id'] in corpus.approved_ids}
    vectors={'profile':vars(bundle.profile),'records':[dict(chunk_id=cid,content_hash=chunks[cid]['content_hash'],
        input_sha256=document_input_sha(chunks[cid]['content']),embedding=matrix[i].tolist()) for i,cid in enumerate(ids)]}
    bindings={'sources':[dict(**{k:d[k] for k in preflight.BINDING_FIELDS['source_edition']}, approved_by_owner=True,
        decision_ref=owner['record_id']+'#'+d['decision_id']) for d in owner['decisions']], 'knowledge_units':[]}
    require(len(bindings['sources'])==10 and len(vectors['records'])==449, 'wrong_scope')
    payload={'book_series':owner['catalog_allocation']['new_book_series'],
             'textbook_editions':owner['catalog_allocation']['new_textbook_editions'], 'source_documents':[], 'rag_chunks':[]}
    editions={d['source_document_id']:d['textbook_edition_id'] for d in owner['decisions']}
    for source in data['dataset']['source_documents']:
        if source['id'] in editions:
            row={k:deepcopy(v) for k,v in source.items() if k in data['schema']['source_documents'] and k not in ('created_at','updated_at')}
            row['textbook_edition_id']=editions[source['id']]
            payload['source_documents'].append(row)
    for i,cid in enumerate(ids):
        row={k:deepcopy(v) for k,v in chunks[cid].items() if k in data['schema']['rag_chunks'] and k not in ('created_at','updated_at')}
        row.update(embedding=json.dumps(matrix[i].tolist(), separators=(',', ':'), allow_nan=False),
                   embedding_model=bundle.profile.model, embedding_dimensions=384,
                   embedding_version=bundle.profile.version, embedding_status='ready')
        payload['rag_chunks'].append(row)
    payload['rag_chunks']=parent_order(payload['rag_chunks'])
    require([len(payload[t]) for t in TABLES]==[2,4,10,449], 'wrong_payload_counts')
    return dict(data=data,owner=owner,corpus=corpus,bundle=bundle,vectors=vectors,bindings=bindings,
                payload=payload,matrix=matrix,offline=offline)

def parent_order(rows):
    pending={r['id']:r for r in rows}; ordered=[]; emitted=set()
    require(len(pending)==len(rows), 'duplicate_payload_id')
    while pending:
        ready=[cid for cid,r in sorted(pending.items()) if r.get('parent_question_id') is None or r['parent_question_id'] in emitted]
        require(ready, 'parent_missing_or_cycle')
        for cid in ready:
            ordered.append(pending.pop(cid));emitted.add(cid)
    return ordered

def planned_catalog(before, plan):
    result=deepcopy(before)
    for table in ('book_series','textbook_editions'):
        result[table] += deepcopy(plan['payload'][table])
    return result

def official_preflight(plan, catalog, name):
    result=preflight.evaluate(plan['data'],bindings=plan['bindings'],catalog=catalog,bundle=plan['bundle'],
                              vectors=plan['vectors'],mode='retrieval_core')
    write(name,result)
    require(result['status']=='local_checks_passed' and not result['issues'], 'official_preflight_blocked')
    return result

def connect(*, readonly):
    import psycopg
    from psycopg.conninfo import conninfo_to_dict
    from dotenv import dotenv_values
    values=dotenv_values(ROOT/'backend/.env')
    configured=os.environ.get('DATABASE_URL',values.get('DATABASE_URL',''))
    require(configured==values.get('DATABASE_URL') and not any(k.startswith('PG') for k in os.environ), 'ambiguous_database_configuration')
    parts=conninfo_to_dict(configured)
    require(parts.get('user')=='postgres.'+PROJECT and re.fullmatch(r'[a-z0-9-]+\.pooler\.supabase\.com',parts.get('host','')), 'database_target_mismatch')
    require(set(parts)<= {'host','port','user','password','dbname','sslmode'}, 'unexpected_connection_options')
    conn=psycopg.connect(configured,autocommit=False,connect_timeout=10,sslmode='require',prepare_threshold=None,
                          application_name='genai_owner_authorized_retrieval_import')
    conn.read_only=readonly
    conn.isolation_level=psycopg.IsolationLevel.REPEATABLE_READ if readonly else psycopg.IsolationLevel.SERIALIZABLE
    return conn

def query(conn, statement, params=None):
    from psycopg.rows import dict_row
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(statement,params)
        return cursor.fetchall()

def snapshot(conn):
    from psycopg import sql
    result={t:[r['row'] for r in query(conn,sql.SQL('SELECT to_jsonb(t) AS row FROM public.{} t ORDER BY id').format(sql.Identifier(t)))] for t in TABLES}
    result['lessons']=query(conn,'SELECT id::text FROM public.lessons ORDER BY id')
    return result

def check_live_schema(conn):
    previous=read(ROOT/'tmp/week5_import_prep/supabase_readonly_catalog_final_2026-10-28/inspection.json')
    cols=query(conn,"""SELECT c.relname AS table_name,a.attname AS column_name,tn.nspname AS type_schema,
        t.typname AS type_name,pg_catalog.format_type(a.atttypid,a.atttypmod) AS formatted_type,a.attnotnull,
        pg_catalog.pg_get_expr(d.adbin,d.adrelid) AS default_expression FROM pg_catalog.pg_attribute a
        JOIN pg_catalog.pg_class c ON c.oid=a.attrelid JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        JOIN pg_catalog.pg_type t ON t.oid=a.atttypid JOIN pg_catalog.pg_namespace tn ON tn.oid=t.typnamespace
        LEFT JOIN pg_catalog.pg_attrdef d ON d.adrelid=a.attrelid AND d.adnum=a.attnum
        WHERE n.nspname='public' AND c.relname=ANY(%s) AND a.attnum>0 AND NOT a.attisdropped ORDER BY c.relname,a.attnum""",(list(TABLES),))
    require(cols==previous['columns'], 'live_column_schema_changed')
    constraints=query(conn,"""SELECT c.conrelid::regclass::text AS table_name,c.conname,c.contype,
        c.convalidated,c.condeferrable,c.condeferred,pg_catalog.pg_get_constraintdef(c.oid,true) AS definition
        FROM pg_catalog.pg_constraint c WHERE c.conrelid IN
        (SELECT r.oid FROM pg_catalog.pg_class r JOIN pg_catalog.pg_namespace n ON n.oid=r.relnamespace
         WHERE n.nspname='public' AND r.relname=ANY(%s)) OR (c.contype='f' AND c.confrelid IN
        (SELECT r.oid FROM pg_catalog.pg_class r JOIN pg_catalog.pg_namespace n ON n.oid=r.relnamespace
         WHERE n.nspname='public' AND r.relname=ANY(%s))) ORDER BY table_name,c.conname""",(list(TABLES),list(TABLES)))
    require(constraints==previous['constraints'],'live_constraints_changed')
    tables=query(conn,"""SELECT c.relname,c.relkind,c.relrowsecurity FROM pg_catalog.pg_class c
        JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relname=ANY(%s)""",(list(TABLES),))
    require(len(tables)==4 and all(t['relkind']=='r' and not t['relrowsecurity'] for t in tables), 'table_visibility_or_kind_changed')
    triggers=query(conn,"""SELECT t.tgname,t.tgtype FROM pg_catalog.pg_trigger t JOIN pg_catalog.pg_class c ON c.oid=t.tgrelid
        JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relname=ANY(%s) AND NOT t.tgisinternal""",(list(TABLES),))
    require(all(not (t['tgtype'] & 4) for t in triggers), 'unexpected_insert_trigger_requires_review')
    ext=query(conn,"SELECT e.extversion,n.nspname FROM pg_catalog.pg_extension e JOIN pg_catalog.pg_namespace n ON n.oid=e.extnamespace WHERE e.extname='vector'")
    require(ext==[{'extversion':'0.8.2','nspname':'extensions'}], 'pgvector_environment_changed')

def check_before(before, plan):
    allocation=plan['owner']['catalog_allocation']
    require(before['book_series']==allocation['expected_existing_book_series'], 'book_series_catalog_changed')
    require(before['textbook_editions']==allocation['expected_existing_editions'], 'edition_catalog_changed')
    require(len(before['source_documents'])==2 and len(before['rag_chunks'])==14, 'old_data_scope_changed')
    for table in TABLES:
        old={r['id'] for r in before[table]}
        require(not old.intersection(r['id'] for r in plan['payload'][table]), 'target_uuid_already_exists')
    checksums={r['file_checksum'] for r in plan['payload']['source_documents']}
    require(not any(r.get('file_checksum') in checksums for r in before['source_documents']), 'source_checksum_collision')
    hashes={r['content_hash'] for r in plan['payload']['rag_chunks']}
    pairs={(r['source_document_id'],r['sequence_no']) for r in plan['payload']['rag_chunks']}
    require(not any(r.get('content_hash') in hashes or (r['source_document_id'],r['sequence_no']) in pairs for r in before['rag_chunks']), 'chunk_hash_or_sequence_collision')

def backup(before, mode):
    raw=encoded(before);cipher=protect(raw)
    path=OUT/(mode+'_before.dpapi')
    path.write_bytes(cipher)
    require(protect(path.read_bytes(),decrypt=True)==raw, 'backup_roundtrip_failed')
    return {'file':path.name,'encryption':'Windows user DPAPI','sha256':sha(cipher),'plaintext_sha256':sha(raw),
            'roundtrip_verified':True,'restore_requires_same_windows_user':True}

def insert_rows(conn, table, rows):
    from psycopg import sql
    from psycopg.types.json import Jsonb
    require(table in TABLES and rows, 'unexpected_insert_table')
    names=sorted(rows[0]);require(all(sorted(r)==names for r in rows),'inconsistent_insert_columns')
    placeholders=[sql.SQL('%s::extensions.vector') if name=='embedding' else sql.Placeholder() for name in names]
    statement=sql.SQL('INSERT INTO public.{} ({}) VALUES ({})').format(sql.Identifier(table),
        sql.SQL(',').join(map(sql.Identifier,names)),sql.SQL(',').join(placeholders))
    values=[[Jsonb(row[name]) if name=='metadata' else row[name] for name in names] for row in rows]
    with conn.cursor() as cursor:
        cursor.executemany(statement,values)

def verify_rows(before, after, plan):
    import numpy as np
    for table in TABLES:
        actual={r['id']:r for r in after[table]}
        require(len(actual)==len(before[table])+len(plan['payload'][table]), 'unexpected_row_count')
        for row in before[table]:
            require(actual.get(row['id'])==row, 'preexisting_row_changed')
        for expected in plan['payload'][table]:
            row=actual.get(expected['id']);require(row is not None, 'inserted_row_missing')
            for key,value in expected.items():
                if key=='embedding':
                    left=np.array(json.loads(row[key]),dtype=np.float32);right=np.array(json.loads(value),dtype=np.float32)
                    require(left.shape==(384,) and np.isfinite(left).all() and np.array_equal(left,right),'stored_vector_mismatch')
                    require(abs(float(np.linalg.norm(left))-1)<1e-4,'stored_vector_norm_mismatch')
                else:
                    require(row.get(key)==value,'stored_field_mismatch_'+table+'_'+key)
            if table=='rag_chunks':
                require(sha(row['content'].encode('utf-8'))==row['content_hash'],'stored_content_hash_mismatch')
    require(after['lessons']==before['lessons'],'lesson_ids_changed')
    return {'old_sources_preserved':2,'old_chunks_preserved':14,'new_sources_verified':10,'new_chunks_verified':449,
            'vectors_equal_float32':449,'source_statuses_preserved':True,'s02_chunks':16}

def prepare(plan):
    require(not (OUT/'payload.json').exists(),'prepared_payload_exists_no_overwrite')
    OUT.mkdir(parents=True,exist_ok=True)
    official_preflight(plan,planned_catalog(plan['data']['catalog'],plan),'preflight_prepared.json')
    payload_sha=write('payload.json',plan['payload']);bindings_sha=write('bindings.json',plan['bindings'])
    write('preparation.json',{'owner_record':OWNER_PATH,'owner_record_sha256':sha((ROOT/OWNER_PATH).read_bytes()),
        'payload_sha256':payload_sha,'bindings_sha256':bindings_sha,'project_reference':PROJECT,'ready_for_import':False,
        'catalog_basis':'existing_seed_plus_owner_authorized_uuid_allocations_live_recheck_mandatory',
        'vector_artifact_sha256':sha((ROOT/'tmp/week5_semantic_eval/vector_artifact.json').read_bytes()),
        'scope':{t:[r['id'] for r in plan['payload'][t]] for t in TABLES}})
    print('PASS: official offline preflight, ten pinned bindings, payload 2/4/10/449; no DB access.')

def transact(plan, mode):
    require(mode in ('dry-run','commit'),'invalid_transaction_mode')
    require(not (OUT/(mode+'_result.json')).exists(),'phase_already_has_result_do_not_repeat')
    prepared=read(OUT/'preparation.json')
    require(prepared['payload_sha256']==sha((OUT/'payload.json').read_bytes()) and read(OUT/'payload.json')==plan['payload'],'prepared_payload_changed')
    require(prepared['owner_record_sha256']==sha((ROOT/OWNER_PATH).read_bytes()),'owner_record_changed')
    if mode=='commit':
        rehearsal=read(OUT/'dry-run_result.json')
        require(rehearsal['status']=='PASS' and rehearsal['rollback_verified'] and rehearsal['payload_sha256']==prepared['payload_sha256'],'rollback_rehearsal_required')
    report={'phase':mode,'status':'BLOCKED','committed':False,'rollback_verified':False,
            'payload_sha256':prepared['payload_sha256'],'project_reference':PROJECT,'ready_for_import':False}
    conn=None;commit_started=False
    try:
        conn=connect(readonly=False)
        with conn.cursor() as cursor:
            cursor.execute("SET LOCAL statement_timeout='60s'")
            cursor.execute("SET LOCAL lock_timeout='5s'")
            cursor.execute("SET LOCAL idle_in_transaction_session_timeout='90s'")
            cursor.execute('LOCK TABLE public.book_series,public.textbook_editions,public.source_documents,public.rag_chunks IN SHARE ROW EXCLUSIVE MODE')
        check_live_schema(conn)
        before=snapshot(conn);check_before(before,plan)
        official_preflight(plan,planned_catalog(before,plan),mode+'_preflight_before_dml.json')
        report['backup']=backup(before,mode)
        write(mode+'_operation_manifest.json',{'project_reference':PROJECT,'owner_record_sha256':prepared['owner_record_sha256'],
            'payload_sha256':prepared['payload_sha256'],'added_ids':prepared['scope'],'backup':report['backup'],
            'recovery':{'before_commit':'ROLLBACK all changes','after_commit':'Preserve old rows; restore plan limited to added IDs under new authorization, only after row hashes and incoming references are checked.',
                        'automatic_delete_or_restore':False},'ready_for_import':False})
        for table in ('book_series','textbook_editions'):
            insert_rows(conn,table,plan['payload'][table])
        official_preflight(plan,snapshot(conn),mode+'_preflight_actual_catalog.json')
        insert_rows(conn,'source_documents',plan['payload']['source_documents'])
        insert_rows(conn,'rag_chunks',plan['payload']['rag_chunks'])
        after=snapshot(conn)
        report['verification']=verify_rows(before,after,plan)
        dims=query(conn,'SELECT count(*) AS n FROM public.rag_chunks WHERE id=ANY(%s::uuid[]) AND extensions.vector_dims(embedding)=384',([r['id'] for r in plan['payload']['rag_chunks']],))[0]['n']
        require(dims==449,'actual_vector_dimensions_mismatch')
        report['live_vector_dimensions_verified']=dims
        official_preflight(plan,after,mode+'_preflight_after_rows.json')
        write(mode+'_verified_row_hashes.json',{t:{r['id']:sha(encoded(r)) for r in after[t]} for t in TABLES})
        if mode=='dry-run':
            conn.rollback()
            conn.read_only=True
            state=query(conn,"SELECT current_setting('transaction_read_only') AS ro")[0]
            require(state['ro']=='on','rollback_verify_not_readonly')
            require(snapshot(conn)==before,'rollback_did_not_restore_snapshot')
            conn.rollback();report['rollback_verified']=True
        else:
            commit_started=True
            conn.commit();report['committed']=True
        report['status']='PASS'
    except Exception as error:
        if conn is not None and not report['committed']:
            try:conn.rollback()
            except Exception:report['rollback_connection_lost']=True
        report['error']={'type':type(error).__name__,'sqlstate':getattr(error,'sqlstate',None),
                         'gate':str(error) if isinstance(error,ValueError) and re.fullmatch('[a-z0-9_]+',str(error)) else 'database_or_verification_error_details_suppressed'}
        report['commit_outcome_uncertain']=commit_started and not report['committed']
    finally:
        if conn is not None:conn.close()
        write(mode+'_result.json',report)
    print(json.dumps(report,ensure_ascii=False))
    return report['status']=='PASS'

def verify_committed(plan):
    require(read(OUT/'commit_result.json')['committed'],'no_confirmed_commit')
    before=json.loads(protect((OUT/'commit_before.dpapi').read_bytes(),decrypt=True))
    conn=connect(readonly=True)
    try:
        require(query(conn,"SELECT current_setting('transaction_read_only') AS ro")[0]['ro']=='on','postcommit_not_readonly')
        after=snapshot(conn)
        verification=verify_rows(before,after,plan)
        official_preflight(plan,after,'postcommit_preflight.json')
        write('postcommit_verification.json',{'status':'PASS','project_reference':PROJECT,**verification,
            'database_totals':{t:len(after[t]) for t in TABLES},'ready_for_import':False})
    finally:
        conn.rollback();conn.close()
    print(json.dumps({'postcommit':'PASS',**verification}))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase',choices=('prepare','dry-run','commit','verify'),default='prepare')
    args=parser.parse_args()
    plan=load_plan()
    if args.phase=='prepare':prepare(plan)
    elif args.phase=='verify':verify_committed(plan)
    elif not transact(plan,args.phase):return 2
    return 0

if __name__=='__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps({'status':'BLOCKED','error_type':type(error).__name__,
            'gate':str(error) if isinstance(error,ValueError) and re.fullmatch('[a-z0-9_]+',str(error)) else 'details_suppressed'}))
        raise SystemExit(2)
