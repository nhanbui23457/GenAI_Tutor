# Frontend — GenAI Tutor

Giao diện web (React + TypeScript + Vite + Tailwind) cho học sinh lớp 3–5 và quản trị viên.
Cách chạy cả dự án (backend, `.env`, xử lý lỗi): xem [README ở thư mục gốc](../README.md).

## 1. Cách khởi chạy

Backend phải chạy trước, ở cổng 8000. Sau đó mở Terminal tại `D:\GenAI_Tutor\frontend` và chạy:

```powershell
npm run dev        # nếu PowerShell chặn script thì dùng: npm.cmd run dev
```

Mở địa chỉ Vite in ra trong Terminal, thường là `http://localhost:5173`. Vite chuyển các request `/api` tới địa chỉ trong `API_PROXY_TARGET` (file `frontend/.env`).

Kiểm tra trước khi commit:

```powershell
npm run lint
npm run build
npm test
```

## 2. Luồng đi và cách sử dụng

### Sơ đồ tổng quát

```
Khách ──► /about (Giới thiệu) ──► /register ──► /login
             ▲  mở trang nào khác cũng bị chuyển về đây
             │  (link gốc được giữ lại để đăng nhập xong quay về)
             │
Đăng nhập ───┼──► Học sinh ──► / (chọn lớp) ──► /lessons/:grade ──► /lessons/:grade/:topicCode
             │                                         │
             │        /learn/:lessonId (học cùng Tí Bot) ◄┘
             │              └► …/practice (giới thiệu) ─► …/practice/play ─► …/practice/result
             │        /progress · /review · /ai-tutor · /profile   (luôn có trên menu)
             │
             └──► Admin ──► /admin (Tổng quan) ─► /admin/grades · /admin/lessons · /admin/questions · /admin/students
```

### 2.1. Khách (chưa đăng nhập)

1. Mở bất kỳ địa chỉ nào → được đưa về **Giới thiệu** (`/about`): giới thiệu Tí Bot và 4 bước học. Thanh tiêu đề chỉ có nút **Đăng nhập** và **Đăng ký**.
2. **Tạo tài khoản** (`/register`): nhập Họ và tên, Email, Mật khẩu (ít nhất 8 ký tự) và Xác nhận mật khẩu → bấm **Đăng ký**. Đăng ký xong chuyển sang trang Đăng nhập, email đã điền sẵn.
3. **Đăng nhập** (`/login`): nhập Email và Mật khẩu. Sai 5 lần liên tiếp thì tài khoản tạm khóa 15 phút.
4. Đăng nhập xong:
   - Học sinh quay lại trang đang định mở (ví dụ link một bài học); nếu không có thì về lớp đã chọn, chưa chọn lớp thì về trang chủ.
   - Admin luôn vào `/admin`.

### 2.2. Học sinh

**Lần đầu vào**
1. Chưa chọn lớp thì web hiện hộp **Chọn lớp học** (Lớp 3, 4, 5). Lớp được lưu lên máy chủ (`/profile`) và trên trình duyệt; đổi máy vẫn giữ lớp. Đổi lại được ở **Hồ sơ**.
2. Trang chủ (`/`) hiện 3 thẻ lớp; đã chọn lớp rồi thì có nút **Tiếp tục học lớp N**.

**Học một bài**
1. **Bài học của em** (menu) → danh sách **chủ đề** của lớp (`/lessons/:grade`): đổi bộ sách, tìm chủ đề hoặc bài.
2. Chọn chủ đề → **các bài trong chủ đề** (`/lessons/:grade/:topicCode`), mỗi bài ghi *Đã học* / *Chưa học* (Đã học = đã làm xong bài luyện tập của bài đó).
3. Chọn bài → **Học bài cùng Tí Bot** (`/learn/:lessonId`): Tí Bot dẫn dắt bằng câu hỏi gợi mở. Em có thể bấm các nút nhanh: *Gợi ý cho em quan sát*, *Cho em ví dụ nhé*, *Cho em nghĩ thử*, *Gợi mở thêm nhé*, *Nói cách khác giúp em*, *Giải thích cho em*, *Tóm tắt bài học*, hoặc gõ / nói câu hỏi.
4. Hiểu bài rồi bấm **Em sẵn sàng làm bài**.

