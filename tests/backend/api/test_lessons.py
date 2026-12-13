"""Danh sách bài học, chi tiết, kiến thức của bài, giáo trình theo sách (BE-LS-*)."""
import pytest
import uuid

from support.fixtures import API, BOOKS


def lesson_id(db, code="A1-B1"):
    return str(db.value("SELECT id FROM public.lessons WHERE code=%s", (code,)))


def test_be_ls_01_list_lessons_by_grade(client, student):
    response = client.get(f"{API}/lessons?grade_level=3", headers=student.headers)
    assert response.status_code == 200
    lessons = response.json()
    assert lessons and all(item["grade_level"] == 3 for item in lessons)
    assert {"id", "code", "title", "series_code", "topic_code"} <= set(lessons[0])
    assert "A1-B1" in {item["code"] for item in lessons}


def test_be_ls_02_lesson_detail(client, db, student):
    response = client.get(f"{API}/lessons/{lesson_id(db)}", headers=student.headers)
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "A1-B1" and body["title"].startswith("Bài 1")


def test_be_ls_03_unknown_lesson_is_404(client, student):
    response = client.get(f"{API}/lessons/{uuid.uuid4()}", headers=student.headers)
    assert response.status_code == 404


def test_be_ls_04_lesson_knowledge_units(client, db, student):
    response = client.get(f"{API}/lessons/{lesson_id(db)}/knowledge-units", headers=student.headers)
    assert response.status_code == 200
    units = response.json()
    assert units and units[0]["code"].startswith("G3_")
    assert {"title", "learning_objective", "scope"} <= set(units[0])


def test_be_ls_05_curriculum_list_by_book(client, student):
    response = client.get(f"{API}/curriculum?grade_level=3&series_code=CD", headers=student.headers)
    assert response.status_code == 200
    items = response.json()
    assert items and all(i["grade_level"] == 3 and i["series_code"] == "CD" for i in items)
    assert {"lesson_code", "title", "section_count", "workbook_question_count"} <= set(items[0])


def test_be_ls_06_curriculum_detail_has_sections(client, student):
    response = client.get(f"{API}/curriculum/3/CD/A1-B1", headers=student.headers)
    assert response.status_code == 200
    detail = response.json()
    assert detail["lesson_code"] == "A1-B1"
    assert detail["sections"] and all(s["content"] for s in detail["sections"])
    # Chỉ nội dung lý thuyết đã duyệt, không lộ đáp án/lời giải.
    assert all(s["content_type"] != "solution" for s in detail["sections"])


def test_be_ls_07_curriculum_unknown_lesson_or_book(client, student):
    assert client.get(f"{API}/curriculum/3/CD/KHONG-CO", headers=student.headers).status_code == 404
    assert client.get(f"{API}/curriculum/3/XYZ/A1-B1", headers=student.headers).status_code in (404, 422)


def test_be_ls_08_inactive_lesson_is_hidden_from_students(client, db, admin, student):
    lid = lesson_id(db, "F1-B1")
    response = client.delete(f"{API}/admin/lessons/{lid}", headers=admin.headers)
    assert response.status_code == 204
    try:
        codes = {item["code"] for item in client.get(f"{API}/lessons?grade_level=3", headers=student.headers).json()}
        assert "F1-B1" not in codes
    finally:
        db.execute("UPDATE public.lessons SET is_active=true WHERE id=%s", (lid,))


@pytest.mark.parametrize("grade,series,count", BOOKS)
def test_be_ls_09_each_book_serves_only_approved_texts(client, student, all_books, grade, series, count):
    """Chuyển từ legacy test_curriculum_api/test_study_corpus: đủ số bài mỗi bộ sách, nội dung khớp hash đã duyệt."""
    from app.services.retrieval_catalog import ApprovedCorpus, sha
    from app.services.study_corpus import LocalStudyCorpus
    allowed = {**ApprovedCorpus().allowed(grade, series)}
    notes = LocalStudyCorpus()
    response = client.get(f"{API}/curriculum?grade_level={grade}&series_code={series}", headers=student.headers)
    assert response.status_code == 200
    from app.services.textbook_catalog import textbook
    book_codes = {lesson["lesson_code"] for lesson in textbook(grade, series)["lessons"]}
    # Chỉ xét bài thuộc danh mục SGK; bài thử nghiệm do test admin tạo thì bỏ qua.
    lessons = [row for row in response.json() if row["lesson_code"] in book_codes]
    assert len(book_codes) == count and {row["lesson_code"] for row in lessons} == book_codes
    for row in lessons:
        assert "sections" not in row and row["section_count"] > 0
        detail = client.get(f"{API}/curriculum/{grade}/{series}/{row['lesson_code']}", headers=student.headers).json()
        assert detail["grade_level"] == grade and detail["series_code"] == series
        assert len(detail["sections"]) == row["section_count"]
        assert detail["page_end"] >= detail["page_start"] > 0
        for section in detail["sections"]:
            assert section["content_type"] in {"theory", "summary"}
            if section["id"] in allowed:
                assert sha(section["content"].encode("utf-8")) == allowed[section["id"]]
            else:  # ghi chú tóm tắt đã duyệt cho bài sách không có trong kho RAG
                assert section["id"] in notes.notes and section["content"] == notes.notes[section["id"]]["content"]
            assert set(section) == {"id", "title", "content", "content_type", "source_title", "page_start", "page_end"}


