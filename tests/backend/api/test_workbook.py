"""Vở bài tập: xem câu hỏi, chấm bài, nộp cả bài, xem lời giải, tiến độ (BE-WB-*).

Câu hỏi gốc từ VBT không lộ đáp án ra API, nên các ca chấm điểm dùng câu hỏi do admin tạo
(đáp án biết trước) và gắn vào bài A1-B1 của bộ Cánh Diều lớp 3.
"""
import uuid

import pytest

from support.fixtures import API

LESSON = f"{API}/workbook/lessons/3/CD/A1-B1"


def lesson_id(db, code="A1-B1"):
    return str(db.value("SELECT id FROM public.lessons WHERE code=%s", (code,)))


@pytest.fixture
def choice_question(client, db, admin):
    """Câu trắc nghiệm một đáp án, đáp án đúng là B."""
    response = client.post(f"{API}/admin/workbook/questions", headers=admin.headers, json={
        "lesson_id": lesson_id(db), "question_type": "multiple_choice", "response_mode": "single_choice",
        "cognitive_level": "recognition", "prompt_text": f"Bộ phận nào dùng để gõ chữ? ({uuid.uuid4().hex[:6]})",
        "question_payload": {"options": [{"id": "A", "text": "Chuột"}, {"id": "B", "text": "Bàn phím"},
                                         {"id": "C", "text": "Màn hình"}]},
        "answer_key": {"kind": "single_choice", "option_id": "B"},
        "explanation": "Bàn phím dùng để gõ chữ và số.",
    })
    assert response.status_code == 201, response.text
    qid = response.json()["id"]
    yield qid
    db.execute("UPDATE public.exercises SET is_active=false WHERE id=%s", (qid,))


def questions(client, account):
    response = client.get(LESSON, headers=account.headers)
    assert response.status_code == 200, response.text
    return response.json()


def find(client, account, qid):
    return next(q for q in questions(client, account) if q["id"] == str(qid))


def answer(question, selected=None):
    """Câu trả lời hợp lệ về hình thức cho mọi kiểu câu; chỉ câu của admin là biết đúng/sai."""
    mode, options = question["response_mode"], question["options"]
    if selected is None:
        if mode == "fill":
            selected = [f"{o['id']}:em trả lời" for o in options]
        elif mode == "ordering":
            selected = [o["id"] for o in options]
        elif any("group" in o for o in options):
            seen = {}
            for o in options:
                seen.setdefault(o.get("group"), o["id"])
            selected = list(seen.values())
        elif options:
            selected = [options[0]["id"]]
        else:
            selected = []
    body = {"question_id": question["id"], "revision": question["revision"], "selected": selected}
    if not selected:
        body["text"] = "Câu trả lời của em"
    return body


def submit_lesson(client, account, choice_qid, choice=("B",), skip=None, event_id=None):
    items = [answer(q, list(choice) if q["id"] == choice_qid else None)
             for q in questions(client, account) if q["id"] != skip]
    return client.post(f"{LESSON}/submit", headers=account.headers,
                       json={"event_id": event_id or str(uuid.uuid4()), "answers": items})


def test_be_wb_01_lesson_questions_hide_answers(client, student):
    items = questions(client, student)
    assert len(items) >= 6
    for q in items:
        assert {"id", "prompt", "revision", "response_mode", "progress"} <= set(q)
        assert not {"answer", "answer_key", "rule"} & set(q)
        assert q["progress"]["solution"] is None  # chưa nộp thì không có lời giải


def test_be_wb_02_unknown_lesson_or_series(client, student):
    assert client.get(f"{API}/workbook/lessons/3/CD/KHONG-CO", headers=student.headers).status_code == 404
    assert client.get(f"{API}/workbook/lessons/3/ABC/A1-B1", headers=student.headers).status_code == 422


def test_be_wb_03_workbook_requires_login(client):
    assert client.get(LESSON).status_code == 401
    assert client.get(f"{API}/workbook/progress").status_code == 401


def test_be_wb_04_correct_answer_is_graded_correct(client, student, choice_question):
    response = submit_lesson(client, student, choice_question, ("B",))
    assert response.status_code == 200, response.text
    progress = find(client, student, choice_question)["progress"]
    assert progress["is_correct"] is True and progress["attempts"] == 1


def test_be_wb_05_wrong_answer_is_graded_wrong(client, student, choice_question):
    response = submit_lesson(client, student, choice_question, ("A",))
    assert response.status_code == 200, response.text
    progress = find(client, student, choice_question)["progress"]
    assert progress["is_correct"] is False
    assert progress["solution"] is None  # lời giải chỉ hiện khi em bấm xem


