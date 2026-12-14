"""Synchronize the pinned 131-lesson catalog into the relational curriculum.

Call ``sync_catalog(connection)`` inside an existing transaction. The CLI accepts
only a loopback PostgreSQL DSN so it cannot write to a remote Supabase project.
"""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlparse
from uuid import NAMESPACE_URL, uuid5

import psycopg

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'backend'))
from app.services.study_corpus import PINS, source_digest
from app.services.textbook_catalog import INDEX

SERIES_NAMES = {'CD': 'Cánh Diều', 'CTST': 'Chân Trời Sáng Tạo', 'KNTT': 'Kết Nối Tri Thức'}


def catalog():
    blob = INDEX.read_bytes()
    if source_digest(blob) != PINS['textbook_catalog.json']:
        raise ValueError('Textbook catalog changed; review required')
    books = json.loads(blob)['books']
    keys = [(book['grade_level'], book['series_code'], lesson['lesson_code'])
            for book in books for lesson in book['lessons']]
    if len(books) != 5 or len(keys) != 131 or len(keys) != len(set(keys)):
        raise ValueError('Unexpected textbook catalog scope')
    return books


def one_or_none(cursor, query, params):
    cursor.execute(query, params)
    rows = cursor.fetchall()
    if len(rows) > 1:
        raise ValueError('Ambiguous curriculum identity')
    return rows[0][0] if rows else None


def sync_catalog(connection):
    """Keep existing UUIDs; add only missing series/editions/topics/lessons."""
    books = catalog()
    with connection.cursor() as cursor:
        cursor.execute('SELECT pg_advisory_xact_lock(%s)', (71131812008,))
        for book in books:
            grade, code = book['grade_level'], book['series_code']
            if code not in SERIES_NAMES:
                raise ValueError('Unknown book series')
            sid = one_or_none(cursor, 'SELECT id FROM public.book_series WHERE code=%s', (code,))
            if sid is None:
                sid = uuid5(NAMESPACE_URL, f'genai:series:{code}')
                cursor.execute('INSERT INTO public.book_series(id,code,name) VALUES (%s,%s,%s)',
                               (sid, code, SERIES_NAMES[code]))
            eid = one_or_none(cursor, "SELECT id FROM public.textbook_editions WHERE book_series_id=%s "
                              "AND grade_level=%s AND subject_code='TIN_HOC'", (sid, grade))
            if eid is None:
                eid = uuid5(NAMESPACE_URL, f'genai:edition:{grade}:{code}:TIN_HOC')
                cursor.execute('INSERT INTO public.textbook_editions(id,book_series_id,grade_level,title) '
                               'VALUES (%s,%s,%s,%s)', (eid, sid, grade, f'Tin học {grade} — {SERIES_NAMES[code]}'))
            topics = {}
            for index, lesson in enumerate(book['lessons']):
                topic_code = lesson['topic_code']
                if topic_code not in topics:
                    tid = one_or_none(cursor, 'SELECT id FROM public.curriculum_topics '
                                      'WHERE textbook_edition_id=%s AND code=%s', (eid, topic_code))
                    if tid is None:
                        tid = uuid5(NAMESPACE_URL, f'genai:topic:{grade}:{code}:{topic_code}')
                        # CD lessons carry no topic title: keep existing reviewed
                        # titles and expose the code for new CD topics. CTST/KNTT
                        # lessons carry topic_title (same as migration 017).
                        title = lesson.get('topic_title') or topic_code or 'Danh sách bài học'
                        cursor.execute('INSERT INTO public.curriculum_topics '
                                       '(id,textbook_edition_id,code,title,sort_order) VALUES (%s,%s,%s,%s,%s)',
                                       (tid,eid,topic_code,title,len(topics)+1))
                    topics[topic_code] = tid
                existing = one_or_none(cursor, 'SELECT l.id FROM public.lessons l '
                    'JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id '
                    'WHERE t.textbook_edition_id=%s AND l.code=%s', (eid, lesson['lesson_code']))
                match = re.search(r'B(\d+)$', lesson['lesson_code'])
                number = int(match.group(1)) if match else None
                if existing:
                    cursor.execute('UPDATE public.lessons SET curriculum_topic_id=%s, title=%s, '
                                   'lesson_number=%s, sort_order=%s WHERE id=%s',
                                   (topics[topic_code],lesson['title'],number,index+1,existing))
                else:
                    lid = uuid5(NAMESPACE_URL, f"genai:lesson:{grade}:{code}:{lesson['lesson_code']}")
                    cursor.execute('INSERT INTO public.lessons '
                                   '(id,curriculum_topic_id,code,title,lesson_number,sort_order) '
                                   'VALUES (%s,%s,%s,%s,%s,%s)',
                                   (lid,topics[topic_code],lesson['lesson_code'],lesson['title'],number,index+1))
        cursor.execute("SELECT count(*) FROM public.lessons l JOIN public.curriculum_topics t "
                       "ON t.id=l.curriculum_topic_id JOIN public.textbook_editions e "
                       "ON e.id=t.textbook_edition_id WHERE e.subject_code='TIN_HOC'")
        count = cursor.fetchone()[0]
        if count < 131:
            raise ValueError('Curriculum sync incomplete')
    return count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dsn', required=True)
    args = parser.parse_args()
    if urlparse(args.dsn).hostname not in {'localhost', '127.0.0.1', '::1'}:
        raise SystemExit('Only loopback PostgreSQL is allowed by this Week 8 CLI')
    with psycopg.connect(args.dsn) as conn:
        count = sync_catalog(conn)
    print(json.dumps({'lessons':count, 'catalog_sha256':PINS['textbook_catalog.json']}))


if __name__ == '__main__':
    main()
