"""Đăng ký, đăng nhập, phiên đăng nhập, đổi mật khẩu, phân quyền (BE-AU-*)."""
from support.fixtures import API, PASSWORD, login, make_account, register, unique_email


def test_be_au_01_register_returns_public_fields_only(client):
    email = unique_email()
    response = register(client, name="  Nguyễn Văn An  ", email=email)
    assert response.status_code == 201, response.text
    student = response.json()["student"]
    assert student["email"] == email
    assert student["name"] == "Nguyễn Văn An"  # đã cắt khoảng trắng
    assert student["role"] == "student"  # không tự đăng ký được admin
    assert set(student) == {"id", "email", "name", "avatar_url", "created_at", "role"}
    assert response.headers["Cache-Control"] == "no-store"


def test_be_au_02_register_duplicate_email_is_rejected(client):
    email = unique_email()
    assert register(client, email=email).status_code == 201
    response = register(client, email=email)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "account_exists"


def test_be_au_03_register_validates_input(client, db):
    cases = [
        {"name": "An", "email": unique_email(), "password": "1234567"},          # mật khẩu < 8
        {"name": "An", "email": "khong-phai-email", "password": PASSWORD},       # email sai
        {"name": "   ", "email": unique_email(), "password": PASSWORD},          # tên rỗng
        {"name": "An", "email": unique_email(), "password": PASSWORD, "role": "admin"},  # trường lạ
    ]
    before = db.value("SELECT count(*) FROM public.students")
    for body in cases:
        response = client.post(f"{API}/auth/register", json=body)
        assert response.status_code == 422, body
    assert db.value("SELECT count(*) FROM public.students") == before


def test_be_au_04_password_is_stored_hashed(client, db):
    email = unique_email()
    register(client, email=email)
    stored = db.value("SELECT pin_hash FROM public.students WHERE login_code=%s", (email,))
    assert stored and PASSWORD not in stored


def test_be_au_05_login_success_returns_bearer_token(client):
    email = unique_email()
    register(client, email=email)
    response = login(client, email)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["token_type"] == "bearer" and body["access_token"]
    assert 60 <= body["expires_in"] <= 3600
    me = client.get(f"{API}/auth/me", headers={"Authorization": "Bearer " + body["access_token"]})
    assert me.status_code == 200 and me.json()["email"] == email


def test_be_au_06_wrong_password_and_unknown_email_look_the_same(client):
    email = unique_email()
    register(client, email=email)
    wrong = login(client, email, "SaiMatKhau123")
    unknown = login(client, unique_email(), PASSWORD)
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()  # không lộ email nào đã tồn tại


def test_be_au_07_account_locks_after_five_failed_logins(client):
    email = unique_email()
    register(client, email=email)
    for _ in range(5):
        assert login(client, email, "SaiMatKhau123").status_code == 401
    assert login(client, email).status_code == 401  # đúng mật khẩu vẫn bị khóa 15 phút


def test_be_au_08_protected_routes_need_valid_token(client):
    assert client.get(f"{API}/auth/me").status_code == 401
    bad = {"Authorization": "Bearer abc.def.ghi"}
    assert client.get(f"{API}/auth/me", headers=bad).status_code == 401


def test_be_au_09_admin_route_rejects_student(client, student, admin):
    assert client.get(f"{API}/auth/admin", headers=student.headers).status_code == 403
    response = client.get(f"{API}/auth/admin", headers=admin.headers)
    assert response.status_code == 200 and response.json()["role"] == "admin"


def test_be_au_10_role_is_read_from_database_not_token(client, db, admin):
    # Hạ quyền admin trong DB: token cũ không còn quyền admin.
    db.execute("UPDATE public.students SET account_role='student' WHERE id=%s", (admin.id,))
    assert client.get(f"{API}/admin/students", headers=admin.headers).status_code == 403


def test_be_au_11_change_password_requires_current_password(client, student):
    response = client.post(f"{API}/auth/change-password", headers=student.headers,
                           json={"current_password": "SaiMatKhau123", "new_password": "MatKhauMoi123!"})
    assert response.status_code in (400, 401, 403, 422)
    assert login(client, student["email"]).status_code == 200


def test_be_au_12_change_password_revokes_old_token(client, student):
    response = client.post(f"{API}/auth/change-password", headers=student.headers,
                           json={"current_password": PASSWORD, "new_password": "MatKhauMoi123!"})
    assert response.status_code == 204, response.text
    assert client.get(f"{API}/auth/me", headers=student.headers).status_code == 401
    assert login(client, student["email"]).status_code == 401
    assert login(client, student["email"], "MatKhauMoi123!").status_code == 200


def test_be_au_13_disabled_account_cannot_login_or_use_token(client, admin, student):
    response = client.patch(f"{API}/admin/students/{student.id}", headers=admin.headers,
                            json={"is_active": False})
    assert response.status_code == 200, response.text
    assert client.get(f"{API}/auth/me", headers=student.headers).status_code == 401
    assert login(client, student["email"]).status_code == 401


def test_be_au_14_email_login_is_case_insensitive(client):
    email = unique_email()
    register(client, email=email)
    assert login(client, email.upper()).status_code == 200


def test_be_hl_01_health_endpoints(client):
    assert client.get("/health").status_code == 200
    response = client.get("/health/db")
    assert response.status_code == 200, response.text


def test_be_hl_02_private_responses_are_not_cached(client, student):
    for path in ("/auth/me", "/profile", "/learning-sessions", "/workbook/progress", "/me/weak-points"):
        response = client.get(API + path, headers=student.headers)
        assert response.status_code == 200, path
        assert response.headers.get("Cache-Control") == "no-store", path


def test_be_hl_03_cors_allows_only_configured_origins(client):
    allowed = client.options(f"{API}/auth/login", headers={
        "Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    denied = client.options(f"{API}/auth/login", headers={
        "Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in denied.headers


def test_be_hl_04_auth_endpoints_are_rate_limited(client):
    # 120 yêu cầu/phút/IP cho đăng nhập, đăng ký, đổi mật khẩu.
    body = {"email": "khong-hop-le", "password": "x"}
    codes = [client.post(f"{API}/auth/login", json=body).status_code for _ in range(121)]
    assert codes[:120] == [422] * 120
    assert codes[120] == 429


def test_be_pf_01_profile_defaults_then_updates(client, student):
    response = client.get(f"{API}/profile", headers=student.headers)
    assert response.json() == {"name": "Nguyễn Văn An", "grade_level": None, "school": ""}
    response = client.patch(f"{API}/profile", headers=student.headers,
                            json={"name": " Nguyễn Văn Bình ", "grade_level": 4, "school": "TH Lê Lợi"})
    assert response.status_code == 200, response.text
    assert client.get(f"{API}/profile", headers=student.headers).json() == {
        "name": "Nguyễn Văn Bình", "grade_level": 4, "school": "TH Lê Lợi"}
    assert client.get(f"{API}/auth/me", headers=student.headers).json()["name"] == "Nguyễn Văn Bình"


def test_be_pf_02_profile_rejects_invalid_grade(client, student):
    for grade in (2, 6, "3"):
        response = client.patch(f"{API}/profile", headers=student.headers,
                                json={"name": "An", "grade_level": grade})
        assert response.status_code == 422, grade


def test_be_pf_03_profile_is_private_per_student(client, student, other_student):
    client.patch(f"{API}/profile", headers=student.headers, json={"name": "An", "grade_level": 5})
    assert client.get(f"{API}/profile", headers=other_student.headers).json()["grade_level"] is None


def test_be_hl_05_root_describes_service(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "running" and response.json()["docs"] == "/docs"
