"""Quản trị: phân quyền, chủ đề, bài học, câu hỏi luyện tập, học sinh, câu hỏi vở bài tập (BE-AD-*)."""
import uuid

import pytest

from support.fixtures import API, PASSWORD, login

ADMIN = f"{API}/admin"


def code(prefix="T"):
    return f"{prefix}{uuid.uuid4().hex[:6].upper()}"


@pytest.fixture
def edition(client, admin):
    topics = client.get(f"{ADMIN}/topics", headers=admin.headers).json()
    return next(t["textbook_edition_id"] for t in topics if t["grade_level"] == 3 and t["series_code"] == "CD")


@pytest.fixture
def topic(client, admin, edition):
    response = client.post(f"{ADMIN}/topics", headers=admin.headers,
                           json={"textbook_edition_id": edition, "code": code("Z"), "title": "Chủ đề thử nghiệm"})
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def lesson(client, admin, topic):
    response = client.post(f"{ADMIN}/lessons", headers=admin.headers, json={
        "curriculum_topic_id": topic["id"], "code": code("ZB"), "title": "Bài thử nghiệm",
        "content_md": "# Nội dung\nMáy tính có bàn phím."})
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def unit(db):
    return str(db.value("SELECT id FROM public.knowledge_units WHERE code='G3_A_04'"))


def exercise_body(lesson_id, unit_id=None):
    return {"lesson_id": lesson_id, "question_type": "multiple_choice", "response_mode": "single_choice",
            "cognitive_level": "recognition", "prompt_text": "Bộ phận nào dùng để gõ chữ?",
            "question_payload": {"options": [{"id": "A", "text": "Chuột"}, {"id": "B", "text": "Bàn phím"}]},
            "answer_key": {"kind": "single_choice", "option_id": "B"},
            "explanation": "Bàn phím dùng để gõ chữ.", "primary_knowledge_unit_id": unit_id}


def test_be_ad_01_student_cannot_use_admin_api(client, student, edition):
    checks = [("GET", "/topics", None), ("GET", "/lessons", None), ("GET", "/students", None),
              ("GET", "/workbook/questions", None),
              ("POST", "/topics", {"textbook_edition_id": edition, "code": "X1", "title": "Hack"})]
    for method, path, body in checks:
        response = client.request(method, ADMIN + path, headers=student.headers, json=body)
        assert response.status_code == 403, (method, path)
    assert client.get(f"{ADMIN}/topics").status_code == 401


def test_be_ad_02_create_update_hide_topic(client, admin, topic):
    response = client.patch(f"{ADMIN}/topics/{topic['id']}", headers=admin.headers, json={"title": "Đã đổi tên"})
    assert response.status_code == 200 and response.json()["title"] == "Đã đổi tên"
    assert client.delete(f"{ADMIN}/topics/{topic['id']}", headers=admin.headers).status_code == 204
    hidden = next(t for t in client.get(f"{ADMIN}/topics", headers=admin.headers).json() if t["id"] == topic["id"])
    assert hidden["is_active"] is False  # xóa = ẩn, không mất dữ liệu


def test_be_ad_03_topic_validation(client, admin, edition):
    bad = [{"textbook_edition_id": edition, "code": "có dấu", "title": "X"},
           {"textbook_edition_id": edition, "code": "OK1", "title": ""},
           {"textbook_edition_id": edition, "code": "OK1", "title": "X", "extra": 1}]
    for body in bad:
        assert client.post(f"{ADMIN}/topics", headers=admin.headers, json=body).status_code == 422, body


def test_be_ad_04_duplicate_topic_code_is_rejected(client, admin, edition, topic):
    response = client.post(f"{ADMIN}/topics", headers=admin.headers,
                           json={"textbook_edition_id": edition, "code": topic["code"], "title": "Trùng"})
    assert response.status_code == 409


