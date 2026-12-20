# Đưa bản demo lên web (miễn phí)

Giao diện chạy trên **Vercel**, backend chạy trên **Render**, database vẫn là Supabase của nhóm.

## 1. Chuẩn bị mã nguồn

Vercel và Render cần quyền truy cập repo. Nếu bạn không phải chủ repo, hãy **Fork** repo về tài khoản GitHub của mình
(bỏ chọn *Copy the main branch only* để có nhánh `dev`), rồi triển khai từ bản fork.

## 2. Backend trên Render

1. Đăng nhập [Render](https://dashboard.render.com) bằng GitHub → **New → Blueprint** → chọn repo, nhánh `dev`. Render tự đọc `render.yaml`.
2. Nhập các giá trị được hỏi:
   - `DATABASE_URL`, `GEMINI_API_KEY`: lấy từ `backend/.env`.
   - `CORS_ORIGINS`: tạm nhập `http://localhost:5173`, sẽ sửa ở bước 4.
3. Chờ triển khai xong, mở `https://<tên-backend>.onrender.com/health/db`. Phải thấy `"database":"connected"`.

## 3. Giao diện trên Vercel

1. Đăng nhập [Vercel](https://vercel.com) bằng GitHub → **Add New → Project** → chọn repo.
2. **Root Directory**: `frontend`. Framework: Vite.
3. **Environment Variables**: thêm `VITE_API_URL` = `https://<tên-backend>.onrender.com/api/v1`.
4. Bấm **Deploy**. Vercel lấy nhánh mặc định của repo; nếu đó không phải `dev`, vào **Settings** đổi nhánh production thành `dev` rồi deploy lại.

`VITE_API_URL` được ghi vào giao diện lúc build, nên mỗi lần đổi phải deploy lại.

## 4. Cho phép giao diện gọi backend

Trên Render → **Environment**, sửa `CORS_ORIGINS` thành đúng địa chỉ Vercel, ví dụ `https://ten-du-an.vercel.app`
(không có dấu `/` ở cuối), rồi lưu để backend khởi động lại.

## 5. Kiểm tra

Đăng ký → đăng nhập → chọn lớp → mở một bài → hỏi Gia sư AI. Tải lại trang `/ai-tutor`: không được báo 404.

Hỏi "Chuột máy tính dùng để làm gì?" ở lớp 3: dưới câu trả lời phải có dòng **Nguồn: SGK Tin học 3 …, trang …**.

## 6. Tìm kiến thức trong SGK (RAG)

- Khi build, Docker tải model `multilingual-e5-small` (470 MB), tạo bản nén (174 MB) và đối chiếu với bản gốc. Lần build
  đầu vì vậy lâu hơn vài phút. Vector đã lưu trong database dùng được luôn, không phải tạo lại.
- **Bật/tắt:** biến `EMBEDDING_PROVIDER` trên Render. `onnx_e5` là bật, `none` là tắt. Khi tắt, Tí Bot trả lời bằng kiến thức
  chung và không có dòng Nguồn.
- Gói Free có 512 MB RAM. CI chạy `scripts/check_embedding_memory.py` trong container giới hạn 512 MB (8 câu hỏi cùng lúc)
  và in RAM đã dùng, để báo sớm nếu vượt mức.
- Dòng Nguồn chỉ hiện khi câu trả lời thật sự dùng một đoạn SGK. Hỏi ngoài bài học thì không có dòng này.

## Giới hạn của bản demo

- Backend ngủ sau 15 phút không có ai dùng, lần mở sau chờ khoảng 1 phút. Nên mở link trước khi trình bày vài phút.
- Trang SGK, file PDF bài học và hình Vở bài tập được cắt từ PDF gốc (không nằm trong git). Trên Render chỉ hiện được
  sau khi người có thư mục PDF chạy `python scripts/upload_source_images.py --apply` trong thư mục `backend`
  (cần migration 016). Chạy không có `--apply` trước để xem dung lượng sẽ lưu.
- Key Gemini miễn phí chỉ cho 15 câu hỏi/phút cho mỗi model. Backend tự chuyển sang model kế tiếp trong
  `GEMINI_FALLBACK_MODELS` khi hết lượt, đủ khoảng 60 câu/phút. Hạn mức theo ngày đặt lại lúc 15:00 giờ Việt Nam.
- Dùng chung database với nhóm: tài khoản và bài làm trên web là dữ liệu thật trong database đó.

## Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| "Không kết nối được máy chủ" | Chờ 1 phút rồi thử lại. Vẫn lỗi thì kiểm tra `CORS_ORIGINS` và `VITE_API_URL`. |
| `/health/db` báo 503 | Kiểm tra `DATABASE_URL` trên Render. |
| Chatbot không trả lời | Kiểm tra `GEMINI_API_KEY`, `GEMINI_MODEL` và xem **Logs** trên Render (dòng `gemini_call_failed`). |
| Render báo *Ran out of memory* | Đặt `EMBEDDING_PROVIDER=none` rồi lưu: web chạy lại như khi chưa có RAG. |
| Trang SGK hoặc hình Vở bài tập không hiện | Chưa ai chụp sẵn ảnh từ PDF gốc vào database: xem mục Giới hạn ở trên. |
| Ảnh bài học không hiện | Ảnh tải lên trước khi có bảng `lesson_images` chỉ nằm trên máy đã tải. Máy đó chạy `python scripts/upload_lesson_images.py --apply` trong thư mục `backend`. |
