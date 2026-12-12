# GenAI Tutor

Gia sư AI môn Tin học tiểu học (lớp 3–5): học bài theo phương pháp Socratic, luyện tập có gợi ý và theo dõi tiến độ học tập.

| Thư mục | Nội dung |
|---|---|
| `backend/` | API FastAPI + PostgreSQL/pgvector (đăng nhập, phiên học, gia sư AI, luyện tập) |
| `frontend/` | Giao diện React + Vite + Tailwind |
| `data_pipeline/` | Dữ liệu SGK/VBT và prompt cho gia sư |
| `docs/` | Tài liệu bàn giao, ERD, hướng dẫn triển khai |

## Yêu cầu

- Python 3.13
- Node.js 20 trở lên
- PostgreSQL có extension pgvector (máy cục bộ hoặc Supabase)

## Chạy dự án lần đầu

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

> Nếu `Activate.ps1` bị chặn hoặc `python` không chạy, xem mục **Xử lý lỗi thường gặp** ở cuối file.

Tạo file cấu hình (chỉ làm nếu `.env` chưa có):

```powershell
Copy-Item .env.example .env
```

Mở `backend/.env` và điền:

- `DATABASE_URL`: chuỗi kết nối PostgreSQL mà nhóm dùng.
- `JWT_SECRET`: khóa bí mật riêng, tạo bằng lệnh:
  ```powershell
  python -c "import secrets; print(secrets.token_urlsafe(48))"
  ```

Nếu dùng **database mới, trống** thì khởi tạo schema và dữ liệu mẫu (không chạy lại lệnh này trên database dùng chung của nhóm):

```powershell
python scripts/init_db.py
```

### 2. Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
```

Trong `frontend/.env`, đặt `API_PROXY_TARGET` trùng địa chỉ backend, mặc định là:

```
API_PROXY_TARGET=http://127.0.0.1:8000
```

## Chạy hằng ngày

Mở **hai** cửa sổ terminal:

```powershell
# Terminal 1: backend
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

```powershell
# Terminal 2: frontend
cd frontend
npm run dev
```

Truy cập web tại `http://localhost:5173`.

Kiểm tra backend:

- `http://127.0.0.1:8000/health`: API đang chạy
- `http://127.0.0.1:8000/health/db`: kết nối được database
- `http://127.0.0.1:8000/docs`: tài liệu API (Swagger)

## Bật tính năng gia sư AI

Các tính năng gia sư (học bài, luyện tập, hỏi đáp tự do) mặc định đang **tắt**. Để bật, thêm vào `backend/.env`:

```
WEEK6_API_ENABLED=true
TUTOR_PROVIDER=fake          # phản hồi giả lập, không cần API key
```

Muốn dùng Gemini thật, đổi `TUTOR_PROVIDER=gemini` và điền **cả** `GEMINI_API_KEY` lẫn `GEMINI_MODEL`.

`WEEK6_LESSON_RAG_ENABLED` và `WEEK6_PRACTICE_APPROVED_ENABLED` chỉ hoạt động khi `APP_ENV=test`, nên đừng bật hai cờ này ở môi trường khác.

Sau khi sửa `.env`, khởi động lại backend.

## Sử dụng web

```
/  →  /lessons/:grade  →  /learn/:lessonId  →  /learn/:lessonId/practice  →  …/play  →  …/result
```