**Luyện tập**
1. **Giới thiệu luyện tập** (`…/practice`): bài gồm 3 mức *Nhận biết → Thông hiểu → Vận dụng*. Bấm **Bắt đầu luyện tập** (hoặc **Tiếp tục luyện tập** nếu đang làm dở).
2. **Làm bài** (`…/practice/play`): làm lần lượt từng câu (trắc nghiệm, đúng/sai, nối, kéo thả, sắp xếp, điền đáp án…) → **Gửi câu trả lời**.
   - Đúng: *"Chính xác! Em giỏi lắm!"* → **Câu tiếp theo**.
   - Sai: được thử lại; bấm **Gợi ý** để nhận gợi ý tăng dần 3 cấp (Quan sát → Nghĩ thử → Gợi mở). Đủ điều kiện thì được xem **Đáp án**.
3. Làm hết câu → **Kết quả luyện tập** (`…/practice/result`): số câu đúng ngay lần đầu, đúng sau khi thử lại, đã xem đáp án, tổng số lần trả lời, kèm lời khen theo mức.
4. **Luyện vở bài tập** (`/learn/:lessonId/workbook`, mở từ thẻ 📒 ở trang giới thiệu luyện tập): làm các câu trong vở bài tập của bài, chọn câu bằng ô số; bài làm lưu theo tài khoản. Câu trắc nghiệm / sắp xếp / điền được chấm ngay, câu tự luận chỉ lưu để đối chiếu; mở **Xem lời giải** khi làm đúng hoặc sau 3 lần thử.

**Các mục trên thanh menu**
| Mục | Đường dẫn | Dùng để |
|---|---|---|
| Bài học của em | `/lessons/:grade` | Về danh sách chủ đề của lớp đã chọn |
| Tiến độ | `/progress` | Số bài đã học, câu đã luyện, tỉ lệ đúng ngay lần đầu, chuỗi ngày học, biểu đồ 14 ngày, tiến độ theo chủ đề, hoạt động gần đây |
| Ôn luyện | `/review` | **Bài học cần luyện tập** (chưa làm xong, phải xem đáp án, hoặc đúng ngay lần đầu dưới 70%), bài yếu nhất ở đầu, nút **Luyện lại →**; cuối trang là các bài đã vững |
| Gia sư của em | `/ai-tutor` | Hỏi đáp tự do về Tin học, có sẵn câu hỏi gợi ý; lưu lịch sử các cuộc trò chuyện (đổi tên được); mở trang là vào cuộc gần nhất |
| Menu tài khoản | `/profile`, `/about` | Hồ sơ (sửa tên hiển thị, đổi lớp, thành tích), Quản trị (chỉ admin), Giới thiệu, Đăng xuất |

### 2.3. Quản trị viên (admin)

Khu quản trị có khung riêng: menu sáng bên trái (Tổng quan, Lớp học, Chủ đề, Câu hỏi, Học sinh), cuối menu có tên tài khoản, **Trang học sinh** (xem giao diện học sinh) và **Đăng xuất**. Màn hình nhỏ thì menu nằm ngang phía trên.

