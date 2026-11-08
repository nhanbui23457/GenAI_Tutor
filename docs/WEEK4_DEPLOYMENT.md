# Nghiệm thu Tuần 4 — GenAI_Tutor

Ngày báo cáo: **08/11/2026**, Asia/Bangkok. Phạm vi: Auth, Student/Admin và Chat History. Không triển khai Tuần 6. Các thao tác triển khai và browser được lưu với timestamp UTC trong bằng chứng local.

**Kết luận: chức năng Tuần 4 trên working tree nhánh `backend` đạt các kiểm tra đã thực hiện. Nghiệm thu bản tích hợp trên `dev` còn BLOCKED vì chưa được gộp và chưa chạy kiểm thử trên phiên bản của TV3.** Không có commit/push/merge, checkout, reset hoặc rebase trong đợt này.

## Chức năng thực tế

- Đăng ký/đăng nhập qua FastAPI + psycopg, lưu tài khoản thật trên Supabase development GenAI_Tutor, ref `ttdjkownobhnelojuvel`. Mật khẩu lưu bằng Argon2, không lưu mật khẩu/token vào báo cáo hoặc Git.
- Public signup luôn tạo student. Đã tạo **một admin theo yêu cầu**; quyền admin đọc từ DB tại mỗi request, không tin role client gửi. Endpoint `/api/v1/auth/admin` trả 200 cho admin, 403 cho student, 401 nếu chưa đăng nhập/vô hiệu hóa.
- Bảo vệ `/admin`, `/admin/questions`, `/admin/lessons`, `/students`; menu quản trị theo vai trò. Các trang quản lý vẫn dùng dữ liệu mẫu và có thông báo rõ, chưa có API CRUD quản lý dữ liệu thật.
- Tạo và đổi tên phiên; hiển thị giờ/phút, ngày/tháng/năm tạo từ `started_at`. Đổi tên/gửi thêm không đổi ngày tạo. Lịch sử giữ được sau F5 và đăng xuất/đăng nhập lại.
- API đóng phiên vẫn hoạt động. Giao diện cho nhập ngay khi mở phiên đã đóng; bấm Gửi sẽ resume rồi mới gửi tin. Không cần nút mở khóa. Mỗi tài khoản chỉ đọc/ghi phiên của mình; admin cũng không được đọc chat của tài khoản khác.
- Mất phản hồi gửi tin: không tự POST lại; yêu cầu tải lịch sử để xác nhận. Mất phản hồi resume: chưa gửi tin, giữ bản nháp, chờ người dùng tải lại và chủ động gửi. Các ca lỗi mạng này đã PASS trong bộ local trước đó, không được tính là mới chạy lại trên Supabase.

## Migration và bảo vệ dữ liệu

| Thành phần | Trạng thái thực tế |
|---|---|
| Backup + restore native PostgreSQL cách ly | PASS trước khi ghi Supabase |
| `backend/db/rollout/week4_runtime_access.sql` | Đã triển khai: REVOKE quyền PUBLIC/anon/authenticated trên đúng ba bảng runtime; ENABLE RLS, không FORCE RLS; giữ quyền backend owner |
| `003_session_history.sql` | Đã triển khai, nguyên SQL đã review; thêm title/updated_at, backfill NULL, index và hai trigger lịch sử |
| `004_account_roles.sql` | Đã diễn tập và triển khai riêng; thêm account_role TEXT NOT NULL DEFAULT student, CHECK student/admin; giữ nguyên các cột/dữ liệu cũ |
| Kiểm tra sau COMMIT | PASS, schema/data fingerprints khớp bản diễn tập; không sửa 17 bảng ngoài runtime |
| Kiểm tra cuối READ ONLY | PASS: RLS bật trên ba bảng; cả sáu cặp role/bảng đều không có quyền table/column; không có thay đổi DB trong lần kiểm tra này |

003 và bảo vệ runtime được thực hiện trong một transaction có kiểm tra trước COMMIT. 004 có transaction riêng và kiểm tra sau COMMIT. Không chạy lại 001/002, init_db.py, seed/import hoặc embedding. Ba bảng runtime trống tại thời điểm migration; không suy rộng thời gian lock/backfill này sang database lớn.

SHA-256 SQL đã triển khai:

