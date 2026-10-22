# Tích hợp Frontend Tuần 4

Cập nhật 22/10/2026 (Asia/Bangkok). Tiếp nối hợp đồng trong `WEEK4_HANDOFF.md`; các ghi chú “frontend chưa tích hợp” trong bàn giao là trạng thái trước lượt này.

## Phần đã kết nối

- Đăng ký `{name,email,password}`, hiển thị lỗi và chuyển sang đăng nhập với email vừa đăng ký. Không gửi `grade` hoặc `confirmPassword` lên API.
- Đăng nhập thật, lưu JWT và thời điểm hết hạn trong `sessionStorage`, gọi `/auth/me` để lấy tên/email. Tải lại trang vẫn khôi phục đăng nhập trong tab; đăng xuất xóa token.
- Bảo vệ `/ai-tutor` và `/profile`; token hết hạn hoặc API riêng tư trả 401 dẫn về đăng nhập. Lỗi kết nối/503 khi tải hồ sơ có nút thử lại, không tự coi là sai mật khẩu.
- Tạo phiên `free_chat`, chọn phiên, tải thêm phiên cũ, gửi tin, tải lịch sử và tải thêm tin cũ. UUID giữ nguyên dạng chuỗi; trang tin cũ được ghép trước, tin gửi thành công ghép sau, loại trùng theo ID.
- Lựa chọn phiên nằm trong query `?session=...`, giúp tải lại đúng phiên. Có nút kết thúc phiên; phiên đã đóng chỉ đọc.
- Dùng tin và phản hồi do Backend trả về; bỏ `getDemoAnswer` và tin chào mẫu khỏi lịch sử. Hiển thị rõ **demo/chưa có AI thật** và nhãn **Phản hồi thử nghiệm** trên tin có `is_demo=true`.
- Khóa gửi khi đang xử lý. Nếu mất phản hồi hoặc máy chủ trả 5xx khi gửi, yêu cầu tải lại lịch sử trước khi nhập/gửi tiếp; không tự động gửi lại POST.

Giữ bố cục và các trang hiện có. Tên học sinh trên trang chủ, menu và hồ sơ lấy từ Auth. Lớp chỉ lưu trên thiết bị theo ID học sinh; trường học vẫn là lựa chọn trong phiên giao diện. Backend chưa có API cập nhật hồ sơ. Các phần bài học, bài tập, tiến độ, sao/huy hiệu và quản trị ngoài phạm vi này vẫn là giao diện/dữ liệu hiện có của TV3.

## File thay đổi

| Nhóm | File |
|---|---|
| API và chat | `frontend/src/lib/api.ts`, `frontend/src/lib/useTutor.ts` (mới) |
| Auth | `frontend/src/auth/AuthProvider.tsx`, `RequireAuth.tsx`, `useAuth.ts` (mới) |
| Giao diện | `frontend/src/App.tsx`, `components/layout/MainLayout.tsx`, `pages/Login.tsx`, `Register.tsx`, `AITutor.tsx`, `Home.tsx`, `Profile.tsx` |
| Cấu hình | `frontend/vite.config.ts`, `frontend/.env.example` |
| Kiểm thử/tài liệu | `frontend/tests/week4-browser.mjs` (mới), `frontend/README.md`, tài liệu này, các bằng chứng trong `docs/week4/frontend-*` |

Không đổi dependencies hoặc `package-lock.json`, không đổi `tsconfig.app.json`. Không sửa Backend, `.env` thật, Supabase, `data_pipeline`, System Prompt hay file backup. Không thực hiện commit/push/merge/reset/stash/chuyển nhánh.

## Kết quả kiểm thử

- TypeScript (`tsc -b`) và Vite production build: **đạt**.
- ESLint toàn bộ Frontend: **đạt**.
- Chrome headless chạy Frontend thật `http://127.0.0.1:5173`, qua Vite proxy đến Backend đang chạy tại `http://127.0.0.1:8001`, DB PGlite local theo môi trường đã xác nhận: **18/18 kiểm tra đạt**.
- Bằng chứng máy đọc: [frontend-browser-results.json](week4/frontend-browser-results.json).
- Ảnh đã kiểm tra: [desktop](week4/frontend-desktop.png), [mobile 390px](week4/frontend-mobile.png).

