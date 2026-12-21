# Backend — GenAI Tutor

API viết bằng FastAPI, dùng PostgreSQL + pgvector. Cách chạy cả dự án: xem [README gốc](../README.md).

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `app/api/routes/` | Các đường dẫn API |
| `app/schemas/` | Cấu trúc dữ liệu vào, ra |
| `app/services/` | Xử lý nghiệp vụ: tài khoản, bài học, vở bài tập, truy xuất |
| `app/tutor_mock/` | Gia sư Tí Bot: trạng thái phiên, gọi mô hình, kiểm tra câu trả lời |
| `app/core/` | Cấu hình, bảo mật, xử lý lỗi |
| `db/` | Migration và dữ liệu mẫu |
| `rag/` | Dữ liệu SGK/VBT đã xử lý ([hướng dẫn pipeline](rag/week3/README.md)) |
| `scripts/` | Công cụ migration, xử lý dữ liệu và kiểm tra |

## Cài đặt

Chạy trong thư mục `backend/`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env      # bỏ qua nếu đã có .env
```

Trong `.env`, bắt buộc điền `DATABASE_URL` và `JWT_SECRET` (ít nhất 32 byte). Các biến khác được giải thích ngay trong `.env.example`. Không commit `.env`.

## Database

```powershell
.\.venv\Scripts\python.exe scripts/migrate.py            # chỉ xem, không thay đổi gì
.\.venv\Scripts\python.exe scripts/migrate.py --apply    # chạy các migration còn thiếu
```

- Với database trống, `--apply` chạy toàn bộ migration và nạp dữ liệu mẫu.
- Database không nằm trên máy cục bộ (như Supabase) cần thêm `--allow-remote`. Chỉ dùng khi nhóm đã đồng ý.
- Không dùng `init_db.py` để tạo database mới: script này chỉ chạy migration 001.
- Không sửa hoặc đổi tên migration đã chạy, vì `migrate.py` đối chiếu tên và mã băm của từng file.

## Chạy

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

- `http://127.0.0.1:8000/health`: API đang chạy
- `http://127.0.0.1:8000/health/db`: kết nối được database
- `http://127.0.0.1:8000/docs`: tài liệu API

## Kiểm thử

Danh sách ca kiểm thử và lệnh chạy từng bộ: [test-cases-backend.md](../docs/test-cases-backend.md).

## Tài liệu

- [Giải thích CSDL](../docs/database.md) · [Sơ đồ ERD](../docs/database-erd.md)
- [Tệp SGK cho backend](../docs/textbook-sources.md)
- [Triển khai demo](../docs/deploy-demo.md)