- 003: `7a43bf81ba8a9d2cead0e46eca08e3edaddaf7f6c7471fec8aab3e68338c1c12`
- 004: `3beaf90aebe37eb34707130167f8b9c34518bf687b21c781b7a1bd444c7ed016`

Data API vẫn ON/public vẫn exposed; không đổi Dashboard. Việc chặn ba bảng thực hiện bằng ACL/RLS. Backend tiếp tục truy cập bằng role đã kiểm tra; không mở quyền trực tiếp cho frontend. Các grant/RLS của bảng RAG không thay đổi.

Sau dọn fixture: `students=1` (admin), `learning_sessions=0`, `chat_messages=0`. Chỉ xóa tài khoản thử có email ngẫu nhiên, ID và vai trò student khớp đợt chạy; các phiên/tin của đúng tài khoản đó được xóa theo FK cascade. Không xóa tài khoản admin hoặc dữ liệu khác. Các ID fixture nằm trong bằng chứng local, không cần đưa vào Git.

## Backup và phục hồi

Backup **schema/data ứng dụng trong public**, không phải toàn bộ Supabase project. Đã giữ bảng, index, constraints, triggers, functions, policies và ACL thuộc phạm vi public; dependency bên ngoài là `extensions.vector`. Không sao lưu Supabase Auth/Storage/Vault hoặc mật khẩu role hệ thống.

- Nguồn PostgreSQL **17.11**; tools pg_dump/pg_restore/psql và local server **17.10**; cùng major 17 nhưng khác minor, đã kiểm chứng restore thực tế. pgvector **0.8.2** ở schema extensions.
- Docker Desktop 4.97.0, Docker Client/Engine 29.9.2, WSL 2. Image pgvector chính thức `0.8.2-pg17-bookworm`, cố định platform digest `sha256:e04af45eb526378554a24ed05b37d9ea56fd623feca9adf264d4f47d875c9a93`.
- pg_dump custom toàn public qua Session pooler 5432, chung exported snapshot `REPEATABLE READ READ ONLY` với phép đối chiếu. Không dùng transaction pooler để backup.
- Archive được mã hóa **AES-256-GCM trước khi ghi đĩa**, nằm ngoài Git. Khóa 256 bit ở thư mục riêng ngoài Git; hai thư mục giới hạn ACL cho tài khoản Windows hiện tại và SYSTEM.
- Archive: `C:\Users\sunfl\GenAI_Tutor_Recovery\genai_after_week5_20261107T154009Z.dump.aesgcm`
- SHA-256 archive mã hóa: `0481cdf9799f95b1c11cd5fd8ca623e3548caa87de666439ce36dd66a19746d9`
- Manifest, helper `archive_crypto.mjs` và `README_RECOVERY.txt` ở cùng thư mục archive. Khóa ở `C:\Users\sunfl\GenAI_Tutor_Recovery_Keys`; không in nội dung khóa. Helper chỉ cần Node.js built-in crypto/fs, không phụ thuộc profile Windows; đã giải mã độc lập và kiểm tra từ chối ciphertext bị sửa.
- Restore vào container mới `genai-week4-restore-20261107`, DB `genai_restore_check_week4`, port nội bộ 55487, network=none, không publish port host, PGDATA tmpfs. Không có credential nguồn trong container.
- Restore strict `--single-transaction --exit-on-error`, không disable trigger. Tạo pgvector và role NOLOGIN giả lập trước; không sao chép mật khẩu role. Điều chỉnh local duy nhất về ACL: khôi phục USAGE mặc định của PUBLIC trên schema public sau khi tạo schema rỗng; đối chiếu đúng snapshot, không sửa archive gốc.
- Kết quả: **20 bảng, 587 hàng**, schema/data/vector digests khớp. 188 cột, 132 constraints, 67 index, 1 function, 6 trigger, 0 policy ở snapshot trước migration. Không còn đối tượng public bị lỗi hoặc bỏ qua khi restore.

Các số lượng được bảo toàn: **3 book_series, 5 textbook_editions, 12 source_documents, 463 rag_chunks**, gồm **449 vector có đủ 384 chiều và 14 chunk legacy không có embedding**; các bảng knowledge, lessons, exercises và liên kết giữ nguyên. Digest vector nguồn/restore/sau triển khai: `041bb1cf127c75d378526d8beb076d8aaf1fa3d634a9855f7d4039fc8516bef4`.

