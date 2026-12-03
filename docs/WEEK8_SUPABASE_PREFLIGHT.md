# Tuần 8: đối chiếu Supabase trước khi cập nhật

Kiểm tra ngày 03/12/2026, dự án Supabase `ttdjkownobhnelojuvel`. Mọi truy vấn Supabase trong bước này chỉ đọc. PR [#4](https://github.com/nhanbui23457/GenAI_Tutor/pull/4) đưa code từ `backend` sang `dev` vẫn đang mở; chưa merge. Không có migration hoặc dữ liệu mới nào được ghi lên Supabase.

## Cấu trúc cũ và dữ liệu

- Supabase có 20 bảng ứng dụng trong `public`, chưa có `public.schema_migrations` hay các bảng của migration 005–013.
- Hiện có 3 bài học, 15 câu luyện tập (0 câu `approved`), 463 đoạn RAG và 3 tài khoản học sinh. Hai bảng tiến độ bài/kiến thức đều có 0 dòng.
- Dựng PostgreSQL 17 tạm trên Docker từ migration 001, seed, rồi 002–004. So sánh 401 thành phần với Supabase: 191 cột, 134 ràng buộc, 68 index và 8 trigger. Tên và định nghĩa khớp. Hai khác biệt khi xuất ra văn bản đã được kiểm tra: PowerShell đổi dấu tiếng Việt trong giá trị mặc định `learning_sessions.title` của bản Docker tạm (file SQL gốc và Supabase đều ghi đúng `Cuộc trò chuyện mới`); `format_type` hiện `vector` trên Supabase và `extensions.vector` trên Docker do `search_path`, còn kiểu thật trên Supabase nằm trong schema `extensions`. Hàm `public.set_updated_at()` cũng hiện diện và đúng nội dung migration 001. Vì vậy có thể dùng baseline 001–004 sau khi xác nhận bản sao lưu và phạm vi client.

## Quyền truy cập cần xử lý

17/20 bảng `public` chưa bật RLS và vai trò `anon`/`authenticated` có quyền `SELECT`, bao gồm `exercises`, `exercise_hints` và `attempts`. Đây là rủi ro lộ dữ liệu qua Data API. SQL dự kiến là [`backend/db/preflight/legacy_data_api_lockdown.sql`](../backend/db/preflight/legacy_data_api_lockdown.sql): bật RLS và thu hồi quyền của các vai trò này trên 20 bảng cũ. Thao tác ấy sẽ chặn client đọc trực tiếp các bảng nếu client đó tồn tại. Theo [hướng dẫn Supabase](https://supabase.com/docs/guides/api/securing-your-api), cần xét cả quyền `GRANT` và chính sách RLS.

Mã `frontend`/`backend` trong repository chưa thấy dùng `supabase-js` hoặc gọi PostgREST trực tiếp. Log Edge từ 26/11 đến hết 02/12/2026 không có request `/rest/v1/`; khoảng log này không chứng minh mọi client ngoài repository đã ngừng dùng Data API. Người phụ trách triển khai cần xác nhận có client ngoài repository hay không trước khi chạy SQL khóa quyền.

## Điều kiện còn thiếu trước khi ghi

1. **Bản sao lưu khôi phục được:** connector Supabase hiện có không cung cấp danh sách Backups hoặc bản dump; chưa xác nhận được bản sao lưu gần nhất. Kiểm tra trong [Database → Backups](https://supabase.com/dashboard/project/ttdjkownobhnelojuvel/database/backups) hoặc tạo bản dump hợp lệ và lưu ngoài repository. [Supabase hướng dẫn](https://supabase.com/docs/guides/platform/backups) cách xem bản sao lưu và xuất dump.
2. **Client trực tiếp:** nhóm xác nhận ứng dụng nào đang dùng Data API trên các bảng cũ; nếu có, chuyển luồng đó sang backend API hoặc chốt chính sách RLS phù hợp trước khi thu hồi quyền.
3. **Triển khai code:** PR #4 cần nhóm trưởng duyệt/merge theo quy trình của nhóm; chuẩn bị backend/PDF nguồn và kiểm tra sau khi cập nhật. Không coi migration là thay cho việc triển khai ứng dụng.
4. **Nội dung:** danh mục 131 bài có thể đồng bộ và giữ ID của 3 bài cũ. 15 câu nháp và liên kết RAG chỉ mở khi người phụ trách nội dung duyệt. Không tự đánh dấu `approved`.

Sau khi các điều kiện trên có bằng chứng, thực hiện theo thứ tự: khóa Data API cũ, ghi baseline 001–004, chạy migration 005–013, đồng bộ danh mục, rồi kiểm tra lại API, RLS, dữ liệu và khả năng khôi phục. Chưa đánh dấu bước 10 hoàn thành.