def test_be_ad_05_create_and_update_lesson(client, admin, lesson):
    response = client.patch(f"{ADMIN}/lessons/{lesson['id']}", headers=admin.headers,
                            json={"title": "Bài đã sửa", "content_md": "Nội dung mới"})
    assert response.status_code == 200, response.text
    assert response.json()["title"] == "Bài đã sửa"
    listed = {l["id"]: l for l in client.get(f"{ADMIN}/lessons?grade_level=3", headers=admin.headers).json()}
    assert listed[lesson["id"]]["content_md"] == "Nội dung mới"


def test_be_ad_06_hidden_lesson_disappears_for_students(client, admin, student, lesson):
    assert client.get(f"{API}/lessons/{lesson['id']}", headers=student.headers).status_code == 200
    assert client.delete(f"{ADMIN}/lessons/{lesson['id']}", headers=admin.headers).status_code == 204
    assert client.get(f"{API}/lessons/{lesson['id']}", headers=student.headers).status_code == 404


def test_be_ad_06b_restore_hidden_lesson(client, admin, student, lesson):
    """Nút "Khôi phục" gửi PATCH {is_active: true}: bài hiện lại cho học sinh, nội dung giữ nguyên."""
    assert client.delete(f"{ADMIN}/lessons/{lesson['id']}", headers=admin.headers).status_code == 204
    response = client.patch(f"{ADMIN}/lessons/{lesson['id']}", headers=admin.headers, json={"is_active": True})
    assert response.status_code == 200, response.text
    assert response.json()["is_active"] is True
    assert response.json()["title"] == lesson["title"] and response.json()["content_md"] == lesson["content_md"]
    assert client.get(f"{API}/lessons/{lesson['id']}", headers=student.headers).status_code == 200


def test_be_ad_07_update_unknown_record_is_404(client, admin):
    response = client.patch(f"{ADMIN}/lessons/{uuid.uuid4()}", headers=admin.headers, json={"title": "X"})
    assert response.status_code == 404


def test_be_ad_08_create_exercise_starts_as_draft(client, admin, lesson, unit):
    response = client.post(f"{ADMIN}/exercises", headers=admin.headers, json=exercise_body(lesson["id"], unit))
    assert response.status_code == 201, response.text
    exercise = response.json()
    assert exercise["review_status"] == "draft"
    listed = client.get(f"{ADMIN}/lessons/{lesson['id']}/exercises", headers=admin.headers).json()
    assert exercise["id"] in {e["id"] for e in listed}


def test_be_ad_09_approve_needs_knowledge_unit_and_three_hints(client, admin, lesson, unit):
    exercise = client.post(f"{ADMIN}/exercises", headers=admin.headers, json=exercise_body(lesson["id"], unit)).json()
    url = f"{ADMIN}/exercises/{exercise['id']}"
    # Chưa có 3 gợi ý → không duyệt được.
    assert client.patch(url, headers=admin.headers, json={"review_status": "approved"}).status_code in (409, 422)
    assert client.put(f"{url}/hints", headers=admin.headers, json={"hints": ["Gợi ý 1", "Gợi ý 2"]}).status_code == 422
    response = client.put(f"{url}/hints", headers=admin.headers, json={"hints": ["Gợi ý 1", "Gợi ý 2", "Gợi ý 3"]})
    assert response.status_code == 200, response.text
    response = client.patch(url, headers=admin.headers, json={"review_status": "approved"})
    assert response.status_code == 200, response.text
    assert response.json()["review_status"] == "approved"


