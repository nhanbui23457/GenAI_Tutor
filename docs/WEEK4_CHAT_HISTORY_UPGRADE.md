# Nâng cấp Tuần 4 — Auth và Chat History

Cập nhật 08/11/2026 (Asia/Bangkok). Nhánh `backend`, nền HEAD `90fff55e11ee60c1ea2c505cedcaa773c39ca3ba`. **Migration 003 đã triển khai trên Supabase development** sau backup/restore local PASS; cùng đợt đã bảo vệ ba bảng runtime và bổ sung 004 cho vai trò admin. Chưa commit/push/merge. Đây là hợp đồng lịch sử hiện hành; kết quả triển khai, Auth/admin và rủi ro gộp với dev xem [biên bản](WEEK4_DEPLOYMENT.md).

## Chức năng hoàn thành

Đã thực hiện theo thứ tự người dùng duyệt: backup mã hóa toàn public → restore PostgreSQL 17/pgvector cách ly → diễn tập quyền/003 → triển khai development → bổ sung và kiểm tra admin. Dữ liệu Tuần 5 được đối chiếu bằng số lượng/digest trước và sau; không import/embedding lại.

- Tạo phiên có tên tùy chọn, đổi tên nhiều lần cả khi phiên đang đóng. Tên mặc định: `Cuộc trò chuyện mới`.
- Phiên active gửi tin bình thường; completed/abandoned cũng cho nhập ngay khi mở lịch sử. Khi người dùng bấm Gửi, frontend gọi resume rồi mới gửi tin sau khi server xác nhận thành công. Giữ nguyên session ID, bài học, chế độ, started_at và toàn bộ tin cũ; đặt status về active, ended_at về NULL.
- GET chi tiết/lịch sử không sửa phiên. PATCH đóng phiên cũ giữ nguyên hợp đồng và tính lặp an toàn. Resume phiên đã active và đổi sang cùng tên không tạo hoạt động mới.
- `updated_at` cập nhật trong cùng transaction khi thêm tin, đổi tên, đóng/mở lại phiên. Danh sách xếp `updated_at DESC, id DESC`.
- Frontend có ô tên khi tạo và form đổi tên; không còn nút kết thúc/mở khóa phiên. Danh sách và đầu cuộc trò chuyện hiển thị ngày/tháng/năm, giờ/phút tạo từ `started_at` theo múi giờ trình duyệt; đổi tên/gửi thêm không đổi ngày tạo. Lịch sử vẫn lấy từ Database khi F5 và đăng nhập lại. Giữ nội dung bài học/bài tập và các trang TV3 khác.
- Hợp đồng lịch sử/JWT giữ nguyên; Auth bổ sung `student.role` và endpoint kiểm tra admin. Mọi thao tác phiên vẫn kiểm tra chủ sở hữu, kể cả admin; tài khoản khác nhận 404. Response riêng tư có `Cache-Control: no-store`.

## Hợp đồng API

Tiền tố `/api/v1`, cần `Authorization: Bearer <access_token>`. Body JSON chỉ nhận các trường được khai báo; không nhận student_id từ frontend.

| Method / đường dẫn | Request | Response |
|---|---|---|
| POST `/learning-sessions` | `{"mode":"free_chat","title":"Ôn tập Tin học"}` | 201 Session |
| GET `/learning-sessions?limit=20&cursor=...` | Không có body | 200 `{items,next_cursor}` |
| GET `/learning-sessions/{id}` | Không có body | 200 Session |
| PATCH `/learning-sessions/{id}` | `{"status":"completed"}` hoặc abandoned | 200 Session; chỉ đóng như API cũ |
| PATCH `/learning-sessions/{id}/title` | `{"title":"Tên mới"}` | 200 Session |
| POST `/learning-sessions/{id}/resume` | Không cần body | 200 Session |
| POST `/learning-sessions/{id}/messages` | `{"content":"Em muốn hỏi tiếp"}` | 201 `{messages,reply_mode}` như cũ |
| GET `/learning-sessions/{id}/messages?limit=50&cursor=...` | Không có body | 200 `{items,next_cursor}` như cũ |

Ví dụ Session sau resume:

