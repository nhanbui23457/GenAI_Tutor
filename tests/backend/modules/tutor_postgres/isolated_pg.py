"""Disposable native PostgreSQL, network=none, reached by a loopback byte relay.

No existing container, database URL, volume, dotenv or production seed is used.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import socket
import socketserver
import subprocess
from threading import Thread
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[4]
IMAGE = 'pgvector/pgvector:0.8.2-pg17'
DATABASE = 'genai_week6_acceptance'


def docker(*args, input=None, env=None):
    result = subprocess.run(['docker', *args], input=input, capture_output=True,
                            encoding='utf-8', check=True, env=env, timeout=120,
                            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    return result.stdout.strip()


@contextmanager
def postgres(*, bootstrap=True):
    name = 'genai-week6-final-' + uuid4().hex[:12]
    password = secrets.token_urlsafe(32)
    environment = dict(os.environ, POSTGRES_PASSWORD=password)
    container = docker('run', '-d', '--rm', '--pull=never', '--name', name,
        '--network=none', '--tmpfs', '/var/lib/postgresql/data:rw',
        '--label', 'genai.scope=week6-final-isolated', '-e', 'POSTGRES_PASSWORD',
        '-e', f'POSTGRES_DB={DATABASE}', IMAGE, env=environment)
    try:
        info = json.loads(docker('inspect', container))[0]
        assert info['HostConfig']['NetworkMode'] == 'none'
        assert not info['HostConfig']['PortBindings']
        assert info['HostConfig']['Tmpfs']['/var/lib/postgresql/data'] == 'rw'
        # TCP is enabled only by the final server. The initdb bootstrap server
        # temporarily accepts Unix sockets, so a socket-only probe can race shutdown.
        docker('exec', container, 'bash', '-c',
               'for i in {1..60}; do pg_isready -h 127.0.0.1 -U postgres -d genai_week6_acceptance >/dev/null && exit 0; sleep 0.5; done; exit 1')

        def sql(text):
            return docker('exec', '-i', container, 'psql', '-X', '-v', 'ON_ERROR_STOP=1',
                          '-U', 'postgres', '-d', DATABASE, input=text)

        sql('CREATE ROLE anon NOLOGIN; CREATE ROLE authenticated NOLOGIN;')
        migrations = ['001_initial_schema.sql', '003_session_history.sql',
                      '004_account_roles.sql', '005_week6_tutor_state_events.sql', '006_workbook_practice.sql',
                      '007_student_profile.sql', '008_week8_knowledge_progress.sql',
                      '009_week8_lesson_rag_bindings.sql', '010_week8_admin_content.sql',
                      '011_week8_private_data_api.sql', '012_week8_password_token_revocation.sql',
                      '013_week8_workbook_knowledge_map.sql',
                      '015_lesson_images.sql', '016_source_images.sql',
                      '017_grade3_ctst_kntt_topics.sql']
        if bootstrap:
            for filename in migrations:
                sql((ROOT / 'backend/db/migrations' / filename).read_text(encoding='utf-8'))
            sql("""
            INSERT INTO book_series (id,code,name) VALUES
              ('00000000-0000-0000-0000-000000000001','CD','Cánh Diều — kiểm thử');
            INSERT INTO textbook_editions (id,book_series_id,grade_level,title) VALUES
              ('00000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000001',3,'Tin học 3 — kiểm thử');
            INSERT INTO curriculum_topics (id,textbook_edition_id,code,title) VALUES
              ('00000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000002','A1','Kiểm thử A1');
            INSERT INTO lessons (id,curriculum_topic_id,code,title) VALUES
              ('91ebfa59-e661-5c7f-90db-696b8e6a781b','00000000-0000-0000-0000-000000000003','A1-B1','Các thành phần của máy tính');
            """)

        class Relay(socketserver.BaseRequestHandler):
            def handle(self):
                process = subprocess.Popen(['docker', 'exec', '-i', container, 'bash', '-c',
                    'exec 3<>/dev/tcp/127.0.0.1/5432; cat <&3 & reader=$!; '
                    'cat >&3; kill "$reader" 2>/dev/null || true; wait'],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    bufsize=0, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)

                def receive():
                    try:
                        while data := os.read(process.stdout.fileno(), 65536):
                            self.request.sendall(data)
                    except OSError:
                        pass
                    finally:
                        try:
                            self.request.shutdown(socket.SHUT_WR)
                        except OSError:
                            pass

                reader = Thread(target=receive, daemon=True)
                reader.start()
                try:
                    while data := self.request.recv(65536):
                        remaining = memoryview(data)
                        while remaining:
                            sent = process.stdin.write(remaining)
                            if not sent:
                                raise BrokenPipeError('relay closed')
                            remaining = remaining[sent:]
                except OSError:
                    pass
                finally:
                    process.stdin.close()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.terminate()
                        process.wait(timeout=5)
                    reader.join(timeout=5)
                    process.stdout.close()

        class Server(socketserver.ThreadingTCPServer):
            daemon_threads = False

        with Server(('127.0.0.1', 0), Relay) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                yield (f'postgresql://postgres:{password}@127.0.0.1:{server.server_address[1]}'
                       f'/{DATABASE}?sslmode=disable'), dict(
                    image=IMAGE, image_id=info['Image'], container_id=container,
                    network='none', published_ports=[], storage='tmpfs', migrations=migrations)
            finally:
                server.shutdown()
                worker.join(timeout=5)
    finally:
        docker('stop', '--timeout', '5', container)