Để phục hồi độc lập: giữ archive + manifest + helper; giữ khóa ở nơi an toàn riêng, nên có bản lưu ngoài máy hiện tại. Dựng PostgreSQL 17/pgvector 0.8.2 và DB mới cách ly, tạo dependency/role theo manifest, giải mã vào binary stdin của pg_restore bằng Python subprocess, đối chiếu lại counts/digests. Không pipe binary qua PowerShell 5 text pipeline; không tạo dump rõ trên đĩa thường. Container tmpfs là môi trường diễn tập, không phải bản backup lâu dài. Không restore đè nguồn; bản archive là trạng thái **trước** migrations/admin, nên không chứa dữ liệu phát sinh sau đó.

## Kiểm thử và phân loại lỗi

| Phạm vi | PASS | FAIL còn mở | BLOCKED |
|---|---:|---:|---:|
| Backend Auth/admin liên quan, chạy lại ở lần chốt | 28 | 0 | 0 |
| Browser live trên working tree hiện tại | 14 kiểm tra riêng biệt | 0 | 0 |
| TypeScript / ESLint / Vite build | 3 bước | 0 | 0 |
| Nghiệm thu bản tích hợp trên dev của TV3 | Chưa chạy | Chưa xác định | 1 phạm vi tích hợp |

Backend có 13 ca bị deselect bởi bộ lọc, không phải PASS hay BLOCKED. Không chạy lại toàn bộ 57 backend hoặc 25 browser cũ. Kết quả nền 57/57 và 25/25 là bằng chứng trước đó; bộ local ngày tạo/nhắn tiếp/lỗi mạng 14/14 cũng là bằng chứng trước đó, không cộng gộp vào số ca live mới.

Browser live: lượt đầu đạt 12 kiểm tra rồi dừng với TimeoutError ở lần đăng nhập admin sau tài khoản học sinh. Lượt chẩn đoán hẹp xác nhận `login_admin_destination`, trang thực tế `/ai-tutor`: navigation tới cùng `/login` giữ React Router history state và đường dẫn quay lại. Đây là **lỗi kỳ vọng của harness**, không phải lỗi xác thực/phân quyền hay mất dữ liệu. Sửa harness mở một navigation login mới rồi chạy riêng hai ca còn lại. Có hai lượt chưa hoàn tất được giữ trong bằng chứng; không báo đó là một lượt 14/14 liên tục.

Hai ca cuối đều **PASS**:

1. `admin_does_not_read_another_accounts_private_chat`: dùng JWT admin gọi chi tiết và danh sách tin của phiên do tài khoản thử sở hữu, cả hai trả 404.
2. `mobile_layout_and_browser_runtime_pass`: viewport 390×844 không tràn ngang, không có pageerror JavaScript trong lượt kiểm tra.

12 ca trước gồm bảo vệ route khi chưa login, login/admin destination, xác nhận quyền ở bốn route quản trị, F5/menu admin, logout chặn truy cập, đăng ký thật, student login/điều hướng, student bị chặn admin, tạo/đổi tên giữ ngày tạo, tin giữ sau F5, đóng/resume/nhắn tiếp cùng phiên và logout/login giữ lịch sử.

Lỗi môi trường ban đầu `tenant/user not found`/DNS đã hết sau khi người dùng xác nhận Active/Healthy; backup, triển khai và browser thật đều kết nối thành công. Connector GitHub không truy cập được repository; đã dùng remote Git có sẵn để đối chiếu chỉ đọc. Không còn blocker môi trường cho nghiệm thu working tree hiện tại.

Bằng chứng máy đọc nằm trong `tmp/week4_backup_restore/` đã ignore:

- `backup-restore-result.json`, `history-rehearsal.json`, `history-deployment.json`, `admin-schema-deployment.json`.
- `admin-backend-final-results.xml`: 28 PASS; `application-rollout-result.json`: admin, cleanup, runtime counts và bảo toàn dữ liệu ngoài runtime.
- `live-browser-attempt-20261107T160256Z.json`: 12 ca đạt, lượt bị dừng; `live-browser-attempt-20261107T160544Z.json`: chẩn đoán hẹp.
- `live-browser-attempt-20261107T160751Z.json` và `live-browser/results.json`: 2/2 cuối PASS.
- `final-readonly-audit.json`: kiểm tra chỉ đọc ACL/RLS, counts và digest vector; `final-review.json`: tổng hợp kiểm tra, hash các file trong phạm vi và đối chiếu dev.