```json
{
  "id": "8a64b45c-681e-41d1-a3fd-12d63c34bbd2",
  "current_lesson_id": null,
  "mode": "free_chat",
  "status": "active",
  "started_at": "2026-10-20T08:00:00Z",
  "ended_at": null,
  "title": "Ôn tập Tin học",
  "updated_at": "2026-10-28T10:00:00Z"
}
```

`title`: trim hai đầu, 1–120 ký tự Unicode sau trim; từ chối chuỗi trắng/rỗng, ký tự điều khiển, NUL, Unicode lỗi, kiểu dữ liệu khác và tên quá dài (422). Khi tạo, bỏ title hoặc gửi null dùng mặc định; khi đổi tên, title bắt buộc và không nhận null. Mode/current_lesson_id giữ quy tắc cũ: lesson/practice/quiz cần ID bài hợp lệ, free_chat không bắt buộc.

Gửi tin vào phiên đóng trả 409 `session_closed`. Đổi trạng thái completed thành abandoned qua PATCH cũ vẫn trả 409; cần resume rồi mới đóng bằng trạng thái khác. Lặp cùng trạng thái đóng trả nguyên phiên, giữ ended_at/updated_at. 401 cho token lỗi/hết hạn, 404 cho phiên không tồn tại hoặc không thuộc tài khoản; 503 che chẩn đoán database.

## Phân trang theo hoạt động

Cursor phiên mới có phiên bản `activity-v1`, phạm vi tài khoản, dấu vân tay danh sách và cặp `(updated_at,id)`. Dấu vân tay tính từ ID và updated_at của các phiên thuộc tài khoản; truy vấn dấu vân tay và trang dữ liệu cùng snapshot `REPEATABLE READ, READ ONLY`.

- Không có thay đổi: dùng keyset `< (updated_at,id)`; ID phá hòa khi timestamp bằng nhau.
- Có phiên được tạo/đổi tên/đóng/mở lại/thêm tin giữa hai trang: API trả **409 `session_list_changed`**. Frontend bỏ cursor và thay toàn bộ danh sách bằng trang đầu; không ghép tiếp trang cũ. Có thông báo để người dùng tải thêm lần nữa nếu cần.
- Sau thao tác ghi thành công trong tab, frontend tự tải lại trang đầu theo thứ tự API. Phiên đang xem ngoài trang đã tải được giữ thành lựa chọn riêng, không dùng làm mốc phân trang.
- Cursor phiên định dạng cũ theo started_at trả 422 `invalid_cursor`; tải lại danh sách để nhận cursor mới. Cursor là dữ liệu opaque, không phải quyền truy cập; SQL vẫn lọc student_id lấy từ JWT.
- Cursor tin nhắn giữ định dạng cũ theo `(created_at,id)`. Trang đầu lấy tin mới nhất, từng trang hiển thị cũ → mới; trang cũ ghép trước, tin vừa gửi ghép sau.

Thiết kế yêu cầu bắt đầu lại khi danh sách thay đổi, không duy trì snapshot xuyên nhiều request. Việc tính dấu vân tay phải đọc các phiên của tài khoản trên mỗi trang; chưa benchmark tài khoản có số lượng phiên rất lớn hoặc hoạt động liên tục. Đây là giới hạn đã biết, không phải bảo đảm phân trang vô hạn trong lúc có ghi liên tục.

## Mất phản hồi và quyền riêng tư

- Nếu POST tin nhắn đã commit nhưng phản hồi bị mất, frontend khóa gửi và yêu cầu `Tải lại lịch sử`; không tự POST lại. Sau tải lại, bản nháp được xóa và người dùng kiểm tra tin đã lưu trước khi gửi tiếp. Browser đã xác nhận chỉ một POST và một tin học sinh với nội dung đó.
- Nếu resume đã commit nhưng phản hồi bị mất, frontend báo rõ tin nhắn chưa được gửi, giữ bản nháp và khóa gửi; không tự resume lại hay POST tin. `Tải lại lịch sử` đọc trạng thái từ server và giữ bản nháp để người dùng chủ động bấm Gửi tiếp. GET không tự làm thay đổi trạng thái.
- Token hết hạn/401 xóa đăng nhập và đưa về trang login. Các phản hồi riêng tư đến muộn sau khi token/tài khoản đổi bị bỏ qua. Tài khoản khác không đọc/đổi tên/resume phiên qua URL trực tiếp.
- Chưa có idempotency key phía server cho POST tạo phiên/tin nhắn. Client khác tự retry POST vẫn có thể tạo trùng; giao diện hiện tại không tự retry khi kết quả chưa chắc chắn.