1. **Tổng quan** (`/admin`): lời chào, 3 ô tổng (số lớp, chủ đề, bài học) và bảng số chủ đề / bài học theo từng lớp — số liệu thật từ backend.
2. **Lớp học** (`/admin/grades`): thẻ từng lớp kèm số chủ đề, bài học thật. **+ Thêm lớp mới** (lớp 1–12, mô tả, biểu tượng, trạng thái), **Sửa lớp**, **Xóa**, bấm nhãn để chuyển *Đang mở / Tạm ẩn*.
3. **Chủ đề** (`/admin/lessons`): đi theo 3 bước, vị trí đang xem nằm trên URL.
   1. Chọn lớp → **Xem chủ đề →**.
   2. Danh sách chủ đề: lọc theo bộ sách, tìm kiếm, **+ Thêm chủ đề**, **Sửa** / **Xóa** chủ đề, **Xem bài học →**.
   3. Bài học của chủ đề: **+ Thêm bài học**; mỗi bài có **Xem** (nội dung bài đã soạn + mục tiêu kiến thức từ hệ thống), **Sửa**, **Xóa**.
   - Form bài học có ô soạn nội dung với thanh công cụ (chữ đậm, tiêu đề, danh sách, khung 💡 mẹo / ⚠️ chú ý, bảng, liên kết, chèn ảnh bằng link, **✨ Dùng mẫu**) và khung **Xem trước** đúng như học sinh thấy.
4. **Câu hỏi** (`/admin/questions`): Lớp → Chủ đề → Bài học → danh sách câu hỏi của bài.
   - Lọc theo dạng, tìm kiếm, **+ Thêm câu hỏi**; mỗi câu có **Xem** (hiện như học sinh thấy, đáp án tô xanh), **Sửa**, **Xóa**.
   - Form câu hỏi: chọn 1 trong 8 dạng, mức độ, trạng thái duyệt (Nháp / Chờ duyệt / Đã duyệt), đề bài (có chèn ảnh), phần đáp án đổi theo dạng, giải thích và gợi ý 3 cấp.
5. **Học sinh** (`/admin/students`): 4 ô thống kê, khung **Cần quan tâm**, thẻ từng học sinh (tiến độ, điểm, sao, lần học gần nhất); lọc theo lớp / tình trạng, tìm tên hoặc email, sắp xếp. **Xem chi tiết** để đặt lại mật khẩu, khóa / mở khóa tài khoản.

> **Lưu ý:** ở khu quản trị, danh sách lớp / chủ đề / bài học và nội dung bài là dữ liệu thật. Mọi thao tác thêm, sửa, xóa và trang Học sinh (dữ liệu mẫu) **chưa lưu vào CSDL** vì backend chưa có API ghi — tải lại trang là mất.

### 2.4. Quy ước chung

- Mỗi nút **Quay lại** / **←** dẫn về đúng cấp cha: bài học → chủ đề → lớp.
- `:lessonId` là UUID của bài trong CSDL. Không gõ tay mã này; hãy chọn chủ đề rồi chọn bài.
- Cửa sổ soạn thảo (bài học, câu hỏi) hỏi lại trước khi đóng nếu còn thay đổi chưa lưu; phím **Esc** đóng cửa sổ.

## 3. Danh sách trang

| Khu vực | Tên giao diện | Đường dẫn | Ai xem được |
|---|---|---|---|
| Chung | Giới thiệu ứng dụng | `/about` | Mọi người |
| | Đăng nhập / Đăng ký | `/login`, `/register` | Mọi người |
| | Trang chủ (chọn lớp) | `/` | Đã đăng nhập |
| Học tập | Danh sách chủ đề | `/lessons/3`, `/lessons/4`, `/lessons/5` | Đã đăng nhập |
| | Các bài trong chủ đề | `/lessons/:grade/:topicCode` | Đã đăng nhập |
| | Học bài | `/learn/:lessonId` | Đã đăng nhập |
| | Giới thiệu luyện tập | `/learn/:lessonId/practice` | Đã đăng nhập |
| | Làm bài luyện tập | `/learn/:lessonId/practice/play` | Đã đăng nhập |
| | Kết quả luyện tập | `/learn/:lessonId/practice/result` | Đã đăng nhập |
| | Luyện vở bài tập | `/learn/:lessonId/workbook` | Đã đăng nhập |
| Cá nhân | Tiến độ học tập | `/progress` | Đã đăng nhập |
| | Ôn luyện (bài học cần luyện tập) | `/review` | Đã đăng nhập |
| | Hồ sơ cá nhân | `/profile` | Đã đăng nhập |
| | Gia sư AI (hỏi đáp tự do) | `/ai-tutor` | Đã đăng nhập |
| Quản trị | Tổng quan | `/admin` | Admin |
| | Quản lý lớp | `/admin/grades` | Admin |
| | Quản lý chủ đề: Lớp → Chủ đề → Bài học | `/admin/lessons?grade=…&topic=…` | Admin |
| | Quản lý câu hỏi: Lớp → Chủ đề → Bài học → Câu hỏi | `/admin/questions?grade=…&topic=…&lesson=…` | Admin |
| | Quản lý học sinh | `/admin/students` | Admin |

