# Bàn giao Backend Tuần 4 — Auth và Chat History

Cập nhật 08/11/2026 (Asia/Bangkok). Nhánh `backend`, nền Git `90fff55e11ee60c1ea2c505cedcaa773c39ca3ba`. **Đã triển khai lên Supabase development GenAI_Tutor** sau backup mã hóa và restore local PASS: bảo vệ ba bảng runtime, migration 003 cho lịch sử và 004 cho vai trò tài khoản. Nghiệm thu hiện tại: 28 backend liên quan, 14 browser live (12 + 2), TypeScript/ESLint/build PASS. Chưa nghiệm thu bản gộp với dev của TV3; chưa commit/push/merge. Xem [biên bản triển khai](WEEK4_DEPLOYMENT.md) và [hợp đồng lịch sử](WEEK4_CHAT_HISTORY_UPGRADE.md).

## Phạm vi và trạng thái

- Auth email/mật khẩu theo lựa chọn người dùng; giữ cột/hash mật khẩu cũ và logic JWT, bổ sung `students.account_role` qua 004. Đăng ký công khai luôn tạo `student`; quyền `admin` do thao tác quản trị tin cậy cấp.
- Phiên học và lịch sử chat lưu PostgreSQL qua psycopg, có kiểm tra chủ sở hữu.
- Giữ lesson APIs; không thêm embedding/retrieval hoặc gọi LLM.
- Frontend chạy local, Auth và lịch sử qua FastAPI kết nối Supabase development thật; đặt tên, đổi tên, hiển thị giờ/ngày tạo và nhắn tiếp phiên cũ trực tiếp. Không cần nút kết thúc/mở khóa. Khi gửi vào phiên đóng, frontend resume trước; nếu phản hồi không chắc chắn thì dừng, không tự gửi trùng. Runtime bàn giao tắt phản hồi demo; AI sinh câu trả lời chưa được kết nối.
- Các route quản trị yêu cầu xác nhận quyền từ backend. Admin không tự có quyền đọc chat của người khác. Các trang quản lý bài/học sinh/câu hỏi vẫn là giao diện dữ liệu mẫu, có thông báo rõ, chưa có API quản lý dữ liệu thật.
- Kết quả nền 28/10: backend **57/57 PASS**, browser **25/25 kiểm tra PASS**, TypeScript/ESLint/Vite build PASS; bằng chứng trong `tmp/week4_upgrade/`. Lượt 30/10 đạt **14/14 browser PASS**, TypeScript/ESLint/Vite build PASS; bằng chứng trong `tmp/week4_simple_history/`, không chạy lại hai bộ đầy đủ. Ảnh thử nghiệm không thuộc commit. Kết quả trong `docs/week4/` ngày 22/10 là mốc lịch sử.

## Cách dùng các cột hiện có

| API | Cột database | Quy tắc |
|---|---|---|
| `email` | `students.login_code` | Email hợp lệ, chuẩn hóa chữ thường qua API; UNIQUE hiện có chống đăng ký trùng. Không xác minh quyền sở hữu email. |
| `name` | `students.nickname` | Bỏ khoảng trắng hai đầu, 1–80 ký tự; từ chối NUL/Unicode lỗi. |
| `password` | `students.pin_hash` | 8–128 ký tự; lưu hash Argon2, không trả hash ra API. Tên cột cũ được giữ để không đổi schema. |
| Không công khai | `students.recovery_code_hash` | Hash của giá trị ngẫu nhiên để thỏa NOT NULL cũ; chưa cung cấp tính năng khôi phục tài khoản. |
| Không dùng | `students.auth_user_id` | Giữ NULL; đây là Auth của backend, chưa tích hợp Supabase Auth. |
| `student.role` | `students.account_role` | `student` hoặc `admin`; không nhận từ form đăng ký hoặc tin vào role do client/JWT tự gửi. |
| `role=user` | `chat_messages.role=student` | Chuyển tên vai trò khi trả API để khớp kiểu Message frontend. ID là UUID dạng chuỗi, không phải số như demo frontend. |

