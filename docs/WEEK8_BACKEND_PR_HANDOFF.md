# Bàn giao backend Tuần 6–8 vào `dev`

Nhánh `backend` được cập nhật từ `dev` tại `9a6e1c5`, sau đó nhận phần backend, migration và kiểm thử đã làm trên bản Tuần 6–8. PR này không sửa mã frontend. Supabase hiện tại chưa được cập nhật.

## Phạm vi TV2

- API gia sư Tuần 6, RAG theo bài và luyện tập từ câu hỏi đã duyệt.
- API danh mục bài học, SGK/VBT, tiến độ, điểm yếu, quản trị và mật khẩu.
- Migration 008–013, công cụ đối chiếu/chạy migration, bước kiểm tra quyền trước khi áp dụng, CI và Dockerfile backend.
- Kiểm thử API và PostgreSQL trên Docker cô lập; các migration trong PR **không tự chạy trên Supabase**.

## Đầu nối cho TV3

Frontend trên `dev` là phần TV3 phụ trách. Các trang cần đối chiếu với API mới:

| Luồng giao diện | API backend cần dùng |
|---|---|
| Danh sách bài, học bài, trang SGK | `GET /api/v1/curriculum`, `GET /api/v1/curriculum/{grade}/{series}/{code}`, `.../document`, `.../pages/{number}` |
| Luyện tập gia sư | `/api/v1/week6/sessions` và `.../{session_id}/events`; câu hỏi phải được duyệt trước khi mở bài |
| Vở bài tập | `GET /api/v1/workbook/lessons/{grade}/{series}/{code}`, `POST /api/v1/workbook/questions/{qid}/events`, `.../images/{index}` |
| Tiến độ và ôn điểm yếu | `GET /api/v1/workbook/progress`, `GET /api/v1/me/weak-points` |
| Quản lý chủ đề, bài, câu hỏi, học sinh | `/api/v1/admin/topics`, `/lessons`, `/exercises`, `/students` và các thao tác ghi tương ứng |

TV3 cần giữ giao diện hiện có trên `dev`, thay dữ liệu mẫu/trạng thái chỉ lưu trong trình duyệt bằng dữ liệu API khi phù hợp, rồi kiểm tra sau tải lại trang. Nếu API trả dữ liệu sai hoặc thiếu hợp đồng cần thiết, chuyển lỗi cho TV2 xử lý ở backend. Phần quản lý lớp không nằm trong phạm vi này vì mục 10 của `bo_sung` đã được bỏ.

## Điều kiện trước khi đưa dữ liệu lên Supabase

Đối chiếu bản sao lưu và cấu trúc cũ, xác định client nào dùng trực tiếp Supabase Data API, rồi mới áp dụng phần khóa quyền và migration còn thiếu. Đồng bộ danh mục bài học, PDF/media và nội dung đã được giáo viên duyệt theo kế hoạch Tuần 8. Kiểm thử lại API và giao diện sau khi có dữ liệu thật. Không tự duyệt câu hỏi nháp hoặc liên kết RAG dùng riêng cho test.

Xem thêm `WEEK8_CONTENT_REVIEW.md` và `WEEK8_SOURCE_FILES.md` về điều kiện nội dung và tệp nguồn.
