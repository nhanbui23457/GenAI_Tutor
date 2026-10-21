# Kiểm thử Backend Tuần 4

Chạy từ gốc repository:
```powershell
python -m pip install -r backend/requirements-test.txt
pnpm --dir backend/tests install --frozen-lockfile --ignore-scripts
python -B -m pytest backend/tests/test_week4.py -q -p no:cacheprovider --junitxml=docs/week4/backend_test_results.xml
```

Python 3.10+ và Node.js cần có trên máy. Có thể đặt `WEEK4_NODE` thành đường dẫn Node nếu không có trong PATH. PGlite/Playwright chỉ là dependency kiểm thử; ứng dụng vẫn dùng FastAPI + PostgreSQL/pgvector.

Fixture không đọc `.env`, không sử dụng DATABASE_URL sẵn có và không kết nối Supabase. Mỗi lượt tạo PostgreSQL WASM trong RAM trên loopback và tự dừng khi hoàn tất. Các tài khoản/lesson/tin nhắn trong tests đều là dữ liệu giả trong DB đó.

Bài kiểm tra gồm Auth, mật khẩu/token, khóa đăng nhập, sở hữu phiên, commit/rollback, lịch sử, phân trang, lỗi dữ liệu đầu vào, cache, CORS và hồi quy lesson/health API.

Giới hạn: đây không phải kiểm thử PostgreSQL server nhiều kết nối cạnh tranh, toàn schema/pgvector/RLS hoặc dữ liệu Supabase thật. Xem [bàn giao](../../docs/WEEK4_HANDOFF.md).

`test_browser.py` và `browser_smoke.mjs` được giữ từ phiên trước. Chỉ chạy riêng khi TV3 đã tích hợp frontend và chủ động thiết lập `WEEK4_FRONTEND`; không dùng chúng làm minh chứng cho frontend demo hiện hành.