`students` chưa có cột lớp/trường học. API đăng ký **không nhận hoặc âm thầm bỏ `grade`**. Frontend lưu lớp 3–5 trên thiết bị theo ID học sinh như đã tích hợp ngày 22/10; không thay đổi trong lần nâng cấp này. `confirmPassword` được đối chiếu ở form và không gửi lên API.

Tài khoản mã học sinh/PIN cũ nếu được tạo ngoài API chưa có bước chuyển đổi sang email. Khi triển khai thực tế, ba bảng runtime trống; 004 vẫn giữ nguyên dữ liệu/cột cũ và mặc định vai trò student cho bản ghi cũ, đã kiểm thử local.

## API

Tiền tố: `/api/v1`. Nội dung gửi: `Content-Type: application/json`.
Các API riêng tư cần `Authorization: Bearer <access_token>`; trong Swagger dùng nút Authorize.

| Method | Đường dẫn | Dữ liệu gửi / kết quả |
|---|---|---|
| POST | `/auth/register` | `{name,email,password}` → 201 `{student}` |
| POST | `/auth/login` | `{email,password}` → 200 `{access_token,token_type,expires_in,student}` |
| GET | `/auth/me` | Thông tin học sinh đang đăng nhập |
| GET | `/auth/admin` | Thông tin tài khoản nếu role hiện tại trong DB là admin; student nhận 403 |
| POST | `/learning-sessions` | `{mode,current_lesson_id?,title?}` → 201 phiên mới |
| GET | `/learning-sessions?limit=20&cursor=...` | `{items,next_cursor}`, hoạt động gần nhất trước |
| GET | `/learning-sessions/{id}` | Một phiên thuộc học sinh đang đăng nhập |
| PATCH | `/learning-sessions/{id}` | `{status:"completed"}` hoặc `"abandoned"` |
| PATCH | `/learning-sessions/{id}/title` | `{title:"Tên mới"}` → 200 phiên |
| POST | `/learning-sessions/{id}/resume` | Không cần body → 200 phiên active, ended_at=null |
| POST | `/learning-sessions/{id}/messages` | `{content}` → 201 `{messages,reply_mode}` |
| GET | `/learning-sessions/{id}/messages?limit=50&cursor=...` | `{items,next_cursor}` |

Ví dụ đăng ký:

```json
{"name":"Học sinh thử nghiệm","email":"student@example.com","password":"ExamplePass123!"}
```

Mật khẩu trong ví dụ chỉ dùng với môi trường thử riêng, không dùng làm mật khẩu thật.

`student` gồm `id,email,name,avatar_url,created_at,role`.
Phiên gồm `id,current_lesson_id,mode,status,started_at,ended_at,title,updated_at`.
Tin nhắn gồm `id,session_id,role,content,created_at,is_demo`.

### Phiên và phân trang

- `free_chat` không yêu cầu bài; `lesson/practice/quiz` yêu cầu `current_lesson_id` tồn tại. Các mode này mới lưu ngữ cảnh phiên, chưa triển khai chấm bài/quiz.
- Tạo phiên và tin nhắn không nhận `student_id`, `role` hay `metadata` từ trình duyệt.
- Chỉ chủ phiên được đọc/ghi/kết thúc phiên; phiên của người khác trả 404 như phiên không tồn tại.
- Lặp cùng trạng thái đóng trả lại kết quả cũ. Gửi tin vào phiên đã đóng trả 409; cần POST resume trước khi gửi tiếp. GET chỉ đọc và không tự mở lại phiên.
- Title 1–120 ký tự sau trim; từ chối tên trắng/rỗng, ký tự điều khiển/NUL/Unicode lỗi. Bỏ title hoặc null khi tạo dùng `Cuộc trò chuyện mới`; đổi tên yêu cầu title hợp lệ. Cho phép đổi nhiều lần, gồm cả phiên đã đóng.
- Limit từ 1 đến 100. `next_cursor=null` nghĩa là hết trang.
- Danh sách phiên sắp xếp giảm dần theo `updated_at,id`. Khi hoạt động làm thay đổi danh sách giữa hai trang, trả 409 `session_list_changed`; frontend bỏ cursor và thay danh sách từ trang đầu. Cursor phiên cũ theo started_at cần tải lại (422). Chi tiết và giới hạn trong tài liệu nâng cấp.
- Lần lấy tin đầu tiên trả trang **mới nhất**, nhưng các tin trong trang xếp cũ → mới. Dùng `next_cursor` để lấy trang cũ hơn và ghép **trước** danh sách hiện có.
- Tin gửi thành công được ghép **sau** danh sách. Các cursor dùng thời gian + UUID để không bỏ/trùng tin khi cùng timestamp.
- Nội dung tin 1–4.000 ký tự sau trim. System messages không trả về frontend.
- Mỗi lần gửi là một transaction: lưu tin học sinh và phản hồi demo cùng thành công hoặc cùng rollback. Khóa hàng phiên giữ thứ tự ghi và đồng bộ với thao tác đóng phiên.
- POST gửi tin chưa có khóa chống lặp request. Frontend cần khóa nút khi đang gửi và kiểm tra lịch sử trước khi gửi lại sau lỗi mạng không rõ kết quả.

