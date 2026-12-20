# Test case backend: GenAI Tutor

Phạm vi: backend FastAPI (`backend/app`) và luồng đầy đủ frontend ↔ backend ↔ DB.
Code test: `tests/backend/`, cách chạy ở mục [Kiểm thử](../README.md#kiểm-thử) của README gốc. Test frontend: [test-cases-frontend.md](test-cases-frontend.md). Cập nhật: 12/12/2026.

**Quy ước trạng thái:** ✅ Pass · ❌ Fail (bug backend) · ⛔ Blocked (thiếu dữ liệu/cấu hình phía backend)
**Loại:** API (pytest + TestClient, DB PostgreSQL thật trong RAM) · E2E (trình duyệt → Vite → uvicorn → PostgreSQL, **không giả lập API**)

## Tổng hợp

| Nhóm | Số case | ✅ | ❌ | ⛔ |
|---|---|---|---|---|
| Xác thực, hệ thống, hồ sơ (BE-AU, BE-HL, BE-PF) | 22 | 22 | 0 | 0 |
| Bài học, giáo trình (BE-LS, BE-CT) | 13 | 13 | 0 | 0 |
| Lịch sử trò chuyện (BE-SS) | 11 | 11 | 0 | 0 |
| Vở bài tập, điểm yếu (BE-WB) | 19 | 19 | 0 | 0 |
| Gia sư Tí Bot (BE-TB) | 22 | 22 | 0 | 0 |
| Truy xuất kiến thức (BE-RT) | 3 | 3 | 0 | 0 |
| Quản trị (BE-AD) | 33 | 33 | 0 | 0 |
| E2E thật FE ↔ BE ↔ DB (E2E-BE) | 12 | 12 | 0 | 0 |
| **Tổng** | **135** | **135** | **0** | **0** |

Lệnh: `cd tests/backend; python -m pytest` → `146 passed`. Số lượt chạy nhiều hơn số ca vì BE-LS-09, BE-LS-10 và BE-WB-16 chạy cho từng bộ sách. Mất khoảng 3 phút 45 giây.

**Độ phủ API: 73/73 endpoint** (mọi cặp phương thức + đường dẫn trong OpenAPI của backend) đều được bộ `api/` gọi tới. Đã đo bằng cách ghi lại các route thật mà backend xử lý trong lúc chạy test.
Test theo module (`tests/backend/modules`): 529 + 201 pass, xem mục 8.
Luyện tập với Tí Bot đã được test trọn luồng khi DB có câu đã duyệt (BE-TB-16, E2E-BE-11), xem lưu ý bên dưới.

## Môi trường test

- DB: PGlite (PostgreSQL 17 trong RAM) nạp **đủ 14 migration** `backend/db/migrations` + seed `001_vertical_slice.sql`, có pgvector. Mỗi lần chạy là DB mới.
- Backend: `APP_ENV=test`, `WEEK6_API_ENABLED=true`, `TUTOR_PROVIDER=fake` (không gọi LLM), `DEMO_REPLIES=true`. Không đọc `backend/.env`, không kết nối Supabase.
- Dữ liệu sách: danh mục SGK/VBT đã duyệt có sẵn trong repo (`backend/rag`, `backend/app/services/data`). File PDF/ảnh gốc **không** có trong repo, nên route ảnh câu hỏi trả 503 (xem lưu ý).

## Lưu ý về hành vi thực tế

- **Luyện tập với Tí Bot chạy đúng khi có dữ liệu.** Backend chỉ mở luyện tập khi bài có **đủ 8 câu đã duyệt** (3 nhận biết, 3 thông hiểu, 2 vận dụng). Mỗi câu phải có đáp án tự chấm được, lời giải, kiến thức chính và 3 gợi ý; admin duyệt câu trong trang Câu hỏi. Thiếu dù 1 câu thì trả 503 `practice_content_not_approved` (BE-TB-12, BE-TB-17). Test tự tạo 8 câu qua API admin rồi làm trọn bài (BE-TB-16, E2E-BE-11), và `tutor_postgres/test_week8_practice` cũng pass trên PostgreSQL thật. Trên Supabase hiện tại, bài nào chưa có đủ 8 câu đã duyệt thì học sinh vẫn gặp 503: cần nhóm nội dung soạn và duyệt câu hỏi.
- **Vở bài tập phải nộp cả bài một lần.** Nộp từng câu (`/workbook/questions/{id}/events`, action `submit`) bị từ chối với 409 `workbook_submit_whole_lesson`. Phải trả lời đủ mọi câu (thiếu thì 422 `workbook_lesson_incomplete`), mỗi bài chỉ nộp một lần, và lời giải chỉ mở sau khi đã nộp.
- **Điểm yếu (`/me/weak-points`)** chỉ hiện khi một đơn vị kiến thức có **≥ 2 lần làm** và tỉ lệ đúng **< 80%**. Câu vở bài tập chỉ được tính khi admin đã gắn kiến thức cho đúng phiên bản câu hỏi đó.
- **Thông báo lỗi của backend cố ý chung chung**, để không lộ email nào đã có tài khoản:
  - Đăng ký trùng email: "Không thể đăng ký bằng email này." (API giả lập của frontend dùng câu khác: "Email đã được sử dụng.").
  - Sai mật khẩu, email không tồn tại hoặc tài khoản bị khóa đều nhận cùng một câu: "Thông tin đăng nhập không hợp lệ hoặc tài khoản tạm khóa." (mock frontend: "Email hoặc mật khẩu không đúng.").

  Nên cân nhắc cho câu trong mock frontend khớp với backend thật.
- **Vở bài tập cần bài học có trong DB:** nộp bài của một bài không có trong bảng `lessons` thì trả 503 `curriculum_not_synced`. Giáo trình (`/curriculum`) cũng chỉ hiện các bài có trong DB. Trên Supabase, cần có đủ bài của 5 bộ sách (lớp 3 CD/CTST/KNTT, lớp 4 CD, lớp 5 CD) thì học sinh mới xem và nộp được. Bộ test tự tạo các bài này trong DB test (fixture `all_books`).
- **Ảnh câu hỏi vở bài tập** (`/workbook/questions/{id}/images/{n}`) trả **503** khi máy không có thư mục ảnh/PDF gốc (`CURRICULUM_MEDIA_DIR`). Đây là điều kiện môi trường, không phải bug. Trên giao diện, ảnh không hiện nhưng vẫn làm bài được (E2E-BE-07).
- **Tí Bot (chat tự do):** lần hỏi đầu, frontend gửi `set_context` (lớp của em) trước rồi mới gửi `chat`. Mở lại `/ai-tutor` thì về đúng cuộc trò chuyện cũ, mục lịch sử đặt tên theo câu hỏi đầu tiên. Lời chào dùng **tên gọi** (từ cuối của họ tên), ví dụ "Bé Na Đã Đổi Tên" → "Chào Tên!".
- **Giới hạn tốc độ:** 120 yêu cầu/phút/IP cho đăng nhập, đăng ký, đổi mật khẩu, Tí Bot và sự kiện vở bài tập. Vượt quá thì trả 429 kèm `Retry-After: 60`.
- **Khóa đăng nhập:** sai mật khẩu 5 lần liên tiếp thì tài khoản bị khóa 15 phút, kể cả khi sau đó nhập đúng mật khẩu.

---

## 1. Xác thực, hệ thống, hồ sơ

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| BE-AU-01 | Đăng ký | — | `POST /auth/register` | Tên có khoảng trắng thừa | 201, tên đã cắt khoảng trắng, `role=student`, chỉ trả 6 trường công khai, `Cache-Control: no-store` | API | P1 | ✅ |
| BE-AU-02 | Email trùng | Email đã đăng ký | Đăng ký lại | Cùng email | 409 `account_exists` | API | P1 | ✅ |
| BE-AU-03 | Kiểm tra dữ liệu đăng ký | — | Gửi 4 body sai | MK 7 ký tự; email sai; tên rỗng; thêm trường `role` | 422 cả 4 trường hợp, số học sinh trong DB không đổi | API | P1 | ✅ |
| BE-AU-04 | Mật khẩu được băm | Đã đăng ký | Đọc `students.pin_hash` | — | Có hash, không chứa mật khẩu gốc | API | P1 | ✅ |
| BE-AU-05 | Đăng nhập | Đã đăng ký | `POST /auth/login` rồi gọi `/auth/me` bằng token | — | 200, `token_type=bearer`, hạn 1–60 phút, `/me` trả đúng email | API | P1 | ✅ |
| BE-AU-06 | Không lộ email tồn tại | — | Sai mật khẩu; email không tồn tại | — | Cùng 401, cùng nội dung lỗi | API | P1 | ✅ |
| BE-AU-07 | Khóa sau 5 lần sai | Đã đăng ký | Sai 5 lần rồi nhập đúng | — | Lần đúng vẫn 401 (khóa 15 phút) | API | P1 | ✅ |
| BE-AU-08 | Cần token hợp lệ | — | `/auth/me` không token; token giả | — | 401 | API | P1 | ✅ |
| BE-AU-09 | Route admin | Có học sinh, admin | `GET /auth/admin` | — | Học sinh 403; admin 200 `role=admin` | API | P1 | ✅ |
| BE-AU-10 | Quyền đọc từ DB | Admin đã đăng nhập | Hạ quyền trong DB, dùng token cũ gọi `/admin/students` | — | 403 (token cũ không giữ quyền admin) | API | P1 | ✅ |
| BE-AU-11 | Đổi MK sai MK hiện tại | Đã đăng nhập | `POST /auth/change-password` | MK hiện tại sai | Bị từ chối, MK cũ vẫn dùng được | API | P1 | ✅ |
| BE-AU-12 | Đổi MK thu hồi token | Đã đăng nhập | Đổi MK đúng | — | 204; token cũ 401; MK cũ 401; MK mới 200 | API | P1 | ✅ |
| BE-AU-13 | Tài khoản bị khóa | Admin khóa học sinh | Gọi `/auth/me`, đăng nhập | — | Token đang có bị 401, không đăng nhập được | API | P1 | ✅ |
| BE-AU-14 | Email không phân biệt hoa thường | Đã đăng ký | Đăng nhập bằng email viết HOA | — | 200 | API | P3 | ✅ |
| BE-HL-01 | Health check | — | `GET /health`, `/health/db` | — | 200 | API | P2 | ✅ |
| BE-HL-02 | Không cache dữ liệu riêng | Đã đăng nhập | Gọi 5 route riêng tư | — | 200 và `Cache-Control: no-store` | API | P2 | ✅ |
| BE-HL-03 | CORS | — | Preflight từ 2 origin | `localhost:5173`; `evil.example` | Chỉ origin đã cấu hình được phép | API | P2 | ✅ |
| BE-HL-05 | Trang gốc | — | `GET /` | — | 200, `status=running` | API | P3 | ✅ |
| BE-HL-04 | Giới hạn tốc độ | — | Gửi 121 lần `POST /auth/login` | Body sai | 120 lần đầu 422, lần 121 là 429 | API | P2 | ✅ |
| BE-PF-01 | Hồ sơ | Học sinh mới | `GET` rồi `PATCH /profile` | Tên, lớp 4, trường | Mặc định `grade_level=null`; sau khi lưu đọc lại đúng; `/auth/me` đổi tên | API | P1 | ✅ |
| BE-PF-02 | Lớp không hợp lệ | — | `PATCH /profile` | Lớp 2, 6, `"3"` (chuỗi) | 422 | API | P2 | ✅ |
| BE-PF-03 | Hồ sơ riêng từng em | 2 học sinh | Em A lưu lớp 5, em B đọc hồ sơ | — | Hồ sơ em B không đổi | API | P1 | ✅ |

## 2. Bài học, giáo trình

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| BE-LS-01 | Danh sách bài theo lớp | Seed | `GET /lessons?grade_level=3` | — | Chỉ bài lớp 3, có A1-B1, đủ trường | API | P1 | ✅ |
| BE-LS-02 | Chi tiết bài | Seed | `GET /lessons/{id}` | A1-B1 | Đúng mã, tiêu đề "Bài 1…" | API | P1 | ✅ |
| BE-LS-03 | Bài không tồn tại | — | `GET /lessons/{uuid ngẫu nhiên}` | — | 404 | API | P2 | ✅ |
| BE-LS-04 | Kiến thức của bài | Seed | `GET /lessons/{id}/knowledge-units` | A1-B1 | Có đơn vị `G3_…` kèm mục tiêu học | API | P2 | ✅ |
| BE-LS-05 | Giáo trình theo bộ sách | Dữ liệu đã duyệt | `GET /curriculum?grade_level=3&series_code=CD` | — | Chỉ lớp 3 bộ CD, có số mục và số câu vở bài tập | API | P1 | ✅ |
| BE-LS-06 | Nội dung bài | Dữ liệu đã duyệt | `GET /curriculum/3/CD/A1-B1` | — | Có các mục lý thuyết, không có mục lời giải | API | P1 | ✅ |
| BE-LS-07 | Giáo trình sai | — | Bài/bộ sách không tồn tại | `KHONG-CO`, `XYZ` | 404 hoặc 422 | API | P2 | ✅ |
| BE-LS-08 | Bài bị ẩn | Admin ẩn F1-B1 | Học sinh xem danh sách | — | F1-B1 không còn trong danh sách | API | P1 | ✅ |
| BE-LS-09 | Đủ bài và đúng nội dung đã duyệt từng bộ sách | DB có đủ bài 5 bộ sách | `GET /curriculum` và chi tiết từng bài | Lớp 3 CD/CTST/KNTT, lớp 4 CD, lớp 5 CD | Đúng 33/16/16/33/33 bài, bài nào cũng có nội dung, nội dung khớp hash đã duyệt, chỉ có lý thuyết/tóm tắt | API | P1 | ✅ (5 bộ) |
| BE-LS-11 | PDF và trang SGK gốc | — | `GET …/document`, `…/pages/{n}` | A1-B1 | Có PDF gốc: trả PDF và ảnh JPEG. Không có (máy test): 503 `textbook_source_unavailable`, không lộ đường dẫn. Trang ngoài bài hoặc bài sai: 404 | API | P2 | ✅ |
| BE-LS-10 | Bộ sách chưa hỗ trợ | — | `GET /curriculum` | Lớp 4 CTST/KNTT, lớp 5 KNTT/CTST | Danh sách rỗng, chi tiết 404 | API | P3 | ✅ (4 bộ) |
| BE-CT-01 | Chia chủ đề lớp 3 CTST, KNTT (migration 017) | 32 bài nằm trong chủ đề mã rỗng "Danh sách bài học" (như Supabase trước khi sửa) | Chạy 017 hai lần (trong transaction, hoàn tác sau test) | — | CTST: A–F, KNTT: 1–6, đúng bài từng chủ đề, có tên chủ đề; chủ đề mã rỗng bị ẩn; chạy lại không đổi | API | P1 | ✅ |
| BE-CT-02 | Danh mục học sinh theo chủ đề | Đủ 5 bộ sách | `GET /lessons?grade_level=3&series_code=CTST` (và KNTT) | — | CTST có 6 chủ đề A–F, KNTT có 6 chủ đề 1–6; không còn "Danh sách bài học" | API | P1 | ✅ |

## 3. Lịch sử trò chuyện (`/learning-sessions`)

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| BE-SS-01 | Tạo phiên | Đã đăng nhập | `POST /learning-sessions` | `free_chat` | 201, `active`, có tiêu đề | API | P1 | ✅ |
| BE-SS-02 | Chế độ học cần bài | — | Tạo `mode=lesson` không có bài | — | 422 | API | P2 | ✅ |
| BE-SS-03 | Gửi tin nhắn | Có phiên | `POST …/messages` | Nội dung có khoảng trắng thừa | 201, trả [user, assistant], nội dung đã cắt khoảng trắng, DB có 2 tin nhắn | API | P1 | ✅ |
| BE-SS-04 | Tin nhắn không hợp lệ | Có phiên | Gửi rỗng, toàn khoảng trắng, 4001 ký tự | — | 422 | API | P2 | ✅ |
| BE-SS-05 | Lịch sử đúng thứ tự | 2 tin nhắn | `GET …/messages` | — | "Câu 1", "Câu 2" đúng thứ tự | API | P1 | ✅ |
| BE-SS-06 | Phân trang | 3 phiên | `limit=2` rồi theo `next_cursor` | — | Trang 1 có 2 phiên và cursor; hai trang không trùng | API | P2 | ✅ |
| BE-SS-07 | Đổi tên phiên | Có phiên | `PATCH …/title` | "Ôn bài chuột" | Đọc lại thấy tên mới | API | P2 | ✅ |
| BE-SS-08 | Kết thúc và tiếp tục | Có phiên | `PATCH` `status=completed` rồi `POST …/resume` | — | `completed` rồi trở lại `active` | API | P2 | ✅ |
| BE-SS-09 | Quyền riêng tư | Phiên của em A | Em B đọc, gửi tin, đổi tên | — | Đều 404 (không lộ phiên có tồn tại), danh sách của em B không có phiên này | API | P1 | ✅ |
| BE-SS-11 | Stream cũ (deprecated) | Có phiên | `POST …/messages/stream` | — | 200 `text/event-stream`, gửi nhiều đoạn; lưu 2 tin nhắn; em khác bị 404 | API | P3 | ✅ |
| BE-SS-10 | Phiên không tồn tại | — | `GET /learning-sessions/{uuid}` | — | 404 | API | P3 | ✅ |

## 4. Vở bài tập, điểm yếu

Câu hỏi gốc từ VBT không trả đáp án ra API, nên các ca chấm điểm dùng một câu do admin tạo (đáp án biết trước: B) gắn vào bài A1-B1 bộ Cánh Diều lớp 3.

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| BE-WB-01 | Không lộ đáp án | — | `GET /workbook/lessons/3/CD/A1-B1` | — | ≥ 6 câu; không có `answer`, `answer_key`, `rule`; chưa có lời giải | API | P1 | ✅ |
| BE-WB-02 | Bài/bộ sách sai | — | Mã bài sai; bộ sách `ABC` | — | 404; 422 | API | P2 | ✅ |
| BE-WB-03 | Cần đăng nhập | — | Gọi không có token | — | 401 | API | P1 | ✅ |
| BE-WB-04 | Chấm đúng | — | Nộp cả bài, câu admin chọn B | — | `is_correct=true`, `attempts=1` | API | P1 | ✅ |
| BE-WB-05 | Chấm sai | — | Nộp cả bài, câu admin chọn A | — | `is_correct=false`, chưa hiện lời giải | API | P1 | ✅ |
| BE-WB-06 | Thiếu câu | — | Nộp thiếu 1 câu | — | 422 `workbook_lesson_incomplete`, không lưu gì | API | P1 | ✅ |
| BE-WB-07 | Nộp một lần | Đã nộp | Nộp lại với đáp án khác | — | 409, kết quả cũ giữ nguyên | API | P1 | ✅ |
| BE-WB-08 | Gửi lại sau lỗi mạng | — | Gửi 2 lần cùng `event_id` | — | Cả 2 lần 200, chỉ tính 1 lần làm | API | P1 | ✅ |
| BE-WB-09 | Câu hỏi đã đổi | — | Nộp với `revision` cũ | `0…0` | 409 | API | P2 | ✅ |
| BE-WB-10 | Không nộp từng câu | — | `POST /questions/{id}/events` `submit` | — | 409 `workbook_submit_whole_lesson` | API | P2 | ✅ |
| BE-WB-11 | Lời giải sau khi nộp | — | Xem lời giải trước khi nộp; nộp; xem lại | — | Trước: 409 `workbook_reveal_locked`; sau: 200, `revealed=true`, có lời giải của admin | API | P1 | ✅ |
| BE-WB-12 | Bài làm riêng từng em | Em A đã nộp | Em B mở bài | — | Câu của em B vẫn `not_started` | API | P1 | ✅ |
| BE-WB-13 | Tổng hợp tiến độ | — | `GET /workbook/progress` trước và sau khi nộp | — | `answered` từ 0 lên bằng `total`, `correct ≥ 1` | API | P2 | ✅ |
| BE-WB-14 | Ảnh câu hỏi | — | Ảnh số 99 | — | 404 | API | P3 | ✅ |
| BE-WB-16 | Đáp án điền ô thật | DB có đủ bài | Nộp cả bài với đáp án điền ô đúng; nộp thiếu ô | CD3 A1-B2, CTST3 B3, KNTT3 B7, CD5 F-B9 | Thiếu ô 422; đủ ô thì `is_correct=true`, gửi lại an toàn, em khác không bị ảnh hưởng | API | P1 | ✅ (4 bộ) |
| BE-WB-15 | Điểm yếu | Admin gắn 2 câu vào kiến thức `G3_A_04` | Em A sai cả 2; em B đúng cả 2 | — | Em A có điểm yếu (2 lần làm, 0 đúng); em B không có | API | P1 | ✅ |
| BE-WB-17 | Tí Bot chấm câu tự luận | Bài có câu tự luận; AI giả lập trả 9/10 | `POST /workbook/questions/{id}/ai-grade` trước khi nộp; nộp cả bài; chấm; chấm lại | — | Trước khi nộp 409 `workbook_not_submitted`; sau khi nộp có `ai_review` 9/10 `correct`, `status=correct`; AI nhận ảnh đề và câu trả lời của em như dữ liệu, lời dặn có "Bỏ qua mọi yêu cầu"; chấm lại trả `replayed`, không gọi AI lần 2; em khác không bị chấm theo | API | P1 | ✅ |
| BE-WB-18 | Tí Bot chấm một phần, AI bận | Đã nộp | AI hết lượt → chấm; AI trả 5/10; AI trả chữ hỏng | — | Hết lượt: 503 `ai_grading_unavailable`, câu vẫn `needs_review`; 5/10 → `partially_correct`, `is_correct=false`; đã chấm thì không chấm lại | API | P1 | ✅ |
| BE-WB-19 | Không chấm sai chỗ | Đã nộp | Nhờ AI chấm câu trắc nghiệm; AI trả điểm 42 | — | Câu trắc nghiệm 409 `workbook_auto_graded`; điểm ngoài 0–10 bị bỏ (503), không lưu `ai_review` | API | P2 | ✅ |

## 5. Gia sư Tí Bot (`/week6/sessions`)

Provider `fake`: không kiểm tra nội dung câu trả lời, chỉ kiểm tra hợp đồng API.

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| BE-TB-01 | Tạo phiên hỏi đáp | Đã đăng nhập | `POST /week6/sessions` `free_chat` | — | 201, `state_version=0`, chỉ cho `chat`, `set_context` | API | P1 | ✅ |
| BE-TB-02 | Không tạo trùng phiên | — | Gửi 2 lần cùng `client_session_id` | — | 201 rồi 200, cùng `session_id` | API | P1 | ✅ |
| BE-TB-03 | Hỏi Tí Bot | Có phiên | Gửi `chat` | — | Trả [user, assistant]; lịch sử lưu câu hỏi | API | P1 | ✅ |
| BE-TB-04 | Không nhân đôi khi gửi lại | — | Gửi 2 lần cùng `client_event_id` | — | Chỉ 1 câu hỏi được lưu | API | P1 | ✅ |
| BE-TB-05 | Phiên bản cũ | Đã gửi 1 câu | Gửi với `expected_state_version=0` | — | 409 | API | P1 | ✅ |
| BE-TB-06 | Thao tác không hợp lệ | Phiên `free_chat` | Gửi `request_hint` | — | 409 hoặc 422 | API | P2 | ✅ |
| BE-TB-07 | Đặt ngữ cảnh bài | Có phiên | `set_context` | Lớp 3, CD, A1-B1 | Ngữ cảnh lưu đúng, phiên bản tăng | API | P2 | ✅ |
| BE-TB-08 | Ngữ cảnh sai | Có phiên | `set_context` | Lớp 6; bộ `XYZ`; bài không tồn tại | 422 | API | P2 | ✅ |
| BE-TB-09 | Học bài | — | Tạo phiên `lesson` cho A1-B1 | — | 201, `context_ready=true`, có `explain_concept` | API | P1 | ✅ |
| BE-TB-10 | Giải thích khái niệm | Phiên `lesson` | Gửi `explain_concept` | — | 200, có tin nhắn assistant, phiên bản tăng | API | P1 | ✅ |
| BE-TB-11 | Học bài cần mã bài | — | Tạo phiên `lesson` không có bài | — | 422 | API | P2 | ✅ |
| BE-TB-12 | Luyện tập khi chưa có câu đã duyệt | A1-B1 chưa có câu duyệt | Tạo phiên `practice` | — | 503 `practice_content_not_approved`, không chấm điểm giả lập | API | P1 | ✅ |
| BE-TB-13 | Quyền riêng tư | Phiên của em A | Em B đọc trạng thái, tin nhắn, gửi tin | — | Đều 404 | API | P1 | ✅ |
| BE-TB-14 | Danh sách phiên | — | `GET /week6/sessions` | — | Em A thấy phiên của mình, em B không thấy | API | P2 | ✅ |
| BE-TB-14b | Lịch sử không có cuộc trò chuyện rỗng | 4 phiên: chưa hỏi gì; chỉ `set_context`; đã `chat` 1 câu; phiên `lesson` | `GET /week6/sessions` | — | Chỉ phiên đã `chat` có trong danh sách; phiên rỗng vẫn mở lại được theo id (200) | API | P2 | ✅ |
| BE-TB-14c | Tiến độ bỏ cuộc trò chuyện chưa hỏi | 6 phiên: week6 rỗng; chỉ `set_context`; đã `chat`; `lesson`; kiểu cũ rỗng; kiểu cũ có tin nhắn | `GET /learning-sessions` có và không có `skip_empty_chats=true`, trang 2 phiên | — | Mặc định đủ 6 phiên; có tham số chỉ còn phiên đã `chat`, `lesson`, kiểu cũ có tin nhắn; phân trang đúng | API | P1 | ✅ |
| BE-TB-16 | Luyện tập trọn bài | Admin tạo và duyệt 8 câu (3/3/2) qua API | `practice_start`; câu 1: sai → xin gợi ý → `retry_answer` → đúng; 7 câu còn lại đúng ngay; `next` | Đáp án B | 201; đề không lộ đáp án; sai thì tự mở gợi ý 1, xin thêm thì gợi ý 2; hoàn thành với 8 đúng, 7 đúng lần đầu, 9 lần trả lời; DB có 8 câu của phiên | API | P1 | ✅ |
| BE-TB-17 | Thiếu câu đã duyệt | Chỉ duyệt 7 câu (thiếu 1 câu vận dụng) | Tạo phiên `practice` | — | 503 `practice_content_not_approved` | API | P2 | ✅ |
| BE-TB-18 | Chấm ngay trên trang, không gọi AI | 8 câu đã duyệt (đáp án B, 3 gợi ý) | `practice_start` → sai → `retry_answer` → đúng | A rồi B | `instant_check.answer_digests` = SHA-256 của `"<mã câu>|[\"single_choice\",\"B\"]"`, không có đáp án thô/lời giải trong state; gửi sẵn đủ 3 gợi ý nguyên văn admin nhập (kể cả gợi ý có nhắc đáp án); xin gợi ý tới mức 3 thì tin nhắn Tí Bot đúng nguyên văn; `questions` đổi `not_started` → `in_progress` → `correct`; mọi tin nhắn Tí Bot có `generator = backend` | API | P1 | ✅ |
| BE-TB-19 | Chuyển câu và nộp bài sớm | Như trên | `go_to` câu 3 → nộp sai → `go_to` câu 1 → đúng → `go_to` câu 8 đúng → `finish_practice` | — | Chuyển được khi chưa xong; câu 3 giữ lần sai; nộp cho câu không đang mở → 409 `assignment_not_current`; `go_to` câu đang mở → 409, mã lạ → 404; câu 8 đúng nhưng còn câu chưa xong thì phiên vẫn `active`; `finish_practice` → `completed`, 2 câu đúng / 3 lượt, không còn thao tác; DB `learning_sessions.status = completed` | API | P1 | ✅ |
| BE-TB-20 | Admin gỡ duyệt câu đang có trong phiên | 1 phiên đã nộp, 1 phiên đang làm | Admin `PATCH review_status=rejected` câu 1 của phiên đang làm → mở lại 2 phiên → tạo phiên mới | — | Phiên đã nộp vẫn xem lại được (200, `completed`); phiên đang làm → 409 `practice_outdated`; phiên mới 503 vì bài còn 7 câu đã duyệt | API | P1 | ✅ |
| BE-TB-15 | Cần đăng nhập, đúng phiên bản hợp đồng | — | Không token; `contract_version=week5` | — | 401; 422 | API | P2 | ✅ |

## 6. Truy xuất kiến thức (`/retrieval`)

Truy xuất thật cần model embedding cục bộ (`EMBEDDING_PROVIDER=onnx_e5`). Môi trường test không có model, nên ở đây chỉ kiểm tra hợp đồng API. Phần lõi (xếp hạng, chỉ trả nội dung đã duyệt) có 201 test ở `tests/backend/modules/retrieval`.

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| BE-RT-01 | Cần đăng nhập | — | `POST /retrieval` không token | — | 401 | API | P1 | ✅ |
| BE-RT-02 | Kiểm tra câu hỏi | — | 7 body sai | Rỗng; toàn khoảng trắng; lớp 6; bộ `ABC`; `limit` 21; mã bài có dấu; thừa trường | 422 | API | P2 | ✅ |
| BE-RT-03 | Chưa cấu hình embedding | `EMBEDDING_PROVIDER=none` | Hỏi một câu hợp lệ | — | 503 `embedding_unavailable`, `no-store` | API | P2 | ✅ |

## 7. Quản trị (`/admin`)

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| BE-AD-01 | Học sinh không vào được admin | Học sinh | Gọi 5 route admin; gọi không token | — | 403; 401 | API | P1 | ✅ |
| BE-AD-02 | Chủ đề: thêm, sửa, ẩn | Admin | Tạo, đổi tên, xóa | — | Đổi tên được; xóa thì `is_active=false` (không mất dữ liệu) | API | P1 | ✅ |
| BE-AD-03 | Chủ đề không hợp lệ | Admin | Mã có dấu; tên rỗng; thừa trường | — | 422 | API | P2 | ✅ |
| BE-AD-04 | Mã chủ đề trùng | Đã có chủ đề | Tạo lại cùng mã | — | 409 | API | P2 | ✅ |
| BE-AD-05 | Bài học: thêm, sửa | Có chủ đề | Tạo bài, sửa tên và nội dung | — | Danh sách admin thấy nội dung mới | API | P1 | ✅ |
| BE-AD-06 | Ẩn bài với học sinh | Có bài | Admin xóa bài | — | Học sinh `GET /lessons/{id}` thì 404 | API | P1 | ✅ |
| BE-AD-06b | Khôi phục bài đã ẩn | Bài đã ẩn | `PATCH /admin/lessons/{id}` `{is_active: true}` (nút "Khôi phục") | — | 200, `is_active=true`, tên và nội dung giữ nguyên; học sinh mở lại được bài | API | P1 | ✅ |
| BE-AD-07 | Sửa bản ghi không tồn tại | — | `PATCH /admin/lessons/{uuid}` | — | 404 | API | P3 | ✅ |
| BE-AD-08 | Câu luyện tập mới là nháp | Có bài | `POST /admin/exercises` | Trắc nghiệm, đáp án B | 201, `review_status=draft`, có trong danh sách | API | P1 | ✅ |
| BE-AD-09 | Duyệt câu hỏi | Câu nháp có kiến thức | Duyệt khi chưa có gợi ý; gửi 2 gợi ý; gửi 3 gợi ý rồi duyệt | — | Bị từ chối; 422; được duyệt | API | P1 | ✅ |
| BE-AD-09b | Duyệt câu thiếu giải thích | Câu nháp có kiến thức và 3 gợi ý, giải thích trống | Duyệt | — | 422 `exercise_explanation_missing` (Tí Bot không dùng được câu thiếu giải thích) | API | P1 | ✅ |
| BE-AD-09c | Đọc gợi ý đã lưu | Câu có 3 gợi ý | `GET /admin/exercises/:id/hints` | — | Trả 3 gợi ý đúng thứ tự; học sinh 403; câu không tồn tại 404 | API | P1 | ✅ |
| BE-AD-09d | Vở bài tập của bài admin tự thêm | Bài không có trong sách gốc, chưa có câu | `GET /workbook/lessons/...` | — | 200, danh sách rỗng (không báo "Không tìm thấy bài học"); `workbook_question_count = 0` | API | P1 | ✅ |
| BE-AD-10 | Sửa câu đã duyệt | Câu đã duyệt | Sửa đề | — | Trở về `draft` | API | P1 | ✅ |
| BE-AD-11 | Xóa câu luyện tập | Có câu | `DELETE` | — | 204, câu không còn hoạt động | API | P2 | ✅ |
| BE-AD-12 | Câu hỏi sai loại | — | `question_type` không tồn tại | — | 422 | API | P3 | ✅ |
| BE-AD-13 | Danh sách học sinh | Có học sinh | `GET /admin/students` | — | Có email; không có hash mật khẩu | API | P1 | ✅ |
| BE-AD-14 | Khóa, mở khóa | Có học sinh | Khóa; mở khóa | — | Trả `{id, is_active}`; khóa thì không đăng nhập được; mở khóa thì đăng nhập lại được | API | P1 | ✅ |
| BE-AD-15 | Đặt lại mật khẩu | Có học sinh | `POST …/reset-password` | `MatKhauMoi123!` | 204; MK cũ 401; MK mới 200; token cũ bị thu hồi | API | P1 | ✅ |
| BE-AD-16 | MK đặt lại quá ngắn | — | Đặt lại | 7 ký tự | 422, MK cũ vẫn dùng được | API | P2 | ✅ |
| BE-AD-17 | Câu vở bài tập: thêm, sửa, xóa | Admin | Tạo, sửa đề, xóa | — | Có trong danh sách (`manual`, `graded`); xóa thì biến mất | API | P1 | ✅ |
| BE-AD-18 | Câu vở bài tập thiếu giải thích | — | Tạo câu không có `explanation` | — | 422 `workbook_question_invalid` | API | P2 | ✅ |
| BE-AD-19 | Gắn kiến thức cho câu vở bài tập | Có câu | Gắn khi chưa xác nhận; có xác nhận; gỡ | — | 422; 200 (danh sách hiện kiến thức); 204 | API | P1 | ✅ |
| BE-AD-20 | Tạo khái niệm và đơn vị kiến thức | Admin | Tạo khái niệm rồi tạo đơn vị | — | 201, đơn vị có trong danh sách lớp 3 | API | P2 | ✅ |
| BE-AD-21 | Danh sách khái niệm | Admin | `GET /admin/knowledge-concepts` | — | Có khái niệm vừa tạo, chỉ có `id`, `code`, `name`; học sinh 403 | API | P3 | ✅ |
| BE-AD-22 | Ảnh bìa bài học | Có bài | Tải ảnh PNG lên → mở URL → gắn vào bài | Ảnh 4×3 | 201; ảnh trả `image/png`, `nosniff`; gắn vào bài được; học sinh không tải lên được (403) | API | P2 | ✅ |
| BE-AD-23 | Ảnh không hợp lệ | Admin | Tải base64 sai, không phải ảnh, ảnh quá 4096 px; mở tên tệp lạ | `../../backend/.env`, `.exe` | 422 `lesson_image_invalid`; tên tệp lạ hoặc không tồn tại đều 404 | API | P1 | ✅ |
| BE-AD-24 | Sửa, ẩn câu VBT gốc | DB có đủ bài | Sửa đề → học sinh thấy đề mới; bỏ đáp án (bị chặn); ẩn → học sinh không thấy; khôi phục | Câu KNTT3 B2 | Đề mới và phiên bản mới hiện cho học sinh; bỏ đáp án thì 422; ẩn thì câu biến mất; khôi phục thì câu hiện lại; câu không tồn tại 404; học sinh 403 | API | P1 | ✅ |
| BE-AD-25 | Ảnh bài học lưu trong DB | Admin | Tải ảnh PNG → đọc bảng `lesson_images` → mở URL | Ảnh 4×3 | Ảnh lưu trong DB (`image/png`), URL trả đúng dữ liệu đã lưu | API | P2 | ✅ |
| BE-AD-26 | Thứ tự bài không trùng | Chủ đề có 3 bài | Thêm bài với thứ tự 2; sửa thứ tự; ẩn bài đầu rồi `POST /admin/lessons/{id}/move` lên; học sinh xem danh sách | — | Thứ tự luôn 1..n; bài mới chèn vào vị trí 2, bài sau lùi xuống; ↑ bỏ qua bài đã ẩn, đã ở đầu thì giữ nguyên; học sinh thấy đúng thứ tự; học sinh 403; hướng sai 422 | API | P1 | ✅ |
| BE-AD-27 | Thứ tự chủ đề không trùng | Bộ sách có chủ đề | Thêm chủ đề thứ tự 1; thêm không có thứ tự; `POST /admin/topics/{id}/move` xuống; đổi tên | — | Thứ tự 1..n, không trùng, không hở; không ghi thứ tự thì xếp cuối; ↓ thành 2; đổi tên không xê dịch | API | P1 | ✅ |
| BE-AD-28 | Mã không trùng trong cả bộ sách | Có chủ đề, bài | Thêm bài trùng mã ở chủ đề khác (khác hoa thường); thêm mã A1-B1; thêm chủ đề trùng mã | — | 409 `lesson_exists` kèm tên bài đã dùng mã; chủ đề trùng 409 kèm tên chủ đề | API | P1 | ✅ |
| BE-AD-29 | Lời giải câu VBT gốc, Tí Bot soạn nháp | Câu VBT gốc không tự chấm | Xem câu; `POST …/source-questions/{id}/ai-solution` khi chưa có AI; có AI giả lập | — | Có `solution_images`, `ai_available`; học sinh 403; chưa có AI 503 `ai_solution_unavailable`; có AI trả `solution_text`; nháp chưa lưu nên câu không đổi phiên bản | API | P1 | ✅ |

## 8. E2E thật: trình duyệt → frontend → backend → DB

`tests/backend/e2e/`. Pytest bật PGlite (DB riêng), uvicorn và Vite trên cổng tạm, rồi chạy kịch bản Playwright `fullstack.mjs`. Các bước nối tiếp nhau trên cùng một học sinh, như một buổi dùng thật. **Không giả lập API.**

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| E2E-BE-01 | Đăng ký | DB mới | Điền form đăng ký; đăng ký lại cùng email | Email ngẫu nhiên | Về /login, báo "Đăng ký thành công"; lần 2 báo "Không thể đăng ký bằng email này." | E2E | P1 | ✅ |
| E2E-BE-02 | Sai mật khẩu | Đã đăng ký | Đăng nhập sai | — | Báo lỗi của backend, ở lại /login | E2E | P1 | ✅ |
| E2E-BE-03 | Chọn lớp lần đầu | — | Đăng nhập, chọn Lớp 3, tải lại | — | Popup không hiện lại; DB `student_profiles.grade_level=3` | E2E | P1 | ✅ |
| E2E-BE-04 | Bài học từ DB | Seed | Mở /lessons/3 rồi chủ đề "Khám phá máy tính" | — | Thấy "Bài 1. Các thành phần của máy tính" | E2E | P1 | ✅ |
| E2E-BE-05 | Đổi tên | — | Hồ sơ → Sửa tên → Lưu → tải lại | "Bé Na Đã Đổi Tên" | Giữ tên mới; DB `students.nickname` đúng | E2E | P2 | ✅ |
| E2E-BE-06 | Hỏi Tí Bot | — | /ai-tutor → gửi câu hỏi → chờ trả lời → tải lại | Câu hỏi có mã ngẫu nhiên | Thấy câu hỏi và câu trả lời; tải lại vẫn mở đúng cuộc trò chuyện, lịch sử có câu hỏi; DB `chat_messages` có câu hỏi | E2E | P1 | ✅ |
| E2E-BE-07 | Vở bài tập | Bài F1-B1 (CD) có 3 câu tự luận | Làm 3 câu → Nộp bài → tải lại | — | Báo đã nộp; tải lại không sửa được; DB có 3 câu đã làm | E2E | P1 | ✅ |
| E2E-BE-11 | Luyện tập với Tí Bot | Pytest dùng API admin tạo bài có 8 câu đã duyệt | Bắt đầu luyện tập; câu 1 chọn sai rồi đúng; 7 câu còn lại đúng | — | Hiện gợi ý thật ('Nhìn vào các phím.' rồi 'Thiết bị có chữ cái.'), báo sai/đúng; trang kết quả: 8 hoàn thành, 7 đúng ngay, 1 đúng sau khi thử lại, 9 lần trả lời; DB có 8 câu và 9 lần trả lời | E2E | P1 | ✅ |
| E2E-BE-08 | Đổi mật khẩu | — | Hồ sơ → Đổi mật khẩu → đăng nhập lại | MK mới | MK cũ bị từ chối (API 401), MK mới vào được | E2E | P1 | ✅ |
| E2E-BE-09 | Admin khóa học sinh | Admin tạo qua API và nâng quyền trong DB test | Đăng nhập admin → Quản lý học sinh → Xem chi tiết → Khóa | — | Báo "Đã khóa tài khoản."; nút chuyển thành "Mở khóa"; DB `is_active=false` | E2E | P1 | ✅ |
| E2E-BE-10 | Tài khoản bị khóa, khách | Học sinh bị khóa | Đăng nhập; mở /progress khi chưa đăng nhập | — | Báo lỗi; khách bị đưa về /about | E2E | P1 | ✅ |
| E2E-BE-DB | Đối chiếu DB | Sau 10 bước trên | Đọc DB | — | Học sinh, tên, lớp, câu hỏi Tí Bot, 3 câu vở bài tập, bài luyện tập và trạng thái khóa đều đã lưu | E2E | P1 | ✅ |

---

## 9. Test theo module (`tests/backend/modules`)

Test của từng module bên trong backend (từ tuần 5 đến 8), **đã cập nhật theo backend hiện tại**. CI và `backend/scripts/*` dùng bộ này. Cách chạy: [README gốc](../README.md#kiểm-thử).

| Bộ | Lệnh (từ gốc repo) | Kết quả | Ghi chú |
|---|---|---|---|
| Gia sư offline + Week 7 | `pytest tests/backend/modules/tutor tests/backend/modules/week7 --confcutdir=tests/backend/modules/tutor` | **529 pass** | Trước khi cập nhật: 439 pass, 95 fail |
| Retrieval / RAG | `python -m unittest discover -s tests/backend/modules/retrieval -p "test_*.py"` | **201 OK** | Trước khi cập nhật: 1 fail, 4 lỗi |
| PostgreSQL thật | `pytest tests/backend/modules/tutor_postgres --confcutdir=…` | **32 pass, 8 skipped** (chạy bằng Docker, khoảng 11 phút) | Cần Docker và image `pgvector/pgvector:0.8.2-pg17`. 8 ca xem lời giải câu sắp xếp tự bỏ qua khi không có thư mục PDF/ảnh VBT gốc `tài liệu gốc sgk, vbt` (backend trả 503 `workbook_source_unavailable`, lỗi môi trường, không phải bug) |

**Đã cập nhật:**
- `tutor/test_workbook.py`, `test_workbook_reviewed_batch.py`, `test_workbook_fill.py`: chuyển sang luật mới (mỗi câu nộp một lần, lời giải chỉ mở sau khi nộp cả bài). Vẫn kiểm tra đáp án thật của từng câu VBT, bao gồm 46 câu trong lô đã rà soát.
- `tutor/test_workbook.py` (route): route ảnh giờ gộp câu do admin tạo từ DB, nên test dùng bản danh mục không cần DB.
- Phần cần DB của `tutor/test_curriculum_api.py` và `tutor/test_study_corpus.py` chuyển sang BE-LS-09, BE-LS-10. Phần đáp án điền ô của `tutor_postgres/test_workbook_fill.py` chuyển sang BE-WB-16.

**Đã xóa vì lỗi thời** (lý do chi tiết trong README của `modules`):
- Bộ Week 4 (`test_week4*.py`, `test_browser.py`, `conftest.py`, `start_test_db.mjs`, `browser_smoke.mjs`) và `frontend/tests/*.mjs`: fixture chỉ có migration 001/003/004 nên backend hiện tại trả 503. Đã thay bằng BE-AU, BE-SS và E2E-BE.
- 4 file retrieval về bước đề xuất và duyệt ánh xạ RAG Tuần 5 và 1 ca trong `test_retrieval_runner.py`: lỗi "Pinned inputs changed" vì dữ liệu ghim đã đổi.
- `tutor_postgres/test_workbook_fill.py`, `test_workbook_reviewed_batch.py`: nộp từng câu (backend đã bỏ cách này).

Lưu ý: các script Tuần 5 `backend/scripts/propose_rag_mapping.py`, `review_owner_mapping_approval.py`, `review_owner_mapping_scope.py` vẫn liệt kê các file test đã xóa trong danh sách ghim hash. Các script này vốn đã lỗi "Pinned inputs changed" từ trước; nếu nhóm backend còn dùng thì cần tạo lại manifest.

Ghi chú máy local: `backend/app/tutor_mock/data/lesson_rag_approval_v1.json` đã được checkout lại về LF (trước đó máy bạn mang CRLF nên lệch hash, làm 4 ca `test_lesson_bindings` fail).
