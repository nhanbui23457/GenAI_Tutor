"""Copy lesson images saved on this computer into the database, so everyone can see them.

Older backends saved each uploaded image only on the disk of the computer that
uploaded it (tmp/lesson-media/lesson-images, or CURRICULUM_MEDIA_DIR). Run this
once on every computer that uploaded images:

    python scripts/upload_lesson_images.py          # read-only: list what would be copied
    python scripts/upload_lesson_images.py --apply  # copy into the database in DATABASE_URL

Existing rows are never overwritten. The report lists images that lessons use
but no computer has copied yet.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

from app.core.errors import APIError  # noqa: E402
from app.db.client import get_connection  # noqa: E402
from app.services.lesson_media import check_image, legacy_root, store_image, valid_name  # noqa: E402

REFERENCE = re.compile(r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(?:png|jpg|webp))')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--apply', action='store_true', help='Copy the images; default only lists them')
    args = parser.parse_args()

    with get_connection() as conn:
        if conn.execute("SELECT to_regclass('public.lesson_images')").fetchone()[0] is None:
            print('Database chưa có bảng lesson_images. Cần chạy migration 015 trước:')
            print('    python scripts/migrate.py --apply --allow-remote')
            return 1
        stored = {row[0] for row in conn.execute('SELECT name FROM public.lesson_images')}
        used = set()
        for cover, content in conn.execute('SELECT cover_image_path, content_md FROM public.lessons'):
            used.update(REFERENCE.findall(cover or ''))
            used.update(REFERENCE.findall(content or ''))

    root = legacy_root()
    files = sorted(path for path in root.glob('*') if valid_name(path.name)) if root and root.is_dir() else []
    print(f'Thư mục ảnh trên máy này: {root} ({len(files)} ảnh)')
    copied = 0
    for path in files:
        if path.name in stored:
            continue
        blob = path.read_bytes()
        try:
            extension = check_image(blob)
        except APIError:
            print(f'  BỎ QUA (không phải ảnh hợp lệ): {path.name}')
            continue
        if extension != path.name.rsplit('.', 1)[1]:
            print(f'  BỎ QUA (đuôi file không khớp nội dung): {path.name}')
            continue
        note = 'đang dùng trong bài học' if path.name in used else 'chưa bài nào dùng'
        if args.apply:
            store_image(path.name, blob)
            stored.add(path.name)
        copied += 1
        print(f'  {"ĐÃ CHÉP" if args.apply else "SẼ CHÉP"}: {path.name} ({note})')

    print(f'{"Đã chép" if args.apply else "Sẽ chép"} {copied} ảnh.' + ('' if args.apply or not copied else ' Thêm --apply để chép thật.'))
    missing = sorted(used - stored)
    if missing:
        print(f'Bài học còn dùng {len(missing)} ảnh chưa có trong database (máy đã tải lên cần chạy script này):')
        for name in missing:
            print('  ' + name)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
