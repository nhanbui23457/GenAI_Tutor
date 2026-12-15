"""Gia sư Tí Bot (/week6/sessions): hỏi đáp tự do, học bài, luyện tập (BE-TB-*).

Provider là "fake" (không gọi LLM thật). Nội dung câu trả lời không được kiểm tra,
chỉ kiểm tra hợp đồng API: trạng thái phiên, phiên bản, chống gửi trùng, quyền riêng tư.
"""
import uuid

import pytest

from support.fixtures import API

URL = f"{API}/week6/sessions"


def config(**context):
    body = {"contract_version": "week6.v1", "client_session_id": str(uuid.uuid4())}
    if context:
        body["context"] = context
    return body


def create(client, account, mode="free_chat", lesson=None, **context):
    body = {"mode": mode, "tutor_config": config(**context)}
    if lesson:
        body["current_lesson_id"] = lesson
    return client.post(URL, headers=account.headers, json=body)


def event(client, account, state, action, **fields):
    return client.post(f"{URL}/{state['session_id']}/events", headers=account.headers, json={
        "contract_version": "week6.v1", "client_event_id": fields.pop("client_event_id", str(uuid.uuid4())),
        "expected_state_version": fields.pop("version", state["state_version"]), "action": action, **fields})


@pytest.fixture
def a1b1(db):
    return str(db.value("SELECT id FROM public.lessons WHERE code='A1-B1'"))


def test_be_tb_01_create_free_chat(client, student):
    response = create(client, student)
    assert response.status_code == 201, response.text
    state = response.json()
    assert state["mode"] == "free_chat" and state["state_version"] == 0
    assert set(state["allowed_actions"]) == {"chat", "set_context"}


def test_be_tb_02_same_client_session_id_returns_same_session(client, student):
    body = {"mode": "free_chat", "tutor_config": config()}
    first = client.post(URL, headers=student.headers, json=body)
    second = client.post(URL, headers=student.headers, json=body)
    assert first.status_code == 201 and second.status_code == 200  # tạo lại sau lỗi mạng: không nhân đôi
    assert first.json()["session_id"] == second.json()["session_id"]


def test_be_tb_03_chat_saves_question_and_reply(client, student):
    state = create(client, student).json()
    response = event(client, student, state, "chat", content="Máy tính gồm những bộ phận nào?")
    assert response.status_code == 200, response.text
    roles = [m["role"] for m in response.json()["messages"]]
    assert roles == ["user", "assistant"]
    history = client.get(f"{URL}/{state['session_id']}/messages", headers=student.headers).json()
    assert [m["content"] for m in history if m["role"] == "user"] == ["Máy tính gồm những bộ phận nào?"]


def test_be_tb_04_retry_same_event_is_not_duplicated(client, student):
    state = create(client, student).json()
    event_id = str(uuid.uuid4())
    first = event(client, student, state, "chat", content="Xin chào", client_event_id=event_id)
    again = event(client, student, state, "chat", content="Xin chào", client_event_id=event_id)
    assert first.status_code == 200 and again.status_code == 200
    history = client.get(f"{URL}/{state['session_id']}/messages", headers=student.headers).json()
    assert len([m for m in history if m["role"] == "user"]) == 1


def test_be_tb_05_stale_state_version_is_rejected(client, student):
    state = create(client, student).json()
    assert event(client, student, state, "chat", content="Câu 1").status_code == 200
    response = event(client, student, state, "chat", content="Câu 2", version=0)
    assert response.status_code == 409


def test_be_tb_06_action_not_allowed_in_mode(client, student):
    state = create(client, student).json()
    response = event(client, student, state, "request_hint")
    assert response.status_code in (409, 422)


def test_be_tb_07_set_context_to_lesson(client, student):
    state = create(client, student).json()
    response = event(client, student, state, "set_context",
                     context={"grade_level": 3, "series_code": "CD", "lesson_code": "A1-B1"})
    assert response.status_code == 200, response.text
    detail = client.get(f"{URL}/{state['session_id']}", headers=student.headers).json()
    assert detail["context"]["grade_level"] == 3 and detail["context"]["series_code"] == "CD"
    assert detail["state_version"] > state["state_version"]


def test_be_tb_08_invalid_context_is_rejected(client, student):
    state = create(client, student).json()
    for context in ({"grade_level": 6}, {"grade_level": 3, "series_code": "XYZ"},
                    {"grade_level": 3, "series_code": "CD", "lesson_code": "KHONG-CO"}):
        response = event(client, student, state, "set_context", context=context)
        assert response.status_code == 422, context


