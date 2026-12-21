# GIẢI THÍCH CƠ SỞ DỮ LIỆU – THDA_AITutor

## 1. Cơ sở dữ liệu dùng để làm gì?

Cơ sở dữ liệu của THDA_AITutor nối 4 nhóm thông tin chính:

**Bài học → Kiến thức → Tài liệu RAG → Hoạt động của học sinh**

Hệ thống hiện dùng **PostgreSQL + pgvector trên Supabase** và có **29 bảng**.

---

## 2. Cấu trúc chương trình học

Các bảng:

- `book_series`: lưu bộ sách.
- `textbook_editions`: lưu sách theo lớp/môn.
- `curriculum_topics`: lưu chủ đề.
- `lessons`: lưu bài học.

Ví dụ:

**Cánh Diều → Tin học lớp 3 → F1 → F1-B1. Làm việc theo từng bước**

Luồng:

`book_series → textbook_editions → curriculum_topics → lessons`

---

## 3. Kiến thức của từng bài

Các bảng:

- `knowledge_concepts`: khái niệm lớn.
- `knowledge_units`: kiến thức cụ thể học sinh cần biết.
- `lesson_knowledge_map`: nối bài học với kiến thức.

Ví dụ:

**A1-B1 → G3_A_04 – Thành phần cơ bản của máy tính**

Một bài có thể chứa nhiều kiến thức và một kiến thức có thể xuất hiện ở nhiều bài.

---

## 4. SGK/VBT và dữ liệu RAG

Các bảng:

- `source_documents`: lưu thông tin SGK, VBT, lời giải.
- `rag_chunks`: lưu các đoạn nhỏ được tách từ tài liệu.
- `chunk_knowledge_map`: nối chunk với kiến thức.

Luồng:

**SGK/VBT → Clean → Chia chunk → Gắn bài học/kiến thức → `rag_chunks`**

Các loại chunk:

- `theory`
- `example`
- `summary`
- `question`
- `solution`

Câu hỏi và lời giải được tách riêng để AI không lộ đáp án khi chỉ cần đưa gợi ý.

Sau này các chunk có embedding vector để RAG tìm kiến thức liên quan.

---

## 5. Bài tập và 3 mức gợi ý

Các bảng:

- `exercises`: bài tập.
- `exercise_knowledge_map`: nối bài tập với kiến thức.
- `exercise_hints`: lưu các mức gợi ý.

Luồng:

**Câu hỏi → Sai → Hint 1 → Sai → Hint 2 → Sai → Hint 3**

- Hint 1: gợi nhẹ.
- Hint 2: nhắc kiến thức và hướng làm.
- Hint 3: giải thích đầy đủ và có thể đưa đáp án.

---

## 6. Học sinh và quá trình học

Các bảng:

- `students`: học sinh.
- `learning_sessions`: một phiên học.
- `session_exercises`: bài tập được giao trong phiên.
- `attempts`: từng lần học sinh trả lời.

Ví dụ:

**Học sinh → Phiên học → Câu 3 → Lần 1 sai → Hint 1 → Lần 2 đúng**

Nhờ đó hệ thống biết:

- học sinh đã thử bao nhiêu lần;
- trả lời đúng hay sai;
- đã dùng Hint mức nào;
- đạt điểm bao nhiêu.

---

## 7. Chat và tiến độ

Các bảng:

- `chat_messages`: lưu hội thoại giữa học sinh và AI.
- `student_knowledge_progress`: tiến độ theo kiến thức.
- `student_lesson_progress`: tiến độ theo bài học.

Ví dụ:

**G3_A_04 → đang học / cần ôn / đã thành thạo**

và:

**A1-B1 → đang học / hoàn thành / số sao**

---

## 8. Luồng hoạt động tổng thể

SGK / VBT  
↓  
Clean dữ liệu  
↓  
Chia thành chunk  
↓  
Gắn chunk với bài học + kiến thức  
↓  
Lưu vào `rag_chunks`  
↓  
Tạo embedding  
↓  
Học sinh hỏi hoặc làm sai  
↓  
RAG tìm chunk phù hợp  
↓  
AI Gia sư giải thích / đưa Hint  
↓  
Học sinh trả lời  
↓  
Lưu `attempts` + `chat_messages`  
↓  
Cập nhật tiến độ học

