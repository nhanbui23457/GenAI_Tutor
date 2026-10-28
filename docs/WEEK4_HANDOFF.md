# Bàn giao Backend Tuần 4 — Auth và Chat History

Cập nhật 22/10/2026. Nhánh `backend`, nền Git `0ff7b3e`. Người dùng đã tự đồng bộ `dev` và khôi phục stash; lượt này tiếp tục code đã có, không fetch/merge lại.

## Phạm vi và trạng thái

- Auth email/mật khẩu theo lựa chọn người dùng; giữ nguyên schema.
- Phiên học và lịch sử chat lưu PostgreSQL qua psycopg, có kiểm tra chủ sở hữu.
- Giữ lesson APIs; không thêm embedding/retrieval hoặc gọi LLM.
- Frontend hiện hành chỉ được đọc. `Login.tsx`/`Register.tsx` vẫn điều hướng demo; `AITutor.tsx` vẫn dùng state/câu trả lời mẫu. Chưa nối API và chưa nghiệm thu UI đầu-cuối.
- Kết quả backend hiện hành: [báo cáo kiểm thử](week4/backend_test_results.xml), [xác minh và checksum](week4/verification.json). Không dùng kết quả build bản frontend tạm từ phiên trước để kết luận frontend trong dự án đã tích hợp.

## Cách dùng các cột hiện có

| API | Cột database | Quy tắc |
|---|---|---|
| `email` | `students.login_code` | Email hợp lệ, chuẩn hóa chữ thường qua API; UNIQUE hiện có chống đăng ký trùng. Không xác minh quyền sở hữu email. |
| `name` | `students.nickname` | Bỏ khoảng trắng hai đầu, 1–80 ký tự; từ chối NUL/Unicode lỗi. |
| `password` | `students.pin_hash` | 8–128 ký tự; lưu hash Argon2, không trả hash ra API. Tên cột cũ được giữ để không đổi schema. |
| Không công khai | `students.recovery_code_hash` | Hash của giá trị ngẫu nhiên để thỏa NOT NULL cũ; chưa cung cấp tính năng khôi phục tài khoản. |
| Không dùng | `students.auth_user_id` | Giữ NULL; đây là Auth của backend, chưa tích hợp Supabase Auth. |
| `role=user` | `chat_messages.role=student` | Chuyển tên vai trò khi trả API để khớp kiểu Message frontend. ID là UUID dạng chuỗi, không phải số như demo frontend. |

`students` chưa có cột lớp/trường học. API đăng ký **không nhận hoặc âm thầm bỏ `grade`**. TV3 cần giữ lớp như lựa chọn lọc bài trên giao diện/thiết bị, hoặc thống nhất lưu hồ sơ ở giai đoạn khác. Frontend hiện tại chưa lưu lựa chọn này lâu dài. `confirmPassword` được đối chiếu ở form và không gửi lên API.

Tài khoản mã học sinh/PIN cũ nếu được tạo ngoài API chưa có bước chuyển đổi sang email; lượt này không truy vấn hoặc chuyển dữ liệu Supabase.

## API

Tiền tố: `/api/v1`. Nội dung gửi: `Content-Type: application/json`.
Các API riêng tư cần `Authorization: Bearer <access_token>`; trong Swagger dùng nút Authorize.

| Method | Đường dẫn | Dữ liệu gửi / kết quả |
|---|---|---|
| POST | `/auth/register` | `{name,email,password}` → 201 `{student}` |
| POST | `/auth/login` | `{email,password}` → 200 `{access_token,token_type,expires_in,student}` |
| GET | `/auth/me` | Thông tin học sinh đang đăng nhập |
| POST | `/learning-sessions` | `{mode,current_lesson_id?}` → 201 phiên mới |
| GET | `/learning-sessions?limit=20&cursor=...` | `{items,next_cursor}`, phiên mới trước |
| GET | `/learning-sessions/{id}` | Một phiên thuộc học sinh đang đăng nhập |
| PATCH | `/learning-sessions/{id}` | `{status:"completed"}` hoặc `"abandoned"` |
| POST | `/learning-sessions/{id}/messages` | `{content}` → 201 `{messages,reply_mode}` |
| GET | `/learning-sessions/{id}/messages?limit=50&cursor=...` | `{items,next_cursor}` |

