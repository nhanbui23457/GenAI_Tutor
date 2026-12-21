# Thống kê bảng DB, API và trang frontend

Tài liệu này đối chiếu schema trong `backend/db/migrations`, câu SQL và route backend với các điểm gọi API trong `frontend/src`. “Trang sử dụng” nghĩa là trang hoặc luồng frontend có gọi API trực tiếp/qua hook; các route chỉ khai báo nhưng không thấy caller được ghi riêng ở cuối tài liệu.

## Bảng DB → API → trang sử dụng

| Bảng DB | API/backend dùng bảng | Trang hoặc luồng frontend gọi API |
|---|---|---|
| `book_series` | `GET /lessons`, `GET /lessons/{id}`, `GET /curriculum`, `GET /curriculum/{grade}/{series}/{code}`; admin đọc qua `GET /admin/topics`, `GET /admin/lessons` | `LessonList`, `TopicLessons`, `LessonKnowledge`, `LessonManager`, `AdminDashboard`; các trang lấy danh mục bài học qua `useGradeLessons` |
| `textbook_editions` | Các API danh mục ở trên; `POST /admin/topics` kiểm tra edition và tạo chủ đề theo edition | `LessonList`, `TopicLessons`, `LessonKnowledge`, `LessonManager`, `AdminDashboard` |
| `curriculum_topics` | `GET /lessons`, `GET /lessons/{id}`, `GET /curriculum/{grade}/{series}/{code}`; CRUD `/admin/topics`; các truy vấn `/admin/lessons` | `LessonList`, `TopicLessons`, `LessonKnowledge`, `LessonManager`, `AdminDashboard`, `QuestionManager` |
| `lessons` | `GET /lessons`, `GET /lessons/{id}`, `GET /lessons/{id}/knowledge-units`, curriculum detail; CRUD `/admin/lessons`; `/week6/sessions` kiểm tra bài đang học; workbook và admin student summary cũng join bài học | `LessonList`, `TopicLessons`, `LessonKnowledge`, `ExerciseList`, `LessonExercise`, `ExerciseResult`, `WorkbookPractice`, `LearningProgress`, `LessonManager`, `QuestionManager`, `AdminDashboard`, `StudentManager` |
| `knowledge_concepts` | `GET/POST /admin/knowledge-concepts`; được tham chiếu khi tạo `knowledge_units` | **Chưa thấy trang frontend gọi API knowledge-concepts**; quan hệ được dùng bởi catalog knowledge units và endpoint quản trị |
| `knowledge_units` | `GET /lessons/{id}/knowledge-units`, `GET /admin/knowledge-units`; tạo unit qua `POST /admin/knowledge-units`; được dùng khi quản lý map câu hỏi VBT và truy vấn điểm yếu | `LessonManager`, `QuestionManager`, `Review` (gián tiếp qua `/me/weak-points`) |
| `lesson_knowledge_map` | `GET /lessons/{id}/knowledge-units` (join với `knowledge_units`) | `LessonManager` |
| `source_documents` | `POST /retrieval` → `PgHybridRepository` JOIN với `rag_chunks`; được dùng để kiểm trạng thái nguồn và checksum khi tìm kiếm. `GET /curriculum/{grade}/{series}/{code}` lấy thông tin phần học từ corpus artifact, không query bảng này | Không có trang gọi `/retrieval` trực tiếp; chat tutor có thể gọi service này nội bộ. `LessonKnowledge` nhận `sections` từ API curriculum nhưng UI hiện không render `sections` |
| `rag_chunks` | `POST /retrieval` → `PgHybridRepository` tìm vector/toàn văn trên các chunk đã được corpus artifact cho phép; `GET /curriculum/...` cũng dựng `sections` từ corpus artifact thay vì query bảng SQL | Không có trang gọi `/retrieval` trực tiếp; tutor dùng kết quả nội bộ. UI `LessonKnowledge` hiện hiển thị `content_md`, không hiển thị các `sections` SGK trả về |
| `chunk_knowledge_map` | Không thấy truy vấn đọc/ghi bảng trong runtime backend hoặc route API hiện tại | Không có trang gọi. Mapping retrieval hiện lấy từ corpus/artifact đã duyệt; tài liệu retrieval ghi việc nhập bảng này được hoãn |
| `exercises` | CRUD/quản lý `/admin/lessons/{id}/exercises`, `/admin/exercises`; tutor practice đọc câu hỏi từ catalog DB khi cấu hình cho phép | `QuestionManager`; các luồng luyện tập `ExerciseList`, `LessonExercise`, `ExerciseResult` khi practice catalog DB được bật |
| `exercise_knowledge_map` | `/admin/exercises` tạo mapping; API duyệt bài kiểm tra có primary knowledge mapping | `QuestionManager` |
| `exercise_hints` | `PUT /admin/exercises/{id}/hints`, admin duyệt; tutor practice đọc hints | `QuestionManager`; luồng tutor practice `ExerciseList`, `LessonExercise`, `ExerciseResult` khi practice catalog DB được bật |
| `students` | `/auth/register`, `/auth/login`, `/auth/me`, `/auth/admin`, `/auth/change-password`; `/admin/students`; tutor session và workbook/profile | `Register`, `Login`, provider xác thực dùng toàn app, `Profile`, `StudentManager`, các trang học cần đăng nhập |
| `student_profiles` | `GET/PATCH /profile`; `/admin/students` đọc hồ sơ cùng học sinh | `Profile`; chọn lớp/đồng bộ hồ sơ qua `Home`, `LessonList`, layout chính và trang dùng lớp đã lưu |
| `learning_sessions` | `/learning-sessions` (legacy/history); `/week6/sessions` tạo/đọc và cập nhật phiên tutor; `/workbook/progress` join trạng thái phiên | `LearningProgress` gọi danh sách phiên; `FreeChat`, `LessonKnowledge`, `ExerciseList`, `LessonExercise`, `ExerciseResult` qua `useTutorSession`; `WorkbookPractice` gián tiếp qua progress |
| `session_exercises` | Tutor practice gán bài, khôi phục vị trí và đọc trạng thái assignment | `ExerciseList`, `LessonExercise`, `ExerciseResult` qua `/week6` khi practice DB bật |
| `attempts` | Tutor practice đọc/ghi lần làm qua `/week6`; workbook event không ghi bảng này | `ExerciseList`, `LessonExercise`, `ExerciseResult` qua `/week6` khi practice DB bật |
| `chat_messages` | `/learning-sessions/{id}/messages` (legacy); `/week6/sessions/{id}/events` ghi/đọc hội thoại tutor | `/week6` được gọi bởi `FreeChat`, `LessonKnowledge`, `ExerciseList`, `LessonExercise`, `ExerciseResult`; API legacy messages không thấy caller frontend hiện tại |
| `session_tutor_state` | `/week6/sessions` tạo/đọc trạng thái tutor | `FreeChat`, `LessonKnowledge`, `ExerciseList`, `LessonExercise`, `ExerciseResult` qua `useTutorSession` |
| `tutor_events` | `/week6/sessions/{id}/events` ghi, replay và khôi phục event | Cùng các trang dùng `useTutorSession`: `FreeChat`, `LessonKnowledge`, `ExerciseList`, `LessonExercise`, `ExerciseResult` |
| `student_knowledge_progress` | `POST /workbook/lessons/{grade}/{series}/{code}/submit` cập nhật; `GET /me/weak-points` đọc | `WorkbookPractice`; `Review` |
| `student_lesson_progress` | `POST /workbook/lessons/{grade}/{series}/{code}/submit` cập nhật; `/admin/students` đếm số bài đã học | `LearningProgress`, `StudentManager`; `TopicLessons` dùng progress để đánh dấu bài đã học |
| `workbook_progress` | `GET /workbook/progress`, `POST /workbook/lessons/{grade}/{series}/{code}/submit` lưu cả bài; `POST /workbook/questions/{id}/events` mở lời giải; `POST /workbook/questions/{id}/ai-grade` lưu điểm Tí Bot chấm câu tự luận (`ai_review`) | `LearningProgress`, `WorkbookPractice` |
| `workbook_events` | Hai tuyến POST trên lưu sự kiện và hỗ trợ gửi lại an toàn | `WorkbookPractice` |
| `workbook_knowledge_map` | Admin đọc/gắn/gỡ map qua `/admin/workbook/questions` và `/admin/workbook/questions/{id}/knowledge`; `/me/weak-points` dùng mapping đã duyệt | `QuestionManager`, `Review` |
| `lesson_rag_bindings` | Tutor `DatabaseLessonResolver` đọc binding bài–chunk khi `WEEK6_API_ENABLED=true` | Không được frontend gọi trực tiếp; là phụ thuộc backend của tutor ở `LessonKnowledge`, `FreeChat` và các trang tutor khác khi flag bật |
| `lesson_images` | `POST /admin/uploads` lưu ảnh; `GET /curriculum/images/{filename}` trả ảnh | `LessonManager`, `QuestionManager` tải ảnh lên; các trang bài học và câu hỏi hiển thị ảnh |
| `source_images` | Ảnh trang SGK và hình câu VBT: `GET /curriculum/.../pages/{number}`, `GET /workbook/questions/{id}/images/{index}`; nạp bằng `scripts/upload_source_images.py` | `WorkbookPractice` hiển thị hình câu hỏi |

