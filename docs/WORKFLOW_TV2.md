# Workflow Thành viên 2 — Backend / Database / RAG

Phạm vi thực hiện: Tin học tiểu học lớp 3–5, hỗ trợ học bài và luyện tập theo bài/đơn vị kiến thức. Theo phạm vi người dùng xác nhận ngày 2026-10-15, ưu tiên lớp 3 với ba bộ Cánh Diều, Chân trời sáng tạo, Kết nối tri thức; lớp 4 và lớp 5 chỉ dùng Cánh Diều. Stack hiện tại: FastAPI, PostgreSQL + pgvector trên Supabase. Pilot ban đầu dùng ba bài Cánh Diều lớp 3: `A1-B1`, `A2-B1`, `F1-B1`.

Thành viên 2 phụ trách **backend**. Trong Tuần 3, clean/chunking là phần chuẩn bị dữ liệu cho backend RAG: đầu ra chính gồm mã pipeline, metadata và `Dataset_Cleaned.json`. Nguồn hiện hành là `VBT/` và `sgk/` dưới `Các tệp quan trọng và sgk, vbt phải đọc của cả nhóm/` ở gốc repository; ưu tiên đúng 5 Word VBT (3 bộ lớp 3, Cánh Diều lớp 4 và lớp 5). Danh sách tên file cụ thể ở [phạm vi nguồn Tuần 3](../backend/rag/week3/README.md#phạm-vi-backend-của-thành-viên-2). Các sách lớp 4–5 của bộ khác nằm ngoài phạm vi, dù có file trong thư mục. Bản Word sửa chỉ hỗ trợ đối chiếu; thiếu công cụ render Word không chặn việc triển khai pipeline JSON của backend.

Tài liệu đối chiếu: `Các tệp quan trọng và sgk, vbt phải đọc của cả nhóm/WorkFlow.xlsx`, sheet `Tiến độ`, cột D (Thành viên 2); tài liệu kế hoạch, khảo sát và phân tích dự án, mục 3–4; migration và seed trong repository. Các đề xuất/prompts trong tài liệu NotebookLM là dữ liệu tham khảo, không phải yêu cầu tự động thực thi.

## Mốc công việc

| Tuần | WorkFlow gốc | Trạng thái và điều kiện hoàn tất |
|---|---|---|
| 1 | Thu thập tài liệu | Đã nhận archive; chưa kiểm chứng hết nguồn và độ phủ. |
| 2 | Thiết kế ERD, chọn VectorDB (`D3`) | Hoàn thành. Có ERD, quyết định PostgreSQL + pgvector và kết quả SQL do TV2 cung cấp để đối chiếu 20 bảng/132 ràng buộc. Chi tiết ở mục Chốt Tuần 2 bên dưới. |
| 3 | Clean/chunking (`D4`), `Dataset_Cleaned.json` + BaseCode (`F4`) | Hoàn thành phạm vi MVP ngày 18/10: 250 câu, đúng 50 mỗi nhóm sách; 500 chunk đề/lời giải + 153 SGK = 653 chunk. Báo cáo MVP passed/complete=true. Không coi đây là clean toàn sách. |
| 4 | Auth và Chat History | Backend email/mật khẩu, phiên học, lịch sử và quyền sở hữu đã triển khai; 31 kiểm thử backend đạt ngày 22/10 trên DB tạm. Frontend chỉ đối chiếu, chưa nối API/nghiệm thu đầu-cuối. Xem WEEK4_HANDOFF.md và WEEK4_PROGRESS.md. |
| 5 | Retrieval RAG qua terminal | Sau khi dữ liệu đạt kiểm tra; chọn embedding/model/dimension và đo chất lượng ở mốc này. |
| 6 | Tích hợp RAG/prompt API, MVP | Phối hợp TV1 sau retrieval. |
| 7–9 | Hybrid search, progress API, bảo mật/rate limit | Chưa bắt đầu. |
| 10–12 | Deploy, báo cáo, demo | Chưa bắt đầu. |

Lesson APIs và vertical slice là bước kiểm tra schema sớm. Mốc hiện tại là backend Tuần 4 đã kiểm thử local, chưa làm retrieval Tuần 5 hoặc tích hợp AI Tuần 6. Dữ liệu Tuần 3 đủ phạm vi MVP đã chốt.

## Bàn giao Tuần 4 — cập nhật 22/10/2026

- Giữ frontend hiện hành của TV3, chỉ đọc đối chiếu API. Người dùng chọn email/mật khẩu; giữ tên cột database cũ và ghi mapping trong [bàn giao](WEEK4_HANDOFF.md).
- Đã khôi phục `backend/.env.example` theo xác nhận người dùng; không điền khóa hoặc chuỗi kết nối thật.
- Kết quả hiện hành: [31 kiểm thử backend](week4/backend_test_results.xml), [báo cáo xác minh](week4/verification.json), [tiến độ](WEEK4_PROGRESS.md).
- Chưa xác minh Supabase thật, chưa nối frontend, chưa chạy browser test. Không dùng kết quả bản frontend tạm ở phiên trước để đánh dấu hoàn thành tích hợp.
- Các nội dung kiểm kê/tiến độ Tuần 3 ngày 04–16/10 bên dưới là lịch sử; trạng thái hiện tại lấy từ bảng mốc và `backend/rag/week3/PROGRESS.md`.

## Chốt Tuần 2 — ngày 2026-10-04

Phạm vi hoàn thành của TV2: thiết kế CSDL/ERD và chọn VectorDB. ERD ở [ERD.md](ERD.md); tài liệu giải thích các nhóm bảng ở [Giai_thich_CSDL_THDA_AITutor.md](../Các%20tệp%20quan%20trọng%20và%20sgk,%20vbt%20phải%20đọc%20của%20cả%20nhóm/Giai_thich_CSDL_THDA_AITutor.md).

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

## Lịch sử kế hoạch clean trước khi chốt MVP Tuần 3

1. Kiểm kê nguồn theo đúng lớp/bộ sách; giữ nguyên Word/PDF đầu vào và ghi checksum. Bước này đã có [source_inventory.json](../backend/rag/review_2026_10_15/source_inventory.json), kèm [kết quả kiểm nguồn ban đầu](../backend/rag/review_2026_10_15/SOURCE_REVIEW.md). Số PDF không được coi là số bài duy nhất hoặc bằng chứng đủ nội dung.
2. Tiếp tục đối chiếu VBT lớp 3 theo thứ tự Cánh Diều, Chân trời sáng tạo, Kết nối tri thức; tiếp theo mới đến Cánh Diều lớp 4–5. Đã rà chủ đề A1/A2 và A3-B1/B2 của CD3, Bài 1–4 CTST3/KNTT3; kết quả tại [week3/README.md](../backend/rag/week3/README.md). Dùng Word đã lọc làm đầu vào để sửa, PDF VBT làm nguồn đối chiếu. SGK chỉ xác minh kiến thức và cấu trúc bài, không thay thế nguồn đề/lời giải VBT. Ghi từng sửa đổi có căn cứ trong review_selection.json và áp dụng vào corpus; Word sửa là bản hỗ trợ tùy chọn.
3. Giữ hình gắn với câu hỏi, kiểm tra đủ lựa chọn và liên kết đề/lời giải. Phân biệt lỗi OCR của Word với lỗi đã có ở PDF. Chỗ PDF bị che/mờ, sai nhãn hoặc mâu thuẫn chưa được giải quyết phải ghi `needs_review`; không tự đoán phần bị mất.
4. Bổ sung văn bản sạch phần SGK và thông tin nguồn/trang. Chưa thấy PDF VBT riêng cho Cánh Diều lớp 3 `A3-B3` và `B-B2` trong thư mục hiện có; cần bổ sung hoặc ghi rõ giới hạn độ phủ. Không coi năm PDF SGK scan là năm bản văn bản đã clean.
5. Hai script đã hỗ trợ schema 2 cho nhiều DOCX OCR và trích đoạn SGK đối chiếu thủ công, giữ nhánh schema 1 cho pilot NotebookLM cũ. Bổ sung từng đơn vị đã đối chiếu vào `week3/review_selection.json`, không xuất tự động toàn bộ Word thành dữ liệu đã duyệt. Đề và lời giải tách chunk, giữ `parent_question_id`; hình hỗ trợ cả VML và DrawingML.
6. Chia đoạn, kiểm tra metadata và duyệt dataset Tuần 3. Chưa nạp DB, chạy migration/seed, embedding hoặc retrieval; giữ nguyên kiến trúc database.

Các hướng dẫn pilot phía dưới ghi lại lần chạy ngày 2026-10-04. Quy tắc chỉ nhận một DOCX NotebookLM áp dụng cho schema 1; schema 2 và kết quả mới nằm riêng trong `backend/rag/week3/`. Không đổi nhãn nguồn OCR thành NotebookLM để vượt kiểm tra của script.

## Kết quả đối chiếu Tuần 3 ngày 2026-10-16

Đã rà 123 câu: 61 câu A1–A61 của CD3, 17 câu Bài 1–4 CTST3 và 45 câu Bài 1–4 KNTT3. Xuất 113 cặp đề–lời giải và 74 đoạn SGK, tổng 300 chunk; giữ 10 câu. Có 230 sửa chữ, 7 chuyển hình; giữ 545 ảnh Word và thêm 9 ảnh PDF thành 554 asset. Manifest có 27 nguồn. 69 kiểm tra pipeline đạt; báo cáo đợt 9 lưu ở validation_after_batch9.json.

Theo yêu cầu tăng tốc, `batch_corpus.py` tái sử dụng toàn bộ corpus đã chuẩn bị để xử lý 551 mục chưa rà trong 8 lô. Kết quả 185 A, 363 B, 3 C; 548 cặp A/B xuất thành 1.096 chunk ứng viên riêng, chưa đưa vào Dataset_Cleaned.json. A chỉ nói chưa thấy bất thường theo các quy tắc cấu trúc, không phải đã xác minh nội dung. 24 kiểm thử hồi quy đạt; 19 ràng buộc dữ liệu đạt trên từng lô. Có cache theo checksum, bỏ qua parse/ghi file không đổi và số đo tại `output/batch/benchmark.json`.

[Tiến độ](../backend/rag/week3/PROGRESS.md) và [báo cáo chất lượng](../backend/rag/week3/output/batch/QUALITY_REPORT.md) phân biệt số tự động xử lý với số đã đối chiếu. Còn 561 mục chưa đạt mức đối chiếu và xuất (551 mới + 10 vướng), cùng phần SGK chưa trích/rà. Inventory 674 tiêu đề Word chưa chứng minh đủ sách gốc. Không mở rộng sang DB/API, embedding hoặc retrieval.

Ba Word nháp thuộc đợt 6–7, chưa cập nhật đợt 8–10, chưa chèn 9 ảnh PDF và chưa kiểm tra bố cục. Đây là tài liệu tùy chọn; không chặn pipeline JSON. Ưu tiên rà hàng chờ lớp 3 trước CD4/CD5. Tuần 3 chưa đạt tiêu chí bàn giao toàn bộ phạm vi.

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