## Migration 003 và bảo toàn dữ liệu

File: [`backend/db/migrations/003_session_history.sql`](../backend/db/migrations/003_session_history.sql), theo sau 001 và 002 hiện có. Đã đối chiếu local và kiểm tra Supabase development READ ONLY ở lượt trước; schema tương thích, ba bảng runtime trống. Lượt cập nhật giao diện 30/10 không sửa SQL hoặc kiểm tra lại metadata.

1. Kiểm tra ba bảng runtime tồn tại, khóa ghi learning_sessions/chat_messages trong transaction; lock timeout 5 giây, statement timeout 120 giây.
2. Thêm `learning_sessions.title TEXT` và `updated_at TIMESTAMPTZ` nếu chưa có; kiểm tra kiểu cột nếu đã tồn tại.
3. Chỉ backfill trường mới còn NULL: tên mặc định; updated_at = lớn nhất của started_at, ended_at và MAX(chat_messages.created_at), gồm cả system messages. Không dùng NOW cho toàn bộ lịch sử cũ.
4. Đặt default/NOT NULL; CHECK tên 1–120 ký tự, không có khoảng trắng ASCII hai đầu/ký tự điều khiển; thêm index `(student_id, updated_at DESC, id DESC)`.
5. Thêm hai hàm/trigger riêng cho cập nhật hoạt động phiên và INSERT tin nhắn. Timestamp tăng đơn điệu trong phiên và cập nhật cùng transaction. Không sửa hàm `set_updated_at()` dùng ở các bảng khác.

Không DROP bảng/cột, không reset hoặc xóa dữ liệu. Không thay students, nội dung/ID/vai trò/thời điểm/metadata tin cũ, session context hoặc timestamp cũ. Không chạm RAG, 449 chunk/vector, source_documents, textbook_editions hoặc migration 001/002. Migration không đổi grant/RLS.

Kiểm thử local đã xác nhận backfill đúng cho phiên active không có tin, completed có tin muộn hơn ended_at và abandoned lấy thời điểm ended_at khi không có tin; đối chiếu toàn bộ hàng students/messages và mọi cột phiên cũ trước/sau. Chạy lại migration không đổi dữ liệu đã backfill. Cột title có kiểu không tương thích khiến transaction thất bại và không để lại updated_at.

### Triển khai development đã hoàn tất

**003 đã áp dụng lên project development `ttdjkownobhnelojuvel` ngày 07/11/2026.** Trình tự đã thực hiện:

1. Backup custom toàn public từ snapshot READ ONLY, mã hóa trước khi ghi đĩa ngoài Git. Restore strict trên PostgreSQL 17/pgvector 0.8.2: 20 bảng/587 hàng, 463 chunk/449 vector 384 chiều; schema và digests khớp.
2. Diễn tập `backend/db/rollout/week4_runtime_access.sql` + 003 trên bản sao. Xác nhận anon/authenticated bị từ chối ở cả ba bảng runtime; không sửa grants/RLS các bảng RAG.
3. Áp dụng bảo vệ ba bảng và nguyên SQL 003 trong một transaction development, đối chiếu trước COMMIT và kiểm tra lại sau COMMIT. Các bảng runtime lúc đó trống; không mất/chuyển đổi dữ liệu cũ. Không chạy lại 001/002, seed/import hoặc embedding.
4. Diễn tập và áp dụng 004 riêng cho `students.account_role`, sau đó kiểm thử ứng dụng. Cả 17 bảng ngoài runtime và vector giữ nguyên; xem bằng chứng và kết quả cuối ở biên bản triển khai.

