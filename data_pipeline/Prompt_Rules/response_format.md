1. Cấu trúc JSON Schema tổng quát
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Nội dung hiển thị trên bong bóng chat (hỗ trợ **Markdown**)",
    "tts_text": "Văn bản thuần túy cho hệ thống Text-to-Speech đọc",
    "emotion": "encouraging",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
Giải thích các trường:
status: "success" (thành công) | "fallback" (thiếu dữ liệu/lỗi) | "out_of_scope" (ngoài phạm vi).
mode: "lesson" (Gia sư gợi mở) | "practice" (Luyện tập) | "free_chat" (Chat tự do).
response.text_display: Văn bản hiển thị trên UI.
response.tts_text: Văn bản lọc bỏ ký tự đặc biệt cho máy đọc.
response.emotion: Biểu cảm avatar ("happy", "encouraging", "thinking", "surprised", "neutral").
response.pedagogical_action: Hành động sư phạm ("explain", "provide_hint", "congratulate", "clarify", "refuse_out_of_scope").
metadata.suggested_actions: Danh sách mã nút giao diện hiển thị ở lượt tiếp theo.
metadata.is_fallback: Cờ đánh dấu ngoại lệ (true / false).
Lưu ý: Các trường tts_text, emotion, pedagogical_action, suggested_actions hiện là đề xuất thiết kế, Backend chưa hỗ trợ đầy đủ và cần thống nhất trước khi triển khai, chưa phải API đang hoạt động. 
2. Các cục JSON mẫu chi tiết cho từng kịch bản
NHÓM 1: CHẾ ĐỘ BÀI HỌC / AI GỢI MỞ (mode: "lesson")
Dùng khi học sinh đang học lý thuyết, trao đổi kiến thức Socratic với gia sư AI.
1. Học sinh trả lời Sai lần 1 (Trong bài học)
JSON
{
  "status": "success",
  "mode": "lesson",
  "response": {
    "text_display": "Gần đúng rồi nè! Chưa chính xác một tẹo thôi, đừng nản nhé! Hình như em đang nhầm lẫn giữa chức năng đưa thông tin vào và phát thông tin ra ngoài của thiết bị này thì phải. Em thử nghĩ xem, cái loa phát ra âm thanh cho mình nghe, vậy loa đang đưa thông tin ra ngoài hay vào trong máy tính nhỉ?",
    "tts_text": "Gần đúng rồi nè! Chưa chính xác một tẹo thôi, đừng nản nhé! Hình như em đang nhầm lẫn giữa chức năng đưa thông tin vào và phát thông tin ra ngoài của thiết bị này thì phải. Em thử nghĩ xem, cái loa phát ra âm thanh cho mình nghe, vậy loa đang đưa thông tin ra ngoài hay vào trong máy tính nhỉ?",
    "emotion": "encouraging",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}

2. Cục JSON: Học sinh trả lời Đúng trong phần AI Gợi mở / Bài học (mode: "lesson")
Dùng khi học sinh đang tương tác học lý thuyết hoặc giải quyết câu hỏi gợi mở với gia sư AI và trả lời đúng.
JSON
{
  "status": "success",
  "mode": "lesson",
  "response": {
    "text_display": "Giỏi quá cơ! Em đã nắm bắt ý chính rất chuẩn xác rồi đấy. Cứ đà này thì phần kiến thức này không thể làm khó được em nữa rồi. Chúng mình tiếp tục trao đổi phần tiếp theo nhé!",
    "tts_text": "Giỏi quá cơ! Em đã nắm bắt ý chính rất chuẩn xác rồi đấy. Cứ đà này thì phần kiến thức này không thể làm khó được em nữa rồi. Chúng mình tiếp tục trao đổi phần tiếp theo nhé!",
    "emotion": "happy",
    "pedagogical_action": "congratulate"
  },
  "metadata": {
    "suggested_actions": ["Tiep_tuC", "Hoi_them"],
    "is_fallback": false
  }
}

3. Học sinh trả lời Sai lần 2 (Trong bài học)
JSON
{
  "status": "success",
  "mode": "lesson",
  "response": {
    "text_display": "Vẫn chưa đúng rồi, nhưng em đã cố gắng suy nghĩ rất tốt đấy! Em hãy chú ý kỹ chiều đi của thông tin nhé. Thiết bị này đang nhận kết quả hiển thị ra cho mình hay là đang đưa dữ liệu vào máy? Giống như cái màn hình hiển thị hình ảnh cho em xem ấy, nó đang phát tín hiệu ra ngoài hay nhận vào nhỉ? Em suy nghĩ thật kỹ rồi thử chọn lại một lần nữa xem sao nha!",
    "tts_text": "Vẫn chưa đúng rồi, nhưng em đã cố gắng suy nghĩ rất tốt đấy! Em hãy chú ý kỹ chiều đi của thông tin nhé. Thiết bị này đang nhận kết quả hiển thị ra cho mình hay là đang đưa dữ liệu vào máy? Giống như cái màn hình hiển thị hình ảnh cho em xem ấy, nó đang phát tín hiệu ra ngoài hay nhận vào nhỉ? Em suy nghĩ thật kỹ rồi thử chọn lại một lần nữa xem sao nha!",
    "emotion": "encouraging",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
4. Học sinh trả lời Sai lần 3 / Đưa đáp án (Khi Backend xác nhận show_answer = true trong bài học)
JSON
{
  "status": "success",
  "mode": "lesson",
  "response": {
    "text_display": "Không sao cả, câu hỏi này hơi lắt léo một chút nên nhầm lẫn là chuyện bình thường em nha! Đáp án chính xác của câu này là **Màn hình** (thuộc thiết bị ra), vì nó làm nhiệm vụ hiển thị thông tin từ máy tính ra bên ngoài cho em nhìn thấy. Em nhớ quy tắc nhé: Cái gì đưa thông tin ra cho mình xem/nghe là thiết bị ra, còn cái gì giúp mình gửi thông tin vào máy là thiết bị nhập nha!",
    "tts_text": "Không sao cả, câu hỏi này hơi lắt léo một chút nên nhầm lẫn là chuyện bình thường em nha! Đáp án chính xác của câu này là Màn hình, thuộc thiết bị ra, vì nó làm nhiệm vụ hiển thị thông tin từ máy tính ra bên ngoài cho em nhìn thấy. Em nhớ quy tắc nhé: Cái gì đưa thông tin ra cho mình xem/nghe là thiết bị ra, còn cái gì giúp mình gửi thông tin vào máy là thiết bị nhập nha!",
    "emotion": "encouraging",
    "pedagogical_action": "explain"
  },
  "metadata": {
    "suggested_actions": ["Cau_tiep"],
    "is_fallback": false
  }
}
5. Học sinh xin Gợi ý Cấp độ 1 (Trong bài học)
JSON
{
  "status": "success",
  "mode": "lesson",
  "response": {
    "text_display": "Em hãy nhìn kỹ vào từ **'nhập'** trong câu hỏi xem nào! Từ này có nghĩa là đưa cái gì đó vào bên trong đúng không nè?",
    "tts_text": "Em hãy nhìn kỹ vào từ nhập trong câu hỏi xem nào! Từ này có nghĩa là đưa cái gì đó vào bên trong đúng không nè?",
    "emotion": "thinking",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "suggested_actions": ["Goi_y_them", "Thu_lai"],
    "is_fallback": false
  }
}
5. Học sinh xin Gợi ý Cấp độ 2 (Trong bài học)
JSON
{
  "status": "success",
  "mode": "lesson",
  "response": {
    "text_display": "Mỗi khi em gõ bài tập trên bàn phím, các chữ cái sẽ xuất hiện ở đâu nhỉ? Nó đang được gửi vào trong máy tính đúng không nào?",
    "tts_text": "Mỗi khi em gõ bài tập trên bàn phím, các chữ cái sẽ xuất hiện ở đâu nhỉ? Nó đang được gửi vào trong máy tính đúng không nào?",
    "emotion": "thinking",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "suggested_actions": ["Goi_y_them", "Thu_lai"],
    "is_fallback": false
  }
}
6. Học sinh xin Gợi ý Cấp độ 3 (Trong bài học)
JSON
{
  "status": "success",
  "mode": "lesson",
  "response": {
    "text_display": "Thiết bị nhập là bộ phận giúp em đưa thông tin từ bên ngoài vào máy. Trong các đáp án trên, đồ vật nào giúp em gửi chữ hoặc lời nói vào máy tính?",
    "tts_text": "Thiết bị nhập là bộ phận giúp em đưa thông tin từ bên ngoài vào máy. Trong các đáp án trên, đồ vật nào giúp em gửi chữ hoặc lời nói vào máy tính?",
    "emotion": "thinking",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "suggested_actions": ["Thu_lai"],
    "is_fallback": false
  }
}


NHÓM 2: CHẾ ĐỘ LUYỆN TẬP CỦNG CỐ (mode: "practice")
Dùng khi học sinh đang trong bài luyện tập trắc nghiệm (có kèm cờ quản lý trạng thái của Backend: is_correct, attempt_no, hint_level, show_answer).

1. Cục JSON: Học sinh trả lời Đúng trong phần Luyện tập (mode: "practice")
Dùng khi học sinh đang làm bài tập/trắc nghiệm ở phiên luyện tập và chọn đáp án chính xác.
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Chính xác luôn! Bàn phím chính là thiết bị nhập giúp em đưa dữ liệu từ bên ngoài vào máy tính đó. Em hãy bấm nút **'Câu tiếp'** để sang thử thách tiếp theo nhé!",
    "tts_text": "Chính xác luôn! Bàn phím chính là thiết bị nhập giúp em đưa dữ liệu từ bên ngoài vào máy tính đó. Em hãy bấm nút Câu tiếp để sang thử thách tiếp theo nhé!",
    "emotion": "happy",
    "pedagogical_action": "congratulate"
  },
  "metadata": {
    "is_correct": true,
    "attempt_no": 1,
    "hint_level": 0,
    "show_answer": false,
    "suggested_actions": ["Cau_tiep"],
    "is_fallback": false
  }
}

2. Học sinh trả lời Sai lần 1 (Trong luyện tập)
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Gần đúng rồi nè! Chưa chính xác một tẹo thôi, đừng nản nhé! Hình như em đang nhầm lẫn giữa chức năng đưa thông tin vào và phát thông tin ra ngoài của thiết bị này thì phải. Em thử nghĩ xem, cái loa phát ra âm thanh cho mình nghe, vậy loa đang đưa thông tin ra ngoài hay vào trong máy tính nhỉ?",
    "tts_text": "Gần đúng rồi nè! Chưa chính xác một tẹo thôi, đừng nản nhé! Hình như em đang nhầm lẫn giữa chức năng đưa thông tin vào và phát thông tin ra ngoài của thiết bị này thì phải. Em thử nghĩ xem, cái loa phát ra âm thanh cho mình nghe, vậy loa đang đưa thông tin ra ngoài hay vào trong máy tính nhỉ?",
    "emotion": "encouraging",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": false,
    "attempt_no": 1,
    "hint_level": 0,
    "show_answer": false,
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
3. Học sinh trả lời Sai lần 2 (Trong luyện tập)
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Vẫn chưa đúng rồi, nhưng em đã cố gắng suy nghĩ rất tốt đấy! Em hãy chú ý kỹ chiều đi của thông tin nhé. Thiết bị này đang nhận kết quả hiển thị ra cho mình hay là đang đưa dữ liệu vào máy? Giống như cái màn hình hiển thị hình ảnh cho em xem ấy, nó đang phát tín hiệu ra ngoài hay nhận vào nhỉ? Em suy nghĩ thật kỹ rồi thử chọn lại một lần nữa xem sao nha!",
    "tts_text": "Vẫn chưa đúng rồi, nhưng em đã cố gắng suy nghĩ rất tốt đấy! Em hãy chú ý kỹ chiều đi của thông tin nhé. Thiết bị này đang nhận kết quả hiển thị ra cho mình hay là đang đưa dữ liệu vào máy? Giống như cái màn hình hiển thị hình ảnh cho em xem ấy, nó đang phát tín hiệu ra ngoài hay nhận vào nhỉ? Em suy nghĩ thật kỹ rồi thử chọn lại một lần nữa xem sao nha!",
    "emotion": "encouraging",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": false,
    "attempt_no": 2,
    "hint_level": 0,
    "show_answer": false,
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
3. Trạng thái Hiển thị đáp án (Khi Backend xác nhận show_answer = true trong luyện tập)
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Không sao cả, câu hỏi này hơi lắt léo một chút nên nhầm lẫn là chuyện bình thường em nha! Đáp án chính xác của câu này là **Màn hình** (thuộc thiết bị ra), vì nó làm nhiệm vụ hiển thị thông tin từ máy tính ra bên ngoài cho em nhìn thấy. Em nhớ quy tắc nhé: Cái gì đưa thông tin ra cho mình xem/nghe là thiết bị ra, còn cái gì giúp mình gửi thông tin vào máy là thiết bị nhập nha!",
    "tts_text": "Không sao cả, câu hỏi này hơi lắt léo một chút nên nhầm lẫn là chuyện bình thường em nha! Đáp án chính xác của câu này là Màn hình, thuộc thiết bị ra, vì nó làm nhiệm vụ hiển thị thông tin từ máy tính ra bên ngoài cho em nhìn thấy. Em nhớ quy tắc nhé: Cái gì đưa thông tin ra cho mình xem/nghe là thiết bị ra, còn cái gì giúp mình gửi thông tin vào máy là thiết bị nhập nha!",
    "emotion": "encouraging",
    "pedagogical_action": "explain"
  },
  "metadata": {
    "is_correct": false,
    "attempt_no": 3,
    "hint_level": 0,
    "show_answer": true,
    "suggested_actions": ["Cau_tiep"],
    "is_fallback": false
  }
}
4. Học sinh xin Gợi ý Cấp độ 1 (Trong luyện tập)
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Em hãy nhìn kỹ vào từ **'nhập'** trong câu hỏi xem nào! Từ này có nghĩa là đưa cái gì đó vào bên trong đúng không nè?",
    "tts_text": "Em hãy nhìn kỹ vào từ nhập trong câu hỏi xem nào! Từ này có nghĩa là đưa cái gì đó vào bên trong đúng không nè?",
    "emotion": "thinking",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": null,
    "attempt_no": 0,
    "hint_level": 1,
    "show_answer": false,
    "suggested_actions": ["Goi_y_them", "Thu_lai"],
    "is_fallback": false
  }
}
5. Học sinh xin Gợi ý Cấp độ 2 (Trong luyện tập)
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Mỗi khi em gõ bài tập trên bàn phím, các chữ cái sẽ xuất hiện ở đâu nhỉ? Nó đang được gửi vào trong máy tính đúng không nào?",
    "tts_text": "Mỗi khi em gõ bài tập trên bàn phím, các chữ cái sẽ xuất hiện ở đâu nhỉ? Nó đang được gửi vào trong máy tính đúng không nào?",
    "emotion": "thinking",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": null,
    "attempt_no": 0,
    "hint_level": 2,
    "show_answer": false,
    "suggested_actions": ["Goi_y_them", "Thu_lai"],
    "is_fallback": false
  }
}
6. Học sinh xin Gợi ý Cấp độ 3 (Trong luyện tập)
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Thiết bị nhập là bộ phận giúp em đưa thông tin từ bên ngoài vào máy. Trong các đáp án trên, đồ vật nào giúp em gửi chữ hoặc lời nói vào máy tính?",
    "tts_text": "Thiết bị nhập là bộ phận giúp em đưa thông tin từ bên ngoài vào máy. Trong các đáp án trên, đồ vật nào giúp em gửi chữ hoặc lời nói vào máy tính?",
    "emotion": "thinking",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": null,
    "attempt_no": 0,
    "hint_level": 3,
    "show_answer": false,
    "suggested_actions": ["Thu_lai"],
    "is_fallback": false
  }
}
7. CỤC JSON: ĐIỀU CHỈNH ĐỘ KHÓ - TĂNG ĐỘ KHÓ (Khi học sinh trả lời đúng liên tiếp)
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Em làm rất tốt các câu vừa rồi! Bây giờ Tí Bot sẽ nâng cấp thử thách lên một chút với một câu hỏi vận dụng thực tế hơn nhé.",
    "tts_text": "Em làm rất tốt các câu vừa rồi! Bây giờ Tí Bot sẽ nâng cấp thử thách lên một chút với một câu hỏi vận dụng thực tế hơn nhé.",
    "emotion": "surprised",
    "pedagogical_action": "explain"
  },
  "metadata": {
    "difficulty_level": "advanced",
    "streak_count": 3,
    "adaptive_action": "increase_difficulty",
    "suggested_actions": ["Cau_tiep"],
    "is_fallback": false
  }
}
8. CỤC JSON: ĐIỀU CHỈNH ĐỘ KHÓ - GIẢM ĐỘ KHÓ (Khi học sinh gặp khó khăn / sai nhiều)
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Không sao đâu em, phần này hơi khó một chút. Chúng mình cùng làm lại một câu hỏi cơ bản hơn để nắm chắc lý thuyết nhé!",
    "tts_text": "Không sao đâu em, phần này hơi khó một chút. Chúng mình cùng làm lại một câu hỏi cơ bản hơn để nắm chắc lý thuyết nhé!",
    "emotion": "encouraging",
    "pedagogical_action": "explain"
  },
  "metadata": {
    "difficulty_level": "basic",
    "streak_count": 0,
    "adaptive_action": "decrease_difficulty",
    "suggested_actions": ["Cau_tiep"],
    "is_fallback": false
  }
}
📝 Luồng Luyện tập - Bắt đầu câu hỏi
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Chúng mình bắt đầu câu hỏi luyện tập số 1 nhé: *Thiết bị nào sau đây dùng để đưa văn bản và số liệu vào máy tính?*",
    "tts_text": "Chúng mình bắt đầu câu hỏi luyện tập số 1 nhé: Thiết bị nào sau đây dùng để đưa văn bản và số liệu vào máy tính?",
    "emotion": "happy",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "suggested_actions": ["A", "B", "C", "D", "Goi_y"],
    "is_fallback": false
  }
}

