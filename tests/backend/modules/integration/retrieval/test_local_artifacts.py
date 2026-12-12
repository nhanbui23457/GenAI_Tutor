"""Opt-in, real local artifact integrity checks. No inference and no database.

Not part of tests/backend/modules/retrieval discovery. Requires the separately supplied
verified model, evaluation cache and original import evidence. Missing or changed
artifacts FAIL when opted in; a skip is never model/integration PASS evidence.
"""
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'backend/scripts'))


@unittest.skipUnless(os.environ.get('WEEK5_REAL_ARTIFACT_TESTS') == '1',
                     'Opt in explicitly with WEEK5_REAL_ARTIFACT_TESTS=1')
class RealLocalArtifacts(unittest.TestCase):
    def test_verified_model_and_cached_vectors(self):
        from test_retrieval_e2e_local import load_inputs
        corpus, model, vectors, _ = load_inputs()
        self.assertEqual(len(corpus.approved_ids), 449)
        self.assertEqual(vectors.shape, (449, 384))
        self.assertEqual(model.profile.model, 'intfloat/multilingual-e5-small')

    def test_pinned_owner_evidence_and_import_payload(self):
        from import_retrieval_development import load_plan, TABLES
        plan = load_plan()
        self.assertEqual([len(plan['payload'][table]) for table in TABLES], [2, 4, 10, 449])
        self.assertEqual(len(plan['data']['binding_authorizations']), 10)


if __name__ == '__main__':
    unittest.main()
