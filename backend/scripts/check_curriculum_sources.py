"""Check every pinned SGK PDF before starting a backend on another machine."""
import argparse
import json
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))


def main() -> int:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', required=True, type=Path)
    args = parser.parse_args()
    root = args.source_dir.resolve()
    if not root.is_dir():
        parser.error('Source directory does not exist')
    os.environ['CURRICULUM_SOURCE_DIR'] = str(root)
    from app.core.config import get_settings
    from app.services.textbook_catalog import INDEX, source_available
    get_settings.cache_clear()
    books = json.loads(INDEX.read_text(encoding='utf-8'))['books']
    missing = []
    for book in books:
        okay = source_available(book)
        print(f"{'OK' if okay else 'MISSING/CHANGED'}: grade {book['grade_level']} "
              f"{book['series_code']} {book['file_name']}")
        if not okay:
            missing.append(book['file_name'])
    print(f'{len(books) - len(missing)}/{len(books)} verified')
    return 1 if missing else 0


if __name__ == '__main__':
    raise SystemExit(main())