## API có khai báo nhưng chưa thấy trang frontend gọi

Các mục sau có function/route trong code nhưng không tìm thấy caller frontend ngoài test hoặc API declaration:

| API | Ghi chú |
|---|---|
| `GET /curriculum` (`api.curriculum`) | Frontend hiện gọi detail `GET /curriculum/{grade}/{series}/{code}` từ `useStudyLesson`, không gọi endpoint danh mục này. |
| `GET /curriculum/{grade}/{series}/{code}/document` và `/pages/{number}` | Route có khai báo; frontend hiện tại không gọi trực tiếp các URL này. |
| `GET/POST /admin/knowledge-concepts`, `POST /admin/knowledge-units` | Endpoint có tồn tại nhưng hiện không thấy trang quản trị gọi để tạo/liệt kê concepts hoặc tạo units. `GET /admin/knowledge-units` vẫn được `QuestionManager` gọi. |
| `/learning-sessions/{id}`, `POST /learning-sessions`, đổi tên, resume, messages, send/stream, close | Frontend gọi `GET /learning-sessions?skip_empty_chats=true` để liệt kê lịch sử trong `LearningProgress` (bỏ cuộc trò chuyện Gia sư chưa hỏi câu nào) và `PATCH /learning-sessions/{id}/title` để đổi tên cuộc trò chuyện ở `FreeChat` (tự đặt theo câu hỏi đầu hoặc em tự đổi tên); luồng chat/tutor hiện dùng `/week6/sessions`. Một số route legacy được backend đánh dấu deprecated. |
| `POST /retrieval` từ browser | Không có caller frontend trực tiếp; backend tutor gọi retrieval service nội bộ. Không đồng nghĩa bảng retrieval không dùng. |

