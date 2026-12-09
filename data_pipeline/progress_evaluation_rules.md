QUY TẮC ĐÁNH GIÁ TIẾN ĐỘ HỌC TẬP
1. Các trạng thái tiến độ
Trạng thái - Ý nghĩa:
IN_PROGRESS: Học sinh đang học hoặc chưa đủ dữ liệu đánh giá.
MASTERED: Học sinh hoàn thành mục tiêu và đáp ứng tiêu chí đánh giá bài học.
NEEDS_REVIEW: Học sinh chưa nắm vững kiến thức, cần ôn tập.

2. Quy tắc đánh giá
Không xác định MASTERED chỉ dựa trên một câu trả lời đúng.
Căn cứ vào kết quả bài tập, số lần thử và tiêu chí hoàn thành.
Chưa đủ dữ liệu đánh giá → IN_PROGRESS.
Có lỗi lặp lại hoặc kết quả chưa đạt → xem xét NEEDS_REVIEW.
Đáp ứng đầy đủ tiêu chí bài học → xem xét MASTERED.

3. Trách nhiệm của từng thành phần
- AI Tutor:
+) Nhận xét mức độ hiểu bài dựa trên dữ liệu được cung cấp.
+) Không tự quyết định hoặc cập nhật trạng thái chính thức.
- Backend:
+) Là nguồn dữ liệu chính thức về tiến độ học tập.
+) Xác định, cập nhật và lưu trạng thái tiến độ.
+) Quản lý điều kiện chuyển đổi giữa các trạng thái.
+) Cung cấp dữ liệu tiến độ cho AI và Frontend.
- Frontend:
+) Hiển thị trạng thái do Backend trả về.
+) Không tự tính toán hoặc thay đổi trạng thái.

4. Quy tắc tích hợp
Không chèn trạng thái tiến độ vào nội dung hội thoại để Backend dùng Regex trích xuất.
Nếu cần AI đề xuất đánh giá, sử dụng trường progress_observation.
Giá trị hợp lệ (đang để mặc định có thể sửa theo bên code backend khi có code):
POTENTIALLY_MASTERED: Học sinh tự trả lời đúng câu hỏi kiểm tra/vận dụng kiến thức trọng tâm trong vòng 1–2 lần thử (attempt_no <= 2) mà không cần AI bật show_answer = true.
POTENTIALLY_NEEDS_REVIEW: Học sinh trả lời sai hoặc lúng túng từ 3 lần trở lên (attempt_no >= 3) ở cùng một ý nhỏ, hoặc phải xem đáp án gợi ý cuối cùng mới làm được.
INSUFFICIENT_EVIDENCE: Học sinh mới hỏi lý thuyết chung chung, chưa làm bài tập kiểm tra, hoặc mới trả lời được 1 bước khởi động rồi dừng.
Định dạng đề xuất: JSON Structured Output gồm:
reply_text: Nội dung phản hồi hiển thị cho học sinh.
progress_observation: Nhận định tiến độ gửi Backend.
Backend kiểm tra dữ liệu trước khi cập nhật trạng thái chính thức.
Lưu ý: Cấu trúc JSON và cơ chế Structured Output cần thống nhất với TV2 trước khi tích hợp.
Nguyên tắc: Backend quyết định trạng thái; AI nhận xét; Frontend hiển thị.

