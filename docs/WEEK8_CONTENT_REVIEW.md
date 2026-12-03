# Nội dung cần người phụ trách duyệt để chốt Tuần 8

Số liệu từ `python backend/scripts/content_review_inventory.py` (đọc file nguồn trong repo, không ghi database):

| Lớp | Bộ sách | Bài trong danh mục | Bài có đoạn lý thuyết/tóm tắt đã duyệt ở kho nguồn | Câu VBT/SGK có trên web | Câu chấm tự động có quy tắc đã kiểm tra |
|---|---|---:|---:|---:|---:|
| 3 | Cánh Diều | 33 | 9 | 161 | 50 |
| 3 | Chân trời sáng tạo | 16 | 13 | 72 | 50 |
| 3 | Kết nối tri thức | 16 | 5 | 156 | 50 |
| 4 | Cánh Diều | 33 | 13 | 142 | 51 |
| 5 | Cánh Diều | 33 | 15 | 131 | 50 |
| **Tổng** | | **131** | **55** | **662** | **251** |

Các số trên là những loại duyệt khác nhau. Đoạn lý thuyết trong kho nguồn **chưa** có nghĩa bài ↔ đoạn RAG đã được duyệt để gia sư dùng ngoài môi trường test. Câu VBT/SGK có quy tắc chấm **chưa** có nghĩa câu ↔ kiến thức đã được duyệt để tính mức thành thạo. Bộ 8 câu A1-B1 chỉ được duyệt để kiểm thử Tuần 6, không phải bộ câu sản xuất cho cả 131 bài.

Việc duyệt cần làm theo thứ tự:

1. Xác định những bài sẽ mở học và luyện tập trong lần phát hành này. Mỗi bài mở luyện tập Tuần 6 cần 8 câu riêng (3 nhận biết, 3 thông hiểu, 2 vận dụng), có đáp án, giải thích, 3 gợi ý và một kiến thức chính cho mỗi câu. Quản trị viên nhập bản nháp và duyệt từng câu sau khi kiểm tra.
2. Với gia sư học theo bài, kiểm tra từng đoạn lý thuyết/tóm tắt, đúng lớp, bộ sách, mã bài và mã băm; sau đó mới duyệt dòng `lesson_rag_bindings`. Sáu dòng trong file duyệt cũ chỉ cho test, không tự đưa vào production.
3. Nếu muốn mục “Kiến thức cần ôn” phản ánh VBT/SGK, giáo viên duyệt ánh xạ câu ↔ kiến thức trong trang quản lý câu hỏi. Chỉ 251 câu tự chấm là ứng viên; câu tự luận lưu bài làm nhưng không tự tính đúng/sai.

Sau ít nhất hai lượt làm có điểm dưới 0,8, trang Tiến độ liệt kê kiến thức cần ôn. Nút “Ôn lại câu đã duyệt” chỉ hiện khi có câu VBT/SGK tự chấm được duyệt ánh xạ đúng phiên bản; học sinh mở thẳng câu đó để luyện lại. Khi chưa có ánh xạ, hệ thống vẫn ghi điểm yếu nhưng không tự gán một câu không liên quan.

Không đổi `review_status` của 15 câu nháp hiện có trên Supabase chỉ để mở chức năng. Chưa có phê duyệt nội dung cho các câu đó.