Mọi đường dẫn khác hiển thị trang **404**, kèm nút về trang học tập.

## 4. Đường dẫn cũ (vẫn mở được, tự chuyển sang URL mới)

| Đường dẫn cũ | Chuyển tới |
|---|---|
| `/lessons/computer-parts?lesson_id=X` | `/learn/X` |
| `/lessons/computer-parts/exercises?lesson_id=X` | `/learn/X/practice` |
| `/lessons/computer-parts/exercises/practice?lesson_id=X&session_id=S` | `/learn/X/practice/play?session_id=S` |
| `/lessons/computer-parts/exercises/practice/result?session=S&lesson_id=X` | `/learn/X/practice/result?session=S` |
| `/lessons/computer-parts` (không có `lesson_id`) | `/lessons/3` |
| `/students` | `/admin/students` |

## 5. Ghi chú cho người phát triển

- Đường dẫn được khai báo tập trung trong `src/lib/routes.ts` (`paths.lesson(id)`, `paths.practice(id)`…). Khi thêm hoặc đổi trang, sửa ở đó và trong `src/App.tsx`, không tự ghép URL trong từng trang.
- Trang học sinh dùng `src/components/layout/MainLayout.tsx`; khu quản trị dùng `src/components/layout/AdminLayout.tsx`. Việc chặn khách (chỉ cho xem `/about`) nằm ở hai layout này.
- Danh sách bài lấy từ API công khai `GET /api/v1/lessons?grade_level=N` (backend chỉ nhận lớp 1–5). Nội dung bài khi admin bấm "Xem" lấy từ `GET /api/v1/lessons/{id}/knowledge-units`.
- Nội dung bài và đề câu hỏi viết bằng Markdown: soạn bằng `src/components/admin/LessonContentEditor.tsx`, hiển thị bằng `src/components/LessonContent.tsx`.
- Trang Tiến độ và Ôn luyện tổng hợp từ lịch sử phiên học và trạng thái luyện tập (`src/lib/progress.ts`, `src/lib/review.ts`); chỉ xét 8 phiên luyện tập gần nhất.
- Tên và lớp đồng bộ với máy chủ qua `GET/PATCH /api/v1/profile` (`src/lib/profileSync.ts`): đọc khi đăng nhập (chờ tối đa 3 giây), lưu khi đổi. API lỗi thì dùng bản trên trình duyệt (`lib/grades.ts`, `lib/displayName.ts`).
- Vở bài tập dùng `/api/v1/workbook/*`; trang lấy lớp / bộ sách / mã bài từ bài học (`GET /lessons/{id}`).
- Phần quản trị: Tổng quan, danh sách lớp/chủ đề/bài học và nội dung bài là dữ liệu thật. Thêm/sửa/xóa lớp, chủ đề, bài học, câu hỏi và toàn bộ trang Quản lý học sinh **chưa lưu vào CSDL** (backend chưa có API ghi), tải lại trang là mất.