### Auth và lỗi

- Token JWT HS256, kiểm tra issuer/audience/type/chữ ký/hạn dùng; mặc định 30 phút, cấu hình 1–60 phút.
- Kiểm tra tài khoản còn hoạt động và đọc vai trò hiện tại từ DB ở mỗi request riêng tư. Hạ vai trò/vô hiệu hóa có hiệu lực với token đang dùng; quyền admin không thay thế kiểm tra chủ sở hữu phiên.
- Sai mật khẩu 5 lần khóa đăng nhập 15 phút; bộ đếm được commit cả khi API trả 401.
- Lỗi tài khoản không tồn tại, sai mật khẩu, khóa/vô hiệu hóa dùng cùng thông báo đăng nhập.
- Response Auth và phiên học có `Cache-Control: no-store`.
- 401: chưa đăng nhập/token lỗi/hết hạn/thông tin đăng nhập sai; 403: thiếu quyền admin; 404: không thấy phiên/bài; 409: email đã đăng ký, phiên đã kết thúc hoặc danh sách phiên đã thay đổi; 422: dữ liệu/cursor không hợp lệ; 503: thiếu cấu hình hoặc dịch vụ DB không khả dụng.
- Lỗi nghiệp vụ: `{"detail":{"code":"session_not_found","message":"..."}}`. Lỗi validation: `{"detail":[{"loc":["body","..."],"msg":"...","type":"..."}]}`; không trả lại dữ liệu mật khẩu/token. Các lesson/health API cũ có thể trả `detail` dạng chuỗi.
- Chưa có refresh token, reset mật khẩu, xác minh email hoặc logout thu hồi token phía server. Frontend xóa token khi đăng xuất; bản sao token vẫn có hiệu lực tới lúc hết hạn hoặc tài khoản bị vô hiệu hóa. Khóa đăng nhập tạm thời không thu hồi token đã cấp.
- Giới hạn theo IP/đăng ký và chống lạm dụng toàn hệ thống nằm ở đợt hardening; khóa theo tài khoản hiện tại chưa thay thế các biện pháp đó.

## Phản hồi thử nghiệm

Mặc định `DEMO_REPLIES=false`: chỉ lưu tin học sinh, `reply_mode="none"`.
Đặt `DEMO_REPLIES=true` cùng `APP_ENV=development` hoặc `test`: backend thêm một tin assistant cố định, có `is_demo=true` và `reply_mode="demo"`. Frontend phải hiển thị nhãn thử nghiệm, không coi đây là trả lời kiến thức thật.

Không thể bật demo trong `production`. Không gọi API LLM, không đọc system prompt để tạo câu trả lời. TV1 có thể tiếp tục prompt độc lập; tích hợp AI thuộc mốc sau.

## Cấu hình và chạy

`backend/.env.example` đã được khôi phục theo xác nhận của người dùng; không chứa khóa/DSN thật. Không ghi đè `backend/.env` nếu đã tồn tại.

