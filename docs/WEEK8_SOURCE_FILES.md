# Tệp SGK dùng cho Tuần 8

Năm PDF nguồn được kiểm tra bằng SHA-256 ghi trong `backend/app/services/data/textbook_catalog.json`. PDF không nằm trong Git. API xem trang SGK chỉ hoạt động khi máy chạy backend có đủ năm tệp đúng bản.

1. Chép thư mục nguồn SGK vào máy chạy backend, giữ nguyên tên tệp.
2. Chạy `python backend/scripts/check_curriculum_sources.py --source-dir "<đường dẫn thư mục nguồn>"`. Kết quả phải là `5/5 verified`.
3. Đặt `CURRICULUM_SOURCE_DIR` bằng đường dẫn thư mục đó trước khi chạy backend. Nếu dùng Docker, gắn thư mục vào container ở chế độ chỉ đọc và đặt biến môi trường trỏ tới đường dẫn đã gắn.

Ví dụ Docker (PowerShell; thay đường dẫn và các biến cấu hình riêng của bạn):

```powershell
docker build -f backend/Dockerfile -t genai-tutor-backend .
docker run --mount type=bind,source="C:\du-lieu\sgk",target=/data/sgk,readonly -e CURRICULUM_SOURCE_DIR=/data/sgk -e DATABASE_URL=... -e JWT_SECRET=... genai-tutor-backend
```

Chạy lệnh build tại thư mục gốc repo vì image cần các prompt trong `data_pipeline/Prompt_Socratic`.

Không chép PDF hoặc khóa API vào image. Chưa có tệp nguồn ở máy triển khai thì API trả 503 và danh sách bài không hiện liên kết PDF. Không đưa tài liệu lên Supabase Storage trước khi chủ dự án yêu cầu cập nhật Supabase ở cuối Tuần 8.

Ảnh bìa do giáo viên tải lên được lưu tại `CURRICULUM_MEDIA_DIR/lesson-images`. Đặt `CURRICULUM_MEDIA_DIR` trỏ tới một thư mục ghi được và gắn volume bền vững khi dùng Docker. Ảnh đã tải lên không nằm trong Git hay image; cần sao lưu và di chuyển thư mục đó cùng database khi đổi máy. Supabase Storage chưa được dùng trong bản kiểm thử này.
Trong môi trường development/test, nếu chưa đặt biến này, ảnh dùng thư mục `tmp/lesson-media` của checkout để thử tại chỗ. Môi trường production yêu cầu cấu hình thư mục media rõ ràng.
