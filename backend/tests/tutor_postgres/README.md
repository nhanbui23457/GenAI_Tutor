# Nghiệm thu Backend Tuần 6

Chạy từ gốc repository, bằng Python trong môi trường đã cài dependencies
`backend/requirements-test.txt`. Cần Docker đang chạy và image local
`pgvector/pgvector:0.8.2-pg17`; runner dùng `--pull=never`, không tự tải image.

```powershell
backend/.venv/Scripts/python.exe -B backend/scripts/test_week6_final.py --output docs/acceptance/week6/acceptance-20261115
```

`--suite offline` hoặc `--suite postgres` chạy riêng để điều tra lỗi; khi chốt
dùng cả hai. Runner không đọc `.env`, ghi đè DATABASE_URL rỗng trước khi import,
khóa provider fake và khóa mạng trong tests. Các ca adapter Gemini thuộc
regression dùng SDK giả; không tạo client Gemini thật. Không cần API key.

Suite offline kế thừa B1–B7 và các ca hiện có. Suite PostgreSQL dùng API chính,
Auth đăng ký/đăng nhập thật với tài khoản giả, không override identity/service.
Mỗi request tạo lại service và đọc trạng thái SQL; mỗi test dọn fixture trong
database mới, không dùng dữ liệu bên ngoài.

Container có tên ngẫu nhiên `genai-week6-final-*`, `network=none`, không publish
port, dữ liệu trên tmpfs và `--rm`. Relay loopback chuyển byte tới PostgreSQL
trong container, không giả lập SQL. Migrations 001/003/004/005 được áp dụng trong
DB này, tạo role anon/authenticated NOLOGIN không có quyền trên bảng riêng tư.
002 chỉ sửa mapping seed F1 nên không áp dụng: fixture tối thiểu chỉ có A1–B1.
Không chạy seed sản phẩm. Container dừng và bị xóa trong `finally`.

Kết quả gồm `offline.xml`, `postgres.xml`, log, `manifest.json` chung và hai
manifest riêng `offline-manifest.json`, `postgres-manifest.json`. Mỗi JUnit
gắn full HEAD, nhánh, cờ working tree dirty, source_sha256, provider và thời gian.
Manifest liệt kê hash từng file mã/test/migration đã chạy; thay đổi source hoặc
HEAD giữa lượt chạy làm kết quả FAIL. Hai manifest riêng phải cùng HEAD và
source_sha256, đều có `source_unchanged_during_run=true`; JUnit phải có đúng
364 ca offline, 13 ca PostgreSQL và không failure/error/skipped cho mốc này.
Do không commit, đây là bằng chứng cho
**HEAD + working tree được ghi hash**, không khẳng định commit HEAD nguyên bản
đã chứa sửa lỗi/tài liệu mới. File báo cáo không chứa password/token/DSN.

Trên Windows, sandbox có thể chặn Docker hoặc socket nội bộ của asyncio.
Chạy cùng lệnh ngoài sandbox khi được công cụ quyền hạn cho phép; không nới
chặn mạng của test. Nếu bị dừng cưỡng bức trước cleanup, chỉ kiểm tra/dọn đúng
container mang nhãn `genai.scope=week6-final-isolated` do lượt này tạo.

Hợp đồng tích hợp: [WEEK6_API_CONTRACT.md](../../../docs/WEEK6_API_CONTRACT.md).
Báo cáo PASS/FAIL/BLOCKER: [WEEK6_HANDOFF.md](../../../docs/WEEK6_HANDOFF.md).
