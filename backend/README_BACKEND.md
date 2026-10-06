# GenAI Tutor Backend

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

Copy `.env.example` to `.env` and set `DATABASE_URL` to the PostgreSQL connection string from Supabase.

Never commit `.env`.

## 3. Create schema and load the development seed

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