## Bảng/API chưa thấy được sử dụng trong runtime frontend/backend

Đây là kết quả dò code hiện tại, không phải kết luận bảng chắc chắn không có dữ liệu hoặc có thể xóa. “Có API” và “đang được dùng” được tách riêng: route có thể tồn tại nhưng chưa có caller; bảng có route quản trị nhưng không có trang gọi; hoặc không tìm thấy truy vấn SQL runtime.

| Bảng/nhóm | API tồn tại? | Dấu hiệu sử dụng hiện tại | Nhận định |
|---|---|---|---|
| `chunk_knowledge_map` | Không tìm thấy API route đọc/ghi trực tiếp | Không thấy truy vấn runtime đọc/ghi bảng; mapping retrieval hiện lấy từ corpus/artifact đã duyệt | **Chưa thấy được sử dụng bởi runtime hiện tại.** Có thể là schema dự kiến/import tương lai; cần kiểm tra dữ liệu và kế hoạch ingest trước khi bỏ. |
| `knowledge_concepts` | Có `GET/POST /admin/knowledge-concepts` | Không thấy trang frontend gọi API này; bảng được tham chiếu bởi `knowledge_units` qua FK | **Có API nhưng chưa thấy UI sử dụng.** Bảng vẫn là dữ liệu nền cho knowledge units, không nên xóa riêng khi còn FK. |
| `lesson_rag_bindings` | Không có API frontend riêng; backend có resolver đọc bảng | Được dùng trong tutor resolver khi `WEEK6_API_ENABLED=true` và luồng lesson RAG tương ứng được bật | **Chỉ dùng có điều kiện ở backend.** Khi tắt cờ thì không đi qua resolver này; xác nhận cấu hình triển khai trước khi đánh giá bỏ. |
| `source_documents`, `rag_chunks` | Có `POST /retrieval` | `PgHybridRepository` thực sự JOIN/truy vấn hai bảng để tìm chunk; tutor gọi cùng retrieval service nội bộ. Kết quả được đối chiếu với corpus artifact đã duyệt trước khi trả nội dung. Endpoint curriculum tạo `sections` từ artifact, không đọc các bảng này. | **Có đường runtime sử dụng ở backend retrieval.** Chưa thể xác nhận DB triển khai có embedding `ready`/dữ liệu hợp lệ hay retrieval đang trả kết quả nếu chưa kiểm tra DB và cấu hình embedding. Không có caller browser trực tiếp không đồng nghĩa không dùng. |
| `learning_sessions` và `chat_messages` qua API legacy | Có các route legacy `/learning-sessions...` | Frontend còn gọi `GET /learning-sessions` để hiển thị lịch sử; các thao tác CRUD/chat legacy còn lại không thấy caller hiện tại. Luồng tutor mới vẫn dùng `learning_sessions` và `chat_messages` qua `/week6`. | **Một phần API legacy không được gọi, nhưng hai bảng vẫn đang được dùng bởi luồng khác.** |
| `GET /curriculum`, document/pages, `POST /admin/knowledge-units` | Có route | Không thấy trang frontend gọi các endpoint này | **API chưa thấy caller frontend.** Đây không chứng minh bảng mà endpoint có thể truy cập là dư thừa. |