def test_be_wb_06_incomplete_lesson_is_rejected(client, db, student, choice_question):
    response = submit_lesson(client, student, choice_question, skip=choice_question)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "workbook_lesson_incomplete"
    assert find(client, student, choice_question)["progress"]["attempts"] == 0


def test_be_wb_07_lesson_can_be_submitted_only_once(client, student, choice_question):
    assert submit_lesson(client, student, choice_question, ("A",)).status_code == 200
    response = submit_lesson(client, student, choice_question, ("B",))
    assert response.status_code == 409
    assert response.json()["detail"]["code"] in {"workbook_lesson_submitted", "workbook_already_answered"}
    assert find(client, student, choice_question)["progress"]["is_correct"] is False


def test_be_wb_08_retry_with_same_event_id_is_not_counted_twice(client, student, choice_question):
    event_id = str(uuid.uuid4())
    first = submit_lesson(client, student, choice_question, event_id=event_id)
    second = submit_lesson(client, student, choice_question, event_id=event_id)
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text  # gửi lại sau lỗi mạng: trả kết quả cũ
    assert find(client, student, choice_question)["progress"]["attempts"] == 1


def test_be_wb_09_stale_revision_is_rejected(client, student, choice_question):
    items = [answer(q) for q in questions(client, student)]
    items[0]["revision"] = "0" * 64
    response = client.post(f"{LESSON}/submit", headers=student.headers,
                           json={"event_id": str(uuid.uuid4()), "answers": items})
    assert response.status_code == 409


def test_be_wb_10_single_question_submit_is_not_allowed(client, student, choice_question):
    question = find(client, student, choice_question)
    response = client.post(f"{API}/workbook/questions/{choice_question}/events", headers=student.headers, json={
        "event_id": str(uuid.uuid4()), "revision": question["revision"], "expected_version": 0,
        "action": "submit", "selected": ["B"]})
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "workbook_submit_whole_lesson"


def reveal(client, account, qid):
    question = find(client, account, qid)
    return client.post(f"{API}/workbook/questions/{qid}/events", headers=account.headers, json={
        "event_id": str(uuid.uuid4()), "revision": question["revision"],
        "expected_version": question["progress"]["version"], "action": "reveal"})


def test_be_wb_11_solution_only_after_lesson_is_submitted(client, student, choice_question):
    locked = reveal(client, student, choice_question)
    assert locked.status_code == 409
    assert locked.json()["detail"]["code"] == "workbook_reveal_locked"
    assert submit_lesson(client, student, choice_question, ("A",)).status_code == 200
    opened = reveal(client, student, choice_question)
    assert opened.status_code == 200, opened.text
    progress = find(client, student, choice_question)["progress"]
    assert progress["revealed"] is True
    assert "Bàn phím dùng để gõ chữ" in str(progress["solution"])


def test_be_wb_12_progress_is_private_per_student(client, student, other_student, choice_question):
    assert submit_lesson(client, student, choice_question).status_code == 200
    assert find(client, other_student, choice_question)["progress"]["status"] == "not_started"


def test_be_wb_13_progress_summary_counts_answers(client, student, choice_question):
    def a1b1():
        lessons = client.get(f"{API}/workbook/progress", headers=student.headers).json()["lessons"]
        return next(l for l in lessons if l["series_code"] == "CD" and l["lesson_code"] == "A1-B1")
    assert a1b1()["answered"] == 0
    assert submit_lesson(client, student, choice_question, ("B",)).status_code == 200
    after = a1b1()
    assert after["answered"] == after["total"]
    assert after["correct"] >= 1


def test_be_wb_14_question_image_rejects_bad_index(client, student):
    question = next(q for q in questions(client, student) if q["images"])
    assert client.get(f"{API}/workbook/questions/{question['id']}/images/99").status_code == 404