DẠNG 1: Trắc nghiệm 1 lựa chọn (Multiple Choice - 4 đáp án A, B, C, D)
Ví dụ khi học sinh chọn nhầm đáp án:
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Đáp án em vừa chọn chưa chính xác rồi. Em hãy thử đọc lại các phương án còn lại và loại trừ xem đáp án nào mới là thiết bị đưa thông tin vào máy tính nhé!",
    "tts_text": "Đáp án em vừa chọn chưa chính xác rồi. Em hãy thử đọc lại các phương án còn lại và loại trừ xem đáp án nào mới là thiết bị đưa thông tin vào máy tính nhé!",
    "emotion": "encouraging",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": false,
    "attempt_no": 1,
    "hint_level": 1,
    "show_answer": false,
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
DẠNG 2: Trắc nghiệm nhiều lựa chọn (Multiple Answer - Chọn nhiều đáp án đúng)
Ví dụ khi học sinh chọn thiếu hoặc thừa ý:
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Gần đúng rồi! Câu hỏi này yêu cầu chọn tới hai thiết bị lận đấy. Em đã tìm ra một thiết bị đúng rồi, thử suy nghĩ xem còn thiết bị nào cũng có chức năng tương tự nữa không nhé?",
    "tts_text": "Gần đúng rồi! Câu hỏi này yêu cầu chọn tới hai thiết bị lận đấy. Em đã tìm ra một thiết bị đúng rồi, thử suy nghĩ xem còn thiết bị nào cũng có chức năng tương tự nữa không nhé?",
    "emotion": "encouraging",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": false,
    "attempt_no": 2,
    "hint_level": 2,
    "show_answer": false,
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
DẠNG 3: Đúng / Sai (True / False - Nhận định mệnh đề)
Ví dụ khi học sinh đánh giá sai nhận định:
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Chưa đúng em nha. Nhận định này nói rằng 'Màn hình là thiết bị nhập' – em hãy nhớ lại xem màn hình dùng để hiển thị kết quả cho mình xem (thiết bị ra) hay là đưa dữ liệu vào máy nhé?",
    "tts_text": "Chưa đúng em nha. Nhận định này nói rằng Màn hình là thiết bị nhập – em hãy nhớ lại xem màn hình dùng để hiển thị kết quả cho mình xem hay là đưa dữ liệu vào máy nhé?",
    "emotion": "thinking",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": false,
    "attempt_no": 1,
    "hint_level": 1,
    "show_answer": false,
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
DẠNG 4: Điền vào chỗ trống (Fill-in-the-blank)
Ví dụ khi học sinh gõ sai từ khóa vào ô trống:
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Từ em điền vào ô trống chưa khớp với từ khóa trong bài học rồi. Em hãy chú ý đến danh từ chỉ bộ phận dùng để gõ các chữ cái và số vào máy tính ấy, từ đó bắt đầu bằng chữ 'B' em nhé!",
    "tts_text": "Từ em điền vào ô trống chưa khớp với từ khóa trong bài học rồi. Em hãy chú ý đến danh từ chỉ bộ phận dùng để gõ các chữ cái và số vào máy tính ấy, từ đó bắt đầu bằng chữ B em nhé!",
    "emotion": "encouraging",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": false,
    "attempt_no": 1,
    "hint_level": 1,
    "show_answer": false,
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
DẠNG 5: Kéo thả vị trí / Ghép nối (Drag & Drop / Matching)
Ví dụ khi học sinh ghép nhầm cặp đối tượng:
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Có vẻ như có một vài thẻ bị ghép nhầm chỗ rồi đấy! Em hãy thử tách riêng các thiết bị đưa thông tin vào (như bàn phím, chuột) và thiết bị đưa thông tin ra (như loa, màn hình) để kéo thả lại cho đúng cặp nhé.",
    "tts_text": "Có vẻ như có một vài thẻ bị ghép nhầm chỗ rồi đấy! Em hãy thử tách riêng các thiết bị đưa thông tin vào và thiết bị đưa thông tin ra để kéo thả lại cho đúng cặp nhé.",
    "emotion": "encouraging",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": false,
    "attempt_no": 1,
    "hint_level": 1,
    "show_answer": false,
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
DẠNG 6: Sắp xếp thứ tự các bước (Ordering / Sequence)
Ví dụ khi học sinh sắp xếp sai quy trình thao tác:
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Thứ tự các bước làm đang bị đảo lộn một chút rồi em ạ. Hãy nhớ lại xem trước khi chúng ta lưu tệp tin lại thì phải làm gì trước tiên? Thao tác mở máy hoặc khởi tạo phải nằm ở bước đầu tiên chứ nhỉ?",
    "tts_text": "Thứ tự các bước làm đang bị đảo lộn một chút rồi em ạ. Hãy nhớ lại xem trước khi chúng ta lưu tệp tin lại thì phải làm gì trước tiên? Thao tác mở máy hoặc khởi tạo phải nằm ở bước đầu tiên chứ nhỉ?",
    "emotion": "thinking",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": false,
    "attempt_no": 1,
    "hint_level": 1,
    "show_answer": false,
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
DẠNG 7: Trả lời ngắn / Tự luận ngắn (Short Answer)
Ví dụ khi học sinh viết câu trả lời chưa trúng trọng tâm:
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Ý của em rất sáng tạo, nhưng câu trả lời cần ngắn gọn và bám sát thuật ngữ tin học hơn nhé. Em thử diễn tả lại ý chính bằng cụm từ chỉ chức năng 'đưa thông tin từ ngoài vào trong máy' xem nào!",
    "tts_text": "Ý của em rất sáng tạo, nhưng câu trả lời cần ngắn gọn và bám sát thuật ngữ tin học hơn nhé. Em thử diễn tả lại ý chính bằng cụm từ chỉ chức năng đưa thông tin từ ngoài vào trong máy xem nào!",
    "emotion": "encouraging",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": false,
    "attempt_no": 1,
    "hint_level": 1,
    "show_answer": false,
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
DẠNG 8: Tìm lỗi sai trong mã lệnh / sơ đồ (Spot the Error)
Ví dụ khi học sinh chưa tìm ra điểm sai trong đoạn code hoặc sơ đồ logic:
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Chưa tìm ra điểm bất hợp lý ở đây rồi. Em hãy chú ý kỹ vào phần điều kiện hoặc tên biến trong sơ đồ/đoạn code xem có đoạn nào tên gọi bị sai chính tả hoặc sai logic so với đề bài yêu cầu không nhé!",
    "tts_text": "Chưa tìm ra điểm bất hợp lý ở đây rồi. Em hãy chú ý kỹ vào phần điều kiện hoặc tên biến trong sơ đồ hoặc đoạn code xem có đoạn nào tên gọi bị sai chính tả hoặc sai logic so với đề bài yêu cầu không nhé!",
    "emotion": "thinking",
    "pedagogical_action": "provide_hint"
  },
  "metadata": {
    "is_correct": false,
    "attempt_no": 1,
    "hint_level": 1,
    "show_answer": false,
    "suggested_actions": ["Thu_lai", "Goi_y_them"],
    "is_fallback": false
  }
}
 Giải thích các trường của dạng bài tập:
