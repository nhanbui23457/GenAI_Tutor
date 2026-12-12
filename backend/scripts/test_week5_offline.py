"""Run Week 5 unittest checks with all temporary fixtures inside the workspace."""
from pathlib import Path
import sys
import tempfile
import unittest


def main():
    root = Path(__file__).resolve().parents[2]
    tests = root / 'tests/backend/modules/retrieval'
    previous = tempfile.tempdir
    # Existing tests use TemporaryDirectory() without dir. Redirect them without
    # changing the already handed-off tests or the user's system environment.
    with tempfile.TemporaryDirectory(prefix='.offline-tests-', dir=tests) as work:
        try:
            tempfile.tempdir = work
            suite = unittest.defaultTestLoader.discover(str(tests), pattern='test_*.py')
            result = unittest.TextTestRunner(verbosity=2).run(suite)
        finally:
            tempfile.tempdir = previous
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main())
