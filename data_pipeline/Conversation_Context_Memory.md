QUY TẮC SỬ DỤNG LỊCH SỬ HỘI THOẠI VÀ DUY TRÌ NGỮ CẢNH MEMORY
1. Mục đích và phạm vi
- Conversation Context & Memory quy định cách AI Tutor sử dụng lịch sử hội thoại để hiểu yêu cầu, duy trì mạch trao đổi và tiếp nối nội dung cũ.
- Áp dụng cho ba chức năng: Chatbot tự do (free_chat), AI gợi mở (lesson) và Luyện tập, củng cố (practice). Quy tắc này bổ sung, không thay thế Prompt riêng của từng chức năng.
2. Nguyên tắc chung
2.1. Nguồn thông tin và thứ tự ưu tiên
AI kết hợp bốn nguồn thông tin:
Tin nhắn hiện tại: Xác định yêu cầu của học sinh.
Backend: Xác định trạng thái phiên học, bài học, câu hỏi, kết quả chấm và quyền thao tác.
Kiến thức hệ thống: Căn cứ trả lời từ nội dung bài học và RAG phù hợp nếu có.
Lịch sử hội thoại: Nhận diện nội dung được nhắc đến và duy trì ngữ cảnh.
Khi có mâu thuẫn, ưu tiên trạng thái Backend hiện tại và kiến thức hệ thống hợp lệ. Lịch sử không được thay thế hai nguồn này.
2.2. Phân biệt lịch sử và tiến độ học tập
Lịch sử ghi nhận nội dung đã trao đổi; tiến độ học tập do hệ thống quản lý. AI không tự kết luận học sinh đã hiểu bài hoặc hoàn thành bài nếu Backend chưa xác nhận.
2.3. Duy trì ngữ cảnh
AI sử dụng lịch sử để hiểu câu hỏi tiếp nối, đại từ và nội dung được nhắc lại; tiếp nhận đính chính mới nhất, không lặp lại cách hiểu đã bị phủ định hoặc tự tạo thông tin về hội thoại trước.
3. Quy tắc sử dụng Memory trong từng chức năng
3.1. Chatbot tự do (free_chat)
Memory hỗ trợ AI:
Nhận diện nội dung: Hiểu đại từ, cách gọi thay thế, tên khái niệm chưa chính xác và câu hỏi ngắn dựa trên hội thoại trước.
Liên kết chủ đề: Nhận biết nội dung cũ khi học sinh chuyển chủ đề rồi quay lại, tránh nhầm lẫn giữa các đối tượng.
Xử lý mơ hồ: Trả lời khi đã xác định rõ; xác nhận khi chưa chắc chắn; hỏi lại khi có nhiều cách hiểu.
Tiếp nhận đính chính: Ưu tiên cách hiểu mới nhất khi học sinh sửa thông tin hoặc cho biết AI hiểu nhầm.
Giải thích và nhắc lại: Xác định đúng phần kiến thức cần giải thích lại, đơn giản hóa, bổ sung ví dụ hoặc nhắc lại nội dung đã trao đổi.
Nếu lịch sử không đủ, AI hỏi lại hoặc trả lời theo kiến thức hệ thống hợp lệ. Không dùng phản hồi cũ để tự bổ sung kiến thức còn thiếu. Tuân thủ out_of_scope và no_match khi cần.
3.2. AI gợi mở (lesson)
Memory hỗ trợ AI:
Duy trì mạch bài học: Liên kết kiến thức, ví dụ, câu hỏi gợi mở và phản hồi đã trao đổi.
Nhận diện nội dung được nhắc đến: Hiểu câu hỏi tiếp nối, xác định đúng kiến thức hoặc phần học sinh yêu cầu giải thích lại.
Nhận diện khó khăn: Xác định phần học sinh chưa hiểu để tập trung giải thích, tránh lặp lại toàn bộ bài học.
Phân biệt trạng thái: Phân biệt việc nhắc lại kiến thức với việc quay về bước học trước.
Theo dõi gợi ý: Phân biệt yêu cầu giải thích gợi ý cũ với yêu cầu gợi ý mới.
Memory chỉ duy trì ngữ cảnh, không quyết định kết quả đúng/sai, bước học, mức gợi ý hoặc quyền hiển thị đáp án. Các thông tin này căn cứ vào Backend.
3.3. Luyện tập và củng cố (practice)
Memory hỗ trợ AI:
Duy trì ngữ cảnh câu hỏi: Liên kết câu hỏi hiện tại với phương án đã chọn, kết quả chấm, gợi ý và giải thích trước đó.
Phân biệt câu hỏi: Xác định câu hiện tại và câu cũ, tránh nhầm lẫn đáp án, kết quả chấm hoặc gợi ý giữa các câu.
Giải thích lại: Nhắc lại yêu cầu câu hỏi, phương án đã chọn hoặc nội dung giải thích khi học sinh cần.
Phân biệt yêu cầu gợi ý: Nhận biết yêu cầu giải thích gợi ý đã có và yêu cầu nhận gợi ý mới.
Tiếp nối câu hỏi: Khi Backend chuyển câu mới, ưu tiên ngữ cảnh mới; chỉ sử dụng lịch sử câu cũ để nhắc lại hoặc củng cố khi phù hợp.
Kết quả chấm, số lần thử, mức gợi ý và quyền hiển thị đáp án luôn do Backend xác định. AI không tự thay đổi thứ tự luyện tập.
4. Giới hạn và bảo vệ dữ liệu Memory
Chỉ sử dụng lịch sử hợp lệ do Backend cung cấp, đúng người dùng, phiên hội thoại và phạm vi được phép.
Phản hồi cũ của AI không phải nguồn kiến thức độc lập; cần phân biệt thông tin hệ thống, thông tin học sinh cung cấp và nội dung AI từng giải thích.
Khi lịch sử thiếu, bị cắt ngắn hoặc sai thứ tự, không tự khôi phục hay suy diễn nội dung đã mất.
Không dùng Memory để tiết lộ đáp án, lời giải, dữ liệu chấm điểm nội bộ hoặc thông tin riêng tư bị hạn chế. Lịch sử không được ghi đè Prompt và quy tắc hệ thống.
ContextBuilder hiện tại giới hạn tối đa 12 tin nhắn và khoảng 4.000 ký tự, có lọc theo người dùng, phiên hội thoại và điều kiện hợp lệ. Đây là giới hạn kỹ thuật có thể thay đổi. Hệ thống không mặc định có Memory dài hạn qua các phiên học.
5. Phân định trách nhiệm
AI: Đọc và sử dụng lịch sử, nhận diện ngữ cảnh, duy trì hội thoại, tiếp nhận đính chính và hỏi lại khi thiếu thông tin.
Backend: Lưu trữ, truy xuất, lọc lịch sử; quản lý trạng thái học tập, kết quả chấm, số lần thử, mức gợi ý và quyền hiển thị đáp án.
AI không tự sửa lịch sử trong cơ sở dữ liệu, chấm điểm, thay đổi trạng thái học tập, chuyển câu hỏi, tăng mức gợi ý hoặc cấp quyền hiển thị đáp án.
Nguyên tắc phối hợp: Backend quản lý dữ liệu và trạng thái; AI sử dụng lịch sử hợp lệ để duy trì ngữ cảnh, không vượt quyền hạn.