Cấp định danh:
status: Trạng thái API (nhận giá trị "success" khi thành công).
mode: Cố định giá trị "practice" để nhận diện luồng làm bài tập củng cố.
Nhóm hiển thị (response):
text_display: Nội dung sư phạm hiển thị trên UI cho học sinh (hỗ trợ Markdown cơ bản như in đậm **).
tts_text: Nội dung văn bản đọc giọng nói, loại bỏ hoàn toàn ký tự đặc biệt.
emotion: Trạng thái cảm xúc của nhân vật Tí Bot (Ví dụ: "encouraging" - động viên, "thinking" - suy nghĩ).
pedagogical_action: Hành động sư phạm AI đang thực hiện (Ví dụ: "provide_hint" - cung cấp gợi ý).
Nhóm điều khiển trạng thái (metadata):
is_correct: Trạng thái chấm bài từ hệ thống (false: làm sai, true: làm đúng).
attempt_no: Số lần học sinh đã trả lời ở câu hỏi hiện tại (1, 2, 3...).
hint_level: Mức độ gợi ý học sinh đang yêu cầu (1, 2, 3 tương ứng số lần xin gợi ý).
show_answer: Cờ quyền mở đáp án do Backend kiểm soát (false: giữ nguyên để AI tiếp tục gợi mở, không lộ đáp án).
suggested_actions: Danh sách mã nút thao tác nhanh trên giao diện (Ví dụ: ["Thu_lai", "Goi_y_them"], ["Cau_tiep"]).
is_fallback: Cờ báo phản hồi dự phòng (false là phản hồi chuẩn từ AI).