- `DATABASE_URL`: chọn rõ CSDL được phép sử dụng. API đăng ký, tạo phiên, gửi tin sẽ **ghi DB**. Development đã được phê duyệt và triển khai; bộ tests tự động mặc định vẫn dùng fixture riêng, không dùng Supabase.
- `JWT_SECRET`: tạo bí mật ngẫu nhiên riêng, tối thiểu 32 byte. Sinh bằng `python -c "import secrets; print(secrets.token_urlsafe(48))"`, tự điền vào `.env`.
- `ACCESS_TOKEN_MINUTES=30`; `CORS_ORIGINS` là các origin frontend cụ thể, phân tách dấu phẩy; không dùng `*`.
- Tuần 4 không cần OPENAI_API_KEY/GEMINI_API_KEY. Không đặt khóa bí mật vào biến frontend.
- Frontend dùng `VITE_API_URL` hoặc tiền tố `/api/v1`; Vite proxy local qua `API_PROXY_TARGET`. Không đặt khóa bí mật trong các biến frontend.

Sau khi chuẩn bị môi trường và CSDL thử được phép, từ `backend`:
```powershell
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Swagger theo lệnh chung: `http://127.0.0.1:8000/docs`. Runtime bàn giao dùng cổng 8001 và frontend 5173; cách khởi động lại ở biên bản triển khai. Backend mới yêu cầu 003 và 004; cả hai đã áp dụng trên development. Không chạy lại init_db.py/001/002/seed để thử Tuần 4.

## Chạy kiểm thử backend mà không dùng Supabase

Từ gốc repository, dùng Python đã cài dependencies và Node.js:
```powershell
python -m pip install -r backend/requirements-test.txt
pnpm --dir backend/tests install --frozen-lockfile --ignore-scripts
python -B -m pytest backend/tests/test_week4.py backend/tests/test_week4_history.py -q -p no:cacheprovider --junitxml=tmp/week4_upgrade/backend-results.xml
```

Nếu Node không có trong PATH, đặt `WEEK4_NODE` thành đường dẫn `node.exe`. Nếu dùng `backend/.venv`, thay `python` bằng `backend/.venv/Scripts/python.exe`.

Fixture ép tắt dotenv, bỏ DATABASE_URL ngoài môi trường, tạo JWT secret ngẫu nhiên và khởi động DB mới trong RAM tại 127.0.0.1/cổng tạm. Nó tạo các bảng cần từ schema 001, một bảng exercises tối giản và áp dụng migrations 003/004 local. Fixture legacy riêng kiểm tra bảo toàn dữ liệu/backfill/rollback. Không chạy seed hoặc extension pgvector.

Fixture là PostgreSQL WASM/PGlite qua psycopg. Kiểm tra được SQL, FK/constraint liên quan, commit/rollback và hành vi API; không thay thế kiểm thử PostgreSQL server hoặc tải cạnh tranh. Backup/restore native PostgreSQL và triển khai Supabase ngày 07/11 được ghi riêng trong biên bản, không cộng vào số tests fixture.

`backend/tests/test_browser.py` hiện điều phối `frontend/tests/week4-browser.mjs` với Vite/FastAPI/PGlite riêng và đã PASS 25 kiểm tra. Script `browser_smoke.mjs` cũ không thuộc bộ nghiệm thu hiện hành. Cách chạy browser riêng trong [README tests](../backend/tests/README.md); không cần chạy lại backend khi chỉ thay tài liệu/browser harness.

## Việc còn lại

1. Người dùng xem kết quả triển khai và duyệt commit/push riêng theo allowlist. Chưa stage/commit/push; không đưa file prompt ngoài phạm vi, ảnh thử, `.env`, archive hoặc khóa vào Git.
2. Lưu thêm một bản archive mã hóa và khóa ở hai nơi an toàn độc lập theo hướng dẫn phục hồi; bản hiện tại nằm ngoài repository trên máy này.
3. AI sinh câu trả lời, các API quản lý dữ liệu thật và những chức năng Auth chưa hỗ trợ nằm ngoài phạm vi Auth/History hiện tại; chỉ triển khai khi có yêu cầu tiếp theo.