@pytest.mark.parametrize("grade,series", [(4, "CTST"), (4, "KNTT"), (5, "KNTT"), (5, "CTST")])
def test_be_ls_10_books_out_of_scope_are_empty(client, student, grade, series):
    assert client.get(f"{API}/curriculum?grade_level={grade}&series_code={series}", headers=student.headers).json() == []
    assert client.get(f"{API}/curriculum/{grade}/{series}/A1-B1", headers=student.headers).status_code == 404


def test_be_ls_11_textbook_document_and_pages(client, student):
    """PDF SGK gốc không có trong repo: backend báo rõ thiếu tệp, không lộ đường dẫn; trang ngoài bài thì 404."""
    from app.services.textbook_catalog import textbook
    lesson = next(l for l in textbook(3, "CD")["lessons"] if l["lesson_code"] == "A1-B1")
    base = f"{API}/curriculum/3/CD/A1-B1"
    document = client.get(f"{base}/document", headers=student.headers)
    page = client.get(f"{base}/pages/{lesson['page_start']}", headers=student.headers)
    if document.status_code == 200:  # máy có thư mục SGK gốc
        assert document.headers["content-type"] == "application/pdf"
        assert page.status_code == 200 and page.headers["content-type"] == "image/jpeg"
    else:
        assert document.status_code == 503
        assert document.json()["detail"]["code"] == "textbook_source_unavailable"
        assert "\\\\" not in document.text and ":/" not in document.text
    assert client.get(f"{base}/pages/{lesson['page_end'] + 50}", headers=student.headers).status_code == 404
    assert client.get(f"{API}/curriculum/3/CD/KHONG-CO/document", headers=student.headers).status_code == 404


def test_be_ls_12_textbook_pages_from_database_without_pdf(client, student, db):
    """Máy không có PDF SGK (vd. Render) vẫn hiện trang và PDF bài học từ ảnh đã chụp sẵn trong database."""
    import io

    from PIL import Image

    from app.services.source_images import page_key
    from app.services.textbook_catalog import source_bytes, textbook
    book = textbook(3, "CD")
    try:
        source_bytes(book)
        pytest.skip("Máy có PDF SGK gốc: backend đọc trực tiếp từ PDF")
    except Exception:
        pass
    lesson = next(l for l in book["lessons"] if l["lesson_code"] == "A1-B1")
    pages = {}
    for number in range(lesson["page_start"], lesson["page_end"] + 1):
        buffer = io.BytesIO()
        Image.new("RGB", (40, 56), (number * 10 % 255, 90, 160)).save(buffer, "JPEG")
        pages[number] = buffer.getvalue()
        db.execute("INSERT INTO public.source_images(key, media_type, data) VALUES (%s, 'image/jpeg', %s) "
                   "ON CONFLICT (key) DO NOTHING",
                   (page_key(book["sha256"], number + book["pdf_page_offset"] - 1), pages[number]))
    base = f"{API}/curriculum/3/CD/A1-B1"
    page = client.get(f"{base}/pages/{lesson['page_start']}", headers=student.headers)
    assert page.status_code == 200 and page.headers["content-type"] == "image/jpeg"
    assert page.content == pages[lesson["page_start"]]
    document = client.get(f"{base}/document", headers=student.headers)
    assert document.status_code == 200 and document.headers["content-type"] == "application/pdf"
    assert document.content.startswith(b"%PDF") and document.content.count(b"/Type /Page\n") + document.content.count(b"/Type /Page ") >= 1
    # Trang chưa chụp sẵn vẫn báo thiếu PDF như trước; trang ngoài bài vẫn 404.
    other = next(l for l in book["lessons"] if l["lesson_code"] != "A1-B1")
    missing = client.get(f"{API}/curriculum/3/CD/{other['lesson_code']}/pages/{other['page_start']}", headers=student.headers)
    assert missing.status_code == 503 and missing.json()["detail"]["code"] == "textbook_source_unavailable"
    assert client.get(f"{base}/pages/{lesson['page_end'] + 50}", headers=student.headers).status_code == 404
