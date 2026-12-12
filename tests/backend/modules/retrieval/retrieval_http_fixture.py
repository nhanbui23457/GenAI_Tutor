"""Start the real application only against the runner's private loopback fixture."""
import json
import os
from pathlib import Path
import sys
import time

from psycopg.conninfo import conninfo_to_dict

if os.environ.get('WEEK5_OWNED_FIXTURE') != '1' or os.environ.get('PYTHON_DOTENV_DISABLED') != '1':
    raise SystemExit('Owned fixture environment required')
target = conninfo_to_dict(os.environ.get('DATABASE_URL', ''))
if target.get('host') != '127.0.0.1' or not target.get('port'):
    raise SystemExit('Only the owned loopback fixture is permitted')

if os.environ.get('WEEK5_DB_FIXTURE_INSTANCE'):
    # Explicit address only; forbid alternate hostaddr/service resolution.
    if (set(target)-{'host','port','dbname','user','password','sslmode'}
            or target.get('dbname') != 'postgres' or target.get('sslmode') != 'disable'):
        raise SystemExit('Unexpected fixture connection options')
    import psycopg
    try:
        with psycopg.connect(**target, connect_timeout=3) as connection:
            connection.read_only = True
            identity_row = connection.execute('SELECT instance FROM public.week5_fixture_identity').fetchone()
        if identity_row != (os.environ['WEEK5_DB_FIXTURE_INSTANCE'],):
            raise ValueError('instance mismatch')
    except Exception:
        print(json.dumps({'error':'owned_ram_identity_check_failed'}),flush=True)
        raise SystemExit('Owned RAM fixture identity verification failed') from None

    # Preserve Windows event-loop socket pairs without admitting foreign ports.
    from fixture_network_guard import owned_loopback_guard
    sys.addaudithook(owned_loopback_guard(int(target['port'])))

sys.path.insert(0, str(Path(__file__).resolve().parents[4]/'backend'))
import uvicorn
from app.main import app


@app.get('/_week5_fixture_identity', include_in_schema=False)
def identity():
    return {'instance': os.environ['WEEK5_FIXTURE_INSTANCE']}


if os.environ.get('WEEK5_DB_FIXTURE_INSTANCE'):
    from fastapi import Header, HTTPException, BackgroundTasks
    @app.post('/_week5_fixture_shutdown', include_in_schema=False)
    def shutdown(background_tasks:BackgroundTasks, x_fixture_control:str=Header()):
        if x_fixture_control != os.environ['WEEK5_FIXTURE_INSTANCE']:
            raise HTTPException(status_code=403)
        background_tasks.add_task(setattr,server,'should_exit',True)
        return {'stopping':True}


if os.environ.get('WEEK5_DB_FIXTURE_INSTANCE'):
    # Instrument real calls, without substituting any result/dependency. The
    # events contain only stage names/durations, never queries or credentials.
    events=[]
    from app.services.local_embedding import LocalE5Embedder
    from app.db.retrieval_repository import PgVectorRepository
    def measured(name,actual):
        def call(*args,**kwargs):
            tick=time.perf_counter();events.append({'stage':name,'event':'start'})
            print(json.dumps({'trace':events[-1]}),flush=True)
            try:
                value=actual(*args,**kwargs)
                events.append({'stage':name,'event':'done','seconds':time.perf_counter()-tick})
                print(json.dumps({'trace':events[-1]}),flush=True)
                return value
            except Exception as exc:
                events.append({'stage':name,'event':'error','type':type(exc).__name__})
                raise
        return call
    LocalE5Embedder.embed_query=measured('real_query_embedding',LocalE5Embedder.embed_query)
    PgVectorRepository.search=measured('real_pgvector_search',PgVectorRepository.search)

    @app.get('/_week5_fixture_runtime', include_in_schema=False)
    def runtime():
        from app.core.config import get_settings
        from app.services.local_embedding import get_query_embedder
        settings = get_settings()
        encoder = get_query_embedder(settings)
        session = encoder._runtime[1] if encoder._runtime else None
        sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'backend/scripts'))
        from test_local_e5_real import memory_sample
        return {'real_onnx_session_loaded': session is not None,
                'providers': session.get_providers() if session else [],
                'cpu_threads': encoder.cpu_threads,
                'profile': vars(encoder.profile), 'min_score': settings.retrieval_min_score,
                'dependency_overrides': len(app.dependency_overrides), 'memory_mib':memory_sample(),
                'operation_events':list(events)}


class FixtureServer(uvicorn.Server):
    async def startup(self, sockets=None):
        await super().startup(sockets)
        port = self.servers[0].sockets[0].getsockname()[1]
        print(json.dumps({'ready': True, 'port': port, 'pid':os.getpid()}), flush=True)


try:
    server=FixtureServer(uvicorn.Config(app, host='127.0.0.1', port=0, log_level='critical',
                                       access_log=False, timeout_keep_alive=2))
    server.run()
except Exception as exc:
    # Safe fixture diagnostics, without connection strings or exception payloads.
    blocked=isinstance(exc,RuntimeError) and str(exc)=='Only owned fixture sockets are permitted'
    print(json.dumps({'error':'http_fixture_internal_loopback_blocked' if blocked else 'http_fixture_startup_'+type(exc).__name__}),flush=True)
    raise SystemExit(1) from None
