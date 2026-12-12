"""Real Chrome -> Vite proxy -> app.main:app -> disposable native PostgreSQL.

Only the generation provider is fake. Retrieval uses the existing local E5
bundle and six approved chunks, seeded into a new network=none tmpfs database.
No application dependency overrides, production seed, dotenv or remote service.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from uuid import NAMESPACE_URL, uuid5

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'backend'), str(ROOT / 'tests/backend/modules/tutor_postgres')]
from isolated_pg import postgres, docker


def fingerprint():
    from test_week6_final import source_hashes
    rows = source_hashes()
    return dict(source_sha256=hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
                source_files=rows)


def port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def wait_http(url, process):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        assert process.poll() is None, 'Local server exited; see servers.log'
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            time.sleep(.2)
    raise RuntimeError('Local server did not become ready')


def seed(dsn, model_dir, *, all_approved_text=False, output=None):
    import psycopg
    from psycopg.types.json import Jsonb
    from app.services.local_embedding import inspect_bundle, LocalE5Embedder
    from app.services.retrieval_catalog import ApprovedCorpus
    from app.tutor_mock.lesson_bindings import APPROVAL_PATH, APPROVAL_SHA256
    assert hashlib.sha256(APPROVAL_PATH.read_bytes()).hexdigest() == APPROVAL_SHA256
    approval = json.loads(APPROVAL_PATH.read_bytes())
    edition = approval['scope']['textbook_edition_id']
    bundle = inspect_bundle(model_dir)
    embedder = LocalE5Embedder(bundle, bundle.profile, 2)
    corpus = ApprovedCorpus()
    parts = [corpus.bundle(row['chunk_id']) for row in approval['bindings']]
    if all_approved_text:
        from app.services.retrieval_catalog import ContextUnavailable
        from app.services.study_corpus import LocalStudyCorpus
        corpus = LocalStudyCorpus()
        selected = {p['chunk_id']: p for p in parts}
        for cid in sorted(corpus.approved_ids):
            try:
                part = corpus.bundle(cid)
            except ContextUnavailable:
                continue
            bundle_parts = [part, *part['context']]
            if all(p['content_type'] in {'theory', 'summary'} and not p['requires_visual_context']
                   and not p['images'] and len(p['content']) <= 4000 for p in bundle_parts):
                selected.update((p['chunk_id'], p) for p in bundle_parts)
        parts = list(selected.values())
        probes = []
        for grade, series in [(3, 'CD'), (3, 'CTST'), (3, 'KNTT'), (4, 'CD'), (5, 'CD')]:
            scoped = [p for p in parts if (p['grade_level'], p['series_code']) == (grade, series)]
            assert scoped, 'Missing approved text for an integration scope'
            probes.append(dict(grade_level=grade, series_code=series, question=scoped[0]['content'][:600],
                               allowed_ids=[p['chunk_id'] for p in scoped],
                               lesson_code=scoped[0]['metadata']['lesson_code'],
                               lesson_ids=[p['chunk_id'] for p in scoped
                                           if p['metadata']['lesson_code'] == scoped[0]['metadata']['lesson_code']]))
        (output / 'rag-probes.json').write_text(json.dumps(probes), encoding='utf-8')
        study_probes = []
        from app.services.textbook_catalog import INDEX
        for book in json.loads(INDEX.read_text(encoding='utf-8'))['books']:
            for lesson in book['lessons']:
                scoped = [p for p in parts if (p['grade_level'], p['series_code'], p['metadata']['lesson_code'])
                          == (book['grade_level'], book['series_code'], lesson['lesson_code'])
                          and not p['context'] and not p['images']]
                assert scoped, 'No textual evidence for ' + lesson['lesson_code']
                study_probes.append(dict(grade_level=book['grade_level'], series_code=book['series_code'],
                    lesson_code=lesson['lesson_code'], question=scoped[0]['content'][:600],
                    allowed_ids=[p['chunk_id'] for p in parts
                        if (p['grade_level'], p['series_code'], p['metadata']['lesson_code'])
                        == (book['grade_level'], book['series_code'], lesson['lesson_code'])]))
        (output / 'study-probes.json').write_text(json.dumps(study_probes), encoding='utf-8')
    vectors = embedder.embed_documents([p['content'] for p in parts])
    with psycopg.connect(dsn) as conn:
        conn.execute('INSERT INTO textbook_editions(id,book_series_id,grade_level,title) '
                     "SELECT %s,id,3,'Tin học 3 Cánh Diều — kiểm thử' FROM book_series WHERE code='CD'", (edition,))
        for row in {r['lesson_id']: r for r in approval['bindings']}.values():
            topic = conn.execute('INSERT INTO curriculum_topics(textbook_edition_id,code,title) '
                'VALUES (%s,%s,%s) RETURNING id', (edition, row['topic_code'], row['topic_code'])).fetchone()[0]
            conn.execute('INSERT INTO lessons(id,curriculum_topic_id,code,title) VALUES (%s,%s,%s,%s) '
                         'ON CONFLICT(id) DO UPDATE SET curriculum_topic_id=EXCLUDED.curriculum_topic_id',
                         (row['lesson_id'], topic, row['lesson_code'],
                          'Các thành phần của máy tính' if row['lesson_code'] == 'A1-B1' else 'Bài A2-B1 đã duyệt'))
        for index, (part, vector) in enumerate(zip(parts, vectors)):
            source = part['source']
            source_edition = edition
            if (part['grade_level'], part['series_code']) != (3, 'CD'):
                source_edition = str(uuid5(NAMESPACE_URL, f"week6-test-edition:{part['grade_level']}:{part['series_code']}"))
                conn.execute('INSERT INTO book_series(code,name) VALUES (%s,%s) ON CONFLICT(code) DO NOTHING',
                             (part['series_code'], part['series_code'] + ' — kiểm thử'))
                conn.execute('INSERT INTO textbook_editions(id,book_series_id,grade_level,title) '
                             'SELECT %s,id,%s,%s FROM book_series WHERE code=%s ON CONFLICT(id) DO NOTHING',
                             (source_edition, part['grade_level'], 'Tin học — kiểm thử', part['series_code']))
            conn.execute('INSERT INTO source_documents(id,textbook_edition_id,document_type,title,file_name,file_checksum) '
                         "VALUES (%s,%s,'other',%s,%s,%s) ON CONFLICT(id) DO NOTHING",
                         (source['id'], source_edition, source['title'], source['file_name'], source['file_checksum']))
            conn.execute('INSERT INTO rag_chunks(id,source_document_id,content_type,title,content,sequence_no,'
                         'metadata,content_hash,embedding,embedding_model,embedding_dimensions,embedding_version,embedding_status) '
                         "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s::extensions.vector,%s,%s,%s,'ready')",
                         (part['chunk_id'], source['id'], part['content_type'], part['title'], part['content'], index,
                          Jsonb(part['metadata']), part['content_sha256'], json.dumps(vector), bundle.profile.model,
                          bundle.profile.dimensions, bundle.profile.version))
    return bundle.profile


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--probe', action='store_true')
    parser.add_argument('--source-dir', type=Path)
    parser.add_argument('--suite', choices=('tutor', 'workbook'), default='tutor')
    parser.add_argument('--rag-all-approved-text', action='store_true')
    parser.add_argument('--trace-retrieval-errors', action='store_true')
    args = parser.parse_args()
    output = args.output.resolve()
    assert output.is_relative_to(ROOT) and output != ROOT
    output.mkdir(parents=True, exist_ok=True)
    before = fingerprint()
    manifest = dict(head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                    **before, provider='fake', entrypoint='app.main:app', external_services=False,
                    started_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    processes = []
    code = 1
    try:
        with postgres() as (dsn, info):
            manifest['postgres'] = info
            profile = seed(dsn, args.model_dir.resolve(), all_approved_text=args.rag_all_approved_text, output=output)
            if args.suite == 'workbook':
                from app.services.workbook_catalog import workbook_catalog
                # Private test oracle stays in ignored output, never in the UI bundle/API.
                (output / 'private-workbook-keys.json').write_text(json.dumps({
                    qid: row['rule'] for qid, row in workbook_catalog().questions.items() if row['rule']
                }), encoding='utf-8')
            api_port, frontend_port = port(), port()
            # Explicit allowlist: never inherit user DATABASE_URL, keys or dotenv.
            env = {k: v for k, v in os.environ.items() if k.upper() in
                   {'PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'COMSPEC', 'PATHEXT', 'USERPROFILE', 'LOCALAPPDATA',
                    'PROGRAMFILES', 'PROGRAMFILES(X86)'}}
            env.update(PYTHON_DOTENV_DISABLED='1', PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1',
                APP_ENV='test', DATABASE_URL=dsn, JWT_SECRET=secrets.token_urlsafe(48),
                WEEK6_API_ENABLED='true', WEEK6_PRACTICE_APPROVED_ENABLED='true',
                WEEK6_LESSON_RAG_ENABLED='true', TUTOR_PROVIDER='fake', GEMINI_API_KEY='', GOOGLE_API_KEY='',
                DEMO_REPLIES='true', EMBEDDING_PROVIDER='onnx_e5', EMBEDDING_MODEL=profile.model,
                EMBEDDING_DIMENSIONS=str(profile.dimensions), EMBEDDING_VERSION=profile.version,
                EMBEDDING_LOCAL_MODEL_DIR=str(args.model_dir.resolve()), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                CORS_ORIGINS=f'http://127.0.0.1:{frontend_port}', API_PROXY_TARGET=f'http://127.0.0.1:{api_port}',
                VITE_API_URL='/api/v1', WEEK6_FRONTEND_URL=f'http://127.0.0.1:{frontend_port}',
                WEEK6_LOCAL_FIXTURE='1', WEEK6_OUTPUT=str(output), WEEK6_PROBE='1' if args.probe else '0',
                PYTHONPATH=str(ROOT / 'backend'))
            if args.source_dir:
                env['CURRICULUM_SOURCE_DIR'] = str(args.source_dir.resolve())
            guard = output / 'guard'
            guard.mkdir(exist_ok=True)
            (guard / 'sitecustomize.py').write_text(
                "import sys\ndef guard(event, args):\n"
                "    if event == 'socket.connect' and isinstance(args[1], tuple):\n"
                "        if args[1][0] not in ('127.0.0.1', '::1', 'localhost'):\n"
                "            raise RuntimeError('Integration test forbids external connections')\n"
                "sys.addaudithook(guard)\n", encoding='utf-8')
            if args.trace_retrieval_errors:
                with (guard / 'sitecustomize.py').open('a', encoding='utf-8') as trace:
                    trace.write(
                        "import traceback\nfrom app.tutor_mock.retrieval_context import _ScopedRetrieval\n"
                        "_original_retrieve = _ScopedRetrieval.retrieve\n"
                        "def trace_retrieve(self, query):\n"
                        "    try: return _original_retrieve(self, query)\n"
                        "    except Exception:\n"
                        "        traceback.print_exc()\n        raise\n"
                        "_ScopedRetrieval.retrieve = trace_retrieve\n")
            env['PYTHONPATH'] = str(guard) + os.pathsep + env['PYTHONPATH']
            with (output / 'servers.log').open('w', encoding='utf-8') as log:
                try:
                    api = subprocess.Popen([sys.executable, '-B', '-m', 'uvicorn', 'app.main:app',
                        '--host', '127.0.0.1', '--port', str(api_port)], cwd=ROOT / 'backend', env=env,
                        stdout=log, stderr=log, creationflags=flags)
                    processes.append(api)
                    wait_http(f'http://127.0.0.1:{api_port}/health/db', api)
                    node = shutil.which('node')
                    vite = subprocess.Popen([node, str(ROOT / 'frontend/node_modules/vite/bin/vite.js'),
                        'preview', '--host', '127.0.0.1', '--port', str(frontend_port), '--strictPort'],
                        cwd=ROOT / 'frontend', env=env, stdout=log, stderr=log, creationflags=flags)
                    processes.append(vite)
                    wait_http(env['WEEK6_FRONTEND_URL'], vite)
                    browser_script = 'workbook-browser.mjs' if args.suite == 'workbook' else 'week6-browser.mjs'
                    result = subprocess.run([node, str(ROOT / 'frontend/tests' / browser_script)],
                        env=env, capture_output=True, encoding='utf-8', timeout=1200, creationflags=flags)
                    (output / 'browser.log').write_text(result.stdout + result.stderr, encoding='utf-8')
                    print(result.stdout, flush=True)
                    if result.returncode:
                        print(result.stderr, flush=True)
                    code = result.returncode
                    import psycopg
                    with psycopg.connect(dsn) as conn:
                        manifest['database_counts'] = {table: conn.execute('SELECT count(*) FROM ' + table).fetchone()[0]
                            for table in ('students', 'learning_sessions', 'chat_messages', 'tutor_events', 'attempts',
                                          'session_tutor_state', 'exercises', 'exercise_hints', 'rag_chunks')}
                        manifest['real_gemini_messages'] = conn.execute(
                            "SELECT count(*) FROM chat_messages WHERE metadata::text LIKE '%\"generator\": \"gemini\"%'").fetchone()[0]
                finally:
                    for process in reversed(processes):
                        if process.poll() is None:
                            process.terminate()
                            try:
                                process.wait(timeout=10)
                            except subprocess.TimeoutExpired:
                                process.kill()
                                process.wait(timeout=5)
    finally:
        manifest['source_unchanged_during_run'] = before == fingerprint()
        manifest['servers_stopped'] = all(p.poll() is not None for p in processes)
        if 'postgres' in manifest:
            manifest['container_removed'] = not docker('ps', '-a', '-q', '--filter', 'id=' + manifest['postgres']['container_id'])
        manifest['exit_code'] = code
        manifest['finished_at'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return code


if __name__ == '__main__':
    raise SystemExit(main())