Kiểm thử trình duyệt bao gồm đăng ký, email trùng, sai mật khẩu, `/auth/me`, tạo phiên, gửi/nhận demo, tải lại trang, phân trang trên 50 tin và 20 phiên, chọn lại lịch sử, đóng phiên, đăng xuất/đăng nhập lại, 401, hết hạn token, tài khoản mới không có lịch sử của tài khoản khác, viewport mobile không tràn ngang và không có lỗi JavaScript runtime.

Hai tình huống lỗi được **chủ động mô phỏng ở mạng của trình duyệt**: ngắt phản hồi POST sau khi Backend thật đã lưu tin, và trả 503 cho `/auth/me`. Các luồng thành công gọi Backend thật, không mock dữ liệu. Bộ kiểm thử tạo tài khoản/phiên/tin thử nghiệm riêng trong PGlite; không xóa dữ liệu có sẵn. Không chạy lại bộ 31 test Backend vì không thay đổi Backend; kết quả 31/31 là mốc bàn giao trước đó.

## Chạy lại bằng PowerShell

Các lệnh dưới đây bắt đầu từ **gốc repository**. Nếu Backend/PGlite đang chạy, giữ nguyên hai tiến trình đó và chỉ chạy Frontend; không mở thêm server cùng cổng.

### Frontend (máy có Node/npm trong PATH)

```powershell
Set-Location .\frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Mở `http://127.0.0.1:5173/register`. Mặc định trình duyệt gọi `/api/v1`; Vite chuyển `/api` sang `http://127.0.0.1:8001`. Không cần tạo `.env` cho cấu hình mặc định. Có thể cấu hình `API_PROXY_TARGET` trong `frontend/.env.local` nếu đổi cổng Backend. `VITE_API_URL` là URL công khai, tuyệt đối không chứa khóa bí mật. `vite preview` cũng dùng proxy local; khi triển khai static hosting cần reverse proxy riêng hoặc URL API và CORS phù hợp.

```powershell
# Từ frontend
npm run build
npm run lint
```

### Frontend với runtime hiện có trên máy này

Phiên làm việc này không có `node`/`npm` trong PATH. Dependencies đã được cài đúng phiên bản trong `package-lock.json` bằng pnpm của runtime. Sau khi cài xong, có thể chạy ngay từ gốc repository:

```powershell
$node = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
Push-Location .\frontend
& $node .\node_modules\vite\bin\vite.js --host 127.0.0.1 --port 5173 --strictPort
Pop-Location
```

### Backend local, khi cần khởi động lại

PGlite phải đang chạy tại cổng 55432. Nếu chưa chạy, mở một PowerShell riêng từ gốc repository:

```powershell
$node = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
& $node .\backend\tests\start_test_db.mjs 55432
```

Script trên tạo DB thử trong RAM; dừng/khởi động lại PGlite sẽ mất dữ liệu thử. Không chạy lại khi cổng đang được dùng. Đây là fixture đã có, không chạy migration/seed vào Supabase.

Trong PowerShell khác, từ gốc repository:

```powershell
$env:PYTHON_DOTENV_DISABLED = '1'
$env:DATABASE_URL = 'postgresql://postgres:postgres@127.0.0.1:55432/postgres?sslmode=disable'
$env:APP_ENV = 'development'
$env:DEMO_REPLIES = 'true'
$env:ACCESS_TOKEN_MINUTES = '30'
$env:JWT_SECRET = (& .\backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))")
& .\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8001 --reload
```

DSN trên dành riêng cho fixture local, không phải thông tin Supabase. Secret được sinh trong bộ nhớ môi trường, không ghi vào mã nguồn hay `.env`. Việc sinh secret mới làm token từ lần chạy Backend trước mất hiệu lực; đăng nhập lại để lấy token mới. Swagger: `http://127.0.0.1:8001/docs`.

### Kiểm thử trình duyệt

Giữ Backend và Vite chạy với cấu hình local/demo ở trên. Cần Chrome và dependencies đã có trong `backend/tests/node_modules`.

```powershell
# Từ gốc repository
$node = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
& $node .\frontend\tests\week4-browser.mjs
```

Chưa tích hợp Retrieval, RAG, LLM thật, refresh token, khôi phục mật khẩu hoặc lưu lớp/trường ở Backend. Không nghiệm thu Supabase hay production trong phạm vi này.

## Cập nhật phạm vi khối lớp — 22/10/2026

