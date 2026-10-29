"""In-memory test vectors, never model output or an importable artifact.

The corpus and owner authority are read from versioned files. Local model/cache
I/O is replaced only inside tests; importer and preflight guards stay unchanged.
"""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[3]


def synthetic_inputs():
    from app.services.query_embedding import EmbeddingProfile
    from app.services.retrieval_catalog import ApprovedCorpus

    corpus = ApprovedCorpus(ROOT)
    matrix = np.zeros((len(corpus.approved_ids), 384), dtype=np.float32)
    matrix[np.arange(len(matrix)), np.arange(len(matrix)) % 384] = 1
    bundle = SimpleNamespace(profile=EmbeddingProfile('unit-test-only', 384, 'synthetic-not-for-import'))
    return corpus, bundle, matrix, {'kind': 'UNIT_TEST_ONLY'}


@contextmanager
def importer_inputs():
    """Exercise real load_plan against disposable, explicitly synthetic I/O.

    Authenticate the real versioned decisions first. The copied owner record
    below is NOT registered as authority; its evidence is a test sentinel so no
    production snapshot/model/cache is required. No DB or output write allowed.
    """
    import import_retrieval_development as importer

    data = importer.preflight.load(ROOT)
    owner = json.loads((ROOT / importer.OWNER_PATH).read_bytes())
    inputs = synthetic_inputs()
    with tempfile.TemporaryDirectory(prefix='.import-unit-', dir=Path(__file__).parent) as directory:
        root = Path(directory)
        evidence = root / 'unit-evidence.txt'
        evidence.write_bytes(b'UNIT TEST ONLY: not database evidence or an approval')
        owner = deepcopy(owner)
        owner['evidence_sha256'] = {evidence.name: importer.sha(evidence.read_bytes())}
        record = root / importer.OWNER_PATH
        record.parent.mkdir(parents=True)
        record.write_text(json.dumps(owner), encoding='utf-8')
        with patch.object(importer, 'ROOT', root), \
             patch.object(importer.preflight, 'load', return_value=data), \
             patch.object(importer, 'load_inputs', return_value=inputs), \
             patch.object(importer, 'connect', side_effect=AssertionError('DB forbidden in unit tests')), \
             patch.object(importer, 'write', side_effect=AssertionError('Import output forbidden in unit tests')):
            yield root, owner
