# ERD hiện tại — GenAI Tutor

Hiện trạng theo các migration 001–018: **29 bảng, 46 khóa ngoại**. Trong đó [001_initial_schema.sql](../backend/db/migrations/001_initial_schema.sql) tạo 20 bảng, 35 khóa ngoại; migration 005, 006, 007, 009, 013, 015 và 016 thêm 9 bảng, 11 khóa ngoại. Mô tả từng bảng: [database.md](database.md).

Phần đối chiếu sau chỉ áp dụng cho schema 001. Ngày 2026-10-04 đã đối chiếu thêm kết quả SQL Supabase do TV2 cung cấp: đủ 20 bảng, 35 FK, 20 PK, 12 UNIQUE và 65 CHECK; pgvector 0.8.2, cột embedding có kiểu vector. File này mô tả kiến trúc hiện có, không thay đổi schema.

## Sơ đồ khóa chính và khóa ngoại

Sơ đồ rút gọn thuộc tính để thấy quan hệ; tên bảng/cột giữ nguyên SQL. Các cột PK trong bảng nối tạo thành khóa chính ghép. Quan hệ nét liền khi FK tham gia PK, nét đứt khi không tham gia PK; đầu `|o` biểu diễn FK nullable. `students.auth_user_id` là UUID UNIQUE nhưng **không có FK tới auth.users** nên không vẽ quan hệ đó. Quy ước theo [Mermaid ER](https://mermaid.js.org/syntax/entityRelationshipDiagram.html).

```mermaid
erDiagram
    book_series {
        uuid id PK
    }
    textbook_editions {
        uuid id PK
        uuid book_series_id FK
    }
    curriculum_topics {
        uuid id PK
        uuid textbook_edition_id FK
        uuid parent_id FK
    }
    lessons {
        uuid id PK
        uuid curriculum_topic_id FK
    }
    knowledge_concepts {
        uuid id PK
    }
    knowledge_units {
        uuid id PK
        uuid concept_id FK
    }
    lesson_knowledge_map {
        uuid lesson_id PK, FK
        uuid knowledge_unit_id PK, FK
    }
    source_documents {
        uuid id PK
        uuid textbook_edition_id FK
        uuid lesson_id FK
    }
    rag_chunks {
        uuid id PK
        uuid source_document_id FK
        uuid lesson_id FK
        uuid parent_question_id FK
        vector embedding "extensions.vector; dimension not fixed"
    }
    chunk_knowledge_map {
        uuid chunk_id PK, FK
        uuid knowledge_unit_id PK, FK
    }
    exercises {
        uuid id PK
        uuid lesson_id FK
        uuid source_document_id FK
        uuid source_question_chunk_id FK
        uuid source_solution_chunk_id FK
        uuid parent_exercise_id FK
    }
    exercise_knowledge_map {
        uuid exercise_id PK, FK
        uuid knowledge_unit_id PK, FK
    }
    exercise_hints {
        uuid id PK
        uuid exercise_id FK
    }
    students {
        uuid id PK
    }
    learning_sessions {
        uuid id PK
        uuid student_id FK
        uuid current_lesson_id FK
    }
    session_exercises {
        uuid id PK
        uuid session_id FK
        uuid exercise_id FK
    }
    attempts {
        uuid id PK
        uuid session_exercise_id FK
    }
    chat_messages {
        uuid id PK
        uuid session_id FK
        uuid exercise_id FK
        uuid lesson_id FK
        uuid target_knowledge_unit_id FK
    }
    student_knowledge_progress {
        uuid student_id PK, FK
        uuid knowledge_unit_id PK, FK
    }
    student_lesson_progress {
        uuid student_id PK, FK
        uuid lesson_id PK, FK
    }
    session_tutor_state {
        uuid session_id PK, FK
    }
    tutor_events {
        uuid session_id PK, FK
        uuid client_event_id PK
        uuid user_message_id FK
        uuid assistant_message_id FK
        uuid attempt_id FK
    }
    workbook_progress {
        uuid student_id PK, FK
        uuid question_id PK
    }
    workbook_events {
        uuid student_id PK, FK
        uuid event_id PK
        uuid question_id FK
    }
    student_profiles {
        uuid student_id PK, FK
    }
    lesson_rag_bindings {
        uuid lesson_id PK, FK
        uuid chunk_id PK "khong co FK"
    }
    workbook_knowledge_map {
        uuid question_id PK
        uuid knowledge_unit_id FK
    }
    lesson_images {
        text name PK
    }
    source_images {
        text key PK
    }
    book_series ||..o{ textbook_editions : book_series_id
    textbook_editions ||..o{ curriculum_topics : textbook_edition_id
    curriculum_topics |o..o{ curriculum_topics : parent_id
    curriculum_topics ||..o{ lessons : curriculum_topic_id
    knowledge_concepts ||..o{ knowledge_units : concept_id
    lessons ||--o{ lesson_knowledge_map : lesson_id
    knowledge_units ||--o{ lesson_knowledge_map : knowledge_unit_id
    textbook_editions ||..o{ source_documents : textbook_edition_id
    lessons |o..o{ source_documents : lesson_id
    source_documents ||..o{ rag_chunks : source_document_id
    lessons |o..o{ rag_chunks : lesson_id
    rag_chunks |o..o{ rag_chunks : parent_question_id
    rag_chunks ||--o{ chunk_knowledge_map : chunk_id
    knowledge_units ||--o{ chunk_knowledge_map : knowledge_unit_id
    lessons ||..o{ exercises : lesson_id
    source_documents |o..o{ exercises : source_document_id
    rag_chunks |o..o{ exercises : source_question_chunk_id
    rag_chunks |o..o{ exercises : source_solution_chunk_id
    exercises |o..o{ exercises : parent_exercise_id
    exercises ||--o{ exercise_knowledge_map : exercise_id
    knowledge_units ||--o{ exercise_knowledge_map : knowledge_unit_id
    exercises ||..o{ exercise_hints : exercise_id
    students ||..o{ learning_sessions : student_id
    lessons |o..o{ learning_sessions : current_lesson_id
    learning_sessions ||..o{ session_exercises : session_id
    exercises ||..o{ session_exercises : exercise_id
    session_exercises ||..o{ attempts : session_exercise_id
    learning_sessions ||..o{ chat_messages : session_id
    exercises |o..o{ chat_messages : exercise_id
    lessons |o..o{ chat_messages : lesson_id
    knowledge_units |o..o{ chat_messages : target_knowledge_unit_id
    students ||--o{ student_knowledge_progress : student_id
    knowledge_units ||--o{ student_knowledge_progress : knowledge_unit_id
    students ||--o{ student_lesson_progress : student_id
    lessons ||--o{ student_lesson_progress : lesson_id
    learning_sessions ||--o| session_tutor_state : session_id
    session_tutor_state ||--o{ tutor_events : session_id
    chat_messages ||..o| tutor_events : user_message_id
    chat_messages |o..o| tutor_events : assistant_message_id
    attempts |o..o| tutor_events : attempt_id
    students ||--o{ workbook_progress : student_id
    students ||--o{ workbook_events : student_id
    workbook_progress ||--o{ workbook_events : "student_id, question_id"
    students ||--o| student_profiles : student_id
    lessons ||--o{ lesson_rag_bindings : lesson_id
    knowledge_units ||..o{ workbook_knowledge_map : knowledge_unit_id
```

## Hành vi xóa theo SQL

| Bảng chứa FK | Cột | Bảng được tham chiếu | Cho phép null | ON DELETE |
|---|---|---|---|---|
| textbook_editions | book_series_id | book_series | Không | RESTRICT |
| curriculum_topics | textbook_edition_id | textbook_editions | Không | RESTRICT |
| curriculum_topics | parent_id | curriculum_topics | Có | RESTRICT |
| lessons | curriculum_topic_id | curriculum_topics | Không | RESTRICT |
| knowledge_units | concept_id | knowledge_concepts | Không | RESTRICT |
| lesson_knowledge_map | lesson_id | lessons | Không | CASCADE |
| lesson_knowledge_map | knowledge_unit_id | knowledge_units | Không | CASCADE |
| source_documents | textbook_edition_id | textbook_editions | Không | RESTRICT |
| source_documents | lesson_id | lessons | Có | RESTRICT |
| rag_chunks | source_document_id | source_documents | Không | RESTRICT |
| rag_chunks | lesson_id | lessons | Có | RESTRICT |
| rag_chunks | parent_question_id | rag_chunks | Có | SET NULL |
| chunk_knowledge_map | chunk_id | rag_chunks | Không | CASCADE |
| chunk_knowledge_map | knowledge_unit_id | knowledge_units | Không | CASCADE |
| exercises | lesson_id | lessons | Không | RESTRICT |
| exercises | source_document_id | source_documents | Có | RESTRICT |
| exercises | source_question_chunk_id | rag_chunks | Có | SET NULL |
| exercises | source_solution_chunk_id | rag_chunks | Có | SET NULL |
| exercises | parent_exercise_id | exercises | Có | SET NULL |
| exercise_knowledge_map | exercise_id | exercises | Không | CASCADE |
| exercise_knowledge_map | knowledge_unit_id | knowledge_units | Không | CASCADE |
| exercise_hints | exercise_id | exercises | Không | CASCADE |
| learning_sessions | student_id | students | Không | CASCADE |
| learning_sessions | current_lesson_id | lessons | Có | RESTRICT |
| session_exercises | session_id | learning_sessions | Không | CASCADE |
| session_exercises | exercise_id | exercises | Không | RESTRICT |
| attempts | session_exercise_id | session_exercises | Không | CASCADE |
| chat_messages | session_id | learning_sessions | Không | CASCADE |
| chat_messages | exercise_id | exercises | Có | SET NULL |
| chat_messages | lesson_id | lessons | Có | SET NULL |
| chat_messages | target_knowledge_unit_id | knowledge_units | Có | SET NULL |
| student_knowledge_progress | student_id | students | Không | CASCADE |
| student_knowledge_progress | knowledge_unit_id | knowledge_units | Không | RESTRICT |
| student_lesson_progress | student_id | students | Không | CASCADE |
| student_lesson_progress | lesson_id | lessons | Không | RESTRICT |
| session_tutor_state | session_id | learning_sessions | Không | CASCADE |
| tutor_events | session_id | session_tutor_state | Không | CASCADE |
| tutor_events | user_message_id | chat_messages | Không | NO ACTION (kiểm tra cuối giao dịch) |
| tutor_events | assistant_message_id | chat_messages | Có | NO ACTION (kiểm tra cuối giao dịch) |
| tutor_events | attempt_id | attempts | Có | NO ACTION (kiểm tra cuối giao dịch) |
| workbook_progress | student_id | students | Không | CASCADE |
| workbook_events | student_id | students | Không | CASCADE |
| workbook_events | (student_id, question_id) | workbook_progress | Không | CASCADE |
| student_profiles | student_id | students | Không | CASCADE |
| lesson_rag_bindings | lesson_id | lessons | Không | CASCADE |
| workbook_knowledge_map | knowledge_unit_id | knowledge_units | Không | RESTRICT |

`lesson_rag_bindings.chunk_id` và `question_id` của các bảng `workbook_*` không có khóa ngoại tới bảng nội dung. `lesson_images` và `source_images` đứng độc lập, không có khóa ngoại.

## Các ràng buộc đáng chú ý

- `book_series`: code duy nhất; partial unique index cho phép tối đa một bộ sách tham chiếu.
- `textbook_editions`: unique theo bộ/lớp/môn/năm; `edition_year` nullable nên chưa chặn nhiều dòng trùng với năm NULL.
- `curriculum_topics`: unique theo edition/code, FK cha tự tham chiếu; chưa chặn chu trình hoặc cha thuộc edition khác.
- `lessons`: unique theo topic/code; số thứ tự không âm.
- `lesson_knowledge_map`, `chunk_knowledge_map`, `exercise_knowledge_map`: khóa ghép chống trùng cặp. Chunk/exercise có tối đa một mapping primary nhờ partial unique index; DB không bắt buộc phải có primary.
- `rag_chunks`: unique (source_document_id, sequence_no), kiểm tra khoảng trang, enum loại nội dung/trạng thái. `parent_question_id` chỉ là FK: chưa tự bảo đảm trỏ đến question cùng bài/nguồn. `solution_type` chỉ được đặt trên solution nhưng solution vẫn có thể thiếu parent hoặc loại lời giải.
- `exercises`: lưu riêng đề, payload, đáp án/rubric và nguồn; các FK question/solution chưa kiểm tra ngữ nghĩa loại chunk. Exercise AI trong seed vẫn là draft, không phải bài tập SGK/VBT đã duyệt.
- `exercise_hints`: mức 1–3 và unique (exercise_id, hint_level).
- `session_exercises`: unique (session_id, sequence_no); `attempts`: unique (session_exercise_id, attempt_no), điểm 0–1, hint sau không nhỏ hơn trước.
- Hai bảng progress dùng khóa chính ghép theo học sinh/KU hoặc học sinh/bài; số đúng không vượt số lần/bài đã làm. `student_lesson_progress.stars` giới hạn 0–3.
- Có trigger updated_at cho source_documents, rag_chunks, exercises, students và hai bảng progress. Không có CREATE POLICY/ENABLE ROW LEVEL SECURITY trong migration này; trạng thái quyền/RLS trên Supabase **chưa xác minh**.

## Lý do giữ PostgreSQL + pgvector

Curriculum, lesson, KU và dữ liệu nguồn đã có quan hệ FK trong PostgreSQL. `rag_chunks.embedding` đã dùng `extensions.vector`; giữ lựa chọn này để metadata và vector nằm trong cùng hệ quản trị, tránh thêm kho đồng bộ ở giai đoạn pilot. Đây là lý do thiết kế, không phải kết quả benchmark chất lượng/tốc độ.

Schema hiện để vector không cố định số chiều. Model/dimension/index tìm kiếm chỉ chốt khi tới mốc embedding/retrieval; pilot Tuần 3 để vector, model, dimension và token_count NULL. Chưa có ANN index không cản trở clean/chunking. Check trạng thái ready hiện chỉ yêu cầu có vector/model/dimension, chưa bảo đảm số chiều khai báo khớp vector thực.

## Migration và dữ liệu thử

- `001_initial_schema.sql` định nghĩa schema; `001_vertical_slice.sql` tạo curriculum và fixture cho ba bài Cánh Diều lớp 3.
- `002_fix_f1_topic_mapping.sql` sửa dữ liệu mapping F1, không thêm bảng. Seed hiện đã có mapping đúng.
- `scripts/migrate.py` chạy các migration theo thứ tự và ghi lịch sử vào `schema_migrations` (bảng kỹ thuật, không tính trong 29 bảng). `init_db.py` chỉ chạy 001 và seed, không đủ để tạo database mới.
- Artifact NotebookLM thử ở `backend/rag/pilot/` hiện giữ local, chưa thuộc commit chốt Tuần 2. Đây là JSON/Markdown để duyệt. Source ID được xác định theo checksum, không trộn với fixture NotebookLM thiếu checksum trong seed. Việc đối soát ID với nguồn đã có trong DB dành cho loader sau này.
- Lần thực hiện này không thay đổi bảng/ràng buộc, không chạy SQL, không ghi Supabase.
