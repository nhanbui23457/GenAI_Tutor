"""Chụp sẵn trang SGK và hình Vở bài tập từ PDF gốc rồi lưu vào database.

Dành cho máy CÓ thư mục PDF gốc ("tài liệu gốc sgk, vbt"). Sau khi chạy, mọi
backend dùng chung database (máy khác, Render) đều hiện được trang SGK, file PDF
của bài học và hình câu hỏi/lời giải Vở bài tập, dù không có thư mục PDF.

Chạy trong thư mục backend (đã cài requirements.txt, backend/.env có DATABASE_URL):

    python scripts/upload_source_images.py                      # chỉ kiểm tra, không ghi gì
    python scripts/upload_source_images.py --apply              # lưu vào database
    python scripts/upload_source_images.py --source-dir "D:/tai lieu goc sgk, vbt" --apply
    python scripts/upload_source_images.py --only sgk --apply  # chỉ trang SGK (nhẹ hơn), VBT để sau

Gói Supabase miễn phí có 500 MB: xem dòng "Sẽ lưu ... MB" ở lần chạy kiểm tra trước khi --apply.

Mặc định tìm PDF ở CURRICULUM_SOURCE_DIR, nếu trống thì ở thư mục
"tài liệu gốc sgk, vbt" tại gốc dự án. Mỗi PDF phải trùng sha256 trong danh mục.
Ảnh đã có trong database không bị ghi đè; chạy lại nhiều lần vẫn an toàn.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--source-dir', help='Thư mục chứa PDF gốc (mặc định: CURRICULUM_SOURCE_DIR hoặc "tài liệu gốc sgk, vbt")')
    parser.add_argument('--apply', action='store_true', help='Lưu vào database; mặc định chỉ kiểm tra')
    parser.add_argument('--only', choices=['sgk', 'vbt'], help='Chỉ xử lý trang SGK hoặc chỉ hình Vở bài tập')
    args = parser.parse_args()
    if args.source_dir:
        os.environ['CURRICULUM_SOURCE_DIR'] = str(Path(args.source_dir).resolve())

    from app.core.config import get_settings
    from app.core.errors import APIError
    from app.db.client import get_connection
    from app.services import source_images as store
    from app.services.textbook_catalog import INDEX as TEXTBOOKS, _page_image, book_page_indexes, source_bytes
    from app.services.workbook_sources import INDEX as WORKBOOK, _render, source_pdf

    get_settings.cache_clear()
    settings = get_settings()
    root = Path(settings.curriculum_source_dir or BACKEND.parent / 'tài liệu gốc sgk, vbt').resolve()
    print(f'Thư mục PDF: {root}' + ('' if root.is_dir() else '  (KHÔNG TỒN TẠI)'))
    with get_connection() as conn:
        if conn.execute("SELECT to_regclass('public.source_images')").fetchone()[0] is None:
            print('Database chưa có bảng source_images. Cần chạy migration 016 trước:')
            print('    python scripts/migrate.py --apply --allow-remote')
            return 1

    totals = {'new': 0, 'bytes': 0, 'stored': 0}
    problems = []

    def save(key: str, media_type: str, render, label: str) -> None:
        if key in existing:
            totals['stored'] += 1
            return
        try:
            data = render()
        except APIError as error:
            problems.append(f'{label}: {error.message}')
            return
        totals['new'] += 1
        totals['bytes'] += len(data)
        if args.apply:
            store.put(key, media_type, data)

    # 1) Trang SGK của mọi bài học trong danh mục.
    for book in json.loads(TEXTBOOKS.read_text(encoding='utf-8'))['books'] if args.only != 'vbt' else []:
        label = f"SGK lớp {book['grade_level']} {book['series_code']} ({book['file_name']})"
        try:
            blob = source_bytes(book)
        except APIError as error:
            problems.append(f'{label}: {error.message}')
            continue
        keys = {store.page_key(book['sha256'], index): index for index in book_page_indexes(book)}
        existing = store.stored_keys(list(keys))
        before = totals['new']
        for key, index in keys.items():
            save(key, 'image/jpeg', lambda index=index: _page_image(blob, index), f'{label}, trang PDF {index + 1}')
        print(f'  {label}: {len(keys)} trang, {totals["new"] - before} trang mới')

    # 2) Vùng đề, ngữ cảnh và lời giải của Vở bài tập.
    data = json.loads(WORKBOOK.read_text(encoding='utf-8'))
    regions: dict[str, list] = {}
    for question in data['questions']:
        regions.setdefault(question['source_id'], []).extend(
            question['question_regions'] + question.get('context_regions', []) + question['solution_regions'])
    done = 0
    for source in data['sources'] if args.only != 'sgk' else []:
        wanted = {store.region_key(source['sha256'], region): region for region in regions.get(source['id'], [])}
        if not wanted:
            continue
        try:
            blob = source_pdf(source)
        except APIError as error:
            problems.append(f"VBT {source['path']}: {error.message}")
            continue
        existing = store.stored_keys(list(wanted))
        for key, region in wanted.items():
            save(key, 'image/png', lambda region=region: _render(blob, tuple(region)), f"VBT {source['path']}, vùng {region}")
        done += 1
    if args.only != 'sgk':
        print(f'  Vở bài tập: đọc được {done}/{len(data["sources"])} file PDF')

    verb = 'Đã lưu' if args.apply else 'Sẽ lưu'
    print(f'{verb} {totals["new"]} ảnh mới ({totals["bytes"] / 1_000_000:.1f} MB); '
          f'{totals["stored"]} ảnh đã có sẵn trong database.')
    if totals['new'] and not args.apply:
        print('Chạy lại với --apply để lưu thật.')
    if problems:
        print(f'\n{len(problems)} file chưa dùng được (thiếu file hoặc khác bản gốc):')
        for line in problems[:40]:
            print('  - ' + line)
        if len(problems) > 40:
            print(f'  ... và {len(problems) - 40} file khác')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