def test_be_ad_09b_approve_needs_explanation(client, admin, lesson, unit):
    """Tí Bot bỏ qua câu không có giải thích → không cho duyệt, kẻo admin tưởng câu đã luyện được."""
    body = {**exercise_body(lesson["id"], unit), "explanation": "   "}
    exercise = client.post(f"{ADMIN}/exercises", headers=admin.headers, json=body).json()
    url = f"{ADMIN}/exercises/{exercise['id']}"
    assert client.put(f"{url}/hints", headers=admin.headers, json={"hints": ["1", "2", "3"]}).status_code == 200
    response = client.patch(url, headers=admin.headers, json={"review_status": "approved"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "exercise_explanation_missing"


def test_be_ad_09c_read_saved_hints(client, admin, student, lesson, unit):
    """Form Sửa câu hỏi đọc lại 3 gợi ý đã lưu, đúng thứ tự cấp 1→3; chỉ admin được đọc."""
    exercise = client.post(f"{ADMIN}/exercises", headers=admin.headers, json=exercise_body(lesson["id"], unit)).json()
    url = f"{ADMIN}/exercises/{exercise['id']}/hints"
    assert client.get(url, headers=admin.headers).json()["hints"] == []
    client.put(url, headers=admin.headers, json={"hints": ["Nhẹ", "Rõ hơn", "Gần đáp án"]})
    response = client.get(url, headers=admin.headers)
    assert response.status_code == 200, response.text
    assert response.json()["hints"] == ["Nhẹ", "Rõ hơn", "Gần đáp án"]
    assert client.get(url, headers=student.headers).status_code == 403
    assert client.get(f"{ADMIN}/exercises/{uuid.uuid4()}/hints", headers=admin.headers).status_code == 404


def test_be_ad_09d_admin_lesson_workbook_is_empty_not_404(client, admin, student, lesson):
    """Bài admin tự thêm (không có trong sách gốc) chưa có câu vở bài tập → danh sách rỗng, không báo 'Không tìm thấy bài học'."""
    url = f"{API}/workbook/lessons/3/CD/{lesson['code']}"
    response = client.get(url, headers=student.headers)
    assert response.status_code == 200, response.text
    assert response.json() == []
    detail = client.get(f"{API}/curriculum/3/CD/{lesson['code']}").json()
    assert detail["workbook_question_count"] == 0


def test_be_ad_10_editing_approved_exercise_returns_to_draft(client, admin, lesson, unit):
    exercise = client.post(f"{ADMIN}/exercises", headers=admin.headers, json=exercise_body(lesson["id"], unit)).json()
    url = f"{ADMIN}/exercises/{exercise['id']}"
    client.put(f"{url}/hints", headers=admin.headers, json={"hints": ["1", "2", "3"]})
    assert client.patch(url, headers=admin.headers, json={"review_status": "approved"}).status_code == 200
    response = client.patch(url, headers=admin.headers, json={"prompt_text": "Đề đã sửa"})
    assert response.status_code == 200, response.text
    assert response.json()["review_status"] == "draft"


def test_be_ad_11_delete_exercise(client, admin, lesson, unit):
    exercise = client.post(f"{ADMIN}/exercises", headers=admin.headers, json=exercise_body(lesson["id"], unit)).json()
    assert client.delete(f"{ADMIN}/exercises/{exercise['id']}", headers=admin.headers).status_code == 204
    listed = client.get(f"{ADMIN}/lessons/{lesson['id']}/exercises", headers=admin.headers).json()
    assert all(e["id"] != exercise["id"] or e["is_active"] is False for e in listed)


def test_be_ad_12_invalid_exercise_payload(client, admin, lesson):
    body = exercise_body(lesson["id"])
    body["question_type"] = "khong_ton_tai"
    assert client.post(f"{ADMIN}/exercises", headers=admin.headers, json=body).status_code == 422


def test_be_ad_13_list_students_without_private_fields(client, admin, student):
    students = client.get(f"{ADMIN}/students", headers=admin.headers).json()
    row = next(s for s in students if s["id"] == student.id)
    assert row["email"] == student["email"]
    assert not {"pin_hash", "password", "recovery_code_hash"} & set(row)


def test_be_ad_14_disable_and_enable_student(client, admin, student):
    response = client.patch(f"{ADMIN}/students/{student.id}", headers=admin.headers, json={"is_active": False})
    assert response.status_code == 200, response.text
    assert response.json() == {"id": str(student.id), "is_active": False}
    assert login(client, student["email"]).status_code == 401
    client.patch(f"{ADMIN}/students/{student.id}", headers=admin.headers, json={"is_active": True})
    assert login(client, student["email"]).status_code == 200


def test_be_ad_15_reset_student_password(client, admin, student):
    response = client.post(f"{ADMIN}/students/{student.id}/reset-password", headers=admin.headers,
                           json={"new_password": "MatKhauMoi123!"})
    assert response.status_code == 204, response.text
    assert login(client, student["email"]).status_code == 401
    assert login(client, student["email"], "MatKhauMoi123!").status_code == 200
    assert client.get(f"{API}/auth/me", headers=student.headers).status_code == 401  # token cũ bị thu hồi


def test_be_ad_16_reset_password_validation(client, admin, student):
    response = client.post(f"{ADMIN}/students/{student.id}/reset-password", headers=admin.headers,
                           json={"new_password": "1234567"})
    assert response.status_code == 422
    assert login(client, student["email"], PASSWORD).status_code == 200


def test_be_ad_17_workbook_question_crud(client, db, admin):
    a1b1 = str(db.value("SELECT id FROM public.lessons WHERE code='A1-B1'"))
    body = exercise_body(a1b1)
    body.pop("primary_knowledge_unit_id")
    created = client.post(f"{ADMIN}/workbook/questions", headers=admin.headers, json=body)
    assert created.status_code == 201, created.text
    qid = created.json()["id"]
    listed = {q["id"]: q for q in client.get(f"{ADMIN}/workbook/questions", headers=admin.headers).json()}
    assert listed[qid]["manual"] is True and listed[qid]["graded"] is True
    updated = client.patch(f"{ADMIN}/workbook/questions/{qid}", headers=admin.headers, json={"prompt_text": "Đề mới"})
    assert updated.status_code == 200, updated.text
    assert client.delete(f"{ADMIN}/workbook/questions/{qid}", headers=admin.headers).status_code == 204
    assert qid not in {q["id"] for q in client.get(f"{ADMIN}/workbook/questions", headers=admin.headers).json()}


def test_be_ad_18_workbook_question_needs_explanation(client, db, admin):
    a1b1 = str(db.value("SELECT id FROM public.lessons WHERE code='A1-B1'"))
    body = exercise_body(a1b1)
    body.pop("primary_knowledge_unit_id")
    body["explanation"] = None
    response = client.post(f"{ADMIN}/workbook/questions", headers=admin.headers, json=body)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "workbook_question_invalid"


def test_be_ad_19_map_workbook_question_to_knowledge(client, db, admin, unit):
    a1b1 = str(db.value("SELECT id FROM public.lessons WHERE code='A1-B1'"))
    body = exercise_body(a1b1)
    body.pop("primary_knowledge_unit_id")
    qid = client.post(f"{ADMIN}/workbook/questions", headers=admin.headers, json=body).json()["id"]
    url = f"{ADMIN}/workbook/questions/{qid}/knowledge"
    assert client.put(url, headers=admin.headers, json={"knowledge_unit_id": unit}).status_code == 422  # thiếu xác nhận
    response = client.put(url, headers=admin.headers, json={"knowledge_unit_id": unit, "confirmed": True})
    assert response.status_code == 200, response.text
    listed = {q["id"]: q for q in client.get(f"{ADMIN}/workbook/questions", headers=admin.headers).json()}
    assert listed[qid]["knowledge_unit_id"] == unit
    assert client.delete(url, headers=admin.headers).status_code == 204
    client.delete(f"{ADMIN}/workbook/questions/{qid}", headers=admin.headers)


def test_be_ad_20_create_knowledge_concept_and_unit(client, admin):
    concept = client.post(f"{ADMIN}/knowledge-concepts", headers=admin.headers,
                          json={"code": code("KC"), "name": "Khái niệm thử"})
    assert concept.status_code == 201, concept.text
    unit = client.post(f"{ADMIN}/knowledge-units", headers=admin.headers, json={
        "code": code("KU"), "grade_level": 3, "domain_code": "A", "concept_id": concept.json()["id"],
        "title": "Đơn vị thử", "learning_objective": "Biết dùng chuột."})
    assert unit.status_code == 201, unit.text
    units = client.get(f"{ADMIN}/knowledge-units?grade=3", headers=admin.headers).json()
    assert unit.json()["id"] in {u["id"] for u in units}


def png_base64(width=4, height=3):
    import base64
    import io

    from PIL import Image
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), "red").save(buffer, "PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def test_be_ad_21_list_knowledge_concepts(client, admin, student):
    created = client.post(f"{ADMIN}/knowledge-concepts", headers=admin.headers,
                          json={"code": code("KC"), "name": "Khái niệm để liệt kê"}).json()
    listed = client.get(f"{ADMIN}/knowledge-concepts", headers=admin.headers)
    assert listed.status_code == 200
    assert created["id"] in {c["id"] for c in listed.json()}
    assert set(listed.json()[0]) == {"id", "code", "name"}
    assert client.get(f"{ADMIN}/knowledge-concepts", headers=student.headers).status_code == 403


def test_be_ad_22_upload_cover_image_and_show_on_lesson(client, admin, student, lesson):
    upload = client.post(f"{ADMIN}/uploads", headers=admin.headers, json={"data_base64": png_base64()})
    assert upload.status_code == 201, upload.text
    path, url = upload.json()["path"], upload.json()["url"]
    image = client.get(url)
    assert image.status_code == 200 and image.headers["content-type"] == "image/png"
    assert image.headers["X-Content-Type-Options"] == "nosniff"
    assert client.patch(f"{ADMIN}/lessons/{lesson['id']}", headers=admin.headers,
                        json={"cover_image_path": path}).status_code == 200
    assert client.post(f"{ADMIN}/uploads", headers=student.headers, json={"data_base64": png_base64()}).status_code == 403


def test_be_ad_23_upload_rejects_bad_images(client, admin):
    for data in ("khong-phai-base64!!", "aGVsbG8=", png_base64(5000, 1)):
        response = client.post(f"{ADMIN}/uploads", headers=admin.headers, json={"data_base64": data})
        assert response.status_code == 422, data[:20]
        assert response.json()["detail"]["code"] == "lesson_image_invalid"
    for name in ("../../backend/.env", "abc.png", f"{uuid.uuid4()}.exe", f"{uuid.uuid4()}.png"):
        assert client.get(f"{API}/curriculum/images/{name}").status_code == 404, name


def test_be_ad_24_edit_hide_restore_source_workbook_question(client, admin, student, all_books):
    """Admin sửa đề câu VBT gốc, ẩn rồi khôi phục; học sinh thấy đúng thay đổi; đáp án gốc không đổi."""
    questions = client.get(f"{ADMIN}/workbook/questions", headers=admin.headers).json()
    target = next(q for q in questions if not q["manual"] and q["graded"]
                  and (q["grade_level"], q["series_code"], q["lesson_code"]) == (3, "KNTT", "B2"))
    url = f"{ADMIN}/workbook/source-questions/{target['id']}"
    lesson_url = f"{API}/workbook/lessons/3/KNTT/B2"
    original = client.get(url, headers=admin.headers)
    assert original.status_code == 200
    source = original.json()
    assert source["rule"] and source["prompt_text"]
    try:
        edited = client.patch(url, headers=admin.headers, json={
            "prompt_text": "Đề đã được giáo viên sửa.", "rule": source["rule"], "solution_text": source["solution_text"]})
        assert edited.status_code == 200, edited.text
        shown = next(q for q in client.get(lesson_url, headers=student.headers).json() if q["id"] == target["id"])
        assert shown["prompt"] == "Đề đã được giáo viên sửa." and shown["revision"] != target["revision"]
        bad = client.patch(url, headers=admin.headers, json={"prompt_text": "X", "rule": None, "solution_text": None})
        assert bad.status_code == 422  # câu tự chấm không được bỏ đáp án
        assert client.delete(url, headers=admin.headers).status_code == 204
        assert target["id"] not in {q["id"] for q in client.get(lesson_url, headers=student.headers).json()}
    finally:  # khôi phục câu gốc cho các test khác
        restored = client.patch(url, headers=admin.headers, json={
            "prompt_text": source["prompt_text"], "rule": source["rule"], "solution_text": source["solution_text"]})
        assert restored.status_code == 200, restored.text
    assert target["id"] in {q["id"] for q in client.get(lesson_url, headers=student.headers).json()}
    assert client.get(f"{ADMIN}/workbook/source-questions/{uuid.uuid4()}", headers=admin.headers).status_code == 404
    assert client.get(url, headers=student.headers).status_code == 403


def test_be_ad_25_uploaded_image_is_stored_in_database(client, admin, db):
    """Ảnh lưu trong database nên mọi máy chạy backend (và Render) đều thấy, không phụ thuộc ổ đĩa."""
    upload = client.post(f"{ADMIN}/uploads", headers=admin.headers, json={"data_base64": png_base64()})
    assert upload.status_code == 201, upload.text
    name = upload.json()["path"].split("/")[-1]
    assert db.value("SELECT content_type FROM public.lesson_images WHERE name=%s", (name,)) == "image/png"
    stored = bytes(db.value("SELECT data FROM public.lesson_images WHERE name=%s", (name,)))
    assert client.get(upload.json()["url"]).content == stored


# ---------- Mã và thứ tự hiển thị (danh sách kiểm tra lỗi 16/12/2026) ----------

def make_lesson(client, admin, topic_id, lesson_code, **extra):
    return client.post(f"{ADMIN}/lessons", headers=admin.headers, json={
        "curriculum_topic_id": topic_id, "code": lesson_code, "title": f"Bài {lesson_code}", **extra})


def order_of(client, admin, topic_id):
    rows = [l for l in client.get(f"{ADMIN}/lessons?grade_level=3", headers=admin.headers).json()
            if l["curriculum_topic_id"] == topic_id]
    return [l["code"] for l in sorted(rows, key=lambda l: l["sort_order"])], sorted(l["sort_order"] for l in rows)


def test_be_ad_26_lesson_order_is_unique_insert_and_move(client, admin, student, topic):
    names = [code("ZO") for _ in range(4)]
    for name in names[:3]:
        assert make_lesson(client, admin, topic["id"], name).status_code == 201
    assert order_of(client, admin, topic["id"]) == (names[:3], [1, 2, 3])
    # Nhập số đã có: bài mới chèn vào vị trí 2, các bài sau lùi xuống.
    inserted = make_lesson(client, admin, topic["id"], names[3], sort_order=2)
    assert inserted.status_code == 201 and inserted.json()["sort_order"] == 2
    assert order_of(client, admin, topic["id"]) == ([names[0], names[3], names[1], names[2]], [1, 2, 3, 4])
    ids = {l["code"]: l["id"] for l in client.get(f"{ADMIN}/lessons?grade_level=3", headers=admin.headers).json()}
    moved = client.patch(f"{ADMIN}/lessons/{ids[names[2]]}", headers=admin.headers, json={"sort_order": 1})
    assert moved.status_code == 200 and moved.json()["sort_order"] == 1
    assert order_of(client, admin, topic["id"])[0] == [names[2], names[0], names[3], names[1]]
    # ↑ bỏ qua bài đã ẩn: đổi chỗ với bài đang hiện gần nhất.
    assert client.delete(f"{ADMIN}/lessons/{ids[names[0]]}", headers=admin.headers).status_code == 204
    up = client.post(f"{ADMIN}/lessons/{ids[names[3]]}/move", headers=admin.headers, json={"direction": "up"})
    assert up.status_code == 200, up.text
    assert order_of(client, admin, topic["id"]) == ([names[3], names[2], names[0], names[1]], [1, 2, 3, 4])
    top = client.post(f"{ADMIN}/lessons/{ids[names[3]]}/move", headers=admin.headers, json={"direction": "up"})
    assert top.status_code == 200 and top.json()["sort_order"] == 1  # đã ở đầu: giữ nguyên
    # Học sinh thấy đúng thứ tự admin đặt.
    shown = [l["code"] for l in client.get(f"{API}/lessons?grade_level=3&series_code=CD", headers=student.headers).json()
             if l["code"] in names]
    assert shown == [names[3], names[2], names[1]]
    assert client.post(f"{ADMIN}/lessons/{ids[names[3]]}/move", headers=student.headers,
                       json={"direction": "down"}).status_code == 403
    assert client.post(f"{ADMIN}/lessons/{ids[names[3]]}/move", headers=admin.headers,
                       json={"direction": "left"}).status_code == 422


def test_be_ad_27_topic_order_is_unique(client, admin, edition):
    first = client.post(f"{ADMIN}/topics", headers=admin.headers, json={
        "textbook_edition_id": edition, "code": code("Z"), "title": "Đầu tiên", "sort_order": 1})
    assert first.status_code == 201 and first.json()["sort_order"] == 1
    last = client.post(f"{ADMIN}/topics", headers=admin.headers, json={
        "textbook_edition_id": edition, "code": code("Z"), "title": "Cuối cùng"})
    orders = sorted(t["sort_order"] for t in client.get(f"{ADMIN}/topics", headers=admin.headers).json()
                    if t["textbook_edition_id"] == edition)
    assert orders == list(range(1, len(orders) + 1))  # không trùng, không hở
    assert last.json()["sort_order"] == len(orders)
    down = client.post(f"{ADMIN}/topics/{first.json()['id']}/move", headers=admin.headers, json={"direction": "down"})
    assert down.status_code == 200 and down.json()["sort_order"] == 2
    renamed = client.patch(f"{ADMIN}/topics/{first.json()['id']}", headers=admin.headers, json={"title": "Đổi tên"})
    assert renamed.status_code == 200 and renamed.json()["sort_order"] == 2  # đổi tên không xê dịch


def test_be_ad_28_codes_unique_in_whole_book(client, admin, edition, topic, lesson):
    other = client.post(f"{ADMIN}/topics", headers=admin.headers, json={
        "textbook_edition_id": edition, "code": code("Z"), "title": "Chủ đề khác"}).json()
    # Cùng mã bài ở chủ đề khác của cùng bộ sách (kể cả khác hoa thường) bị chặn, kèm tên bài đã dùng.
    duplicate = make_lesson(client, admin, other["id"], lesson["code"].lower())
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"]["code"] == "lesson_exists"
    assert "Bài thử nghiệm" in duplicate.json()["detail"]["message"]
    assert make_lesson(client, admin, other["id"], "A1-B1").status_code == 409  # bài có sẵn của sách
    same_topic = client.post(f"{ADMIN}/topics", headers=admin.headers, json={
        "textbook_edition_id": edition, "code": topic["code"].lower(), "title": "Trùng mã"})
    assert same_topic.status_code == 409 and "Chủ đề thử nghiệm" in same_topic.json()["detail"]["message"]


def test_be_ad_29_source_question_solution_and_ai_draft(client, admin, student, monkeypatch):
    from app.services import workbook_ai
    questions = client.get(f"{ADMIN}/workbook/questions", headers=admin.headers).json()
    target = next(q for q in questions if not q["manual"] and not q["graded"])
    detail = client.get(f"{ADMIN}/workbook/source-questions/{target['id']}", headers=admin.headers).json()
    assert isinstance(detail["solution_images"], list) and detail["ai_available"] is False
    url = f"{ADMIN}/workbook/source-questions/{target['id']}/ai-solution"
    assert client.post(url, headers=student.headers).status_code == 403
    off = client.post(url, headers=admin.headers)  # chưa cấu hình AI
    assert off.status_code == 503 and off.json()["detail"]["code"] == "ai_solution_unavailable"
    monkeypatch.setattr(workbook_ai, "_image", lambda catalog, image: b"png")
    monkeypatch.setattr(workbook_ai, "call_model",
                        lambda *args: '{"solution_text": "- Máy in, loa, tai nghe không phải lúc nào cũng có."}')
    draft = client.post(url, headers=admin.headers)
    assert draft.status_code == 200 and draft.json()["solution_text"].startswith("- Máy in")
    # Nháp chưa lưu: câu hỏi chưa đổi.
    assert client.get(f"{ADMIN}/workbook/source-questions/{target['id']}", headers=admin.headers).json()["revision"] == detail["revision"]
