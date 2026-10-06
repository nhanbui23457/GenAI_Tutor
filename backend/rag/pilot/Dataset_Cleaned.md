# Dataset thử từ output NotebookLM

Chưa nạp DB; mọi chunk cần duyệt; không phải bản chép nguyên văn SGK/VBT.

| Bài | Đoạn đầu vào | Chunk xuất | Đoạn cần bổ sung |
|---|---:|---:|---:|
| A1-B1 | 8 | 5 | 3 |
| A2-B1 | 2 | 0 | 2 |
| F1-B1 | 2 | 1 | 1 |

## a1_b1_benefits

NotebookLM DOCX; paragraph(s) 244

Nêu được một số việc máy tính giúp con người (vẽ hình, làm toán, nghe nhạc, xem phim...) và nơi máy tính thường được sử dụng (gia đình, trường học, văn phòng...).

Đối chiếu sgk_cd3: PDF [6]; trang in [5]; source_page_checked.
Cần duyệt: Cần người duyệt nội dung tổng hợp NotebookLM và mapping trước khi sử dụng.

## a1_b1_components

NotebookLM DOCX; paragraph(s) 253

Nhận ra và gọi đúng tên 4 thành phần cơ bản của máy tính để bàn: Thân máy, Màn hình, Bàn phím, Chuột.

Đối chiếu sgk_cd3: PDF [7]; trang in [6]; source_page_checked.
Cần duyệt: Cần người duyệt nội dung tổng hợp NotebookLM và mapping trước khi sử dụng.

## a1_b1_functions

NotebookLM DOCX; paragraph(s) 262

Nêu đúng chức năng chính của từng bộ phận: Thân máy (lưu trữ, xử lý thông tin), Bàn phím (thu nhận thông tin/nhập chữ số), Chuột (điều khiển), Màn hình (hiện thông tin ra).

Đối chiếu sgk_cd3: PDF [7]; trang in [6]; source_page_checked.
Cần duyệt: Cần người duyệt nội dung tổng hợp NotebookLM và mapping trước khi sử dụng.

## a1_b1_speaker

NotebookLM DOCX; paragraph(s) 271

Biết loa là thiết bị phát ra âm thanh từ máy tính và là thành phần thường có thêm, không bắt buộc thuộc 4 thành phần cơ bản.

Đối chiếu sgk_cd3: PDF [7]; trang in [6]; source_page_checked.
Cần duyệt: Cần người duyệt nội dung tổng hợp NotebookLM và mapping trước khi sử dụng.

## a1_b1_environments

NotebookLM DOCX; paragraph(s) 1096

Ví dụ các môi trường sử dụng máy tính: gia đình, trường học, văn phòng, nhà máy.

Đối chiếu sgk_cd3: PDF [6]; trang in [5]; source_page_checked.
Cần duyệt: Cần người duyệt nội dung tổng hợp NotebookLM và mapping trước khi sử dụng.

## f1_b1_sequence

NotebookLM DOCX; paragraph(s) 1324

Liệt kê công việc theo thứ tự các bước thực hiện rõ ràng, không bỏ sót.

Đối chiếu sgk_cd3: PDF [63, 64]; trang in [62, 63]; source_page_checked.
Cần duyệt: Cần người duyệt nội dung tổng hợp NotebookLM và mapping trước khi sử dụng.

## Nội dung chưa đủ để xuất chunk

- a1_b1_summary_outline: Chỉ mô tả cần tóm tắt, chưa chứa nội dung ghi nhớ.
- a1_b1_questions_outline: Không có nguyên đề từng câu, lựa chọn, hình và mã từng phần; chưa thể tách question.
- a1_b1_solutions_outline: Chỉ mô tả lời giải; thiếu đáp án thật và liên kết đến từng question.
- a2_b1_theory_outline: Chỉ nêu chủ đề khái niệm/mối quan hệ, chưa giải thích nội dung; cần bổ sung output NotebookLM.
- a2_b1_qa_outline: Đây là chỉ dẫn tách chunk, không có đề/đáp án; số trang tham chiếu mâu thuẫn.
- f1_b1_exercise_outline: Là mô tả dạng bài/kiến thức kiểm tra, không phải đề bài cụ thể; thiếu đề/lời giải và ảnh.
