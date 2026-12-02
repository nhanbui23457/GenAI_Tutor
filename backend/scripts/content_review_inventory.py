"""Read-only content coverage to prepare a human Week 8 review."""
import json
import sys
from collections import defaultdict
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.services.retrieval_catalog import ApprovedCorpus
from app.services.textbook_catalog import INDEX
from app.services.workbook_catalog import workbook_catalog


def main():
    books = json.loads(INDEX.read_text(encoding='utf-8'))['books']
    corpus = ApprovedCorpus()
    workbook = workbook_catalog()
    theory = defaultdict(set)
    for cid in corpus.approved_ids:
        row = corpus._chunks[cid]
        if row['content_type'] in {'theory', 'summary'}:
            meta = row['metadata']
            theory[(meta['grade_level'], meta['series_code'])].add(meta['lesson_code'])
    print('grade series lessons theory_lessons workbook_questions auto_graded')
    for book in books:
        grade, series = book['grade_level'], book['series_code']
        ids = [qid for qid, row in workbook.questions.items()
               if (row['question']['metadata']['grade_level'], row['question']['metadata']['series_code'])
               == (grade, series)]
        print(grade, series, len(book['lessons']), len(theory[(grade, series)]),
              len(ids), sum(workbook.get(qid)['rule'] is not None for qid in ids))


if __name__ == '__main__':
    main()
