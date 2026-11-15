# GenAI Tutor Backend

## Backend Tuần 6 — ngày 15/11/2026

Practice A1–B1 có catalog đã duyệt 8 bài/24 hint, policy D01/D02 và API
`week6.v1`. Xem [hợp đồng API](../docs/WEEK6_API_CONTRACT.md),
[báo cáo nghiệm thu](../docs/WEEK6_HANDOFF.md) và
[cách chạy regression PostgreSQL cách ly](tests/week6_postgres/README.md).
Các cờ kích hoạt mặc định tắt; đợt nghiệm thu chỉ dùng provider fake và DB local.

## Backend Tuần 4 — ngày 22/10/2026

Đã có Auth email/mật khẩu, API phiên học và lịch sử chat; 31 kiểm thử backend đạt trên DB thử riêng. Xem [hợp đồng API và bàn giao](../docs/WEEK4_HANDOFF.md), [tiến độ](../docs/WEEK4_PROGRESS.md) và [cách chạy kiểm thử](tests/README.md).

Frontend hiện hành chưa nối các API mới. Không sửa frontend trong lượt này; chưa nghiệm thu UI đầu-cuối hoặc Supabase thật.

## Phạm vi thành viên 2 và dữ liệu Tuần 3

Thành viên 2 phụ trách backend FastAPI, database PostgreSQL/pgvector và pipeline RAG. Nguồn dữ liệu nằm trong `Các tệp quan trọng và sgk, vbt phải đọc của cả nhóm/VBT/` và `sgk/` dưới cùng thư mục chung này ở gốc dự án. Đầu vào VBT chính là 5 file Word: lớp 3 gồm Cánh Diều, Chân trời sáng tạo, Kết nối tri thức; lớp 4 và lớp 5 chỉ dùng Cánh Diều. Ưu tiên xử lý lớp 3.

Tuần 3 tập trung clean/chunking, metadata nguồn và xuất dataset JSON cho backend. Xem [hướng dẫn pipeline và danh sách nguồn](rag/week3/README.md) cùng [workflow thành viên 2](../docs/WORKFLOW_TV2.md). Các script mặc định tìm nguồn trong thư mục chung nêu trên; có thể chỉ định `--source-root`. Bản Word sửa là tài liệu đối chiếu tùy chọn. Phạm vi MVP đã chốt ngày 18/10/2026: 250 câu, 653 chunk; không đồng nghĩa clean toàn bộ sách.

## Files created in steps 16-18

```text
backend/
├── app/
│   ├── main.py
│   ├── api/routes/health.py
│   ├── core/config.py
│   └── db/client.py
├── db/
│   ├── migrations/001_initial_schema.sql
│   └── seeds/001_vertical_slice.sql
├── scripts/init_db.py
└── .env.example
```

## 1. Create virtual environment

Windows PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Configure environment

Copy `.env.example` to `.env` only if `.env` does not already exist. Set `DATABASE_URL` to an explicitly approved database and generate a private `JWT_SECRET` (at least 32 bytes). The sample intentionally leaves both values empty. Week 4 tests do not require or use this file.

Auth/session/message POST APIs write data. Use the isolated test suite for verification; do not point test requests at the existing Supabase project. The restored sample also documents token lifetime, CORS and optional demo replies.

Never commit `.env`.

## 3. Create schema and load the development seed

Historical bootstrap instructions below are for a new, explicitly approved database only. Do not rerun migration/seed for the existing Supabase project or for Week 4 verification.

```powershell
python scripts/init_db.py
```

To create only the schema:

```powershell
python scripts/init_db.py --skip-seed
```

## 4. Run FastAPI

```powershell
uvicorn app.main:app --reload
```

Open:

- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/health/db`
- `http://127.0.0.1:8000/docs`