Trong cấu hình workspace hiện tại, `backend/.env` đặt `WEEK6_API_ENABLED=true`; nhánh tutor Week 6 và lesson resolver DB được bật theo cấu hình này. Retrieval còn cần embedding provider và các chunk trong DB có embedding đúng phiên bản, trạng thái `ready`. Chưa kiểm tra được điều kiện dữ liệu đó chỉ từ schema/code.

Trước khi xóa bảng hoặc migration, cần kiểm tra foreign key, dữ liệu trong DB triển khai, job/import ngoài ứng dụng, và cấu hình feature flag. Danh sách này chỉ phản ánh code trong repository tại thời điểm rà soát.

## Phạm vi và lưu ý

- Router `/workbook`, `/profile`, `/me` và `/week6` chỉ được gắn vào app khi `WEEK6_API_ENABLED=true`; xem `backend/app/main.py` và `backend/app/core/config.py`. Các hàng phụ thuộc các API này được đánh dấu có điều kiện.
- `health/db` chỉ kiểm tra kết nối DB, không truy cập bảng nghiệp vụ.
- `schema_migrations` là metadata của migration runner, không phải bảng nghiệp vụ/API trang frontend; không xếp vào danh sách bảng sản phẩm ở trên.
- Bảng thể hiện liên hệ trong code, không xác nhận dữ liệu thực có trong DB đang chạy. Cần truy vấn catalog và row count trên đúng DB nếu mục tiêu là quyết định bảng nào có thể xóa.

## Trang frontend → API được gọi

`/api/v1` là tiền tố chung (nếu cấu hình API base URL đã bao gồm tiền tố này thì không lặp lại). Các API trong nhóm `/profile`, `/me`, `/workbook`, `/week6` chỉ hoạt động khi backend bật `WEEK6_API_ENABLED`; các luồng tutor/practice dùng catalog DB còn tùy cấu hình backend.

