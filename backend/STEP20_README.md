# Step 20 - Lesson read APIs

Copy these files into the existing `backend/` directory.

Endpoints:
- `GET /api/v1/lessons`
- `GET /api/v1/lessons?grade_level=3`
- `GET /api/v1/lessons?series_code=CD`
- `GET /api/v1/lessons/{lesson_id}`
- `GET /api/v1/lessons/{lesson_id}/knowledge-units`

After copying, run:

```powershell
uvicorn app.main:app --reload
```

Then open:

`http://127.0.0.1:8000/docs`

Expected with the current seed:
- `GET /api/v1/lessons` returns 3 lessons.
- Each seeded lesson returns its mapped grade-3 Knowledge Unit.
