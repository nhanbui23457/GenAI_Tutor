# DANH SÁCH ĐƯỜNG DẪN GIAO DIỆN — GENAI TUTOR

## 1. Cách khởi chạy

Mở Terminal trong VS Code tại thư mục `D:\GenAI_Tutor\frontend`, chạy:

```bash
npm run dev
```

Mở địa chỉ Vite hiển thị trong Terminal, thường là `http://localhost:5173`.

## 2. Danh sách trang

| STT | Tên giao diện | Đường dẫn |
|---:|---|---|
| 1 | Trang chủ | http://localhost:5173/ |
| 2 | Dashboard Giáo viên/Admin | http://localhost:5173/admin |
| 3 | Danh sách bài học | http://localhost:5173/lessons/3 |
| 4 | Kiến thức bài học | http://localhost:5173/lessons/computer-parts |
| 5 | Bài tập bài học | http://localhost:5173/lessons/computer-parts/exercise |
| 6 | Kết quả bài tập | http://localhost:5173/lessons/computer-parts/result |
| 7 | Tiến độ học tập | http://localhost:5173/progress |
| 8 | Hồ sơ cá nhân | http://localhost:5173/profile |
| 9 | Gia sư AI | http://localhost:5173/ai-tutor |
| 10 | Quản lý học sinh | http://localhost:5173/students |
| 11 | Quản lý câu hỏi | http://localhost:5173/admin/questions |
| 12 | Quản lý bài học | http://localhost:5173/admin/lessons |
| 13 | Đăng nhập | http://localhost:5173/login |
| 14 | Đăng ký | http://localhost:5173/register |

## 3. Điều hướng trong khu vực Giáo viên/Admin

Trang Dashboard tại `/admin` có 3 chức năng điều hướng:

- **Quản lý bài học:** `/admin/lessons`
- **Quản lý câu hỏi:** `/admin/questions`
- **Quản lý học sinh:** `/students`

Các trang Manager được sử dụng lại từ những component hiện có, không tạo thêm trang quản lý trùng lặp.

## 4. Lưu ý

- Phạm vi khối lớp: lớp 3, lớp 4, lớp 5 (`/lessons/3`, `/lessons/4`, `/lessons/5`). URL lớp không hợp lệ được điều hướng về trang chọn lớp.

- Nếu Terminal hiển thị cổng khác `5173`, hãy thay cổng tương ứng trong các URL.
- Các đường dẫn trên dựa theo cấu hình route trong `App.tsx`; component tương ứng phải tồn tại thì trang mới hiển thị.
- Nếu không mở được một trang, hãy kiểm tra route trong `App.tsx`, tên file component và lỗi hiển thị trong Terminal.
- Dashboard Giáo viên/Admin hiện là trang điều hướng, không tự động cung cấp chức năng đăng nhập phân quyền.
- Danh sách này dùng để truy cập trực tiếp giao diện, không khẳng định tất cả chức năng đã kết nối backend hoặc hoạt động hoàn chỉnh.