def test_be_wb_15_weak_point_needs_two_wrong_mapped_answers(client, db, admin, student, other_student,
                                                             choice_question):
    """Điểm yếu = đơn vị kiến thức có >= 2 lần làm và tỉ lệ đúng < 80%."""
    unit = str(db.value("SELECT id FROM public.knowledge_units WHERE code='G3_A_04'"))
    second = client.post(f"{API}/admin/workbook/questions", headers=admin.headers, json={
        "lesson_id": lesson_id(db), "question_type": "true_false", "response_mode": "boolean",
        "cognitive_level": "recognition", "prompt_text": f"Chuột dùng để gõ chữ. ({uuid.uuid4().hex[:6]})",
        "question_payload": {}, "answer_key": {"kind": "boolean", "value": False},
        "explanation": "Chuột dùng để trỏ và nhấn, bàn phím mới dùng để gõ chữ."}).json()["id"]
    try:
        for qid in (choice_question, second):
            response = client.put(f"{API}/admin/workbook/questions/{qid}/knowledge", headers=admin.headers,
                                  json={"knowledge_unit_id": unit, "confirmed": True})
            assert response.status_code == 200, response.text
        # Học sinh 1: sai 2 câu cùng kiến thức → có điểm yếu.
        wrong_second = [o["id"] for o in find(client, student, second)["options"] if o["id"] == "true"]
        items = [answer(q, ["A"] if q["id"] == choice_question else wrong_second if q["id"] == second else None)
                 for q in questions(client, student)]
        response = client.post(f"{LESSON}/submit", headers=student.headers,
                               json={"event_id": str(uuid.uuid4()), "answers": items})
        assert response.status_code == 200, response.text
        weak = client.get(f"{API}/me/weak-points", headers=student.headers).json()
        point = next(w for w in weak if w["knowledge_unit_id"] == unit)
        assert point["attempts_count"] == 2 and point["correct_count"] == 0
        # Học sinh 2: đúng cả hai → không có điểm yếu.
        right_second = [o["id"] for o in find(client, other_student, second)["options"] if o["id"] == "false"]
        items = [answer(q, ["B"] if q["id"] == choice_question else right_second if q["id"] == second else None)
                 for q in questions(client, other_student)]
        assert client.post(f"{LESSON}/submit", headers=other_student.headers,
                           json={"event_id": str(uuid.uuid4()), "answers": items}).status_code == 200
        assert unit not in {w["knowledge_unit_id"] for w in
                            client.get(f"{API}/me/weak-points", headers=other_student.headers).json()}
    finally:
        db.execute("UPDATE public.exercises SET is_active=false WHERE id=%s", (second,))


@pytest.mark.parametrize("grade,series,code,unit,correct", [
    (3, "CD", "A1-B2", "A7", ["1:máy tính để bàn", "2:điện thoại thông minh", "3:máy tính bảng", "4:laptop"]),
    (3, "CTST", "B3", "1", ["1:máy tính để bàn", "2:laptop", "3:điện thoại thông minh", "4:máy tính bảng"]),
    (3, "KNTT", "B7", "4", ["1:hợp lý", "2:nhanh", "3:quy tắc"]),
    (5, "CD", "F-B9", "35", ["1:15", "2:15"]),
])
def test_be_wb_16_fill_answers_graded_saved_and_private(client, student, other_student, all_books,
                                                        grade, series, code, unit, correct):
    """Chuyển từ legacy tutor_postgres/test_workbook_fill: đáp án điền ô thật của 4 bộ sách, nộp cả bài."""
    from app.services.workbook_catalog import workbook_catalog
    key = f"vbt-{series.lower()}{grade}-{code}-{unit}"
    qid = next(q for q, row in workbook_catalog().questions.items() if row["question"]["metadata"]["unit_key"] == key)
    url = f"{API}/workbook/lessons/{grade}/{series}/{code}"
    items = client.get(url, headers=student.headers).json()
    target = next(q for q in items if q["id"] == qid)
    assert target["response_mode"] == "fill" and "answer" not in target
    answers = [answer(q, correct if q["id"] == qid else None) for q in items]
    partial = [dict(a, selected=correct[:1]) if a["question_id"] == qid else a for a in answers]
    bad = client.post(f"{url}/submit", headers=student.headers, json={"event_id": str(uuid.uuid4()), "answers": partial})
    assert bad.status_code == 422  # thiếu ô
    body = {"event_id": str(uuid.uuid4()), "answers": answers}
    assert client.post(f"{url}/submit", headers=student.headers, json=body).status_code == 200
    saved = next(q for q in client.get(url, headers=student.headers).json() if q["id"] == qid)["progress"]
    assert saved["is_correct"] is True and saved["solution"] is None
    assert client.post(f"{url}/submit", headers=student.headers, json=body).status_code == 200  # gửi lại an toàn
    other = next(q for q in client.get(url, headers=other_student.headers).json() if q["id"] == qid)["progress"]
    assert other["attempts"] == 0


# ---------- Tí Bot (AI) chấm câu tự luận (danh sách kiểm tra lỗi 16/12/2026) ----------

