"""Tên sách và số trang in trên sách cho dòng Nguồn dưới câu trả lời của Tí Bot."""
import pytest

from app.services.textbook_catalog import book_reference, textbook


def source(grade, series, **changes):
    return {'file_checksum': textbook(grade, series)['sha256'], 'page_start': 15, 'page_end': 16, **changes}


# Đã đối chiếu với số in trên trang của 5 tệp PDF gốc.
@pytest.mark.parametrize('grade,series,pdf_page,title,printed', [
    (3, 'CD', 12, 'SGK Tin học 3 Cánh Diều', 11),
    (4, 'CD', 10, 'SGK Tin học 4 Cánh Diều', 9),
    (5, 'CD', 15, 'SGK Tin học 5 Cánh Diều', 13),
    (3, 'CTST', 18, 'SGK Tin học 3 Chân trời sáng tạo', 17),
    (3, 'KNTT', 21, 'SGK Tin học 3 Kết nối tri thức', 20),
])
def test_pdf_page_becomes_printed_page(grade, series, pdf_page, title, printed):
    ref = book_reference(grade, series, source(grade, series, page_start=pdf_page, page_end=pdf_page + 1))
    assert ref == (title, printed, printed + 1)


def test_printed_numbering_is_kept():
    assert book_reference(3, 'CD', source(3, 'CD', page_numbering='printed'))[1:] == (15, 16)


def test_other_file_or_missing_page_never_shows_a_guessed_page():
    assert book_reference(3, 'CD', source(3, 'CD', file_checksum='khac')) is None
    assert book_reference(3, 'CD', {}) is None
    assert book_reference(4, 'KNTT', {'file_checksum': 'x'}) is None
    assert book_reference(3, 'CD', source(3, 'CD', page_start=None, page_end=1))[1:] == (None, None)


def test_every_approved_sgk_chunk_has_a_printed_page():
    from app.services.retrieval_catalog import ApprovedCorpus
    corpus = ApprovedCorpus()
    seen = 0
    for cid in corpus.approved_ids:
        part = corpus._view(cid)
        if part['source'].get('document_type') == 'sgk':
            seen += 1
            _, start, end = book_reference(part['grade_level'], part['series_code'], part['source'])
            assert 1 <= start <= end
    assert seen


def test_admin_source_sections_show_printed_pages():
    """Trang quản trị chèn "Nguồn: ..., tr. N" từ đây vào bài học."""
    from app.api.routes.curriculum import study_section
    from app.services.retrieval_catalog import ApprovedCorpus
    corpus = ApprovedCorpus()
    parts = [corpus._view(cid) for cid in corpus.approved_ids]
    part = next(p for p in parts if p['title'] == 'Các thành phần cơ bản của máy tính' and p['series_code'] == 'CD')
    assert part['source']['page_start'] == 7  # trang của tệp PDF
    assert study_section(part).page_start == study_section(part).page_end == 6
