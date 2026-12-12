"""Reproducible Week 6 final regression; fake providers and disposable local PG only."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode('utf-8').strip()


def source_hashes():
    paths = set()
    for directory in ('backend/app', 'backend/scripts', 'tests/backend/modules/tutor', 'tests/backend/modules/tutor_postgres',
                      'backend/db/migrations', 'frontend/src', 'frontend/tests', 'data_pipeline/Prompt_Socratic'):
        paths.update(p for p in (ROOT / directory).rglob('*') if p.is_file()
                     and '__pycache__' not in p.parts and p.suffix != '.pyc')
    for name in ('frontend/package.json', 'frontend/package-lock.json', 'frontend/vite.config.ts',
                 'frontend/index.html', 'backend/requirements.txt', 'backend/requirements-test.txt',
                 'docs/WEEK6_API_CONTRACT.md', 'docs/WEEK6_HANDOFF.md',
                 'tests/backend/modules/retrieval/test_retrieval.py',
                 'backend/rag/week3/output/Dataset_MVP_Cleaned.json',
                 'backend/rag/week5/owner_mapping_review_packet.json',
                 'backend/rag/week5/stage2_mapping_owner_decisions.json'):
        paths.add(ROOT / name)
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, help='Evidence directory within the repository')
    parser.add_argument('--suite', choices=('all', 'offline', 'postgres'), default='all')
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if not output.is_relative_to(ROOT):
        parser.error('--output must be within the repository')
    output.mkdir(parents=True, exist_ok=True)
    hashes = source_hashes()
    digest = sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    head = git('rev-parse', 'HEAD')
    metadata = dict(head=head, branch=git('branch', '--show-current'),
        source_sha256=digest, working_tree_dirty=bool(git('status', '--porcelain')),
        provider='fake (Gemini adapter tests use a fake SDK)', dotenv_disabled=True,
        timestamp_utc=datetime.now(timezone.utc).isoformat(), client_timezone='Asia/Bangkok')
    environment = dict(os.environ, PYTHON_DOTENV_DISABLED='1', APP_ENV='test', DATABASE_URL='',
        JWT_SECRET=secrets.token_urlsafe(48), TUTOR_PROVIDER='fake', GEMINI_API_KEY='', GEMINI_MODEL='',
        WEEK6_API_ENABLED='false', WEEK6_PRACTICE_APPROVED_ENABLED='false', WEEK6_LESSON_RAG_ENABLED='false',
        DEMO_REPLIES='false', EMBEDDING_PROVIDER='none', PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1',
        PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
    results = {}
    for name, directory in [('offline', 'tests/backend/modules/tutor'), ('postgres', 'tests/backend/modules/tutor_postgres')]:
        if args.suite not in ('all', name):
            continue
        started = datetime.now(timezone.utc).isoformat()
        stable_at_start = source_hashes() == hashes and git('rev-parse', 'HEAD') == head
        xml = output / (name + '.xml')
        command = [sys.executable, '-B', '-m', 'pytest', directory, '--confcutdir=' + directory,
                   '-q', '-p', 'no:cacheprovider', '-o', 'faulthandler_timeout=600', '--durations=5',
                   '--junitxml=' + str(xml)]
        print(f'Running {name} at HEAD {head}; source {digest}', flush=True)
        log = output / (name + '.log')
        with log.open('w', encoding='utf-8') as stream:
            result = subprocess.run(command, cwd=ROOT, env=environment, stdout=stream,
                                    stderr=subprocess.STDOUT, timeout=1800)
        print(log.read_text(encoding='utf-8', errors='replace'), flush=True)
        suite_unchanged = stable_at_start and source_hashes() == hashes and git('rev-parse', 'HEAD') == head
        counts = {key: 0 for key in ('tests', 'failures', 'errors', 'skipped')}
        if xml.exists():
            tree = ET.parse(xml)
            for suite in tree.iter('testsuite'):
                props = suite.find('properties')
                if props is None:
                    props = ET.SubElement(suite, 'properties')
                for key, value in dict(metadata, source_unchanged_during_run=suite_unchanged).items():
                    ET.SubElement(props, 'property', name=key, value=str(value))
                for key in counts:
                    counts[key] += int(suite.get(key, '0'))
            tree.write(xml, encoding='utf-8', xml_declaration=True)
        results[name] = dict(exit_code=result.returncode, **counts,
                            source_unchanged_during_run=suite_unchanged,
                            started_utc=started, finished_utc=datetime.now(timezone.utc).isoformat(),
                            junit_sha256=sha256(xml.read_bytes()).hexdigest() if xml.exists() else None)
        suite_passed = suite_unchanged and result.returncode == 0 and counts['tests'] > 0 and not (
            counts['failures'] or counts['errors'] or counts['skipped'])
        suite_manifest = dict(**metadata, status='PASS' if suite_passed else 'FAIL',
            source_unchanged_during_run=suite_unchanged, suites={name: results[name]}, source_files=hashes)
        (output / (name + '-manifest.json')).write_text(
            json.dumps(suite_manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    unchanged = source_hashes() == hashes and git('rev-parse', 'HEAD') == head
    passed = unchanged and all(r['source_unchanged_during_run'] and r['exit_code'] == 0 and r['tests'] > 0 and not
                               (r['failures'] or r['errors'] or r['skipped']) for r in results.values())
    manifest = dict(**metadata, status='PASS' if passed else 'FAIL',
                    source_unchanged_during_run=unchanged, suites=results, source_files=hashes)
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in manifest.items() if k != 'source_files'}, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
