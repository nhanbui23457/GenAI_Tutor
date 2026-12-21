# Kiểm thử gia sư trên PostgreSQL thật

Chạy từ thư mục gốc repo. Cần cài `backend/requirements-test.txt`, bật Docker và có sẵn image `pgvector/pgvector:0.8.2-pg17`.

```powershell
python -m pytest tests/backend/modules/tutor_postgres --confcutdir=tests/backend/modules/tutor_postgres
```

- Database chạy trong container tạm, không kết nối mạng, và bị xóa sau khi kiểm thử.
- Không đọc `backend/.env`, không kết nối Supabase và không gọi mô hình AI thật.
