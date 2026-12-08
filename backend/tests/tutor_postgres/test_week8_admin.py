"""Admin edits persist in the local database and student tokens cannot edit them."""
from base64 import b64encode
from io import BytesIO
import psycopg
from PIL import Image

from app.core.config import get_settings


def test_admin_content_and_password_lifecycle(api, monkeypatch, tmp_path):
    client, student_headers = api['client'], api['headers']
    assert client.get('/api/v1/admin/lessons', headers=student_headers).status_code == 403
    with psycopg.connect(api['dsn']) as conn:
        email = conn.execute('SELECT login_code FROM students ORDER BY created_at LIMIT 1').fetchone()[0]
        conn.execute("UPDATE students SET account_role='admin' WHERE login_code=%s", (email,))
        edition = conn.execute("SELECT id FROM textbook_editions WHERE grade_level=3 LIMIT 1").fetchone()[0]
    # The role is checked from the current DB row, even for an existing token.
    assert client.get('/api/v1/admin/lessons', headers=student_headers).status_code == 200
    concept = client.post('/api/v1/admin/knowledge-concepts', headers=student_headers,
        json={'code': 'admin-test-concept', 'name': 'Test concept'})
    assert concept.status_code == 201, concept.text
    unit = client.post('/api/v1/admin/knowledge-units', headers=student_headers,
        json={'code': 'admin-test-unit', 'grade_level': 3, 'domain_code': 'A',
              'concept_id': concept.json()['id'], 'title': 'Test unit',
              'learning_objective': 'Test objective'})
    assert unit.status_code == 201, unit.text
    ku = unit.json()['id']
    topic = client.post('/api/v1/admin/topics', headers=student_headers,
        json={'textbook_edition_id': str(edition), 'code': 'ADMIN-TOPIC', 'title': 'Chủ đề thử nghiệm'})
    assert topic.status_code == 201, topic.text
    topic_id = topic.json()['id']
    lesson = client.post('/api/v1/admin/lessons', headers=student_headers,
        json={'curriculum_topic_id': topic_id, 'code': 'ADMIN-LESSON', 'title': 'Bài thử nghiệm',
              'content_md': 'Nội dung do giáo viên soạn'})
    assert lesson.status_code == 201, lesson.text
    lesson_id = lesson.json()['id']
    monkeypatch.setenv('CURRICULUM_MEDIA_DIR', str(tmp_path))
    get_settings.cache_clear()
    image = BytesIO()
    Image.new('RGB', (2, 2), 'blue').save(image, format='PNG')
    encoded = b64encode(image.getvalue()).decode('ascii')
    assert client.post('/api/v1/admin/uploads', headers=api['account'](),
                       json={'data_base64': encoded}).status_code == 403
    uploaded = client.post('/api/v1/admin/uploads', headers=student_headers,
                           json={'data_base64': encoded})
    assert uploaded.status_code == 201, uploaded.text
    cover = uploaded.json()['path']
    assert client.patch(f'/api/v1/admin/lessons/{lesson_id}', headers=student_headers,
        json={'cover_image_path': cover}).status_code == 200
    assert client.get(uploaded.json()['url']).content == image.getvalue()
    catalog = client.get('/api/v1/curriculum?grade_level=3&series_code=CD')
    assert catalog.status_code == 200, catalog.text
    assert any(row['lesson_code'] == 'ADMIN-LESSON' and row['cover_image_url'] == uploaded.json()['url']
               for row in catalog.json())
    assert client.patch(f'/api/v1/admin/lessons/{lesson_id}', headers=student_headers,
        json={'title': 'Bài đã sửa'}).json()['title'] == 'Bài đã sửa'
    question = client.post('/api/v1/admin/exercises', headers=student_headers,
        json={'lesson_id': lesson_id, 'question_type': 'multiple_choice',
              'response_mode': 'single_choice', 'cognitive_level': 'recognition',
              'prompt_text': 'Chọn đáp án đúng',
              'question_payload': {'options': [{'id': 'a', 'text': 'Đúng'}, {'id': 'b', 'text': 'Sai'}]},
              'answer_key': {'kind': 'single_choice', 'option_id': 'a'},
               'explanation': 'Đáp án A đúng.'})
    assert question.status_code == 201, question.text
    qid = question.json()['id']
    assert client.patch(f'/api/v1/admin/exercises/{qid}', headers=student_headers,
        json={'review_status': 'approved'}).status_code == 422
    hints = client.put(f'/api/v1/admin/exercises/{qid}/hints', headers=student_headers,
        json={'hints': ['Gợi ý 1', 'Gợi ý 2', 'Gợi ý 3']})
    assert hints.status_code == 200, hints.text
    assert client.patch(f'/api/v1/admin/exercises/{qid}', headers=student_headers,
        json={'review_status': 'approved'}).status_code == 422
    linked = client.patch(f'/api/v1/admin/exercises/{qid}', headers=student_headers,
        json={'primary_knowledge_unit_id': str(ku)})
    assert linked.status_code == 200, linked.text
    listed = client.get(f'/api/v1/admin/lessons/{lesson_id}/exercises', headers=student_headers)
    assert listed.json()[0]['primary_knowledge_unit_id'] == str(ku)
    approved = client.patch(f'/api/v1/admin/exercises/{qid}', headers=student_headers,
        json={'review_status': 'approved'})
    assert approved.status_code == 200, approved.text
    assert approved.json()['review_status'] == 'approved'
    cleared = client.patch(f'/api/v1/admin/exercises/{qid}', headers=student_headers,
        json={'primary_knowledge_unit_id': None})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()['review_status'] == 'draft'
    assert client.get(f'/api/v1/admin/lessons/{lesson_id}/exercises',
        headers=student_headers).json()[0]['primary_knowledge_unit_id'] is None
    assert client.get(f'/api/v1/admin/lessons/{lesson_id}/exercises',
        headers=student_headers).json()[0]['id'] == qid
    assert client.delete(f'/api/v1/admin/exercises/{qid}', headers=student_headers).status_code == 204
    assert client.delete(f'/api/v1/admin/lessons/{lesson_id}', headers=student_headers).status_code == 204
    assert not any(row['lesson_code'] == 'ADMIN-LESSON' for row in
                   client.get('/api/v1/curriculum?grade_level=3&series_code=CD').json())
    with psycopg.connect(api['dsn']) as conn:
        assert conn.execute('SELECT is_active FROM lessons WHERE id=%s', (lesson_id,)).fetchone()[0] is False

    new_headers = api['account']()
    students = client.get('/api/v1/admin/students', headers=student_headers)
    assert students.status_code == 200, students.text
    target_id = students.json()[0]['id']
    changed = client.patch(f'/api/v1/admin/students/{target_id}', headers=student_headers,
        json={'admin_note': 'Cần hỗ trợ'})
    assert changed.status_code == 200, changed.text
    assert client.post(f'/api/v1/admin/students/{target_id}/reset-password',
        headers=student_headers, json={'new_password': 'New-local-password42!'}).status_code == 204
    assert client.get('/api/v1/auth/me', headers=new_headers).status_code == 401
    with psycopg.connect(api['dsn']) as conn:
        target_email = conn.execute('SELECT login_code FROM students WHERE id=%s', (target_id,)).fetchone()[0]
    assert client.post('/api/v1/auth/login', json={'email': target_email,
        'password': 'New-local-password42!'}).status_code == 200
    change_headers = api['account']()
    assert client.post('/api/v1/auth/change-password', headers=change_headers,
        json={'current_password': 'wrong-password', 'new_password': 'Next-local-password42!'}).status_code == 401
    account_email = client.get('/api/v1/auth/me', headers=change_headers).json()['email']
    assert client.post('/api/v1/auth/change-password', headers=change_headers,
        json={'current_password': 'Week6-local-fixture-password42!',
              'new_password': 'Next-local-password42!'}).status_code == 204
    assert client.get('/api/v1/auth/me', headers=change_headers).status_code == 401
    assert client.post('/api/v1/auth/login', json={'email': account_email,
        'password': 'Week6-local-fixture-password42!'}).status_code == 401
    assert client.post('/api/v1/auth/login', json={'email': account_email,
        'password': 'Next-local-password42!'}).status_code == 200