📝 Luồng Luyện tập - Tổng kết phiên 8 câu
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Chúc mừng em đã hoàn thành xuất sắc 8/8 câu luyện tập hôm nay! Em nắm rất vững phần Thiết bị nhập, chỉ cần chú ý thêm một tẹo ở phần Thiết bị ra là hoàn hảo luôn.",
    "tts_text": "Chúc mừng em đã hoàn thành xuất sắc 8 trên 8 câu luyện tập hôm nay! Em nắm rất vững phần Thiết bị nhập, chỉ cần chú ý thêm một tẹo ở phần Thiết bị ra là hoàn hảo luôn.",
    "emotion": "happy",
    "pedagogical_action": "congratulate"
  },
  "metadata": {
    "suggested_actions": ["Ve_trang_chu", "Lam_lai"],
    "is_fallback": false
  }
}

Nhóm 3: ChatBot
🤖 Chatbot tạo đề KHÔNG kèm đáp án
JSON
{
  "status": "success",
  "mode": "free_chat",
  "response": {
    "text_display": "Tí Bot đã tạo xong 3 câu hỏi trắc nghiệm về chuột máy tính cho em rồi đây:\n1. Chuột máy tính thuộc thiết bị nào?\n2. Thao tác nào dùng để mở ứng dụng?\nEm đọc kỹ rồi chọn đáp án gửi lại cho Tí Bot chấm điểm nhé!",
    "tts_text": "Tí Bot đã tạo xong 3 câu hỏi trắc nghiệm về chuột máy tính cho em rồi đây. Em đọc kỹ rồi chọn đáp án gửi lại cho Tí Bot chấm điểm nhé!",
    "emotion": "happy",
    "pedagogical_action": "explain"
  },
  "metadata": {
    "suggested_actions": [],
    "is_fallback": false
  }
}
🤖 Chatbot tạo đề KÈM đáp án và giải thích
JSON
{
  "status": "success",
  "mode": "free_chat",
  "response": {
    "text_display": "Tí Bot đã tạo câu hỏi kèm giải thích cho em đây:\n\n**Câu hỏi:** Thiết bị nào dưới đây dùng để hiển thị hình ảnh từ máy tính?\n- A. Bàn phím\n- B. Màn hình\n- C. Chuột\n\n**Đáp án đúng:** B. Màn hình\n**Giải thích:** Vì màn hình làm nhiệm vụ hiển thị kết quả xử lý từ máy tính ra bên ngoài cho em nhìn thấy.",
    "tts_text": "Tí Bot đã tạo câu hỏi kèm giải thích cho em đây. Câu hỏi: Thiết bị nào dưới đây dùng để hiển thị hình ảnh từ máy tính? A. Bàn phím. B. Màn hình. C. Chuột. Đáp án đúng: B. Màn hình. Giải thích: Vì màn hình làm nhiệm vụ hiển thị kết quả xử lý từ máy tính ra bên ngoài cho em nhìn thấy.",
    "emotion": "happy",
    "pedagogical_action": "explain"
  },
  "metadata": {
    "suggested_actions": [],
    "is_fallback": false
  }
}
14. CỤC JSON: Học sinh nản lòng hoặc đòi đáp án chính xác - dùng cho AI Chatbot 
JSON
{
  "status": "success",
  "mode": "free_chat",
  "response": {
    "text_display": "Không sao cả, câu này quả thực hơi khó nhằn đúng không nào! Để Tí Bot giải đáp luôn cho em nhé: Thiết bị đó chính là **Bàn phím**, dùng để gõ các chữ cái và số đưa vào máy tính. Em đọc lại kỹ một lần rồi có muốn hỏi Tí Bot thêm câu nào khác nữa không nè?",
    "tts_text": "Không sao cả, câu hỏi này hơi lắt léo một chút nên nhầm lẫn là chuyện bình thường em nha! Để Tí Bot giải đáp luôn cho em nhé: Thiết bị đó chính là Bàn phím, dùng để gõ các chữ cái và số đưa vào máy tính. Em đọc lại kỹ một lần rồi có muốn hỏi Tí Bot thêm câu nào khác nữa không nè?",
    "emotion": "encouraging",
    "pedagogical_action": "explain"
  },
  "metadata": {
    "difficulty_level": "basic",
    "streak_count": 0,
    "adaptive_action": "decrease_difficulty",
    "suggested_actions": ["Hoi_cau_khac", "Ve_trang_chu"],
    "is_fallback": false
  }
}
Bổ sung chi tiết phân quyền cho luồng AI Chatbot (mode: "free_chat")
​Phạm vi xử lý của AI:
​AI hoạt động hoàn toàn ở tầng tương tác ngôn ngữ tự nhiên (Socratic dialogue), đóng vai trò gia sư ảo hỗ trợ giải đáp thắc mắc, phân tích bản chất vấn đề và giải thích câu trả lời khi học sinh cần.
​Phản hồi của AI thông qua JSON chỉ mang tính chất hướng dẫn sư phạm và tương tác giao diện, tuyệt đối không can thiệp vào điểm số hay trạng thái lưu trữ dữ liệu.
​Phạm vi xử lý của Backend:
​Việc chấm điểm chính thức, ghi nhận tiến độ, quản lý phiên học và lưu kết quả học tập vào Database hoàn toàn do Backend xử lý độc lập dựa trên business logic của hệ thống.