## Nhánh dev và rủi ro gộp

Working branch vẫn là `backend`, HEAD `90fff55e11ee60c1ea2c505cedcaa773c39ca3ba`. Remote dev xác nhận qua ls-remote: **`f0c396ae2e41186c9af409fe1e37dc0d0276e67f`**, commit “Kết nối FE với API Chatbot”. Merge base với HEAD hiện tại chính là `90fff55e...`. Chỉ fetch object bằng `--no-tags --no-write-fetch-head --refmap=` để đọc diff; branch refs, index và working tree không bị đổi bởi fetch. `dev` local và `origin/dev` hiện còn cũ, không dùng chúng để khẳng định trạng thái remote mới nhất.

| File cùng thay đổi | Rủi ro và nội dung cần giữ khi được phép gộp |
|---|---|
| `frontend/src/lib/useTutor.ts` | **Cao**: TV3 đổi luồng hiển thị tin tạm/gửi/đồng bộ; Tuần 4 thêm rename, resume, updated_at, xử lý cursor thay đổi và kết quả ghi chưa chắc chắn. Không chọn toàn bộ ours/theirs; cần kết hợp theo từng hành vi. |
| `frontend/src/lib/api.ts` | Thêm Student.role/adminMe, Session.title/updated_at, rename/resume/cursor của Tuần 4, đồng thời giữ hàm SSE streamMessage của TV3. |
| `frontend/src/pages/AITutor.tsx` | Giữ MarkdownMessage và hiển thị xuống dòng của TV3; giữ form đổi tên, ngày tạo và khả năng nhắn tiếp phiên đóng của Tuần 4. |
| `backend/app/api/routes/sessions.py` | Dev bổ sung endpoint stream, Tuần 4 thêm title/resume. Giữ cả route cần thiết, rà soát sở hữu phiên và quy tắc không gửi trùng khi lỗi/mất phản hồi. |

Đây là kết quả so sánh nguồn, **chưa chạy merge để chứng minh có hay không có conflict văn bản**. Các component 8 dạng câu hỏi, Markdown, dependencies và tests riêng của TV3 không bị sửa/ghi đè. Dev mới chưa có toàn bộ nâng cấp history/admin đang uncommitted ở đây; không thể thay bản frontend hiện tại bằng dev rồi dùng kết quả PASS cũ làm nghiệm thu.

Sau khi chủ dự án duyệt cách gộp: giữ cả hai phía trong một nhánh tích hợp riêng; review kỹ bốn file trên; giữ các component/lockfile của TV3; cập nhật mock/type Student/Session trong tests nếu thiếu trường mới. Sau gộp cần chạy TypeScript, lint, build và tests Markdown/API stream/useTutor của TV3; chạy các ca Auth/admin, history/resume/phân trang và mất phản hồi bằng fixture cách ly. Kiểm tra cả DEMO_REPLIES=false và đường stream để không coi tin đã lưu nhưng chưa có assistant là lý do tự gửi lại. Chỉ sau đó mới xác nhận bản tích hợp dev PASS; không triển khai LLM/Tuần 6 trong bước này.

## Cách mở ứng dụng và giới hạn còn lại

Trên máy bàn giao, frontend `http://127.0.0.1:5173/login`, API `http://127.0.0.1:8001`, Swagger `/docs`. Tài khoản admin dùng thông tin đã được chủ dự án cung cấp; không ghi mật khẩu trong tài liệu. Đăng ký mới tạo student và lưu vào Supabase thật.

Hai tiến trình local dùng helper trong tmp, secret JWT riêng ngoài Git và cấu hình nguồn đã kiểm tra. Khi cần chạy lại sau khi dừng máy, từ gốc repo mở hai terminal riêng (chỉ khi các cổng tương ứng chưa có server):

```powershell
& .\backend\.venv\Scripts\python.exe -B tmp/week4_backup_restore/serve_application.py backend
```

