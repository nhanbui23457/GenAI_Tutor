# GenAI Tutor

Gia sư AI môn Tin học tiểu học (lớp 3–5): học bài theo phương pháp Socratic, luyện tập có gợi ý, hỏi đáp dựa trên SGK và theo dõi tiến độ.

| Thư mục | Nội dung |
|---|---|
| `backend/` | API FastAPI + PostgreSQL/pgvector, dữ liệu RAG |
| `frontend/` | Giao diện React + Vite + Tailwind |
| `data_pipeline/` | Prompt và quy tắc cho gia sư |
| `tests/` | Kiểm thử backend và frontend |
| `docs/` | CSDL, test case, hướng dẫn triển khai |

## Cài đặt

Cần Python 3.13, Node.js 20+ và PostgreSQL có pgvector (cục bộ hoặc Supabase). Chạy từng khối từ thư mục gốc.

```powershell
# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env      # bỏ qua nếu đã có .env
```

```powershell
# Frontend
cd frontend
npm install
Copy-Item .env.example .env      # bỏ qua nếu đã có .env
```

Điền `backend/.env`:

- `DATABASE_URL`: chuỗi kết nối PostgreSQL.
- `JWT_SECRET`: tạo bằng `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
- `WEEK6_API_ENABLED=true`: bật học bài, luyện tập và gia sư (mặc định tắt).
- `TUTOR_PROVIDER`: `fake` (giả lập, không cần key), `gemini` (cần `GEMINI_API_KEY` và `GEMINI_MODEL`) hoặc `ollama` (chạy cục bộ).

Trong `frontend/.env`, đặt `API_PROXY_TARGET=http://127.0.0.1:8000`.

Chỉ với **database mới, trống**, chạy `.\.venv\Scripts\python.exe scripts/migrate.py --apply` trong `backend/`. Không chạy trên database chung của nhóm.

## Chạy

```powershell
# Terminal 1
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

```powershell
# Terminal 2
cd frontend
npm run dev
```

Web: <http://localhost:5173> · API docs: <http://127.0.0.1:8000/docs> · Kiểm tra database: <http://127.0.0.1:8000/health/db>

Nếu dùng Ollama, có thể chạy `start-web.cmd` ở thư mục gốc thay cho hai terminal.

## Kiểm thử

```powershell
cd frontend
npm run lint
npm run build
npm test
```