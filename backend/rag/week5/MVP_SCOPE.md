# Phạm vi MVP — quyết định Tuần 3, xác nhận lại ngày 24/10/2026

Đây là phạm vi dữ liệu do người dùng xác nhận, áp dụng cho việc tiếp tục Tuần 5 – Chặng 2. Xác nhận phạm vi không phải phê duyệt KU hoặc mapping.

## Năm nhóm được chọn

| Nhóm dữ liệu | Câu hỏi | Lời giải | Chunk SGK đã chọn | Tổng chunk |
|---|---:|---:|---:|---:|
| Lớp 3 Cánh Diều | 50 | 50 | 33 | 133 |
| Lớp 3 Chân trời sáng tạo | 50 | 50 | 53 | 153 |
| Lớp 3 Kết nối tri thức | 50 | 50 | 22 | 122 |
| Lớp 4 Cánh Diều | 50 | 50 | 23 | 123 |
| Lớp 5 Cánh Diều | 50 | 50 | 22 | 122 |
| **Tổng** | **250** | **250** | **153** | **653** |

MVP tập trung chủ yếu vào kiến thức lớp 3. Lớp 4–5 chỉ lấy một bộ sách để giới hạn dữ liệu và giảm độ phức tạp. Số chunk SGK theo nhóm được đối chiếu với dataset Tuần 3 hiện có, không phải mẫu mới.

## Ràng buộc Chặng 2

1. Chỉ hoàn thiện KU và mapping cho kiến thức được đại diện trong 653 chunk này, có đối chiếu SGK.
2. Tài liệu lớp 4–5 Chân trời sáng tạo và Kết nối tri thức có sẵn nhưng nằm ngoài MVP. Không đưa chúng vào dataset, catalog đề xuất hoặc mapping của lượt này.
3. Giữ nguyên số câu hỏi và lời giải; không lấy mẫu lại, clean lại, chunk lại hoặc thay nội dung/ID/cờ Tuần 3.
4. Không xây danh mục KU bao phủ toàn bộ SGK lớp 3–5. Mỗi KU đề xuất phải có danh sách chunk MVP cụ thể và căn cứ SGK; không thêm KU chỉ vì thấy chủ đề trong tài liệu chưa lấy mẫu.
5. Chunk SGK cũng là dữ liệu MVP. KU chỉ có chunk SGK đã chọn vẫn được xem xét; không ép gán KU cho câu hỏi/lời giải không đủ căn cứ, không lan mapping ra toàn bài.
6. Giữ mô hình lớp/bộ sách/edition để có thể mở rộng về sau. Mở rộng dữ liệu cần một phạm vi công việc mới; không triển khai trong lượt này.
7. Mọi KU/mapping vẫn `needs_review`, `ready_for_import=false`. Dừng ở Chặng 2; không import, chạy migration/seed, embedding, kết nối DB hay thực hiện Chặng 3.

## Kết quả rà 56 KU đề xuất

Cả 56 định nghĩa mới có ít nhất một chunk trong MVP và căn cứ từ chunk SGK đã chọn: 24 KU lớp 3, 14 KU lớp 4 Cánh Diều, 18 KU lớp 5 Cánh Diều. Không có KU nào chỉ phục vụ tài liệu ngoài mẫu. Giữ 56 đề xuất để người phụ trách duyệt độ chia nhỏ kiến thức và các liên kết; không tạo thêm KU trong lượt này.

Hai KU chỉ phục vụ SGK:

- `g3-benefits` — “Lợi ích của máy tính”: chunk `bf21ee6d-de0d-5661-ad30-0abfa3145696`, unit `cd3-a1-b1-benefits`.
- `g3-slides` — “Các bước tạo bài trình chiếu đơn giản”: chunk `4adae84f-25c8-518b-836b-638fbb496297`, unit `ctst3-b12-presentation-steps`.

Ba KU seed vẫn được phân biệt với 56 đề xuất mới. Tám chunk chưa có KU, 44 chunk có nhiều mục tiêu và 78 cảnh báo nhãn nguồn tiếp tục chờ duyệt. Kiểm tra phạm vi không tự xác nhận tính đúng của từng liên kết chunk–KU.

Xem bảng từng KU trong [mapping_proposals.md](mapping_proposals.md), danh sách ID/objective/căn cứ SGK trong [proposal_review.md](proposal_review.md) và trường `mvp_scope_audit`/`ku_review_groups[].mvp_relevance` trong [mapping_proposals.json](mapping_proposals.json).

## Tái kiểm tra

`propose_rag_mapping.py` chặn nhóm lớp/bộ sách ngoài phạm vi, thay đổi số lượng từng nhóm, thay nguồn đã chọn, thêm sách đối chiếu hoặc KU không phục vụ chunk MVP. Checksum cố định chặn cả việc đổi mẫu nhưng giữ nguyên số lượng. Annotations và nguồn đối chiếu vẫn được kiểm tra theo cơ chế bằng chứng hiện có.

Dataset: `backend/rag/week3/output/Dataset_MVP_Cleaned.json`.

SHA-256: `4cb281c200b219defddf6de1b4bb220982aeb85dea45f30862214cfc4f655924`.

```powershell
python -B -X utf8 backend/scripts/propose_rag_mapping.py
python -B -X utf8 backend/scripts/test_week5_offline.py
```

Thêm `--write-reports` ở lệnh đầu để cập nhật riêng các báo cáo đề xuất Chặng 2. Các file bàn giao Chặng 1/2 cũ tiếp tục giữ nguyên checksum; manifest bổ sung bao gồm tài liệu phạm vi này.