---


## 9. Giải thích đơn giản 29 bảng

## Nhóm 1 – Chương trình học

### 1. `book_series`
Lưu **tên bộ sách**.

Ví dụ: Cánh Diều, Chân trời sáng tạo, Kết nối tri thức.

Hiểu đơn giản: **Học theo bộ sách nào?**

### 2. `textbook_editions`
Lưu **quyển sách cụ thể theo lớp và môn**.

Ví dụ: Tin học lớp 3 – Cánh Diều.

Hiểu đơn giản: **Đây là quyển sách nào?**

### 3. `curriculum_topics`
Lưu **chủ đề hoặc nhóm bài học**.

Ví dụ: F1. Thực hiện công việc theo các bước.

Hiểu đơn giản: **Bài học nằm trong chủ đề nào?**

### 4. `lessons`
Lưu **từng bài học cụ thể**.

Ví dụ: F1-B1 – Làm việc theo từng bước.

Hiểu đơn giản: **Học sinh đang học bài nào?**

---

## Nhóm 2 – Kiến thức

### 5. `knowledge_concepts`
Lưu **khái niệm lớn** có thể xuất hiện ở nhiều lớp.

Ví dụ: phần cứng/phần mềm, Internet, tệp và thư mục, thuật toán.

Hiểu đơn giản: **Nhóm kiến thức lớn là gì?**

### 6. `knowledge_units`
Lưu **đơn vị kiến thức cụ thể học sinh cần biết ở từng lớp**.

Ví dụ: `G3_A_04 – Thành phần cơ bản của máy tính`.

Hiểu đơn giản: **Học sinh cần biết chính xác điều gì?**

### 7. `lesson_knowledge_map`
Nối **bài học** với **kiến thức**.

Ví dụ:

`A1-B1 → G3_A_04`

Hiểu đơn giản: **Bài này dạy kiến thức gì?**

---

## Nhóm 3 – SGK, VBT và RAG

### 8. `source_documents`
Lưu thông tin về **tài liệu nguồn** như SGK, VBT, lời giải VBT.

Hiểu đơn giản: **AI lấy kiến thức từ tài liệu nào?**

### 9. `rag_chunks`
Lưu **những đoạn nhỏ được tách từ SGK/VBT**.

Ví dụ:
- đoạn lý thuyết;
- ví dụ;
- câu hỏi;
- lời giải;
- ghi nhớ.

Hiểu đơn giản: thay vì đọc cả quyển sách, AI **tìm đúng đoạn nhỏ cần dùng**.

### 10. `chunk_knowledge_map`
Nối **chunk** với **kiến thức liên quan**.

Hiểu đơn giản: **Đoạn tài liệu này nói về kiến thức nào?**

---

## Nhóm 4 – Bài tập và gợi ý

### 11. `exercises`
Lưu **bài tập/câu hỏi** cho học sinh làm.

Ví dụ:
- trắc nghiệm;
- đúng/sai;
- ghép nối;
- điền đáp án;
- tình huống.

Hiểu đơn giản: **Học sinh đang làm câu gì?**

### 12. `exercise_knowledge_map`
Nối **bài tập** với **kiến thức được kiểm tra**.

Hiểu đơn giản: **Câu này đang kiểm tra kiến thức nào?**

### 13. `exercise_hints`
Lưu **3 mức gợi ý** cho bài tập.

- Hint 1: gợi nhẹ.
- Hint 2: nhắc kiến thức và hướng làm.
- Hint 3: giải thích đầy đủ và có thể đưa đáp án.

Hiểu đơn giản: **Nếu học sinh sai thì AI gợi ý thế nào?**

---

## Nhóm 5 – Học sinh và phiên học

### 14. `students`
Lưu **thông tin tài khoản học sinh**.

Hiểu đơn giản: **Ai đang sử dụng hệ thống?**

### 15. `learning_sessions`
Lưu **mỗi lần học của học sinh**.

Ví dụ: học sinh mở hệ thống lúc 19:00 và học bài A1-B1.

Hiểu đơn giản: **Đây là phiên học nào?**

### 16. `session_exercises`
Lưu **những bài tập được giao trong một phiên học**.

Hiểu đơn giản: **Trong lần học này, học sinh được làm những câu nào?**