| Trang/luồng | API được gọi trực tiếp hoặc qua hook | Mục đích |
|---|---|---|
| `Login` và `AuthProvider` (toàn ứng dụng) | `POST /auth/login`, `GET /auth/me`; trang admin còn gọi `GET /auth/admin` | Đăng nhập, khôi phục tài khoản hiện tại và kiểm tra quyền admin. |
| `Register` | `POST /auth/register` | Tạo tài khoản học sinh. |
| `Home`, `LessonList`, layout chọn lớp, `Profile` | `GET /profile`, `PATCH /profile` | Đồng bộ lớp, trường và hồ sơ học sinh (tùy cấu hình/luồng trang). |
| `LessonList`, `TopicLessons` | `GET /lessons?grade=...`; `GET /me/learning-progress` | Danh mục bài theo lớp và dấu tiến độ đã học. |
| `LessonKnowledge` | `GET /lessons/{id}`, `GET /lessons/{id}/knowledge-units`, `GET /curriculum/{grade}/{series}/{code}`; các API `/week6/sessions...` qua `useTutorSession` | Nội dung bài, kiến thức gắn với bài và khung chat gia sư. |
| `ExerciseList`, `LessonExercise`, `ExerciseResult`, `FreeChat` | `/week6/sessions` tạo/đọc phiên; `/week6/sessions/{id}/events` gửi sự kiện; `GET /week6/sessions/{id}` đọc trạng thái | Chat và tương tác tutor/practice. Các trang practice có thể thêm dữ liệu bài từ catalog theo cấu hình. `GET /week6/sessions` (lịch sử ở `FreeChat`) chỉ liệt kê cuộc trò chuyện đã có ít nhất một sự kiện `chat`; mở `/ai-tutor` không kèm `chat_key`/`session_id` thì vào cuộc đầu danh sách (gần nhất), chưa có thì mở cuộc mới. |
| `WorkbookPractice` | `GET /workbook/lessons/{lessonId}/questions`, `POST /workbook/questions/{questionId}/events`, `POST /workbook/questions/{questionId}/ai-grade`, API ảnh workbook | Tải câu hỏi workbook, ghi câu trả lời/sự kiện, nhờ Tí Bot chấm câu tự luận sau khi nộp và lấy ảnh câu hỏi. |
| `LearningProgress` | `GET /learning-sessions?skip_empty_chats=true`, `GET /lessons`, `GET /me/learning-progress` | Lịch sử phiên và tổng hợp tiến độ; mở Gia sư mà chưa hỏi câu nào không tính là phiên học. |
| `Review` | `GET /me/weak-points` | Danh sách kiến thức cần ôn. |
| `Profile` | `GET/PATCH /profile`, `POST /auth/change-password` | Hồ sơ và đổi PIN/mật khẩu. |
| `AdminDashboard` | `GET /admin/topics`, `GET /admin/lessons`, `GET /admin/students` | Số liệu tổng quan quản trị. |
| `LessonManager` | `GET/POST/PUT/DELETE /admin/topics...`, `/admin/lessons...`; `POST /admin/topics/{id}/move`, `POST /admin/lessons/{id}/move` đổi thứ tự; `GET /lessons/{id}/knowledge-units`; tải ảnh bài | Quản lý chủ đề, nội dung bài và ảnh. |
| `QuestionManager` | `GET /admin/knowledge-units`, CRUD `/admin/exercises...`, `/admin/lessons/{id}/exercises`, API hints; API `/admin/workbook/questions...` và gắn/gỡ knowledge mapping; `POST /admin/workbook/source-questions/{id}/ai-solution` nhờ Tí Bot soạn nháp lời giải | Quản lý câu hỏi, gợi ý và mapping kiến thức. |
| `StudentManager` | `GET /admin/students`, `PATCH /admin/students/{id}`, API reset PIN/recovery code | Quản lý học sinh, trạng thái tài khoản. |
| Các route chưa có caller frontend tìm thấy | `GET /curriculum`; `/curriculum/.../document` và `/pages/{n}`; `/admin/knowledge-concepts`; `POST /admin/knowledge-units`; phần lớn CRUD `/learning-sessions`; `POST /retrieval` từ browser | Có khai báo API nhưng không thấy trang hiện tại gọi trực tiếp. Retrieval vẫn có thể được backend tutor gọi nội bộ. |

## Từ điển bảng và cột

Danh sách dưới đây mô tả ý nghĩa dữ liệu theo schema migrations hiện có. `PK` là khóa chính, `FK` là khóa tham chiếu; các cột thời gian/UUID tự sinh được ghi rõ. Đây là cấu trúc dự kiến của schema, không phải kết quả đọc trực tiếp một DB production.

