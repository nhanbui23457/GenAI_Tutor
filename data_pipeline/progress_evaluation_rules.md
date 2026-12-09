QUY TẮC ĐÁNH GIÁ TIẾN ĐỘ HỌC TẬP

1. Các trạng thái tiến độ
- IN_PROGRESS: đang học hoặc chưa đủ dữ liệu đánh giá.
- MASTERED: hoàn thành mục tiêu và đáp ứng tiêu chí đánh giá bài học.
- NEEDS_REVIEW: chưa nắm vững, cần ôn tập.

2. Quy tắc đánh giá
- Không xác định MASTERED chỉ dựa trên một câu trả lời đúng.
- Căn cứ vào kết quả bài tập, số lần thử và tiêu chí hoàn thành.
- Chưa đủ dữ liệu → IN_PROGRESS; lỗi lặp lại hoặc chưa đạt → xem xét NEEDS_REVIEW; đáp ứng đủ tiêu chí → xem xét MASTERED.

3. Trách nhiệm
- AI Tutor: nhận xét mức độ hiểu bài dựa trên dữ liệu được cung cấp; không tự quyết định hoặc cập nhật trạng thái chính thức.
- Backend: nguồn dữ liệu chính thức về tiến độ; xác định, cập nhật, lưu trạng thái; quản lý điều kiện chuyển trạng thái; cung cấp dữ liệu cho AI và Frontend.
- Frontend: chỉ hiển thị trạng thái Backend trả về; không tự tính hay thay đổi.

4. Quy tắc tích hợp
- Không chèn trạng thái vào nội dung hội thoại để Backend dùng Regex trích xuất.
- Khi cần AI đề xuất, dùng trường progress_observation (giá trị mặc định, có thể sửa theo code backend):
  + POTENTIALLY_MASTERED: tự trả lời đúng câu kiểm tra/vận dụng kiến thức trọng tâm trong 1–2 lần thử (attempt_no <= 2), không cần AI bật show_answer = true.
  + POTENTIALLY_NEEDS_REVIEW: sai hoặc lúng túng từ 3 lần (attempt_no >= 3) ở cùng một ý nhỏ, hoặc phải xem đáp án gợi ý cuối mới làm được.
  + INSUFFICIENT_EVIDENCE: mới hỏi lý thuyết chung chung, chưa làm bài kiểm tra, hoặc mới trả lời 1 bước khởi động rồi dừng.
- Định dạng: JSON Structured Output gồm reply_text (phản hồi hiển thị cho học sinh) và progress_observation (nhận định gửi Backend). Backend kiểm tra dữ liệu trước khi cập nhật trạng thái chính thức.
- Lưu ý: cấu trúc JSON và cơ chế Structured Output cần thống nhất với TV2 trước khi tích hợp.
- Nguyên tắc: Backend quyết định trạng thái; AI nhận xét; Frontend hiển thị.