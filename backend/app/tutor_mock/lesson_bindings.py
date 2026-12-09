"""Six owner-approved lesson bindings; opt-in test use, no inferred KU UUIDs."""
from hashlib import sha256
import json
import logging
from pathlib import Path
from typing import Literal
from uuid import UUID

from app.services.retrieval_catalog import ApprovedCorpus
from .context import LessonEvidenceBinding

ROOT = Path(__file__).resolve().parents[3]
APPROVAL_PATH = Path(__file__).with_name('data') / 'lesson_rag_approval_v1.json'
APPROVAL_SHA256 = '9e1eaf35a93d1b31c3f2ebfcc866fdd827a8c5ede4b3c1b829ce9817528cec7e'
logger = logging.getLogger('genai.tutor.lesson_bindings')


class RuntimeLessonBinding(LessonEvidenceBinding):
    usage: Literal['core', 'auxiliary']


def current_catalog(lesson_ids):
    # Read the current catalog, including subject and exact edition/topic identity.
    # No seed import, guessed UUID, or write to the shared Week 4 tables.
    from psycopg.rows import dict_row
    from app.db.client import get_connection
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""SELECT l.id, l.code, ct.code AS topic_code,
            te.id AS textbook_edition_id, te.grade_level, te.subject_code,
            bs.code AS series_code, bs.is_active
            FROM public.lessons l
            JOIN public.curriculum_topics ct ON ct.id=l.curriculum_topic_id
            JOIN public.textbook_editions te ON te.id=ct.textbook_edition_id
            JOIN public.book_series bs ON bs.id=te.book_series_id
            WHERE l.id=ANY(%s)""", (list(lesson_ids),))
        return {str(row['id']): row for row in cursor.fetchall()}


class ApprovedLessonResolver:
    """Recheck all six pins/approvals/catalog rows on each call; no authority cache."""
    trusted = True
    def __init__(self, *, artifact_path=APPROVAL_PATH, corpus_factory=None, catalog_loader=None):
        self.artifact_path = artifact_path
        self.corpus_factory = corpus_factory or ApprovedCorpus
        self.catalog_loader = catalog_loader or current_catalog

    def __call__(self, lesson_id):
        try:
            blob = self.artifact_path.read_bytes()
            if sha256(blob).hexdigest() != APPROVAL_SHA256:
                return ()
            record = json.loads(blob)
            rows, scope = record['bindings'], record['scope']
            if str(lesson_id) not in {row['lesson_id'] for row in rows}:
                return ()
            if record['status'] != 'approved' or len(rows) != 6:
                return ()
            for name, expected in record['evidence_sha256'].items():
                if sha256((ROOT / name).read_bytes()).hexdigest() != expected:
                    return ()
            corpus = self.corpus_factory()
            allowed = corpus.allowed(3, 'CD')
            catalog = self.catalog_loader(tuple(dict.fromkeys(UUID(row['lesson_id']) for row in rows)))
            result = []
            for row in rows:
                lesson = catalog.get(row['lesson_id'])
                if (not lesson or str(lesson['id']) != row['lesson_id']
                        or lesson['code'] != row['lesson_code'] or lesson['topic_code'] != row['topic_code']
                        or str(lesson['textbook_edition_id']) != scope['textbook_edition_id']
                        or lesson['grade_level'] != 3 or lesson['series_code'] != 'CD'
                        or lesson['subject_code'] != 'TIN_HOC' or lesson['is_active'] is not True):
                    return ()
                cid = row['chunk_id']
                if (row['status'] != 'approved' or cid not in corpus.approved_ids
                        or cid in corpus.warning_ids or allowed.get(cid) != row['content_sha256']):
                    return ()
                part = corpus.bundle(cid)
                # Canonical approved text only; no expansion into a question, answer or visual bundle.
                if (part['chunk_id'] != cid or part['content_sha256'] != row['content_sha256']
                        or sha256(part['content'].encode('utf-8')).hexdigest() != row['content_sha256']
                        or part['content_type'] != row['content_type']
                        or part['content_type'] not in {'theory', 'summary'}
                        or part['grade_level'] != 3 or part['series_code'] != 'CD'
                        or part['metadata']['topic_code'] != row['topic_code']
                        or part['metadata']['lesson_code'] != row['lesson_code']
                        or part['knowledge_units'] != [{'proposal_key': row['knowledge_unit_key'], 'role': row['role']}]
                        or part['source']['id'] != row['source_document_id']
                        or part['source']['file_checksum'] != row['source_sha256']
                        or part['source']['page_start'] != row['page_start']
                        or part['source']['page_end'] != row['page_end']
                        or part['context'] or part['context_chunk_ids'] or part['parent_question_id']
                        or part['images'] or part['requires_visual_context']):
                    return ()
                if row['lesson_id'] == str(lesson_id):
                    result.append(RuntimeLessonBinding(**{key: row[key] for key in
                        ('lesson_id', 'chunk_id', 'knowledge_unit_key', 'content_sha256', 'role', 'usage')}))
            return tuple(result)
        except (OSError, ValueError, KeyError, TypeError):
            return ()


class DatabaseLessonResolver:
    """Use only admin-approved DB bindings backed by the pinned accepted corpus."""
    trusted = True

    def __init__(self, *, corpus_factory=None, catalog_loader=None):
        self.corpus_factory = corpus_factory or ApprovedCorpus
        self.catalog_loader = catalog_loader or current_catalog

    def __call__(self, lesson_id):
        from psycopg.rows import dict_row
        from app.db.client import get_connection
        try:
            with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
                cur.execute("""SELECT lesson_id, chunk_id, content_sha256,
                    knowledge_unit_key, role, usage, review_status
                    FROM public.lesson_rag_bindings WHERE lesson_id=%s
                    ORDER BY usage, chunk_id""", (lesson_id,))
                rows = cur.fetchall()
            if not rows or any(row['review_status'] != 'approved' for row in rows):
                return ()
            lesson = self.catalog_loader((lesson_id,)).get(str(lesson_id))
            if not lesson or not lesson['is_active'] or lesson['subject_code'] != 'TIN_HOC':
                return ()
            corpus = self.corpus_factory()
            allowed = corpus.allowed(lesson['grade_level'], lesson['series_code'])
            bindings = []
            for row in rows:
                cid = str(row['chunk_id'])
                if (cid not in allowed or cid in corpus.warning_ids
                        or allowed[cid] != row['content_sha256']):
                    return ()
                part = corpus.bundle(cid)
                if (part['content_type'] not in {'theory', 'summary'}
                        or part['metadata']['lesson_code'] != lesson['code']
                        or part['metadata']['topic_code'] != lesson['topic_code']
                        or part['grade_level'] != lesson['grade_level']
                        or part['series_code'] != lesson['series_code']
                        or part['content_sha256'] != row['content_sha256']
                        or part['context'] or part['images'] or part['parent_question_id']
                        or not any(link['proposal_key'] == row['knowledge_unit_key']
                                   and link['role'] == row['role']
                                   for link in part['knowledge_units'])
                        or row['usage'] == 'core' and row['role'] != 'primary'):
                    return ()
                bindings.append(RuntimeLessonBinding(lesson_id=lesson_id, chunk_id=cid,
                    knowledge_unit_key=row['knowledge_unit_key'],
                    content_sha256=row['content_sha256'], role=row['role'], usage=row['usage']))
            return tuple(bindings) if any(item.usage == 'core' for item in bindings) else ()
        except Exception as exc:
            # A missing migration, changed evidence, or missing source is never
            # permission to let a lesson request fall back to broad free chat.
            logger.warning('lesson_binding_unavailable cause=%s', type(exc).__name__)
            return ()


def configured_context():
    from app.core.config import get_settings
    from .curriculum_context import Week6ContextBuilder
    settings = get_settings()
    if settings.week6_lesson_rag_enabled and settings.app_env == 'test':
        return Week6ContextBuilder(lesson_binding_loader=ApprovedLessonResolver(),
                                   allow_general_chat=settings.free_chat_general_ai_enabled)
    if settings.week6_api_enabled:
        return Week6ContextBuilder(lesson_binding_loader=DatabaseLessonResolver(),
                                   allow_general_chat=settings.free_chat_general_ai_enabled)
    return Week6ContextBuilder(allow_general_chat=settings.free_chat_general_ai_enabled)