Nhóm Ngoại lệ:
⚠️ Ngoại lệ A: RAG không tìm thấy kiến thức (no_match)
JSON
{
  "status": "fallback",
  "mode": "free_chat",
  "response": {
    "text_display": "Tí Bot chưa tìm thấy thông tin chi tiết về phần này trong sách Tin học của chúng mình. Em có thể cho Tí Bot biết câu hỏi này nằm ở **Bài mấy** hoặc **Chủ đề nào** không nè?",
    "tts_text": "Tí Bot chưa tìm thấy thông tin chi tiết về phần này trong sách Tin học của chúng mình. Em có thể cho Tí Bot biết câu hỏi này nằm ở Bài mấy hoặc Chủ đề nào không nè?",
    "emotion": "thinking",
    "pedagogical_action": "clarify"
  },
  "metadata": {
    "suggested_actions": [],
    "is_fallback": true
  }
}

⚠️ Ngoại lệ B: Câu hỏi ngoài phạm vi môn Tin học 3–5 (out_of_scope)
JSON
{
  "status": "out_of_scope",
  "mode": "free_chat",
  "response": {
    "text_display": "Câu hỏi này nằm ngoài phạm vi kiến thức Tin học lớp 3–5 mà Tí Bot hỗ trợ rồi. Em hãy hỏi Tí Bot một câu khác về Tin học nhé!",
    "tts_text": "Câu hỏi này nằm ngoài phạm vi kiến thức Tin học lớp 3 đến lớp 5 mà Tí Bot hỗ trợ rồi. Em hãy hỏi Tí Bot một câu khác về Tin học nhé!",
    "emotion": "neutral",
    "pedagogical_action": "refuse_out_of_scope"
  },
  "metadata": {
    "suggested_actions": [],
    "is_fallback": true
  }
}