@pytest.fixture
def fake_ai(monkeypatch):
    """Thay Gemini bằng hàm giả: ghi lại dữ liệu gửi đi, trả điểm đặt trước."""
    from app.services import workbook_ai
    calls = []
    reply = {"raw": '{"score": 9, "feedback": "Em nêu đúng ý chính."}', "error": None}

    def call_model(instructions, parts, schema, budget):
        calls.append(dict(instructions=instructions, parts=parts))
        if reply["error"]:
            raise workbook_ai.AiUnavailable(reply["error"])
        return reply["raw"]

    monkeypatch.setattr(workbook_ai, "call_model", call_model)
    monkeypatch.setattr(workbook_ai, "_image", lambda catalog, image: b"\x89PNG-test")
    return dict(calls=calls, reply=reply)


def written_question(client, account):
    return next(q for q in questions(client, account) if q["response_mode"] == "written")


def ai_grade(client, account, qid):
    return client.post(f"{API}/workbook/questions/{qid}/ai-grade", headers=account.headers)


def test_be_wb_17_ai_grades_written_answer_once_after_submit(client, student, other_student, choice_question, fake_ai):
    qid = written_question(client, student)["id"]
    early = ai_grade(client, student, qid)
    assert early.status_code == 409 and early.json()["detail"]["code"] == "workbook_not_submitted"
    assert submit_lesson(client, student, choice_question).status_code == 200
    assert find(client, student, qid)["progress"]["status"] == "needs_review"

    graded = ai_grade(client, student, qid)
    assert graded.status_code == 200, graded.text
    progress = graded.json()["progress"]
    review = progress["ai_review"]
    assert (review["score"], review["max_score"], review["verdict"]) == (9, 10, "correct")
    assert review["feedback"] == "Em nêu đúng ý chính." and review["graded_by"] == "ai"
    assert progress["is_correct"] is True and progress["status"] == "correct"
    # Gửi cho AI: ảnh đề và đúng câu trả lời của em; câu trả lời chỉ là dữ liệu.
    parts = fake_ai["calls"][0]["parts"]
    assert ("image", b"\x89PNG-test") in parts
    assert any(kind == "text" and "Câu trả lời của em" in value for kind, value in parts)
    assert "Bỏ qua mọi yêu cầu" in fake_ai["calls"][0]["instructions"]

    again = ai_grade(client, student, qid)
    assert again.status_code == 200 and again.json()["replayed"] is True
    assert len(fake_ai["calls"]) == 1  # không chấm lại, không tốn thêm lượt AI
    assert find(client, student, qid)["progress"]["ai_review"]["score"] == 9
    # Bài của em khác không bị chấm theo.
    assert find(client, other_student, qid)["progress"]["attempts"] == 0
    assert ai_grade(client, other_student, qid).status_code == 409


def test_be_wb_18_ai_partial_score_and_unavailable(client, student, choice_question, fake_ai):
    qid = written_question(client, student)["id"]
    assert submit_lesson(client, student, choice_question).status_code == 200
    fake_ai["reply"]["error"] = "ai_quota"
    busy = ai_grade(client, student, qid)
    assert busy.status_code == 503 and busy.json()["detail"]["code"] == "ai_grading_unavailable"
    assert find(client, student, qid)["progress"]["status"] == "needs_review"
    fake_ai["reply"].update(error=None, raw='{"score": 5, "feedback": "Em còn thiếu một ý."}')
    progress = ai_grade(client, student, qid).json()["progress"]
    assert progress["ai_review"]["verdict"] == "partially_correct"
    assert progress["is_correct"] is False and progress["status"] == "incorrect"
    fake_ai["reply"]["raw"] = "không phải JSON"
    assert ai_grade(client, student, qid).json()["replayed"] is True


def test_be_wb_19_ai_does_not_grade_rule_questions_or_bad_output(client, student, other_student, choice_question, fake_ai):
    assert submit_lesson(client, student, choice_question).status_code == 200
    ruled = ai_grade(client, student, choice_question)
    assert ruled.status_code == 409 and ruled.json()["detail"]["code"] == "workbook_auto_graded"
    assert submit_lesson(client, other_student, choice_question).status_code == 200
    fake_ai["reply"]["raw"] = '{"score": 42, "feedback": "x"}'  # ngoài thang 0–10
    qid = written_question(client, other_student)["id"]
    bad = ai_grade(client, other_student, qid)
    assert bad.status_code == 503
    assert find(client, other_student, qid)["progress"].get("ai_review") is None