### 17. `attempts`
Lưu **từng lần học sinh trả lời một câu hỏi**.

Ví dụ:

`Lần 1 sai → dùng Hint 1 → Lần 2 đúng`

Hiểu đơn giản: **Học sinh đã trả lời thế nào?**

---

## Nhóm 6 – Chat và tiến độ

### 18. `chat_messages`
Lưu **tin nhắn giữa học sinh và AI gia sư**.

Hiểu đơn giản: **Học sinh và AI đã nói gì với nhau?**

### 19. `student_knowledge_progress`
Lưu **tiến độ của học sinh theo từng kiến thức**.

Ví dụ:

`G3_A_04 → learning`

hoặc:

`G3_A_04 → mastered`

Hiểu đơn giản: **Học sinh đã hiểu kiến thức này đến đâu?**

### 20. `student_lesson_progress`
Lưu **tiến độ theo từng bài học**.

Ví dụ:
- chưa học;
- đang học;
- đã hoàn thành;
- số sao.

Hiểu đơn giản: **Học sinh đã học bài này đến đâu?**

---

## Nhóm 7 – Bảng bổ sung (migration 005–016)

| # | Bảng | Lưu gì |
|---|---|---|
| 21 | `session_tutor_state` | Trạng thái gia sư của từng phiên học |
| 22 | `tutor_events` | Các lượt xử lý của gia sư trong phiên, chống gửi trùng |
| 23 | `workbook_progress` | Tiến độ của học sinh ở từng câu luyện tập VBT |
| 24 | `workbook_events` | Từng thao tác làm bài VBT và kết quả trả về |
| 25 | `workbook_knowledge_map` | Nối câu VBT với kiến thức, kèm trạng thái duyệt |
| 26 | `student_profiles` | Lớp và trường của học sinh |
| 27 | `lesson_rag_bindings` | Nối bài học với chunk RAG, kèm trạng thái duyệt |
| 28 | `lesson_images` | Ảnh dùng trong bài học |
| 29 | `source_images` | Ảnh từ SGK/VBT |

---

## Tóm tắt 20 bảng cốt lõi trong một dòng

| Bảng | Hiểu đơn giản |
|---|---|
| `book_series` | Bộ sách nào? |
| `textbook_editions` | Quyển sách lớp nào? |
| `curriculum_topics` | Chủ đề nào? |
| `lessons` | Bài học nào? |
| `knowledge_concepts` | Khái niệm lớn nào? |
| `knowledge_units` | Kiến thức cụ thể nào? |
| `lesson_knowledge_map` | Bài này dạy kiến thức gì? |
| `source_documents` | Tài liệu nguồn nào? |
| `rag_chunks` | Đoạn tài liệu nào? |
| `chunk_knowledge_map` | Đoạn này nói về kiến thức gì? |
| `exercises` | Học sinh làm câu gì? |
| `exercise_knowledge_map` | Câu này kiểm tra kiến thức gì? |
| `exercise_hints` | Sai thì gợi ý thế nào? |
| `students` | Học sinh nào? |
| `learning_sessions` | Đang học trong phiên nào? |
| `session_exercises` | Phiên này làm những câu nào? |
| `attempts` | Học sinh đã trả lời thế nào? |
| `chat_messages` | Học sinh và AI đã nói gì? |
| `student_knowledge_progress` | Học sinh hiểu kiến thức đến đâu? |
| `student_lesson_progress` | Học sinh học bài đến đâu? |

---

## 10. Ví dụ xuyên suốt

Giả sử học sinh học:

**A1-B1 – Các thành phần của máy tính**

1. `lessons` xác định bài A1-B1.
2. `lesson_knowledge_map` xác định kiến thức `G3_A_04`.
3. `rag_chunks` chứa các đoạn SGK/VBT liên quan.
4. Học sinh hỏi hoặc làm sai.
5. RAG tìm chunk phù hợp.
6. AI đưa giải thích hoặc Hint.
7. Học sinh trả lời lại.
8. `attempts` lưu kết quả.
9. Các bảng progress cập nhật tiến độ.

---

## Tóm tắt

**Cơ sở dữ liệu THDA_AITutor là nơi nối chương trình học, kiến thức, SGK/VBT, bài tập và lịch sử học của học sinh để AI tìm đúng kiến thức và hướng dẫn đúng ngữ cảnh.**