Ví dụ đăng ký:

```json
{"name":"Học sinh thử nghiệm","email":"student@example.com","password":"ExamplePass123!"}
```

Mật khẩu trong ví dụ chỉ dùng với môi trường thử riêng, không dùng làm mật khẩu thật.

`student` gồm `id,email,name,avatar_url,created_at`.
Phiên gồm `id,current_lesson_id,mode,status,started_at,ended_at`.
Tin nhắn gồm `id,session_id,role,content,created_at,is_demo`.

### Phiên và phân trang

- `free_chat` không yêu cầu bài; `lesson/practice/quiz` yêu cầu `current_lesson_id` tồn tại. Các mode này mới lưu ngữ cảnh phiên, chưa triển khai chấm bài/quiz.
- Tạo phiên và tin nhắn không nhận `student_id`, `role` hay `metadata` từ trình duyệt.
- Chỉ chủ phiên được đọc/ghi/kết thúc phiên; phiên của người khác trả 404 như phiên không tồn tại.
- Kết thúc phiên không mở lại được; lặp cùng trạng thái trả lại kết quả cũ. Gửi tin vào phiên đã đóng trả 409.
- Limit từ 1 đến 100. `next_cursor=null` nghĩa là hết trang.
- Danh sách phiên sắp xếp giảm dần theo `started_at,id`.
- Lần lấy tin đầu tiên trả trang **mới nhất**, nhưng các tin trong trang xếp cũ → mới. Dùng `next_cursor` để lấy trang cũ hơn và ghép **trước** danh sách hiện có.
- Tin gửi thành công được ghép **sau** danh sách. Các cursor dùng thời gian + UUID để không bỏ/trùng tin khi cùng timestamp.
- Nội dung tin 1–4.000 ký tự sau trim. System messages không trả về frontend.
- Mỗi lần gửi là một transaction: lưu tin học sinh và phản hồi demo cùng thành công hoặc cùng rollback. Khóa hàng phiên giữ thứ tự ghi và đồng bộ với thao tác đóng phiên.
- POST gửi tin chưa có khóa chống lặp request. Frontend cần khóa nút khi đang gửi và kiểm tra lịch sử trước khi gửi lại sau lỗi mạng không rõ kết quả.

### Auth và lỗi

- Token JWT HS256, kiểm tra issuer/audience/type/chữ ký/hạn dùng; mặc định 30 phút, cấu hình 1–60 phút.
- Kiểm tra học sinh còn hoạt động ở mỗi request riêng tư.
- Sai mật khẩu 5 lần khóa đăng nhập 15 phút; bộ đếm được commit cả khi API trả 401.
- Lỗi tài khoản không tồn tại, sai mật khẩu, khóa/vô hiệu hóa dùng cùng thông báo đăng nhập.
- Response Auth và phiên học có `Cache-Control: no-store`.
- 401: chưa đăng nhập/token lỗi/hết hạn/thông tin đăng nhập sai; 404: không thấy phiên/bài; 409: email đã đăng ký hoặc phiên đã kết thúc; 422: dữ liệu không hợp lệ; 503: thiếu cấu hình hoặc dịch vụ DB không khả dụng.
- Lỗi nghiệp vụ: `{"detail":{"code":"session_not_found","message":"..."}}`. Lỗi validation: `{"detail":[{"loc":["body","..."],"msg":"...","type":"..."}]}`; không trả lại dữ liệu mật khẩu/token. Các lesson/health API cũ có thể trả `detail` dạng chuỗi.
- Chưa có refresh token, reset mật khẩu, xác minh email hoặc logout thu hồi token phía server. Frontend xóa token khi đăng xuất; bản sao token vẫn có hiệu lực tới lúc hết hạn hoặc tài khoản bị vô hiệu hóa. Khóa đăng nhập tạm thời không thu hồi token đã cấp.
- Giới hạn theo IP/đăng ký và chống lạm dụng toàn hệ thống nằm ở đợt hardening; khóa theo tài khoản hiện tại chưa thay thế các biện pháp đó.

## Phản hồi thử nghiệm