Backend mới yêu cầu 003 và 004 đã có. Khi triển khai môi trường khác, cần kiểm tra quyền, backup/restore và dữ liệu môi trường đó; kết quả development trống không chứng minh thời gian khóa trên dữ liệu lớn. Phiên bản ứng dụng cũ vẫn dùng được trên schema bổ sung nhờ default và trigger; rollback sau COMMIT ưu tiên quay lại ứng dụng cũ **giữ nguyên cột/index/trigger mới và dữ liệu**. Nếu SQL chưa COMMIT, ROLLBACK toàn transaction. Không cung cấp rollback xóa cột hoặc xóa lịch sử. Nếu cần hoàn tác database sau COMMIT do sự cố thực tế, phải review riêng để tránh mất dữ liệu phát sinh sau backup.

## Kiểm thử thay đổi giao diện — 30/10/2026

**14/14 browser PASS** trong 1 bài pytest điều phối (lượt cuối 11,00 giây); TypeScript, ESLint toàn frontend và Vite production build PASS. Đã xem ảnh desktop 1280px/mobile 390px. Lần chạy sandbox đầu bị chặn TCP localhost trước khi vào browser; hai lượt có quyền loopback đều PASS, lượt cuối bổ sung kiểm tra gửi tin sau login lại. Đây vẫn là 14 ca riêng biệt, không cộng số lần chạy.

14 kiểm tra browser tập trung trong `frontend/tests/week4-history-browser.mjs`: ngày giờ tạo cố định khác ngày cập nhật; đổi tên hai lần; gửi phiên active đúng một lần; chọn phiên completed chỉ đọc; gửi tiếp tự resume đúng phiên; F5 phiên abandoned và gửi tiếp; mất phản hồi resume không gửi tin và giữ bản nháp; tải lại rồi chủ động gửi không trùng; mất phản hồi tin đã lưu không tự gửi lại; F5 giữ tên/ngày/tin; logout/login và nhắn tiếp; mobile; quyền riêng tư; không có lỗi JavaScript.

Bằng chứng riêng: `tmp/week4_simple_history/browser/results.json`, `browser-results.xml` và ảnh desktop/mobile trong thư mục `browser/` (đã ignore). Dùng fixture PGlite mới trong RAM với API thật; chỉ fixture đặt ngày tạo mẫu để kiểm tra chính xác giờ/ngày, không thay default schema ứng dụng. Không chạy lại 57 backend hoặc toàn bộ 25 browser. Bộ browser đầy đủ được cập nhật cho giao diện mới nhưng không được tính là đã chạy lại.

## Kết quả kiểm thử nền — 28/10/2026

Ngày 28/10/2026, hoàn tất browser lúc 18:00 giờ Asia/Bangkok. Mọi phép ghi của lượt kiểm thử nền này dùng PGlite trong RAM trên 127.0.0.1; backend fixture ép tắt dotenv và thay DATABASE_URL. Kết quả Supabase ngày 07/11 nằm riêng ở biên bản triển khai.

| Phạm vi | Kết quả |
|---|---|
| Backend Auth/History cũ + nâng cấp/migration | **57/57 PASS** (31 cũ + 26 mới), 37,31 giây |
| Browser Chrome headless, frontend → FastAPI → PGlite | **25/25 kiểm tra PASS** trong 1 bài pytest điều phối, 24,89 giây |
| TypeScript `tsc -b` | PASS |
| ESLint toàn frontend | PASS |
| Vite production build | PASS |
| Desktop 1280px / mobile 390px | Không tràn ngang; đã xem ảnh local |

25 kiểm tra browser: bảo vệ chat khi chưa login; đăng ký/prefill email; trùng email; sai mật khẩu; login/hồ sơ; đặt tên/đổi tên hai lần; gửi tin/nhãn demo; F5; mất phản hồi POST tin; phân trang tin; đóng phiên; GET phiên đóng; mất phản hồi resume; thêm tin cùng ID và giữ mọi trường tin cũ; nút resume; cursor cũ bị vô hiệu khi có hoạt động mới; phân trang/chuyển phiên; mobile; lỗi 503 hồ sơ; logout/login giữ lịch sử; server 401; token hết hạn; tài khoản mới không thấy lịch sử khác; URL phiên người khác không lộ nội dung/nút sửa; không có lỗi JS runtime.