| Bảng | Cột — dữ liệu lưu |
|---|---|
| `book_series` | `id` — UUID định danh; `code` — mã bộ sách; `name` — tên bộ sách; `is_reference` — có phải bộ tham chiếu hệ thống; `is_active` — còn sử dụng. |
| `textbook_editions` | `id` — UUID; `book_series_id` — FK bộ sách; `grade_level` — khối lớp 1–5; `subject_code` — mã môn (mặc định `TIN_HOC`); `title` — tên ấn bản; `edition_year` — năm ấn bản (có thể trống). |
| `curriculum_topics` | `id` — UUID; `textbook_edition_id` — FK ấn bản; `parent_id` — FK chủ đề cha (có thể trống); `code` — mã chủ đề trong ấn bản; `title` — tên; `sort_order` — thứ tự hiển thị; `is_active` — trạng thái hoạt động. |
| `lessons` | `id` — UUID; `curriculum_topic_id` — FK chủ đề; `code` — mã bài trong chủ đề; `title` — tiêu đề; `lesson_number` — số bài (có thể trống); `sort_order` — thứ tự; `content_md` — nội dung bài Markdown (có thể trống); `cover_image_path` — đường dẫn ảnh bìa (có thể trống); `is_active` — trạng thái hoạt động. |
| `knowledge_concepts` | `id` — UUID; `code` — mã khái niệm duy nhất; `name` — tên; `description` — mô tả (có thể trống); `is_active` — trạng thái. |
| `knowledge_units` | `id` — UUID; `code` — mã đơn vị kiến thức; `grade_level` — khối lớp; `domain_code` — mã lĩnh vực; `concept_id` — FK khái niệm; `title` — tên đơn vị; `learning_objective` — mục tiêu học tập; `scope` — phạm vi `core/extension/elective`; `confidence` — độ tin cậy phân loại; `is_active` — trạng thái. |
| `lesson_knowledge_map` | `lesson_id` — FK bài; `knowledge_unit_id` — FK đơn vị kiến thức; `coverage_role` — vai trò `introduced/reinforced/assessed`; `match_level` — độ khớp `full/partial/extended`; `confidence` — độ tin cậy; `notes` — ghi chú mapping. Hai FK tạo PK ghép. |
| `source_documents` | `id` — UUID; `textbook_edition_id` — FK ấn bản; `lesson_id` — FK bài nếu gắn riêng; `document_type` — SGK/VBT/lời giải/khác; `title` — tên tài liệu; `file_name` — tên tệp; `storage_path` — nơi lưu tệp; `file_checksum` — mã kiểm tra nội dung; `source_origin` — nguồn gốc; `verification_status` — trạng thái kiểm duyệt; `page_count` — số trang; `notes` — ghi chú; `created_at`, `updated_at` — thời điểm tạo/cập nhật. |
| `rag_chunks` | `id` — UUID; `source_document_id` — FK tài liệu nguồn; `lesson_id` — FK bài nếu có; `content_type` — lý thuyết/ví dụ/câu hỏi/lời giải/tóm tắt; `title` — tiêu đề đoạn; `content` — nội dung đoạn; `sequence_no` — thứ tự đoạn; `page_start`, `page_end` — khoảng trang; `source_locator` — vị trí nguồn; `source_question_code` — mã câu nguồn; `parent_question_id` — FK câu hỏi cha cho lời giải; `solution_type` — dạng lời giải; `has_image` — có hình; `verification_status` — kiểm duyệt; `mapping_status` — trạng thái mapping; `token_count` — số token; `metadata` — metadata JSON; `embedding` — vector tìm kiếm; `embedding_dimensions` — số chiều vector; `embedding_model`, `embedding_version` — model/phiên bản embedding; `content_hash` — hash nội dung; `embedding_status` — trạng thái tạo vector; `created_at`, `updated_at` — thời điểm tạo/cập nhật. |
| `chunk_knowledge_map` | `chunk_id` — FK đoạn RAG; `knowledge_unit_id` — FK kiến thức; `role` — primary/supporting; `confidence` — độ tin cậy. Hai FK tạo PK ghép. |
| `exercises` | `id` — UUID; `lesson_id` — FK bài; `source_document_id` — FK tài liệu nguồn (có thể trống); `source_type` — SGK/VBT/AI; `source_locator` — vị trí câu nguồn; `source_question_chunk_id`, `source_solution_chunk_id` — FK đoạn câu hỏi/lời giải (có thể trống); `question_type` — loại câu hỏi; `response_mode` — dạng trả lời; `cognitive_level` — mức nhận thức; `cognitive_level_source` — nguồn xác định mức; `prompt_text` — đề bài; `question_payload` — cấu hình câu hỏi JSON; `answer_key` — đáp án chuẩn JSON; `grading_rubric` — tiêu chí chấm JSON; `media` — media JSON; `explanation` — giải thích; `auto_gradable` — tự chấm được; `review_status` — trạng thái duyệt; `is_reusable` — có thể tái sử dụng; `is_active` — trạng thái; `parent_exercise_id` — FK câu gốc nếu biến thể; `created_at`, `updated_at` — thời điểm tạo/cập nhật. |
| `exercise_knowledge_map` | `exercise_id` — FK câu hỏi; `knowledge_unit_id` — FK kiến thức; `role` — primary/supporting. Hai FK tạo PK ghép. |
| `exercise_hints` | `id` — UUID; `exercise_id` — FK câu hỏi; `hint_level` — cấp gợi ý 1–3; `hint_text` — nội dung gợi ý; `hint_payload` — dữ liệu gợi ý có cấu trúc JSON; `source` — manual/source/AI; `review_status` — trạng thái duyệt. Mỗi câu có tối đa một gợi ý cho mỗi cấp. |
| `students` | `id` — UUID; `login_code` — mã đăng nhập; `nickname` — tên hiển thị; `avatar_url` — URL ảnh đại diện; `pin_hash` — PIN đã băm; `recovery_code_hash` — mã khôi phục đã băm; `auth_user_id` — ID người dùng auth liên kết; `failed_login_count` — số lần đăng nhập sai; `locked_until` — thời điểm hết khóa; `is_active` — trạng thái tài khoản; `account_role` — vai trò (mặc định student); `admin_note` — ghi chú nội bộ admin (không còn dùng: đã bỏ khỏi API và trang quản trị, cột giữ lại để không mất dữ liệu cũ); `token_version` — phiên bản thu hồi token; `created_at`, `updated_at` — thời điểm tạo/cập nhật. |
| `learning_sessions` | `id` — UUID phiên; `student_id` — FK học sinh; `current_lesson_id` — FK bài hiện tại (có thể trống); `mode` — lesson/practice/quiz/free_chat; `status` — active/completed/abandoned; `context_summary` — tóm tắt ngữ cảnh; `title` — tiêu đề phiên; `started_at`, `ended_at` — thời gian bắt đầu/kết thúc; `updated_at` — thời gian cập nhật. |
| `session_exercises` | `id` — UUID lượt gán câu; `session_id` — FK phiên; `exercise_id` — FK câu hỏi; `sequence_no` — vị trí câu trong phiên; `status` — assigned/answered/skipped; `assigned_at` — thời điểm giao; `completed_at` — thời điểm hoàn thành. |
| `attempts` | `id` — UUID lần làm; `session_exercise_id` — FK lượt câu; `attempt_no` — số lần thử; `student_answer` — câu trả lời JSON; `is_correct` — đúng/sai; `score` — điểm 0–1; `hint_level_before`, `hint_level_after` — cấp gợi ý trước/sau; `feedback` — phản hồi; `submitted_at` — thời điểm nộp. |
| `chat_messages` | `id` — UUID tin nhắn; `session_id` — FK phiên; `role` — student/assistant/system; `message_type` — loại tin nhắn; `content` — nội dung; `exercise_id` — FK câu liên quan; `lesson_id` — FK bài liên quan; `target_knowledge_unit_id` — FK kiến thức mục tiêu; `metadata` — dữ liệu bổ sung JSON; `created_at` — thời điểm tạo. |
| `student_knowledge_progress` | `student_id` — FK học sinh; `knowledge_unit_id` — FK kiến thức; `status` — unknown/learning/review/mastered; `mastery_score` — mức thành thạo 0–1; `attempts_count` — số lần làm; `correct_count` — số lần đúng; `max_hint_level` — cấp gợi ý cao nhất; `first_practiced_at`, `last_practiced_at` — lần học đầu/gần nhất; `updated_at` — lần cập nhật. Hai FK tạo PK ghép. |
| `student_lesson_progress` | `student_id` — FK học sinh; `lesson_id` — FK bài; `status` — not_started/in_progress/completed; `completed_exercises` — số câu hoàn thành; `correct_exercises` — số câu đúng; `stars` — số sao 0–3; `started_at`, `completed_at` — thời gian bắt đầu/hoàn tất; `updated_at` — lần cập nhật. Hai FK tạo PK ghép. |
| `session_tutor_state` | `session_id` — PK/FK phiên; `contract_version` — phiên bản cấu trúc state; `creation_key` — khóa chống tạo phiên trùng; `creation_fingerprint` — hash yêu cầu tạo; `state_version` — phiên bản state; `learning_state` — trạng thái học có thể thay đổi JSON; `policy_snapshot` — snapshot chính sách tutor JSON; `catalog_revisions` — phiên bản catalog đã ghim JSON. |
| `tutor_events` | `session_id` — FK trạng thái phiên; `client_event_id` — ID sự kiện do client tạo; `fingerprint` — hash yêu cầu; `status` — trạng thái xử lý; `accepted_version` — thứ tự sự kiện; `request_payload` — yêu cầu JSON; `execution_snapshot` — snapshot phục hồi JSON; `deadline` — hạn xử lý; `lease_token`, `lease_until` — khóa worker và hạn khóa; `provider_started_at` — lúc gọi model; `user_message_id` — FK tin nhắn user; `assistant_message_id` — FK phản hồi; `attempt_id` — FK lần làm; `result_payload` — kết quả replay JSON; `error_code` — mã lỗi. PK ghép session/event. |
| `workbook_progress` | `student_id` — FK học sinh; `question_id` — ID câu trong catalog workbook; `revision` — hash/phiên bản nội dung câu; `version` — phiên bản tiến độ; `state` — trạng thái trả lời JSON; `updated_at` — lần cập nhật. PK ghép học sinh/câu. |
| `workbook_events` | `student_id` — FK học sinh; `event_id` — ID sự kiện chống ghi lặp; `question_id` — ID câu workbook; `request` — dữ liệu yêu cầu JSON; `result` — kết quả xử lý JSON; `created_at` — lúc ghi. PK ghép học sinh/event. |
| `student_profiles` | `student_id` — PK/FK học sinh; `grade_level` — lớp đã chọn (3–5 hoặc trống); `school` — tên trường; `updated_at` — lần cập nhật. |
| `lesson_rag_bindings` | `lesson_id` — FK bài; `chunk_id` — ID chunk trong corpus đã duyệt; `content_sha256` — hash nội dung chunk; `knowledge_unit_key` — mã kiến thức trong corpus; `role` — primary/supporting; `usage` — core/auxiliary; `review_status` — trạng thái duyệt; `created_at`, `updated_at` — thời gian tạo/cập nhật. PK ghép bài/chunk. |
| `workbook_knowledge_map` | `question_id` — ID câu workbook (PK); `question_revision` — SHA-256 phiên bản câu đã rà soát; `knowledge_unit_id` — FK kiến thức; `review_status` — approved/rejected; `reviewed_at` — thời điểm rà soát. |
| `lesson_images` | `name` — tên tệp ảnh (PK); `content_type` — PNG/JPEG/WEBP; `data` — nội dung ảnh, tối đa 2 MB; `created_at` — lúc tải lên. |
| `source_images` | `key` — mã ảnh theo nguồn SGK/VBT (PK); `media_type` — JPEG/PNG; `data` — nội dung ảnh, tối đa 8 MB; `created_at` — lúc nạp. |

`schema_migrations` là bảng kỹ thuật ghi nhận migration đã áp dụng; không phải dữ liệu nghiệp vụ. Một số API đọc/ghi dữ liệu JSON hoặc tệp trong catalog/filesystem (ví dụ nội dung workbook, ảnh, corpus được duyệt), nên không phải mọi dữ liệu trả về API đều nằm trong một bảng PostgreSQL.