def test_be_tb_09_lesson_mode_starts_with_learning_actions(client, student, a1b1):
    response = create(client, student, mode="lesson", lesson=a1b1)
    assert response.status_code == 201, response.text
    state = response.json()
    assert state["context"]["lesson_id"] == a1b1 and state["context_ready"] is True
    assert "explain_concept" in state["allowed_actions"]


def test_be_tb_10_lesson_explain_concept(client, student, a1b1):
    state = create(client, student, mode="lesson", lesson=a1b1).json()
    response = event(client, student, state, "explain_concept")
    assert response.status_code == 200, response.text
    assert any(m["role"] == "assistant" for m in response.json()["messages"])
    assert client.get(f"{URL}/{state['session_id']}", headers=student.headers).json()["state_version"] > state["state_version"]


def test_be_tb_11_lesson_mode_requires_lesson_id(client, student):
    assert create(client, student, mode="lesson").status_code == 422


def test_be_tb_12_practice_without_approved_questions_is_unavailable(client, student, a1b1):
    """Bài chưa có đủ câu luyện tập đã duyệt: backend từ chối, không chấm điểm giả lập."""
    response = create(client, student, mode="practice", lesson=a1b1)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "practice_content_not_approved"


def approve_exercises(client, admin, lesson_id, unit, plan):
    """plan: {cognitive_level: số câu}. Tạo câu, thêm 3 gợi ý, duyệt qua API admin thật."""
    from api.test_admin import exercise_body
    for level, count in plan.items():
        for index in range(count):
            body = {**exercise_body(lesson_id, unit), "cognitive_level": level,
                    "prompt_text": f"[{level} {index + 1}] Bộ phận nào dùng để gõ chữ?"}
            exercise = client.post(f"{API}/admin/exercises", headers=admin.headers, json=body).json()
            url = f"{API}/admin/exercises/{exercise['id']}"
            assert client.put(f"{url}/hints", headers=admin.headers,
                              json={"hints": ["Nhìn vào các phím.", "Thiết bị có chữ cái.", "Đó là bàn phím."]}).status_code == 200
            response = client.patch(url, headers=admin.headers, json={"review_status": "approved"})
            assert response.status_code == 200, response.text


@pytest.fixture
def practice_lesson(client, db, admin):
    """Một bài mới (lớp 3, Cánh Diều) có đủ 8 câu đã duyệt: 3 nhận biết, 3 thông hiểu, 2 vận dụng."""
    topics = client.get(f"{API}/admin/topics", headers=admin.headers).json()
    edition = next(t["textbook_edition_id"] for t in topics if t["grade_level"] == 3 and t["series_code"] == "CD")
    suffix = uuid.uuid4().hex[:5].upper()
    topic = client.post(f"{API}/admin/topics", headers=admin.headers,
                        json={"textbook_edition_id": edition, "code": f"ZP{suffix}", "title": "Luyện tập thử"}).json()
    lesson = client.post(f"{API}/admin/lessons", headers=admin.headers,
                         json={"curriculum_topic_id": topic["id"], "code": f"ZPB{suffix}", "title": "Bài luyện tập thử"}).json()
    unit = str(db.value("SELECT id FROM public.knowledge_units WHERE code='G3_A_04'"))
    return {"id": lesson["id"], "unit": unit}


def test_be_tb_16_practice_full_flow_with_hints(client, db, admin, student, practice_lesson):
    """Luyện tập với Tí Bot khi DB có câu đã duyệt: 8 câu, sai → gợi ý → làm lại → đúng, hoàn thành."""
    approve_exercises(client, admin, practice_lesson["id"], practice_lesson["unit"],
                      {"recognition": 3, "understanding": 3, "application": 2})
    response = create(client, student, mode="practice", lesson=practice_lesson["id"])
    assert response.status_code == 201, response.text
    state = response.json()
    assert state["allowed_actions"] == ["practice_start"]

    def act(action, **fields):
        nonlocal state
        response = event(client, student, state, action, **fields)
        assert response.status_code == 200, (action, response.text)
        state = response.json()["state_after"]
        return state["learning"]

    learning = act("practice_start")
    seen = []
    for number in range(1, 9):
        assert learning["current_sequence_no"] == number and learning["question_phase"] == "awaiting_answer"
        question = learning["current_question"]
        assert "answer_key" not in question and "explanation" not in question  # không lộ đáp án
        qid = learning["current_session_exercise_id"]
        seen.append(qid)
        if number == 1:  # câu đầu: trả lời sai, xin thêm gợi ý, làm lại cho đúng
            learning = act("submit_answer", session_exercise_id=qid, student_answer={"kind": "single_choice", "option_id": "A"})
            assert learning["last_attempt"]["is_correct"] is False and learning["hint_level"] == 1
            learning = act("request_hint", session_exercise_id=qid)
            assert learning["hint_level"] == 2
            learning = act("retry_answer", session_exercise_id=qid)
        learning = act("submit_answer", session_exercise_id=qid, student_answer={"kind": "single_choice", "option_id": "B"})
        assert learning["last_attempt"]["is_correct"] is True
        if number < 8:
            learning = act("next", session_exercise_id=qid)
    assert len(set(seen)) == 8
    assert learning["practice_completion"] is True
    assert learning["summary"] == {"correct_eventually_count": 8, "correct_first_attempt_count": 7,
                                   "revealed_count": 0, "total_attempts": 9}
    # Kết quả đã lưu vào DB.
    saved = db.value("SELECT count(*) FROM public.session_exercises WHERE session_id=%s", (state["session_id"],))
    assert saved == 8