Chỉ fault injection tại trình duyệt cho hai phản hồi POST bị mất và GET /auth/me trả 503; thao tác thành công dùng API/SQL thật. 57 bài backend không chạy lại sau khi đã PASS vì phần hoàn tất chỉ cập nhật browser harness, đường dẫn bằng chứng và tài liệu. Lần chạy sandbox ban đầu bị chặn kết nối loopback; kết quả PASS là lượt được phép chạy local đầy đủ.

Bằng chứng local được bỏ ngoài commit:

- `tmp/week4_upgrade/backend-results.xml`
- `tmp/week4_upgrade/browser-results.xml` (1 bài điều phối, không phải 1 kiểm tra UI)
- `tmp/week4_upgrade/browser/frontend-browser-results.json` (25 tên kiểm tra)
- `tmp/week4_upgrade/browser/frontend-desktop.png`, `frontend-mobile.png`

### Chạy lại khi có thay đổi cần xác minh

Từ gốc repository, sau khi đã có dependencies Python/backend/tests/frontend:

```powershell
$env:WEEK4_NODE = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
$env:WEEK4_FRONTEND = (Resolve-Path frontend).Path
$env:WEEK4_BROWSER_CASE = 'full'
& .\backend\.venv\Scripts\python.exe -B -m pytest backend/tests/test_browser.py -q -s -p no:cacheprovider --junitxml=tmp/week4_upgrade/browser-results.xml
```

Nếu Node có trên PATH, không cần WEEK4_NODE. Harness tự khởi động và dừng tất cả server/DB local; script browser yêu cầu cờ fixture do harness đặt. Không chạy trực tiếp với backend/Supabase đang dùng. Bộ backend chỉ chạy khi thay đổi ảnh hưởng: `python -B -m pytest backend/tests/test_week4.py backend/tests/test_week4_history.py -q -p no:cacheprovider`. Chi tiết dependencies và build/lint tại [hướng dẫn tests](../backend/tests/README.md) và README frontend.

## Phạm vi file và giới hạn

| Nhóm | File sửa/tạo |
|---|---|
| API/backend | `backend/app/api/routes/sessions.py`, `backend/app/schemas/session.py`, `backend/app/services/session_service.py`, mới `backend/app/core/session_pagination.py` |
| Database | mới `backend/db/migrations/003_session_history.sql` |
| Frontend | `frontend/src/lib/api.ts`, `frontend/src/lib/useTutor.ts`, `frontend/src/pages/AITutor.tsx` |
| Tests | `backend/tests/conftest.py`, `start_test_db.mjs`, `test_browser.py`, mới `test_week4_history.py`, `frontend/tests/week4-browser.mjs`, mới `frontend/tests/week4-history-browser.mjs` |
| Tài liệu | `backend/tests/README.md`, `docs/WEEK4_HANDOFF.md`, `docs/WEEK4_FRONTEND_INTEGRATION.md`, tài liệu này |

Đã kiểm thử ghi trên Supabase development trong lượt triển khai ngày 07/11; chưa kiểm thử tải nhiều transaction cạnh tranh hoặc hiệu năng ở quy mô lớn. Chưa có AI sinh câu trả lời thật trong chat, refresh token, reset mật khẩu, xác minh email hoặc thu hồi JWT khi logout; các giới hạn Auth/demo có từ trước vẫn giữ nguyên. Nâng cấp này không tích hợp AI và không chạy lại 123 E2E Tuần 5.

Ba tệp untracked cũ được giữ nguyên: `backend/rag/week5/.review_work/cd4_pdf_30_32.jpg`, `backend/rag/week5/.review_work/preservation.json`, `data_pipeline/prompts/SYSTEM PROMPT V2.docx`. File prompt khác đang untracked cũng ngoài phạm vi. Không sửa/đọc nội dung các tệp này. `.env` thật không thay đổi. Bằng chứng/ảnh thử nằm dưới `/tmp/` đã ignore; archive và khóa ở ngoài repository. Chỉ stage allowlist sau khi người dùng duyệt; không dùng `git add .`.

Blocker Docker/backup đã được giải quyết; không cần duyệt hoặc chạy lại deployment đã hoàn tất. Commit/push vẫn cần phê duyệt riêng và chưa được thực hiện. Phạm vi file Auth/admin bổ sung được ghi ở biên bản triển khai.
