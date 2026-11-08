# Kiểm thử Backend Tuần 4

Chạy từ gốc repository:
```powershell
python -m pip install -r backend/requirements-test.txt
pnpm --dir backend/tests install --frozen-lockfile --ignore-scripts
python -B -m pytest backend/tests/test_week4.py backend/tests/test_week4_history.py -q -p no:cacheprovider --junitxml=tmp/week4_upgrade/backend-results.xml
```

Python 3.10+ và Node.js cần có trên máy. Có thể đặt `WEEK4_NODE` thành đường dẫn Node nếu không có trong PATH. PGlite/Playwright chỉ là dependency kiểm thử; ứng dụng vẫn dùng FastAPI + PostgreSQL/pgvector.

Fixture không đọc `.env`, không sử dụng DATABASE_URL sẵn có và không kết nối Supabase. Mỗi lượt tạo PostgreSQL WASM trong RAM trên loopback và tự dừng khi hoàn tất. Các tài khoản/lesson/tin nhắn trong tests đều là dữ liệu giả trong DB đó.

Bộ Auth/history nền gồm 57 ca: 31 ca cũ và 26 ca nâng cấp title/resume/updated_at/phân trang/migration. Bộ admin mới nằm riêng ở `test_week4_admin.py`. Fixture mặc định áp dụng SQL 003/004 trong RAM; fixture `--legacy-schema` giữ schema cũ để kiểm tra bảo toàn/backfill, chạy lại migration và rollback khi cột có kiểu không tương thích.

Giới hạn: đây không phải kiểm thử PostgreSQL server nhiều kết nối cạnh tranh, toàn schema/pgvector/RLS hoặc dữ liệu Supabase thật. Xem [bàn giao](../../docs/WEEK4_HANDOFF.md).

Kiểm thử trình duyệt đầy đủ (25 kiểm tra trong một bài pytest điều phối):

```powershell
$env:WEEK4_FRONTEND = (Resolve-Path frontend).Path
$env:WEEK4_BROWSER_CASE = 'full'
python -B -m pytest backend/tests/test_browser.py -q -s -p no:cacheprovider --junitxml=tmp/week4_upgrade/browser-results.xml
```

Cần dependencies frontend và Chrome; có thể đặt `WEEK4_BROWSER_CHANNEL` nếu dùng trình duyệt khác đã cài. Harness tự mở PGlite, FastAPI và Vite trên loopback/cổng tạm, đặt proxy tới đúng API local và dừng các tiến trình sau test. Không cần server đang chạy hoặc sửa `.env`. Script được chạy là `frontend/tests/week4-browser.mjs`; `browser_smoke.mjs` là script cũ, không thuộc bộ nghiệm thu hiện hành.

Script browser yêu cầu cờ `WEEK4_LOCAL_FIXTURE=1` do harness cung cấp; dùng lệnh pytest trên thay vì chạy trực tiếp với một backend chưa xác định. JSON kết quả và ảnh desktop/mobile nằm trong `tmp/week4_upgrade/browser/`, đã được `.gitignore` loại khỏi commit. Xem [bàn giao nâng cấp](../../docs/WEEK4_CHAT_HISTORY_UPGRADE.md) để biết hợp đồng API, giới hạn và kết quả thực tế.

Kiểm tra tập trung cho thay đổi ngày tạo và nhắn tiếp phiên cũ (30/10/2026), không cần chạy lại 57 backend hoặc toàn bộ 25 browser:

```powershell
$env:WEEK4_FRONTEND = (Resolve-Path frontend).Path
$env:WEEK4_BROWSER_CASE = 'history'
python -B -m pytest backend/tests/test_browser.py -q -s -p no:cacheprovider --junitxml=tmp/week4_simple_history/browser-results.xml
```

Chạy `frontend/tests/week4-history-browser.mjs`, gồm 14 kiểm tra: ngày tạo khác ngày cập nhật, đổi tên, gửi phiên active/completed/abandoned, F5, logout/login rồi gửi tiếp, lỗi mất phản hồi resume/tin nhắn không tự gửi trùng, mobile và quyền riêng tư. Chỉ fixture mới trong RAM đặt default started_at cố định; không sửa schema ứng dụng hoặc dữ liệu bên ngoài. JSON và ảnh ở `tmp/week4_simple_history/browser/`, đã ignore.

Nghiệm thu Auth/admin ngày 08/11 (không chạy lại toàn bộ 57/25):

```powershell
python -B -m pytest backend/tests/test_week4_admin.py backend/tests/test_week4.py -q -p no:cacheprovider -k 'admin or role or registration or duplicate_email or failed_login or invalid_tokens or disabled_account or cross_student or private_responses' --junitxml=tmp/week4_backup_restore/admin-backend-final-results.xml
```

Các ca kiểm tra student không tự đăng ký admin, quyền được đọc từ DB dù JWT cũ/claim giả, hạ quyền/vô hiệu hóa, admin không đọc chat người khác, constraint vai trò và 004 giữ dữ liệu cũ/chạy lại an toàn.

`frontend/tests/week4-live-rollout.mjs` là harness riêng cho đợt triển khai development đã được phép, không được fixture pytest gọi. Nó yêu cầu project ref chính xác, frontend loopback và credential qua stdin; không lưu password/token hoặc ảnh. Biến `WEEK4_LIVE_CASE=admin_switch` chỉ chạy 2 ca quyền riêng tư/mobile còn lại. Script điều phối local trong tmp tạo fixture có ID riêng, xóa đúng fixture đó rồi đối chiếu 17 bảng ngoài runtime và vector. Không chạy harness live tự động trong CI hoặc với backend chưa xác định. Bằng chứng và giới hạn từng lượt: [biên bản](../../docs/WEEK4_DEPLOYMENT.md).
