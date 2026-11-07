# Kiểm kê mapping RAG Tuần 5 Chặng 1

Báo cáo offline từ dataset, manifest và catalog khai báo trong seed. Không kết nối hoặc ghi Database.
`confirmed` chỉ xác nhận định danh trong repository; không phải phê duyệt nội dung, xác nhận DB thật hay cho phép import.

## Kết quả

| Chỉ tiêu | Số lượng |
|---|---:|
| Chunk MVP | 653 |
| Source documents | 10 |
| Tổ hợp lớp/bộ sách/chủ đề/bài | 60 |
| Chunk xác nhận nguồn trong manifest | 653 |
| Nguồn xác nhận edition | 1 |
| Chunk xác nhận edition | 33 |
| Chunk xác nhận lesson | 6 |
| Chunk chỉ có ứng viên lesson, còn thiếu căn cứ edition | 18 |
| Chunk chưa có lesson tương ứng trong seed | 629 |
| Chunk xác nhận KU | 0 |
| Chunk xác nhận đầy đủ chuỗi mapping | 0 |
| Chunk cần duyệt mapping | 653 |
| Tổ hợp bài chưa có trong seed | 58 |
| Vi phạm NOT NULL nếu nhập nguyên trạng | 10 |

## Phạm vi dữ liệu

| Lớp | Bộ sách | Chunk | Nhóm bài |
|---|---|---:|---:|
| 3 | CD | 133 | 10 |
| 3 | CTST | 153 | 13 |
| 3 | KNTT | 122 | 5 |
| 4 | CD | 123 | 13 |
| 5 | CD | 122 | 19 |

## Đối chiếu nguồn và edition

| Nguồn | Chunk | Edition | Căn cứ hoặc trở ngại |
|---|---:|---|---|
| sgk-cd3 | 33 | confirmed | exact_source_checksum_and_explicit_pilot_edition |
| sgk-cd4 | 23 | needs_review | edition_absent_from_seed |
| sgk-cd5 | 22 | needs_review | edition_absent_from_seed |
| sgk-ctst3 | 53 | needs_review | edition_absent_from_seed |
| sgk-kntt3 | 22 | needs_review | edition_absent_from_seed |
| vbt-cd3 | 100 | needs_review | edition_identity_not_proven |
| vbt-cd4 | 100 | needs_review | edition_absent_from_seed |
| vbt-cd5 | 100 | needs_review | edition_absent_from_seed |
| vbt-ctst3 | 100 | needs_review | edition_absent_from_seed |
| vbt-kntt3 | 100 | needs_review | edition_absent_from_seed |

SGK CD3 có SHA-256 trùng tài liệu trong manifest pilot, được ràng buộc với edition ID đã khai báo trong seed. VBT CD3 khác file/checksum: cùng lớp và bộ sách chỉ tạo ứng viên, không tự kế thừa edition của SGK. Không suy ra năm xuất bản. Mười source UUID của MVP chưa có trong seed; không thay bằng nguồn NotebookLM hoặc fixture.

## Đối chiếu bài học