```powershell
& .\backend\.venv\Scripts\python.exe -B tmp/week4_backup_restore/serve_application.py frontend
```

Đây là helper local theo máy hiện tại, không phải cấu hình triển khai web public. JWT secret giữ ngoài repository giúp token không đổi tùy ý giữa các lần khởi động. Không chạy lại script deployment/bootstrap chỉ để mở ứng dụng.

Chưa có AI sinh câu trả lời, API CRUD quản trị, refresh token, xác minh email, reset password hoặc thu hồi JWT phía server khi logout; chưa thử tải lớn/nhiều transaction cạnh tranh. Những giới hạn này đã nêu rõ, không được coi là chức năng đã hoàn thành. Không có lỗi ứng dụng Tuần 4 còn mở từ các ca đã chạy; phần tích hợp dev chưa được nghiệm thu.

## File cần đưa vào bản gộp sau khi duyệt

Danh sách đầy đủ gồm thay đổi Tuần 4 đang có từ trước và phần admin/bàn giao bổ sung; không phải mọi file đều được sửa lại trong lần chốt. Manifest ghi SHA-256 từng file để bảo vệ bản đã kiểm tra. Chỉ stage theo danh sách được review, không dùng `git add .`.

| Trạng thái Git | File |
|---|---|
| M — sửa | `backend/app/api/dependencies.py` |
| M — sửa | `backend/app/api/routes/auth.py` |
| M — sửa | `backend/app/api/routes/sessions.py` |
| ?? — mới | `backend/app/core/session_pagination.py` |
| M — sửa | `backend/app/schemas/auth.py` |
| M — sửa | `backend/app/schemas/session.py` |
| M — sửa | `backend/app/services/auth_service.py` |
| M — sửa | `backend/app/services/session_service.py` |
| ?? — mới | `backend/db/migrations/003_session_history.sql` |
| ?? — mới | `backend/db/migrations/004_account_roles.sql` |
| ?? — mới | `backend/db/rollout/week4_runtime_access.sql` |
| M — sửa | `backend/tests/README.md` |
| M — sửa | `backend/tests/conftest.py` |
| M — sửa | `backend/tests/start_test_db.mjs` |
| M — sửa | `backend/tests/test_browser.py` |
| M — sửa | `backend/tests/test_week4.py` |
| ?? — mới | `backend/tests/test_week4_admin.py` |
| ?? — mới | `backend/tests/test_week4_history.py` |
| ?? — mới | `docs/WEEK4_CHAT_HISTORY_UPGRADE.md` |
| ?? — mới | `docs/WEEK4_DEPLOYMENT.md` |
| M — sửa | `docs/WEEK4_FRONTEND_INTEGRATION.md` |
| M — sửa | `docs/WEEK4_HANDOFF.md` |
| M — sửa | `frontend/src/App.tsx` |
| M — sửa | `frontend/src/auth/AuthProvider.tsx` |
| ?? — mới | `frontend/src/auth/RequireAdmin.tsx` |
| M — sửa | `frontend/src/auth/useAuth.ts` |
| M — sửa | `frontend/src/components/layout/MainLayout.tsx` |
| M — sửa | `frontend/src/lib/api.ts` |
| M — sửa | `frontend/src/lib/useTutor.ts` |
| M — sửa | `frontend/src/pages/AITutor.tsx` |
| M — sửa | `frontend/src/pages/Login.tsx` |
| M — sửa | `frontend/tests/week4-browser.mjs` |
| ?? — mới | `frontend/tests/week4-history-browser.mjs` |
| ?? — mới | `frontend/tests/week4-live-rollout.mjs` |

Ngoài phạm vi, giữ nguyên và loại khỏi commit Tuần 4: `backend/rag/week5/.review_work/cd4_pdf_30_32.jpg`, `backend/rag/week5/.review_work/preservation.json`, `data_pipeline/prompts/SYSTEM PROMPT V2.docx`, `data_pipeline/prompts/Prompt theo kiểu Socratic.docx`. Không đọc/sửa các file này trong đợt chốt. Không đưa .env, khóa, archive, ảnh hay bằng chứng tmp vào commit. Index vẫn trống; chưa stage/commit/push. Dừng sau báo cáo để chủ dự án kiểm tra và duyệt bước tiếp theo.
