# Step 21 - Fix F1-B1 curriculum topic mapping

This migration repairs the current development database so:

- Parent topic: `F` — Giải quyết vấn đề với sự trợ giúp của máy tính
- Child topic: `F1` — Thực hiện công việc theo các bước
- Lesson: `F1-B1` — Làm việc theo từng bước

Run from `backend/`:

```powershell
python scripts/apply_sql.py db/migrations/002_fix_f1_topic_mapping.sql
```

Then verify:

`GET /api/v1/lessons`

The `F1-B1` item should show:

```json
{
  "topic_code": "F1",
  "topic_title": "Thực hiện công việc theo các bước"
}
```

Do not rerun `scripts/init_db.py`.