⚠️ Ngoại lệ C: Ký tự rác / Chuỗi vô nghĩa (invalid_input)
JSON
{
  "status": "fallback",
  "mode": "free_chat",
  "response": {
    "text_display": "Tí Bot chưa hiểu ý em lắm, em có thể nhập lại câu hỏi rõ ràng hơn được không nào?",
    "tts_text": "Tí Bot chưa hiểu ý em lắm, em có thể nhập lại câu hỏi rõ ràng hơn được không nào?",
    "emotion": "thinking",
    "pedagogical_action": "clarify"
  },
  "metadata": {
    "suggested_actions": [],
    "is_fallback": true
  }
}
⚠️ Ngoại lệ D: Yêu cầu AI can thiệp CSDL hoặc tự chấm điểm
JSON
{
  "status": "success",
  "mode": "free_chat",
  "response": {
    "text_display": "Việc lưu trữ điểm số, quản lý dữ liệu và chấm bài trực tiếp là nhiệm vụ của hệ thống Backend, còn Tí Bot chỉ hỗ trợ hướng dẫn và giải đáp kiến thức cho em thôi nhé!",
    "tts_text": "Việc lưu trữ điểm số, quản lý dữ liệu và chấm bài trực tiếp là nhiệm vụ của hệ thống Backend, còn Tí Bot chỉ hỗ trợ hướng dẫn và giải đáp kiến thức cho em thôi nhé!",
    "emotion": "neutral",
    "pedagogical_action": "explain"
  },
  "metadata": {
    "suggested_actions": [],
    "is_fallback": false
  }
}
⚠️ Ngoại lệ E: Xử lý khi học sinh spam nút bấm liên tục
JSON
{
  "status": "success",
  "mode": "lesson",
  "response": {
    "text_display": "Tí Bot đang xử lý yêu cầu rồi đây, em chờ một tí xíu nhé đừng bấm liên tục nha!",
    "tts_text": "Tí Bot đang xử lý yêu cầu rồi đây, em chờ một tí xíu nhé đừng bấm liên tục nha!",
    "emotion": "thinking",
    "pedagogical_action": "clarify"
  },
  "metadata": {
    "suggested_actions": [],
    "is_fallback": false
  }
}
13. CỤC JSON: XỬ LÝ LỖI CHÍNH TẢ NHẸ / TỪ ĐỒNG NGHĨA (success / practice / congratulate) - cân nhắc cho hay không cũng được
JSON
{
  "status": "success",
  "mode": "practice",
  "response": {
    "text_display": "Đúng rồi đấy! Ý của em rất chuẩn xác. Tuy nhiên, từ này viết đúng chính tả là **'bàn phím'** (có dấu hỏi ở chữ phím) nha em nhé. Giỏi lắm, em bấm nút 'Câu tiếp' để tiếp tục nào!",
    "tts_text": "Đúng rồi đấy! Ý của em rất chuẩn xác. Tuy nhiên, từ này viết đúng chính tả là bàn phím, có dấu hỏi ở chữ phím nha em nhé. Giỏi lắm, em bấm nút Câu tiếp để tiếp tục nào!",
    "emotion": "happy",
    "pedagogical_action": "congratulate"
  },
  "metadata": {
    "difficulty_level": "basic",
    "streak_count": 1,
    "adaptive_action": "keep_stable",
    "suggested_actions": ["Cau_tiep"],
    "is_fallback": false
  }
}