Mặc định `DEMO_REPLIES=false`: chỉ lưu tin học sinh, `reply_mode="none"`.
Đặt `DEMO_REPLIES=true` cùng `APP_ENV=development` hoặc `test`: backend thêm một tin assistant cố định, có `is_demo=true` và `reply_mode="demo"`. Frontend phải hiển thị nhãn thử nghiệm, không coi đây là trả lời kiến thức thật.

Không thể bật demo trong `production`. Không gọi API LLM, không đọc system prompt để tạo câu trả lời. TV1 có thể tiếp tục prompt độc lập; tích hợp AI thuộc mốc sau.

## Cấu hình và chạy

`backend/.env.example` đã được khôi phục theo xác nhận của người dùng; không chứa khóa/DSN thật. Không ghi đè `backend/.env` nếu đã tồn tại.

- `DATABASE_URL`: chọn rõ CSDL được phép sử dụng. API đăng ký, tạo phiên, gửi tin sẽ **ghi DB**; không thử chúng trên Supabase thật trong phạm vi hiện tại.
- `JWT_SECRET`: tạo bí mật ngẫu nhiên riêng, tối thiểu 32 byte. Sinh bằng `python -c "import secrets; print(secrets.token_urlsafe(48))"`, tự điền vào `.env`.
- `ACCESS_TOKEN_MINUTES=30`; `CORS_ORIGINS` là các origin frontend cụ thể, phân tách dấu phẩy; không dùng `*`.
- Tuần 4 không cần OPENAI_API_KEY/GEMINI_API_KEY. Không đặt khóa bí mật vào biến frontend.
- Với Vite, TV3 cần dùng biến URL công khai `VITE_API_URL`; file frontend hiện vẫn dùng tiền tố `NEXT_PUBLIC_API_URL`. Lượt này chỉ ghi nhận, không sửa frontend.

Sau khi chuẩn bị môi trường và CSDL thử được phép, từ `backend`:
```powershell
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Swagger: `http://127.0.0.1:8000/docs`. Không chạy lại `init_db.py`, migration hoặc seed để thử Tuần 4 trên Supabase hiện có.

## Chạy kiểm thử backend mà không dùng Supabase

Từ gốc repository, dùng Python đã cài dependencies và Node.js:
```powershell
python -m pip install -r backend/requirements-test.txt
pnpm --dir backend/tests install --frozen-lockfile --ignore-scripts
python -B -m pytest backend/tests/test_week4.py -q -p no:cacheprovider --junitxml=docs/week4/backend_test_results.xml
```

Nếu Node không có trong PATH, đặt `WEEK4_NODE` thành đường dẫn `node.exe`. Nếu dùng `backend/.venv`, thay `python` bằng `backend/.venv/Scripts/python.exe`.

Fixture ép tắt dotenv, bỏ DATABASE_URL ngoài môi trường, tạo JWT secret ngẫu nhiên và khởi động DB mới trong RAM tại 127.0.0.1/cổng tạm. Nó chỉ tạo các bảng cần cho kiểm thử từ định nghĩa schema và một bảng exercises tối giản; không chạy migration/seed scripts hoặc extension pgvector.

Đây là PostgreSQL WASM/PGlite qua psycopg. Kiểm tra được SQL, FK/constraint liên quan, commit/rollback và hành vi API; chưa xác nhận môi trường Supabase, RLS/quyền DB, pgvector, trigger/index toàn schema hoặc cạnh tranh nhiều transaction như PostgreSQL server thật.

Các file `test_browser.py`/`browser_smoke.mjs` từ phiên trước được giữ lại nhưng **không chạy/nghiệm thu trong lượt này**. Frontend hiện hành chưa nối API nên không đủ điều kiện cho bài kiểm tra đó.

## Việc còn lại

1. TV3 nối các form và lịch sử theo hợp đồng API trên; xử lý 401, UUID, phân trang và nhãn demo. Không gửi grade/confirmPassword/role trong request.
2. Nhóm kiểm tra đầu-cuối trên môi trường thử đã thống nhất; chưa xác minh hoạt động với Supabase thật.
3. Trước Tuần 6, TV1 bàn giao prompt, quy tắc gợi ý và ví dụ hội thoại để ghép AI. Chưa gửi thông báo cho TV1/TV3 thay người dùng.
4. Chưa commit/push; giữ nguyên file tài liệu prompt của thành viên khác.
