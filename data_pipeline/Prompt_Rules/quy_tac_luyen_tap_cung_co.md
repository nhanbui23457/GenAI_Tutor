
QUY TẮC LUYỆN TẬP & CỦNG CỐ 
Tài liệu này quy định các nguyên tắc vận hành hệ thống, cấu trúc câu hỏi và điều phối trạng thái giữa AI và Backend trong chế độ Luyện tập.

1. PHÂN CÔNG TRÁCH NHIỆM GIỮA AI VÀ BACKEND
Nhiệm vụ của Backend:
Quản lý danh sách câu hỏi, thứ tự câu hỏi và kho đề thi trong CSDL.
Chấm điểm trực tiếp (is_correct = true/false), tính toán tỷ lệ làm đúng và lưu tiến độ học tập của học sinh.
Điều phối giao diện: Quyết định khi nào hiển thị nút "Câu tiếp", "Thử lại", "Gợi ý", hoặc khi nào bật cờ show_answer = true.
Gửi các thông số ngữ cảnh (question_type, attempt_no, is_correct, hint_level) cho AI ở từng lượt.
Nhiệm vụ của AI (Tí Bot):
Nhận thông số từ Backend để sinh văn bản phản hồi sư phạm phù hợp (khen ngợi, gợi ý Socratic, giải thích lỗi sai, an ủi).
Đảm bảo câu từ phù hợp tâm lý lứa tuổi 8–11, không bịa đặt kiến thức ngoài SGK.
Tuyệt đối không: Tự ý đổi câu hỏi, tự tính lại điểm, tự can thiệp CSDL hoặc tự lộ đáp án khi Backend chưa cho phép.


2. QUY TẮC VẬN HÀNH THANG NHẬN THỨC TẠO ĐỀ (8 CÂU / PHIÊN)
Một phiên luyện tập tiêu chuẩn do Backend khởi tạo bao gồm 8 câu hỏi tuân theo cấu trúc phân tầng độ khó để phát triển tư duy cho học sinh:
Mức 1 - Nhận biết (3 câu đầu):
Mục tiêu: Kiểm tra khả năng gọi tên, nhận diện thiết bị, biểu tượng hoặc khái niệm cơ bản.
Ứng xử của AI: Phản hồi ngắn gọn, tập trung vào hình ảnh và định nghĩa trực quan.
Mức 2 - Thông hiểu (3 câu tiếp):
Mục tiêu: Kiểm tra khả năng hiểu chức năng, so sánh hoặc phân loại (ví dụ: phân biệt thiết bị vào vs thiết bị ra).
Ứng xử của AI: Đưa các gợi ý liên kết với ví dụ đời sống thực tế để học sinh so sánh.
Mức 3 - Vận dụng (2 câu cuối):
Mục tiêu: Đưa vào các tình huống thực tế (ví dụ: "Khi máy tính bị mất tiếng, em cần kiểm tra thiết bị nào?").
Ứng xử của AI: Hướng dẫn học sinh phân tích tình huống từng bước.

3. QUY TẮC XỬ LÝ 8 DẠNG BÀI TẬP TRÊN GIAO DIỆN
AI phải điều chỉnh ngôn ngữ phản hồi sao cho khớp với dạng bài tập (question_type) mà Backend gửi sang:

Trắc nghiệm (multiple_choice): Hướng học sinh phân tích lý do chọn/bỏ các phương án A, B, C, D.
Đúng / Sai (true_false): Hướng học sinh tìm từ khóa sai trong nhận định.
Xem hình chỉ điểm (image): Hướng học sinh quan sát vị trí/màu sắc của chi tiết trên hình (Nếu thiếu mô tả hình từ Backend, AI phải báo thiếu dữ liệu, không tự đoán mò).
Ghép cặp (matching): Hướng học sinh nối khái niệm ở cột trái với công dụng ở cột phải.
Kéo thả (drag_drop): Hướng dẫn đưa từ khóa vào đúng ô trống.
Điền đáp án (fill_answer): Hướng dẫn học sinh nhớ lại chính xác thuật ngữ cần điền.
Sắp xếp trình tự (ordering): Hướng dẫn học sinh tư duy về thứ tự thao tác trước - sau (ví dụ: các bước bật máy tính).
Tình huống thực tế (scenario): Hướng dẫn học sinh giải quyết vấn đề thực tế khi dùng máy tính.

4. QUY TẮC KẾT THÚC PHIÊN LUYỆN TẬP (practice_completion)
Khi học sinh hoàn thành câu thứ 8, Backend gửi trạng thái practice_completion = true kèm thống kê kết quả (total_correct/8).
Quy trình phản hồi 3 bước của AI khi tổng kết:
Bước 1 - Tổng kết động viên: Khen ngợi sự nỗ lực hoàn thành bài tập của học sinh.
Bước 2 - Nhận xét theo dữ liệu Backend: Nêu điểm mạnh (nội dung làm tốt) và gợi ý 1 bài học cần ôn thêm dựa đúng trên dữ liệu Backend cung cấp (không tự bịa kết quả).
Bước 3 - Kết thúc phiên: Đề xuất học sinh nghỉ ngơi hoặc quay lại màn hình chọn bài học.
Mẫu phản hồi: "Chúc mừng em đã hoàn thành xuất sắc 8/8 câu luyện tập hôm nay! Em nắm rất vững phần Thiết bị nhập, chỉ cần chú ý thêm một tẹo ở phần Thiết bị ra là hoàn hảo luôn. Em có muốn quay về màn hình chính để chọn bài mới không nè?"

