"""Chủ đề lớp 3 CTST và KNTT (BE-CT-*): migration 017 chia 16 bài mỗi bộ vào đúng chủ đề."""
import sys
from pathlib import Path

import psycopg

from support.fixtures import API

BACKEND = Path(__file__).resolve().parents[3] / "backend"
EXPECTED = {
    "CTST": {"A": ["B1", "B2", "B3", "B4", "B5"], "B": ["B6"], "C": ["B7", "B8"], "D": ["B9"],
             "E": ["B10", "B11A", "B11B"], "F": ["B12", "B13", "B14", "B15"]},
    "KNTT": {"1": ["B1", "B2", "B3", "B4", "B5"], "2": ["B6"], "3": ["B7", "B8", "B9"], "4": ["B10"],
             "5": ["B11", "B12", "B13"], "6": ["B14", "B15", "B16"]},
}
TOPIC_OF = """SELECT s.code, t.code, t.title, l.code FROM public.lessons l
    JOIN public.curriculum_topics t ON t.id=l.curriculum_topic_id
    JOIN public.textbook_editions e ON e.id=t.textbook_edition_id
    JOIN public.book_series s ON s.id=e.book_series_id
    WHERE e.grade_level=3 AND s.code IN ('CTST','KNTT') AND l.is_active"""


def migration_017():
    sys.path.insert(0, str(BACKEND / "scripts"))
    from migrate import sql_body
    return sql_body(BACKEND / "db/migrations/017_grade3_ctst_kntt_topics.sql")


def grouped(rows):
    result = {}
    for series, topic, _title, lesson in rows:
        result.setdefault(series, {}).setdefault(topic, []).append(lesson)
    for topics in result.values():
        for lessons in topics.values():
            lessons.sort(key=lambda code: (int("".join(ch for ch in code if ch.isdigit())), code))
    return result


def test_be_ct_01_migration_017_moves_placeholder_lessons_into_book_topics(database, all_books):
    """Dựng lại tình trạng trên Supabase (32 bài nằm trong chủ đề mã rỗng), chạy 017 hai lần, rồi hoàn tác."""
    with psycopg.connect(database) as conn:
        try:
            conn.execute("""
                INSERT INTO public.curriculum_topics(textbook_edition_id, code, title)
                SELECT DISTINCT t.textbook_edition_id, '', 'Danh sách bài học' FROM public.curriculum_topics t
                JOIN public.textbook_editions e ON e.id=t.textbook_edition_id
                JOIN public.book_series s ON s.id=e.book_series_id
                WHERE e.grade_level=3 AND s.code IN ('CTST','KNTT')
                ON CONFLICT (textbook_edition_id, code) DO NOTHING""")
            conn.execute("""
                UPDATE public.lessons l SET curriculum_topic_id=p.id
                FROM public.curriculum_topics t, public.curriculum_topics p
                WHERE l.curriculum_topic_id=t.id AND p.textbook_edition_id=t.textbook_edition_id AND p.code=''
                  AND t.textbook_edition_id IN (SELECT e.id FROM public.textbook_editions e
                      JOIN public.book_series s ON s.id=e.book_series_id
                      WHERE e.grade_level=3 AND s.code IN ('CTST','KNTT'))""")
            conn.execute("DELETE FROM public.curriculum_topics WHERE code<>'' AND id NOT IN "
                         "(SELECT curriculum_topic_id FROM public.lessons) AND textbook_edition_id IN "
                         "(SELECT textbook_edition_id FROM public.curriculum_topics WHERE code='')")
            assert {topic for _, topic, _, _ in conn.execute(TOPIC_OF).fetchall()} == {""}

            body = migration_017()
            for _ in range(2):  # chạy lại vẫn cho cùng kết quả
                conn.execute(body, prepare=False)
                rows = conn.execute(TOPIC_OF).fetchall()
                assert grouped(rows) == EXPECTED
            titles = {(series, topic): title for series, topic, title, _ in rows}
            assert titles[("CTST", "A")] == titles[("KNTT", "1")] == "Máy tính và em"
            assert titles[("KNTT", "6")] == "Giải quyết vấn đề với sự trợ giúp của máy tính"
            hidden = conn.execute("SELECT count(*) FROM public.curriculum_topics t "
                                  "JOIN public.textbook_editions e ON e.id=t.textbook_edition_id "
                                  "WHERE t.code='' AND e.grade_level=3 AND t.is_active").fetchone()[0]
            assert hidden == 0
        finally:
            conn.rollback()


def test_be_ct_02_student_catalog_shows_book_topics(client, all_books):
    """Danh mục bài cho học sinh: CTST có 6 chủ đề A–F, KNTT có 6 chủ đề 1–6 (không còn "Danh sách bài học")."""
    for series, topics in EXPECTED.items():
        rows = client.get(f"{API}/lessons", params={"grade_level": 3, "series_code": series}).json()
        assert {row["topic_code"] for row in rows} == set(topics)
        assert all(row["topic_title"] != "Danh sách bài học" for row in rows)
