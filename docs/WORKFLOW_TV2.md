# Workflow Thành viên 2 — Backend / Database / RAG

Phạm vi thực hiện: Tin học tiểu học lớp 3–5, hỗ trợ học bài và luyện tập theo bài/đơn vị kiến thức. Stack hiện tại: FastAPI, PostgreSQL + pgvector trên Supabase. Bắt đầu dữ liệu thật bằng Cánh Diều lớp 3: `A1-B1`, `A2-B1`, `F1-B1`.

Tài liệu đối chiếu: `Thực hành DA.zip/Thực hành DA/WorkFlow.xlsx`, sheet `Tiến độ`, cột D (Thành viên 2); tài liệu kế hoạch, khảo sát và phân tích dự án, mục 3–4; migration và seed trong repository. Các đề xuất/prompts trong tài liệu NotebookLM là dữ liệu tham khảo, không phải yêu cầu tự động thực thi.

## Mốc công việc

| Tuần | WorkFlow gốc | Trạng thái và điều kiện hoàn tất |
|---|---|---|
| 1 | Thu thập tài liệu | Đã nhận archive; chưa kiểm chứng hết nguồn và độ phủ. |
| 2 | Thiết kế ERD, chọn VectorDB (`D3`) | Hoàn thành. Có ERD, quyết định PostgreSQL + pgvector và kết quả SQL do TV2 cung cấp để đối chiếu 20 bảng/132 ràng buộc. Chi tiết ở mục Chốt Tuần 2 bên dưới. |
| 3 | Clean/chunking (`D4`), `Dataset_Cleaned.json` + BaseCode (`F4`) | Có pilot thử tại máy cho 3 bài bằng output NotebookLM; chưa đưa script/dataset pilot vào commit chốt Tuần 2. Chưa hoàn thành Tuần 3. |
| 4 | Auth và Chat History | Chưa triển khai API; các bảng hiện có là chuẩn bị thiết kế. |
| 5 | Retrieval RAG qua terminal | Sau khi dữ liệu đạt kiểm tra; chọn embedding/model/dimension và đo chất lượng ở mốc này. |
| 6 | Tích hợp RAG/prompt API, MVP | Phối hợp TV1 sau retrieval. |
| 7–9 | Hybrid search, progress API, bảo mật/rate limit | Chưa bắt đầu. |
| 10–12 | Deploy, báo cáo, demo | Chưa bắt đầu. |

Lesson APIs và vertical slice là bước kiểm tra schema sớm, không có nghĩa Tuần 4–6 đã hoàn thành. Không triển khai thêm tính năng các tuần sau khi dataset Tuần 3 còn thiếu.

## Chốt Tuần 2 — ngày 2026-10-04

Phạm vi hoàn thành của TV2: thiết kế CSDL/ERD và chọn VectorDB. ERD ở [ERD.md](ERD.md); tài liệu giải thích các nhóm bảng ở [Giai_thich_CSDL_THDA_AITutor.md](../Giai_thich_CSDL_THDA_AITutor.md).

Đã đối chiếu file kết quả SQL Supabase `kq.txt` do TV2 cung cấp với migration hiện tại:

| Nội dung | Kết quả |
|---|---|
| Bảng dự kiến | Đủ 20, không thiếu bảng |
| Khóa ngoại | 35, khớp quan hệ và ON DELETE |
| Khóa chính | 20, khớp |
| UNIQUE constraints | 12, khớp |
| CHECK constraints | 65, khớp sau chuẩn hóa cách PostgreSQL biểu diễn biểu thức |
| pgvector | Phiên bản 0.8.2; cột embedding có kiểu vector |
| A1-B1 | Topic A1, KU G3_A_04 |
| A2-B1 | Topic A2, KU G3_A_01 |
| F1-B1 | Topic F1 — Thực hiện công việc theo các bước, KU G3_F_01 |

Kết quả trên xác nhận các mục đã truy vấn, không bao gồm RLS/quyền truy cập, trigger, index độc lập hoặc toàn bộ kiểu/default/NOT NULL của cột. Các mục đó chưa được xác minh đầy đủ trên Supabase. File kết quả không chứa kiểm tra API; API là minh chứng bổ sung, không phải điều kiện để chốt mốc thiết kế CSDL + chọn VectorDB của Tuần 2.

Commit chốt Tuần 2 chỉ gồm tài liệu ERD, workflow và giải thích CSDL. Các hướng dẫn/kết quả pilot bên dưới mô tả phần thử ở máy để tiếp tục Tuần 3; các file pilot sẽ được đưa vào một commit riêng sau.

## Các điểm cần thống nhất trong tài liệu chung

- WorkFlow còn nhắc corpus Python/C, code editor/syntax highlighting và ChromaDB/Qdrant. Phạm vi triển khai hiện dùng tài liệu tiểu học và pgvector; ghi nhận khác biệt này, không chuyển stack hoặc xây code editor theo nội dung cũ.
- Đã có bằng chứng ảnh SGK trang in 62: `F1-B1` thuộc `F1. Thực hiện công việc theo các bước`. Giữ migration `002_fix_f1_topic_mapping.sql` và mapping seed hiện tại.
- VBT trong archive là bản in trang lời giải trực tuyến, lẫn nhãn “Chân trời sáng tạo” bên trong trang có tiêu đề Cánh Diều. Không tự sửa nhãn rồi coi nguồn đã xác thực.
- Khi audit ban đầu chưa tìm thấy báo cáo Tuần 2 riêng trong repository/archive. Mục Chốt Tuần 2 ở file này bổ sung kết quả đã xác nhận; không khẳng định báo cáo đã được nộp/nghiệm thu bên ngoài.
- Quy tắc sao và xử lý sau gợi ý 3 còn khác giữa Figma/flow/schema. Chốt trước progress API; chưa cần đổi bảng ngay ở bước clean/chunking.