def _digest(qid, canonical):
    import hashlib
    import json
    body = json.dumps(canonical, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(f"{qid}|{body}".encode("utf-8")).hexdigest()


def _practice(client, admin, student, practice_lesson):
    approve_exercises(client, admin, practice_lesson["id"], practice_lesson["unit"],
                      {"recognition": 3, "understanding": 3, "application": 2})
    state = create(client, student, mode="practice", lesson=practice_lesson["id"]).json()
    box = {"state": state, "messages": []}

    def act(action, expect=200, **fields):
        response = event(client, student, box["state"], action, **fields)
        assert response.status_code == expect, (action, response.text)
        if expect == 200:
            box["state"] = response.json()["state_after"]
            box["messages"] += response.json()["messages"]
            return box["state"]["learning"]
        return response.json()
    return act, box


def test_be_tb_18_practice_instant_check_without_raw_answer_or_ai(client, db, admin, student, practice_lesson):
    """Trang tự chấm ngay: state có mã băm đáp án + 3 gợi ý, không có đáp án thô; luyện tập không gọi AI."""
    act, box = _practice(client, admin, student, practice_lesson)
    learning = act("practice_start")
    qid = learning["current_session_exercise_id"]
    check = learning["instant_check"]
    assert check["answer_digests"] == [_digest(qid, ["single_choice", "B"])]
    assert _digest(qid, ["single_choice", "A"]) not in check["answer_digests"]
    # Gợi ý admin nhập hiện nguyên văn, kể cả mức 3 "Đó là bàn phím." có nhắc đáp án.
    assert check["hints"] == ["Nhìn vào các phím.", "Thiết bị có chữ cái.", "Đó là bàn phím."]
    raw = str(box["state"])
    assert "answer_key" not in raw and "'option_id': 'B'" not in raw and "explanation" not in raw
    assert [q["status"] for q in learning["questions"]] == ["not_started"] * 8
    assert [q["sequence_no"] for q in learning["questions"]] == list(range(1, 9))
    learning = act("submit_answer", session_exercise_id=qid, student_answer={"kind": "single_choice", "option_id": "A"})
    assert learning["questions"][0]["status"] == "in_progress"
    act("request_hint", session_exercise_id=qid)
    learning = act("request_hint", session_exercise_id=qid)
    assert learning["hint_level"] == 3
    hints = {m["tutor"]["metadata"]["hint_level"]: m["content"] for m in box["messages"]
             if m.get("tutor") and m["tutor"]["response"]["pedagogical_action"] == "provide_hint"}
    assert hints == {1: "Nhìn vào các phím.", 2: "Thiết bị có chữ cái.", 3: "Đó là bàn phím."}
    learning = act("retry_answer", session_exercise_id=qid)
    learning = act("submit_answer", session_exercise_id=qid, student_answer={"kind": "single_choice", "option_id": "B"})
    assert learning["questions"][0]["status"] == "correct" and learning["solution_display"]
    # Lời khen + giải thích lấy nguyên văn từ dữ liệu đã duyệt, không qua AI.
    assistant = [m for m in box["messages"] if m["role"] == "assistant" and m.get("tutor")]
    assert assistant and {m["tutor"]["generator"] for m in assistant} == {"backend"}


def test_be_tb_19_practice_go_to_and_finish_early(client, db, admin, student, practice_lesson):
    """Chuyển câu khi chưa xong, quay lại câu cũ, nộp bài sớm: câu chưa xong tính là chưa đạt."""
    act, box = _practice(client, admin, student, practice_lesson)
    learning = act("practice_start")
    ids = [q["session_exercise_id"] for q in learning["questions"]]
    assert {"go_to", "finish_practice"} <= set(box["state"]["allowed_actions"])
    # Câu 1 chưa trả lời vẫn chuyển được sang câu 3.
    learning = act("go_to", session_exercise_id=ids[2])
    assert learning["current_sequence_no"] == 3 and learning["question_phase"] == "awaiting_answer"
    assert learning["instant_check"]["answer_digests"] == [_digest(ids[2], ["single_choice", "B"])]
    learning = act("submit_answer", session_exercise_id=ids[2], student_answer={"kind": "single_choice", "option_id": "A"})
    # Đang sai dở câu 3 vẫn quay lại câu 1 được; câu 3 giữ nguyên lần sai.
    learning = act("go_to", session_exercise_id=ids[0])
    assert learning["current_sequence_no"] == 1
    assert [q["status"] for q in learning["questions"][:3]] == ["not_started", "not_started", "in_progress"]
    # Không nộp cho câu khác câu đang mở; không chuyển tới câu đang mở hoặc câu không thuộc phiên.
    assert act("submit_answer", expect=409, session_exercise_id=ids[2],
               student_answer={"kind": "single_choice", "option_id": "B"})["detail"]["code"] == "assignment_not_current"
    assert act("go_to", expect=409, session_exercise_id=ids[0])["detail"]["code"] == "assignment_already_current"
    assert act("go_to", expect=404, session_exercise_id=str(uuid.uuid4()))["detail"]["code"] == "assignment_not_found"
    learning = act("submit_answer", session_exercise_id=ids[0], student_answer={"kind": "single_choice", "option_id": "B"})
    learning = act("go_to", session_exercise_id=ids[2])
    assert learning["question_phase"] == "incorrect_feedback" and learning["attempt_no"] == 1
    # Câu cuối đúng nhưng các câu khác chưa xong thì phiên chưa kết thúc.
    learning = act("go_to", session_exercise_id=ids[7])
    learning = act("submit_answer", session_exercise_id=ids[7], student_answer={"kind": "single_choice", "option_id": "B"})
    assert learning["phase"] == "in_progress" and box["state"]["session_status"] == "active"
    learning = act("finish_practice")
    assert learning["phase"] == "completed" and box["state"]["session_status"] == "completed"
    assert learning["completed_count"] == 2 and learning["practice_completion"] is False
    assert learning["summary"] == {"correct_eventually_count": 2, "correct_first_attempt_count": 2,
                                   "revealed_count": 0, "total_attempts": 3}
    assert box["state"]["allowed_actions"] == [] and learning["instant_check"] is None
    assert db.value("SELECT status FROM public.learning_sessions WHERE id=%s", (box["state"]["session_id"],)) == "completed"


def test_be_tb_20_admin_unapproves_question_used_by_sessions(client, db, admin, student, practice_lesson):
    """Admin gỡ duyệt câu đang có trong phiên: phiên đã nộp vẫn xem lại được; phiên đang làm báo
    practice_outdated (trang sẽ mở phiên mới); phiên mới không còn câu bị gỡ."""
    act, box = _practice(client, admin, student, practice_lesson)
    learning = act("practice_start")
    act("finish_practice")
    done_id = box["state"]["session_id"]
    # Phiên thứ hai (mã phiên khách mới), còn đang làm.
    active = client.post(f"{API}/week6/sessions", headers=student.headers, json={
        "mode": "practice", "current_lesson_id": practice_lesson["id"], "title": "Lần 2",
        "tutor_config": config()}).json()
    assert event(client, student, active, "practice_start").status_code == 200
    exercise = db.value("SELECT exercise_id FROM public.session_exercises WHERE session_id=%s AND sequence_no=1",
                        (active["session_id"],))
    response = client.patch(f"{API}/admin/exercises/{exercise}", headers=admin.headers, json={"review_status": "rejected"})
    assert response.status_code == 200, response.text
    done = client.get(f"{API}/week6/sessions/{done_id}", headers=student.headers)
    assert done.status_code == 200 and done.json()["learning"]["phase"] == "completed"
    stale = client.get(f"{API}/week6/sessions/{active['session_id']}", headers=student.headers)
    assert stale.status_code == 409 and stale.json()["detail"]["code"] == "practice_outdated"
    # Bài giờ chỉ còn 7 câu đã duyệt nên phiên mới chưa mở được (thiếu 1 câu nhận biết).
    fresh = client.post(f"{API}/week6/sessions", headers=student.headers, json={
        "mode": "practice", "current_lesson_id": practice_lesson["id"], "title": "Lần 3", "tutor_config": config()})
    assert fresh.status_code == 503


def test_be_tb_17_practice_needs_complete_approved_plan(client, admin, student, practice_lesson):
    """Thiếu 1 câu vận dụng (chỉ 7 câu đã duyệt) thì vẫn chưa mở luyện tập."""
    approve_exercises(client, admin, practice_lesson["id"], practice_lesson["unit"],
                      {"recognition": 3, "understanding": 3, "application": 1})
    response = create(client, student, mode="practice", lesson=practice_lesson["id"])
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "practice_content_not_approved"


def test_be_tb_13_other_student_cannot_access_session(client, student, other_student):
    state = create(client, student).json()
    event(client, student, state, "chat", content="Bí mật của em")
    sid = state["session_id"]
    assert client.get(f"{URL}/{sid}", headers=other_student.headers).status_code == 404
    assert client.get(f"{URL}/{sid}/messages", headers=other_student.headers).status_code == 404
    response = event(client, other_student, state, "chat", content="chen vao")
    assert response.status_code == 404


def test_be_tb_14_session_list_shows_own_free_chats(client, student, other_student):
    mine = create(client, student).json()
    event(client, student, mine, "chat", content="Xin chào")
    listed = client.get(URL, headers=student.headers).json()["items"]
    assert mine["session_id"] in {s["id"] for s in listed}
    assert mine["session_id"] not in {s["id"] for s in client.get(URL, headers=other_student.headers).json()["items"]}


def test_be_tb_14b_session_list_hides_conversations_without_questions(client, student, a1b1):
    """Mở trang Gia sư rồi rời đi (chưa hỏi câu nào) không để lại mục rỗng trong lịch sử."""
    empty = create(client, student).json()
    context_only = create(client, student).json()
    assert event(client, student, context_only, "set_context", context={"grade_level": 3}).status_code == 200
    asked = create(client, student).json()
    assert event(client, student, asked, "chat", content="Chuột dùng để làm gì?").status_code == 200
    lesson = create(client, student, mode="lesson", lesson=a1b1).json()
    listed = {s["id"] for s in client.get(URL, headers=student.headers).json()["items"]}
    assert asked["session_id"] in listed
    assert not listed & {empty["session_id"], context_only["session_id"], lesson["session_id"]}
    # Phiên rỗng vẫn mở lại được theo id (tải lại trang không mất cuộc trò chuyện đang mở).
    assert client.get(f"{URL}/{empty['session_id']}", headers=student.headers).status_code == 200


def test_be_tb_14c_progress_list_skips_chats_without_questions(client, student, a1b1):
    """Trang Tiến độ (GET /learning-sessions?skip_empty_chats=true) không tính cuộc trò chuyện chưa hỏi câu nào."""
    legacy = f"{API}/learning-sessions"
    empty = create(client, student).json()["session_id"]
    context_only = create(client, student).json()
    assert event(client, student, context_only, "set_context", context={"grade_level": 3}).status_code == 200
    asked = create(client, student).json()
    assert event(client, student, asked, "chat", content="Màn hình dùng để làm gì?").status_code == 200
    lesson = create(client, student, mode="lesson", lesson=a1b1).json()["session_id"]
    old_empty = client.post(legacy, headers=student.headers, json={"mode": "free_chat"}).json()["id"]
    old_asked = client.post(legacy, headers=student.headers, json={"mode": "free_chat"}).json()["id"]
    client.post(f"{legacy}/{old_asked}/messages", headers=student.headers, json={"content": "Câu hỏi kiểu cũ"})

    def ids(query=""):
        found, cursor = set(), None
        while True:
            page = client.get(f"{legacy}?limit=2{query}" + (f"&cursor={cursor}" if cursor else ""), headers=student.headers)
            assert page.status_code == 200, page.text
            found |= {s["id"] for s in page.json()["items"]}
            cursor = page.json()["next_cursor"]
            if not cursor:
                return found

    everything = {empty, context_only["session_id"], asked["session_id"], lesson, old_empty, old_asked}
    assert ids() == everything  # mặc định giữ nguyên: liệt kê mọi phiên
    assert ids("&skip_empty_chats=true") == {asked["session_id"], lesson, old_asked}


def test_be_tb_15_requires_login_and_valid_contract(client, student):
    assert client.post(URL, json={"mode": "free_chat", "tutor_config": config()}).status_code == 401
    bad = {"mode": "free_chat", "tutor_config": {"contract_version": "week5", "client_session_id": str(uuid.uuid4())}}
    assert client.post(URL, headers=student.headers, json=bad).status_code == 422
