# Tuần 7 — Tối ưu AI Tutor

## Phạm vi đã làm

- TV2: API chính dùng Hybrid Search: lấy ứng viên theo embedding E5 và từ khóa PostgreSQL, rồi kết hợp thứ hạng bằng reciprocal rank fusion. Chỉ tìm trong các `rag_chunks` có ID, hash nội dung, phiên bản embedding và phạm vi lớp/bộ sách được duyệt. Điểm `score` trả cho client vẫn là cosine similarity; `ranking_kind=hybrid_rrf` cho biết cách xếp hạng.
- Mốc chung: xác nhận hội thoại hai lượt với Gemini thật, RAG thật, trình duyệt Chrome và PostgreSQL Docker tạm. Lượt thứ hai được gửi sau khi tải lại trang; cả hai lượt vẫn còn sau lần tải lại tiếp theo.

## Bằng chứng kiểm tra

| Hạng mục | Kết quả |
|---|---|
| 449 đoạn đã duyệt, 30 câu dương tính cố định, PostgreSQL thật | Trúng chủ đề chính ở hạng 1: 26/30 trước và sau; trúng đoạn chứng cứ ở hạng 1: 17/30 → 21/30; ở top 3: 23/30 → 27/30. |
| Truy vấn an toàn | SQL chỉ đọc; tham số ID/hash/câu hỏi đều được bind; kết quả được kiểm tra lại với danh mục đã duyệt trước khi trả. |
| Kiểm thử tự động liên quan | 81 tests và 31 subtests qua (Week 5 retrieval, Week 6 history/context, Week 7 hybrid). |
| Demo giao diện | Đăng ký, đăng nhập, chọn ngữ cảnh, hỏi hai lượt bằng Gemini, có nguồn RAG; lịch sử tồn tại qua tải lại trang. |
| Cơ sở dữ liệu demo | Docker PostgreSQL `network=none`, dữ liệu ở `tmpfs`; container và server đã được xóa/dừng sau demo. |

Chi tiết chạy cục bộ: `tmp/week7-native-eval.json` và `tmp/week7-real-demo-output/result.json` (thư mục `tmp` bị Git bỏ qua). Các câu hỏi đánh giá là bộ cố định dùng từ Tuần 5, **chưa có đánh giá độc lập của giáo viên**.

## Giới hạn cần theo dõi

- Một câu hỏi (B01) giảm hạng chủ đề chính; một câu khác (P01) tăng hạng. Tổng số câu đúng ở hạng 1 giữ nguyên.
- Cả cách tìm cũ lẫn Hybrid Search còn trả về đoạn gần nghĩa cho 10/10 câu ngoài phạm vi trong bộ thử. Hybrid Search là bộ xếp hạng, chưa phải bộ phân loại từ chối câu ngoài phạm vi. Cần đưa lỗi này vào kiểm tra tổng thể cuối Tuần 8; không dùng kết quả truy xuất đơn lẻ làm bằng chứng rằng câu trả lời ngoài phạm vi là đúng.
- Chưa thay đổi dữ liệu hay migration trên Supabase. Theo quyết định của nhóm, chỉ so sánh và cập nhật Supabase vào cuối Tuần 8 khi Yến yêu cầu.

## Kết luận

Nhiệm vụ TV2 Tuần 7 và mốc kiểm tra hội thoại nhiều lượt đã được thực hiện và kiểm chứng cục bộ. Lỗi truy xuất câu ngoài phạm vi được ghi rõ để xử lý trong lần rà soát tổng thể trước khi đưa dữ liệu lên Supabase.