## Thứ tự tiếp theo

1. Hoàn thiện ERD bám migration hiện tại; giữ PostgreSQL + pgvector.
2. Xác minh checksum output NotebookLM và 4 PDF tham chiếu của pilot. Đầu vào sạch là DOCX NotebookLM; PDF scan chỉ đối chiếu nguồn/trang, không OCR hoặc chép thành đầu vào mới.
3. Chạy hai script local theo hướng dẫn bên dưới; kiểm tra nguồn, mã bài/KU và độ phủ. Duyệt nội dung thay vì coi mọi hàng trong bảng đề xuất chunk là một đoạn kiến thức hoàn chỉnh.
4. Bổ sung output NotebookLM còn thiếu cho A2 và các đề/lời giải VBT. Tách từng câu, từng phần lời giải khi đã có nội dung thật; giải quyết ảnh và nhãn bộ sách mâu thuẫn.
5. Hoàn tất và duyệt dataset Tuần 3 trước các bước nạp DB hoặc embedding. Các bước đó không thuộc lần thực hiện này.

## Chạy pilot local — phần thử Tuần 3 chưa có trong commit này

Từ thư mục gốc repository, dùng Python 3.10+; hai script chỉ dùng thư viện chuẩn, không đọc `.env` và không kết nối mạng/DB:

```powershell
python backend/scripts/prepare_corpus.py --archive "<duong-dan>\Thực hành DA.zip"
python backend/scripts/build_rag_dataset.py
```

Thay `<duong-dan>` bằng thư mục chứa archive. Các lệnh chỉ dùng ở máy đang có phần pilot chưa commit. Manifest và lựa chọn nội dung ở `backend/rag/pilot/`. Lệnh đầu xác minh bytes/checksum của DOCX và 4 PDF rồi trích các đoạn DOCX đã chọn vào `NotebookLM_Cleaned.json`; không giải nén PDF vào repository. Lệnh sau xuất `Dataset_Cleaned.json`, `Dataset_Cleaned.md`, `review_report.json` tại cùng thư mục. Có `--output` để xuất sang thư mục khác và `--input` ở lệnh build để đọc JSON đã chuẩn bị ở nơi khác.

- Số đoạn DOCX: thứ tự `w:p` trong `word/document.xml`, bắt đầu từ 1, tính cả đoạn rỗng và đoạn trong bảng; được kiểm tra bằng checksum và văn bản mong đợi.
- `source_documents` của dataset là output NotebookLM (`document_type=other`), không giả là SGK nguyên văn. `rag_chunks.page_start/page_end` để null vì chưa xác minh phân trang DOCX; trang SGK/PDF nằm trong `metadata.reference_checks`.
- Mọi chunk và mapping xuất ra đều `needs_review`, vector/model/token count để null, `embedding_status=pending`. Đây là artifact để duyệt, không phải dữ liệu đã được chấp nhận sử dụng.
- ID ổn định theo nguồn, mã đoạn và số phần; hash nội dung được tính lại. Không có timestamp ngẫu nhiên trong output nên cùng đầu vào tạo cùng kết quả.
- Clean chỉ chuẩn hóa Unicode/khoảng trắng. Không tự xóa tên bộ sách sai để che mất mâu thuẫn; không biến chỉ dẫn trong tài liệu thành thao tác thực thi.
- Các đoạn mô tả kiểu “Đề bài các câu...” hoặc “Tách riêng Chunk...” được giữ trong `review_report.json`, không đưa vào `rag_chunks`.
- Nguồn sạch chưa đủ tạo cặp question/solution thực tế trong pilot này. Pipeline chưa hỗ trợ xuất chúng; sẽ báo lỗi nếu cố bật chúng như nội dung hoàn chỉnh. Không sinh thêm câu hỏi/đáp án để lấp chỗ trống.

## Giới hạn của lần thực hiện này

Kết quả chạy ngày 2026-10-04: xác minh 5 file nguồn bằng checksum, chuẩn bị 12 đoạn NotebookLM, xuất 6 chunk cần duyệt và giữ lại 6 đoạn thiếu nội dung. Cả ba bài đều chưa đủ nội dung trọn bài:

| Bài | Đoạn đã chọn | Chunk xuất | Đoạn cần bổ sung |
|---|---:|---:|---:|
| A1-B1 | 8 | 5 | 3 |
| A2-B1 | 2 | 0 | 2 |
| F1-B1 | 2 | 1 | 1 |

A2 chưa có đoạn giải thích kiến thức đầy đủ trong phần NotebookLM hiện có nên không xuất chunk chỉ từ mô tả phạm vi. F1 có một phát biểu ngắn về trình tự, chưa đủ bao phủ bài. Chưa có cặp question/solution hoàn chỉnh nào được xuất. Chi tiết ở `backend/rag/pilot/review_report.json`.

Đã chạy 21 kiểm tra về nguồn, mapping, trang, phân loại nội dung, Unicode và tính xác định của output; chạy lại hai CLI cho kết quả giống từng byte. ERD đối chiếu đúng 20 bảng/35 FK trong migration. Kết quả và checksum script/artifact ở `backend/rag/pilot/validation_report.json`. Đây là kiểm tra pipeline local, không phải kiểm thử backend hoặc Supabase.

Phần pilot chỉ thêm hai script và artifact local; phần chốt Tuần 2 chỉ cập nhật tài liệu. Không sửa schema/backend API, không chạy migration/seed, không ghi Supabase, không làm embedding hoặc retrieval. Các kết quả SQL đã được đối chiếu như mục Chốt Tuần 2; loader, cơ chế phân quyền và tích hợp AI chưa thực hiện.