Frontend chỉ còn lớp **3, 4, 5**. Những vị trí trước đây có lớp 1–2 và cách xử lý:

| Vị trí | Thay đổi |
|---|---|
| `Home.tsx` | Bỏ hai thẻ lớp 1–2; giữ nguyên toàn bộ thẻ lớp 3–5. |
| `Register.tsx`, `Profile.tsx` | Chỉ cho chọn/lưu lớp 3–5; đăng ký mặc định lớp 3. Hồ sơ thiếu lớp hợp lệ hiển thị yêu cầu chọn lại, không tự chuyển dữ liệu lớp cũ sang lớp 3. |
| `LessonList.tsx` | Bỏ hai nhóm chủ đề lớp 1–2; kiểm tra tham số lớp chính xác trước khi hiển thị. Giữ nguyên dữ liệu các nhóm lớp 3–5. |
| `StudentManager.tsx` | Bỏ ba học sinh mẫu thuộc lớp 1–2 và hai lựa chọn lọc tương ứng; giữ nguyên bản ghi/ID học sinh lớp 3–5. |
| `LearningProgress.tsx` | Bỏ tiến độ lớp 1–2 và hai hoạt động chỉ gắn với chủ đề lớp 1; tính lại thống kê từ dữ liệu còn lại. |
| `LessonManager.tsx` | Form tạo/sửa bài chỉ nhận lớp 3–5; giữ nguyên bài học có sẵn, bao gồm ID 1 và 2 của bài lớp 3. |
| `huong_dan.md` | Đổi URL danh sách bài học mẫu sang `/lessons/3`. |

Thêm `frontend/src/lib/grades.ts` để dùng chung danh sách lớp hợp lệ và xử lý dữ liệu cũ. `frontend/src/main.tsx` gọi bước dọn dữ liệu khi ứng dụng khởi động: chỉ xóa giá trị không hợp lệ trong các khóa `genai-grade:*` của `localStorage`/`sessionStorage`; giữ giá trị lớp 3–5, JWT và các khóa không liên quan. `App.tsx` bổ sung điều hướng các URL bài học không có route về `/`, kể cả đường dẫn con lớp 1–2. Các đường dẫn chi tiết bài/bài tập đang có vẫn được giữ nguyên. Các đường dẫn chủ đề động chưa có trang chi tiết từ trước cũng về trang chọn lớp; lượt này không bổ sung nội dung mới.

Bài “Các bộ phận của máy tính” từng được gán vào nhóm lớp 1 trong danh mục nhưng cũng được xác định là lớp 3 ở phần quản lý/bài tập. Chỉ bỏ mục gán lớp 1; giữ nguyên nội dung bài, bài tập, câu hỏi và đường dẫn tĩnh của lớp 3. AI Tutor không có lựa chọn khối lớp nên không cần sửa.

Kiểm thử sau thay đổi:

- TypeScript/Vite production build và ESLint: **đạt**.
- Chrome headless: **13/13 kiểm tra khối lớp đạt**; [kết quả](week4/grades-browser-results.json), [trang chủ](week4/grades-home.png), [hồ sơ yêu cầu chọn lại](week4/grades-profile-reselect.png).
- Đã thử chọn và tải lại lớp 3/4/5, lưu/tải lại hồ sơ với từng lớp, URL lớp 1/2 và các giá trị sai/đường dẫn con, dữ liệu cũ trong cả hai storage, giữ JWT, đăng ký/đăng nhập thật và gửi/đọc lại chat demo.
- Chạy lại bộ hồi quy Tuần 4: **18/18 đạt**, bao gồm Auth/JWT/Chat History, phân trang, hết hạn token và lỗi mạng.
- Đối chiếu trước/sau xác nhận dữ liệu thẻ/chủ đề/học sinh/tiến độ lớp 3–5 và các bài trong `LessonManager` được giữ nguyên. Hash các file Auth, API/chat, Login, AI Tutor, nội dung bài học/bài tập/câu hỏi không thay đổi.
- Không sửa Backend, `data_pipeline`, System Prompt, dependencies hoặc cấu trúc thư mục; không thực hiện thao tác Git bị cấm.

Bài kiểm thử mới: `frontend/tests/grades-browser.mjs`. Chạy từ gốc repository khi Vite và Backend local đang hoạt động:

```powershell
$node = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
& $node .\frontend\tests\grades-browser.mjs
& $node .\frontend\tests\week4-browser.mjs
```
