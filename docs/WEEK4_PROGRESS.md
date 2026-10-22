# Tiến độ Backend Tuần 4

Cập nhật 22/10/2026. Phạm vi: Auth email/mật khẩu, phiên học và lịch sử chat; giữ nguyên schema.

## Trạng thái hiện tại

**Phần backend Tuần 4 đã triển khai và đạt 31 kiểm thử local.** Frontend trong repository vẫn là giao diện demo chưa nối API. Chưa nghiệm thu đầu-cuối hoặc xác minh trên Supabase thật.

Người dùng đã tự đồng bộ dev vào backend và khôi phục stash trước lượt này. HEAD được đối chiếu: `0ff7b3e`. Không fetch/merge lại, không commit/push.

## Đã hoàn thành

- Giữ lại toàn bộ module Auth, phiên học, lịch sử và các file kiểm thử đã viết.
- Theo lựa chọn người dùng, API nhận `email,password,name`; database dùng `login_code` cho email chuẩn hóa, `pin_hash` cho hash mật khẩu. Không tạo cột/bảng mới.
- Đăng ký, đăng nhập, lấy tài khoản hiện tại; JWT có hạn dùng, kiểm tra tài khoản hoạt động, khóa đăng nhập sau nhiều lần sai.
- Tạo/liệt kê/xem/kết thúc phiên; đọc và ghi tin nhắn đúng chủ sở hữu; phân trang, commit/rollback, khóa phiên khi ghi; không công khai system messages.
- Từ chối ký tự NUL/Unicode lỗi trước khi ghi DB; kiểm tra không cache dữ liệu riêng tư và không trả dữ liệu mật khẩu/token trong lỗi validation.
- Khôi phục `backend/.env.example` theo xác nhận trực tiếp của người dùng ngày 22/10. Việc xóa trước đó là thay đổi local, chưa có bằng chứng độc lập về nguyên nhân. Bản khôi phục chỉ có cấu hình mẫu, DATABASE_URL/JWT_SECRET rỗng; không sửa `.env`.
- Cập nhật workflow, README và [tài liệu bàn giao](WEEK4_HANDOFF.md).

## Minh chứng kiểm thử

Lượt cuối chạy `backend/tests/test_week4.py`: **31 passed, 0 failed, 0 errors, 0 skipped**, thời gian pytest báo **10,33 giây**. Có một cảnh báo thư viện Starlette về việc dùng httpx trong TestClient; không làm test thất bại.

- [JUnit](week4/backend_test_results.xml).
- [Xác minh môi trường/checksum](week4/verification.json).
- DB là PostgreSQL WASM/PGlite mới trong RAM, dùng psycopg thật và các định nghĩa bảng liên quan; tự dừng sau kiểm thử.
- Fixture tắt dotenv và bỏ DATABASE_URL bên ngoài, không dùng Supabase.
- Kiểm tra được commit/rollback, SQL/constraint liên quan, quyền sở hữu hai tài khoản, thứ tự/phân trang, Auth/token, health/lesson APIs và CORS.
- Chưa kiểm chứng RLS/quyền Supabase, pgvector, toàn bộ trigger/index hoặc cạnh tranh nhiều transaction trên PostgreSQL server thật.

## Chưa hoàn thành / bàn giao cho bước phối hợp

- TV3 nối frontend hiện hành với API. Lượt này chỉ đọc frontend; không tạo hoặc áp dụng patch frontend.
- `grade` chưa có cột hồ sơ và API không nhận trường này. Form frontend hiện chỉ giữ trong state; cần TV3 quyết định lưu lựa chọn lọc bài trên thiết bị. Không tuyên bố tính năng này đã được triển khai trong frontend hiện hành.
- Chưa chạy kiểm thử trình duyệt/luồng UI đầu-cuối. Giữ các file browser test cũ để dùng sau khi có frontend đã tích hợp.
- Chưa làm refresh/revoke token phía server, xác minh email, reset mật khẩu, rate limit theo IP/toàn hệ thống.
- Chưa thay đổi dữ liệu Supabase, chưa chạy migration/seed hoặc embedding/retrieval/LLM.

## Lịch sử phiên trước — không phải bằng chứng tích hợp hiện tại

Ngày 21/10 đã đối chiếu dev, viết các module Tuần 4 và có 26 test backend đạt. Một bản frontend tạm ở ngoài cây `frontend/` đã build/lint được, nhưng lượt browser test chưa có kết quả xác minh. Yêu cầu mới ngày 22/10 chỉ cho đọc frontend nên không tiếp tục bản tạm đó; dùng trạng thái hiện tại ở trên.
