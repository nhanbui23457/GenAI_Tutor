"""Frontend regression against a fresh in-memory PGlite DB and local servers."""
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
import psycopg


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_http(url, process):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        assert process.poll() is None, "Local server exited early"
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            time.sleep(0.2)
    raise AssertionError("Timed out waiting for " + url)


def test_frontend_real_api(client, test_database, tmp_path):
    frontend = os.environ.get("WEEK4_FRONTEND")
    if not frontend:
        pytest.skip("Set WEEK4_FRONTEND to the patched frontend to run the browser check.")
    frontend = Path(frontend).resolve()
    assert (frontend / "src/lib/api.ts").is_file()
    node = os.environ.get("WEEK4_NODE") or shutil.which("node")
    browser_case = os.environ.get("WEEK4_BROWSER_CASE", "full")
    browser_script = {"full": "week4-browser.mjs", "history": "week4-history-browser.mjs"}[browser_case]
    if browser_case == "history":
        # Only the fresh in-memory fixture: make creation and update dates
        # visibly different without waiting or modifying application code.
        with psycopg.connect(test_database) as connection:
            connection.execute("ALTER TABLE public.learning_sessions ALTER COLUMN started_at "
                               "SET DEFAULT TIMESTAMPTZ '2025-01-02 03:04:00+00'")
    # These accounts/messages exist only in this newly created PGlite fixture.
    admin_email = 'browser-admin@example.com'
    admin_password = secrets.token_urlsafe(24)
    admin = client.post('/api/v1/auth/register', json={
        'name': 'Local browser admin', 'email': admin_email, 'password': admin_password,
    })
    assert admin.status_code == 201
    admin_id = admin.json()['student']['id']
    markdown = '# Markdown fixture\n\n**Bold fixture**\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n<script>window.markdownUnsafe=true</script>\n<img src=x onerror="window.markdownUnsafe=true">\n[unsafe](javascript:alert(1))'
    with psycopg.connect(test_database) as connection:
        connection.execute("UPDATE public.students SET account_role='admin' WHERE id=%s", (admin_id,))
        markdown_id = connection.execute("INSERT INTO public.learning_sessions(student_id,mode) VALUES (%s,'free_chat') RETURNING id", (admin_id,)).fetchone()[0]
        connection.execute("INSERT INTO public.chat_messages(session_id,role,content) VALUES (%s,'assistant',%s)", (markdown_id,markdown))
    backend = Path(__file__).resolve().parents[1]
    api_port, frontend_port = free_port(), free_port()
    assert api_port != frontend_port and not {api_port, frontend_port} & {8001, 5173}
    env = os.environ.copy()
    env.update({
        "PYTHON_DOTENV_DISABLED": "1", "DATABASE_URL": test_database, "APP_ENV": "test",
        "DEMO_REPLIES": "true", "CORS_ORIGINS": f"http://127.0.0.1:{frontend_port}",
        "VITE_API_URL": f"http://127.0.0.1:{api_port}/api/v1",
        "API_PROXY_TARGET": f"http://127.0.0.1:{api_port}",
        "WEEK4_FRONTEND_URL": f"http://127.0.0.1:{frontend_port}",
        "WEEK4_LOCAL_FIXTURE": "1",
        "WEEK4_ADMIN_EMAIL": admin_email, "WEEK4_ADMIN_PASSWORD": admin_password,
        "WEEK4_MARKDOWN_SESSION": str(markdown_id),
        "PYTHONPATH": str(backend) + os.pathsep + env.get("PYTHONPATH", ""),
    })
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    processes = []
    with (tmp_path / "servers.log").open("w", encoding="utf-8") as log:
        try:
            api = subprocess.Popen([sys.executable, "-B", "-m", "uvicorn", "app.main:app",
                                    "--host", "127.0.0.1", "--port", str(api_port)],
                                   env=env, stdout=log, stderr=log, creationflags=flags)
            processes.append(api)
            wait_http(f"http://127.0.0.1:{api_port}/health/db", api)
            vite = subprocess.Popen([node, str(frontend / "node_modules/vite/bin/vite.js"),
                                     "--host", "127.0.0.1", "--port", str(frontend_port), "--strictPort"],
                                    cwd=frontend, env=env, stdout=log, stderr=log, creationflags=flags)
            processes.append(vite)
            wait_http(env["WEEK4_FRONTEND_URL"], vite)
            result = subprocess.run([node, str(frontend / "tests" / browser_script)],
                                    env=env, capture_output=True, text=True, encoding="utf-8",
                                    timeout=180, creationflags=flags)
            assert result.returncode == 0, result.stdout + result.stderr
            print(result.stdout)
        finally:
            for process in reversed(processes):
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
