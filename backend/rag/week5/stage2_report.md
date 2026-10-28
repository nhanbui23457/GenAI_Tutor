# Tuần 5 Chặng 2 — Mapping có bằng chứng

Chỉ đọc catalog seed và dữ liệu repository; không truy cập DB. `confirmed` là định danh offline, không phải approved.

653 chunk / 10 nguồn / 60 tổ hợp bài. Tất cả vẫn needs_review; ready_for_import=false.

| Cấp mapping | Xác nhận tổng (chunk) | Xác nhận mới |
|---|---:|---:|
| source_identity | 653 | 0 |
| edition | 33 | 0 |
| lesson | 6 | 0 |
| knowledge_unit | 0 | 0 |
| full_chain | 0 | 0 |

Có 5 chunk có ứng viên KU dựa trên cùng SHA nguồn và trang PDF với pilot; chưa phải cùng nội dung/mục tiêu học tập đã duyệt.
Có 78 chunk mang bằng chứng mâu thuẫn nhãn bộ sách chưa giải quyết. Xem danh sách cụ thể trong manual_review.json.

## Catalog cần đối chiếu/bổ sung

| Bảng | Đề xuất thiếu trong seed |
|---|---:|
| book_series | 2 |
| curriculum_topics | 21 |
| lessons | 58 |
| source_documents | 10 |
| textbook_editions | 4 |

Đây là khóa quan sát được trong manifest/selection, chưa phải catalog chính thức. Mỗi đề xuất ghi evidence, trường chưa biết và nhóm bị ảnh hưởng. Không tự đặt UUID, tên/năm edition hay sinh KU từ tên bài. 10 source giữ UUID của dataset; chưa có trong seed.

## Mâu thuẫn và giới hạn

- Pilot VBT A1-B1/A2-B1 khớp checksum tài liệu tham chiếu, nhưng có vbt_series_label_conflict. Không chuyển 18 chunk VBT này thành lesson confirmed; không suy edition cho DOCX tổng hợp từ PDF tham chiếu.
- Các ghi chú mâu thuẫn chưa giải quyết trong review_selection được trích nguyên văn. Ghi chú đã mô tả xử lý theo SGK vẫn được giữ cho người duyệt; không phân loại mâu thuẫn bằng tìm từ khóa tùy ý.
- Pilot còn cảnh báo nội dung NotebookLM thiếu, số trang A2 chưa xác minh và cách dùng 'thường'/'luôn' ở A1. Đó là cảnh báo lịch sử; chưa kết luận mọi chunk MVP gặp cùng lỗi. Không dùng pilot làm nội dung thay thế.
- Seed chỉ có 3 KU. Chưa đủ bằng chứng xác định cần thêm chính xác bao nhiêu KU; 60 nhóm phải đối chiếu mục tiêu kiến thức. lesson_knowledge_map là ngữ cảnh tham khảo, không phải chunk_knowledge_map.
- Script mapping kiểm tra toàn văn và metadata với reviewed selection. Xác minh bytes nguồn/ZIP/ảnh và nhận định nội dung được bàn giao riêng ở [evidence_recheck.md](evidence_recheck.md); checksum nguồn không chứng minh nhà xuất bản chính thức.

## Điều kiện trước DB thử nghiệm

1. Người phụ trách duyệt edition cho 9 nguồn chưa xác nhận và giải quyết mâu thuẫn nhãn; giữ edition_year NULL nếu chưa có căn cứ (schema cho phép).
2. Duyệt catalog đề xuất theo phụ thuộc bộ sách → edition → chủ đề → bài; đối chiếu snapshot DB thử nghiệm được phép để tránh trùng UUID/khóa. Không giả định seed là toàn bộ DB thật.
3. Duyệt KU theo tập chunk ghi rõ ID + content hash + nguồn/trang + mục tiêu học tập + vai trò. Quyết định chung chỉ áp dụng đúng danh sách chunk được duyệt; không lan sang cả bài hoặc từ câu hỏi sang đáp án.
4. Ghi người duyệt, căn cứ, ngày duyệt và checksum snapshot trong sidecar riêng; không sửa cờ dataset Tuần 3. Chạy lại kiểm tra checksum, FK, lớp/bộ sách, vai trò KU và ngữ cảnh.
5. Chuẩn bị payload/import dry-run riêng sau khi được đồng ý: source_documents.textbook_edition_id là NOT NULL (10 NULL trong bản gốc). lesson_id nullable; thiếu KU/lesson là điều kiện nghiệp vụ, không phải NOT NULL của SQL. Bảo toàn parent/context và chứng minh ảnh cần thiết sẵn có.
6. Chỉ nhập phạm vi đã duyệt vào PostgreSQL thử nghiệm khi người dùng cho phép chặng tiếp theo. Chặng này không có importer, migration, embedding hoặc kết nối DB.

## Hồ sơ bàn giao

- [mapping_plan.json](mapping_plan.json): 653 mapping và registry evidence (đường dẫn, SHA-256, JSON pointer hoặc SQL row selector, giá trị gốc).
- [catalog_proposals.json](catalog_proposals.json): đề xuất catalog chưa duyệt, không có SQL.
- [manual_review.md](manual_review.md), [manual_review.json](manual_review.json): nhóm duyệt và các tập chunk cụ thể.
- [HANDOFF.md](HANDOFF.md), [handoff_manifest.json](handoff_manifest.json): đủ artifact Chặng 1/2 và checksum; giải thích Git/View changes.