| Lớp | Bộ | Chủ đề | Bài | Chunk | Xác nhận lesson | Catalog seed |
|---|---|---|---|---:|---:|---|
| 3 | CD | A1 | A1-B1 | 11 | 3 | present_in_seed |
| 3 | CD | A1 | A1-B2 | 15 | 0 | absent_from_seed |
| 3 | CD | A1 | A1-B3 | 16 | 0 | absent_from_seed |
| 3 | CD | A1 | A1-B4 | 16 | 0 | absent_from_seed |
| 3 | CD | A1 | A1-B5 | 16 | 0 | absent_from_seed |
| 3 | CD | A2 | A2-B1 | 13 | 3 | present_in_seed |
| 3 | CD | A3 | A3-B1 | 17 | 0 | absent_from_seed |
| 3 | CD | A3 | A3-B2 | 16 | 0 | absent_from_seed |
| 3 | CD | A3 | A3-B3 | 4 | 0 | absent_from_seed |
| 3 | CD | A3 | A3-B4 | 9 | 0 | absent_from_seed |
| 3 | CTST | A | B1 | 8 | 0 | absent_from_seed |
| 3 | CTST | A | B2 | 15 | 0 | absent_from_seed |
| 3 | CTST | A | B3 | 12 | 0 | absent_from_seed |
| 3 | CTST | A | B4 | 16 | 0 | absent_from_seed |
| 3 | CTST | A | B5 | 17 | 0 | absent_from_seed |
| 3 | CTST | B | B6 | 14 | 0 | absent_from_seed |
| 3 | CTST | C | B7 | 7 | 0 | absent_from_seed |
| 3 | CTST | C | B8 | 16 | 0 | absent_from_seed |
| 3 | CTST | D | B9 | 12 | 0 | absent_from_seed |
| 3 | CTST | F | B12 | 9 | 0 | absent_from_seed |
| 3 | CTST | F | B13 | 11 | 0 | absent_from_seed |
| 3 | CTST | F | B14 | 6 | 0 | absent_from_seed |
| 3 | CTST | F | B15 | 10 | 0 | absent_from_seed |
| 3 | KNTT | 1 | B1 | 25 | 0 | absent_from_seed |
| 3 | KNTT | 1 | B2 | 26 | 0 | absent_from_seed |
| 3 | KNTT | 1 | B3 | 26 | 0 | absent_from_seed |
| 3 | KNTT | 1 | B4 | 27 | 0 | absent_from_seed |
| 3 | KNTT | 1 | B5 | 18 | 0 | absent_from_seed |
| 4 | CD | A1 | A1-B1 | 10 | 0 | absent_from_seed |
| 4 | CD | A1 | A1-B2 | 9 | 0 | absent_from_seed |
| 4 | CD | A2 | A2-B1 | 10 | 0 | absent_from_seed |
| 4 | CD | A2 | A2-B2 | 9 | 0 | absent_from_seed |
| 4 | CD | B | B-B1 | 10 | 0 | absent_from_seed |
| 4 | CD | B | B-B2 | 10 | 0 | absent_from_seed |
| 4 | CD | C1 | C1-B1 | 14 | 0 | absent_from_seed |
| 4 | CD | C1 | C1-B2 | 5 | 0 | absent_from_seed |
| 4 | CD | C2 | C2-B1 | 5 | 0 | absent_from_seed |
| 4 | CD | D | D-B1 | 7 | 0 | absent_from_seed |
| 4 | CD | E1 | E1-B1 | 14 | 0 | absent_from_seed |
| 4 | CD | E1 | E1-B2 | 14 | 0 | absent_from_seed |
| 4 | CD | E1 | E1-B3 | 6 | 0 | absent_from_seed |
| 5 | CD | A | A-B1 | 6 | 0 | absent_from_seed |
| 5 | CD | A | A-B2 | 7 | 0 | absent_from_seed |
| 5 | CD | A | A-B3 | 3 | 0 | absent_from_seed |
| 5 | CD | B | B-B1 | 9 | 0 | absent_from_seed |
| 5 | CD | B | B-B2 | 5 | 0 | absent_from_seed |
| 5 | CD | C1 | C1-B1 | 9 | 0 | absent_from_seed |
| 5 | CD | C1 | C1-B2 | 5 | 0 | absent_from_seed |
| 5 | CD | C2 | C2-B1 | 9 | 0 | absent_from_seed |
| 5 | CD | C2 | C2-B2 | 7 | 0 | absent_from_seed |
| 5 | CD | D | D-B1 | 10 | 0 | absent_from_seed |
| 5 | CD | E | E-B1 | 11 | 0 | absent_from_seed |
| 5 | CD | E | E-B2 | 3 | 0 | absent_from_seed |
| 5 | CD | E | E-B3 | 8 | 0 | absent_from_seed |
| 5 | CD | E | E-B4 | 5 | 0 | absent_from_seed |
| 5 | CD | F | F-B1 | 9 | 0 | absent_from_seed |
| 5 | CD | F | F-B3 | 7 | 0 | absent_from_seed |
| 5 | CD | F | F-B5 | 3 | 0 | absent_from_seed |
| 5 | CD | F | F-B6 | 3 | 0 | absent_from_seed |
| 5 | CD | F | F-B7 | 3 | 0 | absent_from_seed |

## Việc cần hoàn tất trước khi nhập DB

- Đối chiếu catalog thật ở một bước được cho phép riêng. Các mục thiếu dưới đây chỉ là thiếu trong seed: 2 bộ sách, 4 phạm vi edition, 21 khóa chủ đề, 58 khóa bài; không phải lệnh tự tạo dữ liệu.
- Duyệt định danh edition cho các nguồn còn thiếu, bổ sung danh mục có căn cứ; không đặt năm xuất bản hoặc UUID thay thế theo suy đoán.
- Đối chiếu từng chunk với KU. lesson_knowledge_map chỉ cho ứng viên: không chứng minh mọi đoạn trong bài thuộc KU đó. Không sao chép mapping của chunk NotebookLM sang chunk MVP dựa trên tiêu đề giống nhau.
- source_documents.textbook_edition_id là NOT NULL: cả 10 giá trị trong dataset đang NULL. rag_chunks.lesson_id là nullable; thiếu lesson/KU là thiếu mapping nghiệp vụ, không tự gọi đó là vi phạm NOT NULL.
- Giữ nguyên source_document_id, parent_question_id và context_question_ids. source_documents.lesson_id có thể NULL vì một nguồn chứa nhiều bài.
- metadata.grade_level/series_code phải khớp edition; topic_code/lesson_code phải khớp đủ chuỗi edition → topic → lesson. Không ghép chỉ bằng mã bài. Bảng nối KU yêu cầu ID có thật và tối đa một primary.
- Nội dung source_checked chưa thay thế verification_status/mapping_status. Không nâng cờ kiểm duyệt trong artifact gốc. Chưa tạo embedding; embeddings không phải điều kiện NOT NULL để lưu bản ghi pending.

Chi tiết 653 chunk, UUID ứng viên, căn cứ, danh sách catalog thiếu, schema và checksum đầu vào nằm trong [mapping_audit.json](mapping_audit.json).

## Giới hạn

- Confirmed means offline identity evidence only, never approval of content or a live FK.
- Only an exact source SHA bound to the explicit pilot edition confirms an edition; unique grade/series alone is a candidate.
- Unknown edition years are not inferred. Same lesson codes in different grades/books/topics are distinct.
- The historical pilot supplies identity anchors, not replacement content or automatic KU assignments.
- All original dataset review flags and import blockers remain unchanged; this script cannot authorize import.
- Source bytes outside Git, runtime DB contents, images and embedding readiness are not re-certified by this mapping audit.