1. **Đăng ký / Đăng nhập** tại `/register` và `/login`. Khi chưa đăng nhập chỉ xem được trang Giới thiệu (`/about`). Đăng nhập xong, web quay lại trang em đang định vào; nếu không có thì về lớp đã chọn. Admin luôn vào `/admin`.
2. **Chọn lớp** ở trang chủ. Lớp đã chọn được lưu trên trình duyệt, và nút *Bài học của em* trên menu sẽ đưa thẳng về lớp đó.
3. **Học bài**: tại `/lessons/:grade`, chọn một bài trong chủ đề (danh sách lấy từ backend) để mở `/learn/:lessonId`. Tí Bot dẫn dắt bằng câu hỏi gợi mở.
4. **Luyện tập**: học xong bấm *Em sẵn sàng làm bài* để làm bài luyện tập theo các mức Nhận biết, Thông hiểu, Vận dụng (số câu tùy từng bài), có gợi ý và xem đáp án.
5. **Tiến độ học tập** (`/progress`, mục *Tiến độ* trên thanh menu): xem số bài đã học, số câu đã luyện, tỉ lệ đúng ngay lần đầu, chuỗi ngày học, biểu đồ hoạt động 14 ngày, tiến độ theo chủ đề và các hoạt động gần đây.
6. **Ôn luyện** (`/review`): các bài học em cần luyện tập thêm, dựa trên kết quả luyện tập.
7. **Gia sư AI** (`/ai-tutor`): hỏi đáp tự do.
8. **Quản trị** (`/admin`, chỉ tài khoản admin): quản lý lớp, chủ đề, câu hỏi, học sinh.

Danh sách đầy đủ các trang, kèm bảng chuyển hướng từ URL cũ, có trong [frontend/README.md](frontend/README.md).

## Kiểm thử

```powershell
# Frontend
cd frontend
npm run lint
npm run build
npm test

# Backend: xem hướng dẫn tại tests/backend/README.md
```

## Xử lý lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Không đăng nhập được, báo "Không kết nối được máy chủ" | Backend chưa chạy hoặc sai cổng. Chạy uvicorn, rồi kiểm tra `API_PROXY_TARGET` trong `frontend/.env`. |
| `/health/db` báo lỗi | Kiểm tra `DATABASE_URL` và xem PostgreSQL có đang chạy không. |
| Gõ `python` chỉ ra thông báo "Python không tìm thấy", hoặc `pip` không được nhận diện | Máy chưa cài Python, lệnh `python` đang trỏ vào lối tắt của Microsoft Store. Cài Python 3.13 (`winget install Python.Python.3.13`, hoặc tải từ python.org và tích *Add python.exe to PATH*), rồi mở lại terminal. Nếu vẫn lỗi, tắt `python.exe` và `python3.exe` trong *Settings → Apps → Advanced app settings → App execution aliases*. |
| `npm.ps1 cannot be loaded because running scripts is disabled` | Cùng nguyên nhân với dòng dưới. Dùng `npm.cmd` thay cho `npm` (ví dụ `npm.cmd run dev`), hoặc chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` một lần. |
| `Activate.ps1 cannot be loaded because running scripts is disabled` | Chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` một lần. Nếu không muốn đổi, bỏ bước activate và gọi thẳng `.\.venv\Scripts\python.exe -m pip ...` hoặc `.\.venv\Scripts\python.exe -m uvicorn ...`. |
| `did not find executable ... python.exe` khi chạy backend | Thư mục `.venv` được tạo bởi một tài khoản Windows hoặc bản Python khác. Xóa `backend/.venv` rồi tạo lại theo bước 1. |
| Trang học bài / luyện tập / gia sư không tạo được phiên (lỗi 404) | Thêm `WEEK6_API_ENABLED=true` vào `backend/.env` rồi khởi động lại backend. |

## Tài liệu thêm

- [Hướng dẫn backend](backend/README_BACKEND.md)
- [Hợp đồng API Tuần 4](docs/WEEK4_HANDOFF.md)
- [Tích hợp frontend](docs/WEEK4_FRONTEND_INTEGRATION.md)
- [Sơ đồ CSDL](docs/ERD.md) · [Giải thích CSDL](Giai_thich_CSDL_THDA_AITutor.md)
- [Triển khai Supabase](docs/WEEK5_SUPABASE_DEPLOYMENT.md)

> Không commit các file `.env` (chứa khóa bí mật).
