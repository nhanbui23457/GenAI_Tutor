"""Offline safety/gating checks for the local runner; not integration evidence."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'backend/scripts'))
import test_retrieval_core as runner


class RunnerGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = runner.preflight.load(ROOT)

    def test_remote_credentials_and_pg_defaults_are_not_inherited(self):
        with patch.dict(os.environ, {'DATABASE_URL':'do-not-use', 'PGHOST':'do-not-use',
            'PGSERVICEFILE':'do-not-use', 'EMBEDDING_PROVIDER':'remote', 'JWT_SECRET':'do-not-use'}):
            env = runner.safe_environment()
        self.assertEqual(env['DATABASE_URL'], '')
        self.assertNotIn('PGHOST', env)
        self.assertNotIn('PGSERVICEFILE', env)
        self.assertNotIn('JWT_SECRET', env)
        self.assertEqual(env['EMBEDDING_PROVIDER'], 'none')
        self.assertEqual(env['PYTHON_DOTENV_DISABLED'], '1')

    def test_missing_binding_and_model_block_even_with_inference_flag(self):
        args = SimpleNamespace(model_dir=None, bindings=None, catalog_snapshot=None, allow_model_inference=True)
        with patch.object(runner, 'LocalE5Embedder', side_effect=AssertionError('must not instantiate model')):
            report, payload = runner.prepare_mvp(self.data, args)
        self.assertIsNone(payload)
        self.assertEqual(report['status'], 'blocked')
        self.assertEqual(report['issue_counts']['source_edition_unresolved'], 10)
        self.assertFalse(report['ready_for_import'])

    def test_inference_permission_is_separate_from_local_input_checks(self):
        args = SimpleNamespace(model_dir=None, bindings=None, catalog_snapshot=None, allow_model_inference=False)
        # Only this gating test substitutes a check result; no real authority is written.
        with patch.object(runner.preflight, 'evaluate', return_value={'issue_counts':{'vector_missing':449}}), \
             patch.object(runner, 'LocalE5Embedder', side_effect=AssertionError('permission required')):
            report, payload = runner.prepare_mvp(self.data, args)
        self.assertIsNone(payload)
        self.assertFalse(report['model_inference_authorized_for_this_run'])

    def test_evaluation_cases_have_approved_targets_in_the_requested_scope(self):
        corpus = runner.preflight.ApprovedCorpus(ROOT)
        for label, _, grade, series, key in runner.EVAL_CASES:
            with self.subTest(case=label):
                self.assertTrue(any({'proposal_key':key, 'role':'primary'} in corpus._roles[cid]
                                    for cid in corpus.allowed(grade, series)))

    def test_fixture_ids_cannot_overlap_the_approved_mvp(self):
        fixture = runner.sql_fixture()
        self.assertFalse({r['id'] for r in fixture['rag_chunks']} & self.data['approved_ids'])
        self.assertNotIn('chunk_knowledge_map', fixture)
        self.assertEqual(runner.PROFILE.model, 'controlled-sql-fixture-not-a-model')

    def test_http_fixture_refuses_remote_target_before_app_import(self):
        env = runner.safe_environment()
        env.update(WEEK5_OWNED_FIXTURE='1', DATABASE_URL='host=example.invalid dbname=fixture')
        env['PYTHONPATH'] = os.pathsep.join(sys.path)
        result = subprocess.run([sys.executable, '-B', str(runner.HTTP_FIXTURE)], env=env,
                                capture_output=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'Only the owned loopback fixture', result.stderr)
        self.assertNotIn(b'example.invalid', result.stderr)

    def test_read_report_cannot_be_written_outside_workspace_tmp(self):
        with self.assertRaisesRegex(AssertionError, 'output_must_be_inside_workspace_tmp'):
            runner.main(['--output', str(ROOT/'must-not-create.json')])
        self.assertFalse((ROOT/'must-not-create.json').exists())

    def test_unavailable_runtime_is_blocked_not_falsely_passed_or_inferred(self):
        # A fresh clone has no ignored tmp directory. Create only our scratch root.
        (ROOT/'tmp').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT/'tmp') as directory:
            output = Path(directory)/'result.json'
            with patch.object(runner, 'node_path', return_value=None), \
                 patch.object(runner, 'loopback_available', return_value=False), \
                 patch.object(runner, 'LocalE5Embedder', side_effect=AssertionError('inference forbidden')), \
                 redirect_stdout(io.StringIO()):
                code = runner.main(['--output', str(output), '--allow-model-inference'])
            report = json.loads(output.read_bytes())
        self.assertEqual(code, 2)
        self.assertEqual(report['failed_checks'], 0)
        self.assertEqual(report['passed_checks'], 0)
        self.assertFalse(report['native_postgres_tested'])
        self.assertFalse(report['supabase_tested'])
        self.assertEqual(report['stages']['http']['status'], 'blocked')
        self.assertEqual(report['stages']['mvp_embeddings']['status'], 'blocked')


if __name__ == '__main__': unittest.main()
