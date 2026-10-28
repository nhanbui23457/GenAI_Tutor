# Tuần 5 – Chặng 2: bộ đề xuất mapping có bằng chứng

Đây là đề xuất để duyệt; không phê duyệt, không thay dataset, không nhập DB.
Kiểm tra bằng chứng: **passed**. `ready_for_import=false`.

## Phạm vi MVP đã chốt

Quyết định Tuần 3 được người dùng xác nhận lại ngày 24/10/2026; xem [MVP_SCOPE.md](MVP_SCOPE.md).
Tập trung kiến thức lớp 3; lớp 4–5 chỉ chọn Cánh Diều để giới hạn dữ liệu và độ phức tạp.

| Nhóm dữ liệu | Câu hỏi | Lời giải | Chunk SGK | Tổng |
|---|---:|---:|---:|---:|
| Lớp 3 Cánh Diều | 50 | 50 | 33 | 133 |
| Lớp 3 Chân trời sáng tạo | 50 | 50 | 53 | 153 |
| Lớp 3 Kết nối tri thức | 50 | 50 | 22 | 122 |
| Lớp 4 Cánh Diều | 50 | 50 | 23 | 123 |
| Lớp 5 Cánh Diều | 50 | 50 | 22 | 122 |
| **Tổng** | **250** | **250** | **153** | **653** |

Giữ nguyên mẫu/clean/chunking Tuần 3. Lớp 4–5 CTST/KNTT nằm ngoài lượt này dù có tài liệu.
KU chỉ phục vụ kiến thức có trong 653 chunk; không bổ sung để bao phủ toàn bộ SGK. Chưa thực hiện Chặng 3.

### Rà phạm vi từng KU mới đề xuất

56/56 định nghĩa có chunk MVP và căn cứ SGK thuộc tập đã chọn; không có KU rỗng hoặc chunk ngoài 5 nhóm. Các con số là phạm vi đề xuất, chưa phải duyệt chuyên môn.
24 KU lớp 3, 14 KU lớp 4 Cánh Diều, 18 KU lớp 5 Cánh Diều. Ba KU seed được rà riêng trong danh sách duyệt.
Hai KU `g3-benefits` và `g3-slides` chỉ phục vụ chunk SGK đã chọn, vẫn hợp lệ về phạm vi MVP. Không yêu cầu mỗi KU phải có cả câu hỏi và lời giải.

| KU đề xuất | Nội dung | Hỏi | Giải | SGK | Lớp / bộ có chunk áp dụng |
|---|---|---:|---:|---:|---|
| `g3-benefits` | Lợi ích của máy tính | 0 | 0 | 1 | 3-CD |
| `g3-classify` | Sắp xếp để dễ tìm | 2 | 2 | 3 | 3-CTST |
| `g3-condition` | Công việc theo điều kiện | 2 | 2 | 2 | 3-CTST |
| `g3-desktop` | Làm việc với biểu tượng và cửa sổ | 5 | 5 | 3 | 3-CD, 3-KNTT |
| `g3-device-processing` | Máy xử lí thông tin | 7 | 7 | 4 | 3-CTST, 3-KNTT |
| `g3-electric` | An toàn điện khi dùng máy tính | 4 | 4 | 5 | 3-CD, 3-CTST, 3-KNTT |
| `g3-files` | Tệp, thư mục và cây thư mục | 4 | 4 | 4 | 3-CTST |
| `g3-folder-ops` | Thao tác thư mục | 1 | 1 | 2 | 3-CTST |
| `g3-health` | Tư thế và thời gian sử dụng máy tính | 9 | 9 | 5 | 3-CD, 3-CTST, 3-KNTT |
| `g3-human-processing` | Con người xử lí thông tin | 7 | 7 | 3 | 3-CTST, 3-KNTT |
| `g3-info-forms` | Tiếp nhận và dạng thông tin | 8 | 8 | 3 | 3-CD, 3-CTST, 3-KNTT |
| `g3-internet` | Thông tin và sử dụng Internet | 4 | 4 | 4 | 3-CTST |
| `g3-io` | Thiết bị đưa thông tin vào và ra | 3 | 3 | 5 | 3-CD, 3-CTST, 3-KNTT |
| `g3-keyboard` | Khu vực và hàng phím | 14 | 14 | 5 | 3-CD, 3-CTST, 3-KNTT |
| `g3-mouse` | Sử dụng chuột | 12 | 12 | 9 | 3-CD, 3-CTST, 3-KNTT |
| `g3-personal` | Thông tin cá nhân và gia đình | 2 | 2 | 2 | 3-CTST |
| `g3-power` | Khởi động và tắt máy | 11 | 11 | 8 | 3-CD, 3-CTST, 3-KNTT |
| `g3-protect` | Bảo vệ thông tin cá nhân | 2 | 2 | 2 | 3-CTST |
| `g3-slides` | Các bước tạo bài trình chiếu đơn giản | 0 | 0 | 1 | 3-CTST |
| `g3-task` | Mô tả nhiệm vụ và sự trợ giúp của máy tính | 3 | 3 | 3 | 3-CTST |
| `g3-types` | Các loại máy tính | 8 | 8 | 7 | 3-CD, 3-CTST, 3-KNTT |
| `g3-typing` | Gõ bàn phím đúng ngón | 13 | 11 | 10 | 3-CD, 3-CTST, 3-KNTT |
| `g3-typing-app` | Luyện gõ với phần mềm | 6 | 6 | 5 | 3-CD, 3-CTST, 3-KNTT |
| `g3-web-safe` | Nội dung Internet phù hợp | 2 | 2 | 1 | 3-CTST |
| `g4-care` | Sử dụng và bảo vệ máy tính | 1 | 1 | 1 | 4-CD |
| `g4-file-ops` | Thao tác tệp và thư mục | 2 | 2 | 1 | 4-CD |
| `g4-fluency` | Luyện gõ bàn phím đúng cách | 4 | 3 | 1 | 4-CD |
| `g4-hardware` | Phần cứng máy tính | 4 | 4 | 2 | 4-CD |
| `g4-number-keys` | Gõ hàng phím số | 4 | 3 | 2 | 4-CD |
| `g4-permission` | Tôn trọng quyền sử dụng phần mềm | 3 | 3 | 1 | 4-CD |
| `g4-search` | Tìm kiếm thông tin trên Internet | 8 | 8 | 3 | 4-CD |
| `g4-slide-format` | Định dạng văn bản trên trang chiếu | 4 | 4 | 2 | 4-CD |
| `g4-slide-save` | Lưu bài trình chiếu | 4 | 1 | 1 | 4-CD |
| `g4-slides` | Tạo và bố trí trang chiếu | 7 | 5 | 2 | 4-CD |
| `g4-software` | Phần mềm và quan hệ với phần cứng | 2 | 2 | 2 | 4-CD |
| `g4-transition` | Hiệu ứng chuyển trang chiếu | 1 | 0 | 1 | 4-CD |
| `g4-web-info` | Thông tin trên trang web | 4 | 4 | 2 | 4-CD |
| `g4-web-safe` | Trang web không phù hợp | 4 | 4 | 2 | 4-CD |
| `g5-copy` | Chọn và sao chép khối văn bản | 5 | 5 | 1 | 5-CD |
| `g5-copyright` | Tôn trọng tác giả nội dung | 4 | 4 | 1 | 5-CD |
| `g5-costume` | Trang phục nhân vật Scratch | 3 | 3 | 1 | 5-CD |
| `g5-file-search` | Tìm tệp và cách hiển thị | 3 | 3 | 1 | 5-CD |
| `g5-font` | Định dạng kí tự | 2 | 2 | 1 | 5-CD |
| `g5-image` | Chèn và bố trí ảnh trong văn bản | 3 | 3 | 2 | 5-CD |
| `g5-info-task` | Thông tin để giải quyết nhiệm vụ | 6 | 6 | 2 | 5-CD |
| `g5-move` | Xoá và di chuyển khối văn bản | 1 | 1 | 1 | 5-CD |
| `g5-organize` | Tổ chức cây thư mục | 4 | 4 | 1 | 5-CD |
| `g5-pen` | Bút vẽ trong Scratch | 5 | 5 | 1 | 5-CD |
| `g5-privacy` | Tôn trọng thông tin riêng tư | 1 | 1 | 1 | 5-CD |
| `g5-product` | Tạo sản phẩm số theo ý tưởng | 2 | 2 | 1 | 5-CD |
| `g5-repeat` | Lặp với số lần biết trước | 1 | 1 | 1 | 5-CD |
| `g5-sequence` | Cấu trúc tuần tự trong Scratch | 3 | 3 | 1 | 5-CD |
| `g5-share` | Hợp tác và chia sẻ thông tin | 2 | 2 | 1 | 5-CD |
| `g5-software` | Chọn phần mềm và lợi ích máy tính | 4 | 4 | 3 | 5-CD |
| `g5-until` | Lặp đến khi có điều kiện dừng | 1 | 1 | 1 | 5-CD |
| `g5-website` | Tìm thông tin trên website | 4 | 4 | 1 | 5-CD |

Một chunk có thể là ứng viên của nhiều KU nên không cộng các hàng để tính số chunk duy nhất. ID/hash, mục tiêu và căn cứ SGK theo từng KU nằm ở [proposal_review.md](proposal_review.md) và `mapping_proposals.json#/ku_review_groups`; kiểm kê phạm vi ở `#/mvp_scope_audit`.

## Chất lượng vai trò và ranh giới KU

Xem [mapping_quality_report.md](mapping_quality_report.md) để duyệt theo vấn đề. Vai trò được ghi riêng cho từng KU tại `chunks[].knowledge_unit_roles`; không suy primary từ số ứng viên. Mọi `selected_role` vẫn null. Quyết định chính sách/định nghĩa nằm trong `stage2_review_decisions.json`. Cặp Caps Lock/Shift giữ chưa có KU: objective đã được đồng ý về nội dung nhưng chưa cho phép tạo KU/mapping. Shift có chứng cứ SGK CTST3 PDF 44 và lời giải web lớp 4; không xuất hiện trong hai trang SGK CD4 PDF 31–32 đã xem.

Đã rà 653 chunk: 87 chunk liên quan KU seed; 569 chunk liên quan 56 định nghĩa mới đề xuất (giao nhau 11). Không đồng nghĩa mapping đã đúng/được duyệt.
8 chunk chưa đề xuất KU: không ép đủ 653 mapping. Đã đọc riêng 500 question/solution; 7 cặp có đề xuất khác nhau giữa câu hỏi và lời giải.
Số confirmed cũ giữ nguyên: nguồn 653, edition 33, lesson 6, KU 0, full-chain 0.
Định danh đã có: edition Tin học 3 Cánh Diều `3e929b83-486d-5d12-b7fa-52059993ba86`; hai bài A1-B1 (Các thành phần của máy tính) và A2-B1 (Thông tin và quyết định) tương ứng 6 chunk SGK. Không xác nhận mới edition/lesson cho nguồn lời giải.
Ba KU seed đã xác định được ID/code/objective là G3_A_01, G3_A_04 và G3_F_01; 37/26/24 chunk lần lượt có đề xuất nội dung tương ứng. Đây là nhận diện bản ghi KU, chưa phải phê duyệt liên kết chunk–KU.
5 ứng viên cũ là kết quả logic định danh; số ứng viên nội dung dưới đây là lớp đề xuất bổ sung, không thay thế nó.

## 9 nhóm source–edition

| Nguồn | Chunk | Sách đề xuất | Căn cứ | Mức độ căn cứ | Còn cần duyệt |
|---|---:|---|---|---|---|
| vbt-cd4 | 100 | Tin học 4 – Cánh Diều; edition thiếu trong seed | sgk-cd4 PDF [1, 2, 5, 73, 74]; nội dung/trang theo từng chunk trong JSON | Nội dung phù hợp; chưa chứng minh VBT xuất bản chính thức | Chấp nhận bản tham chiếu; xác nhận FK và danh tính bản xuất bản. |
| sgk-cd4 | 23 | Tin học 4 – Cánh Diều; edition thiếu trong seed | sgk-cd4 PDF [1, 2, 5, 73, 74]; nội dung/trang theo từng chunk trong JSON | Rõ lớp/bộ sách; chưa chốt lần in | Chấp nhận bản tham chiếu; xác nhận FK và danh tính bản xuất bản. |
| sgk-cd5 | 22 | Tin học 5 – Cánh Diều; edition thiếu trong seed | sgk-cd5 PDF [1, 2, 3, 6, 90, 91]; nội dung/trang theo từng chunk trong JSON | Rõ lớp/bộ sách; chưa chốt lần in | Chấp nhận bản tham chiếu; xác nhận FK và danh tính bản xuất bản. |
| sgk-kntt3 | 22 | Tin học 3 – Kết nối tri thức với cuộc sống; edition thiếu trong seed | sgk-kntt3 PDF [1, 2, 5, 77, 78]; nội dung/trang theo từng chunk trong JSON | Rõ lớp/bộ sách; chưa chốt lần in | Chấp nhận bản tham chiếu; xác nhận FK và danh tính bản xuất bản. |
| vbt-cd5 | 100 | Tin học 5 – Cánh Diều; edition thiếu trong seed | sgk-cd5 PDF [1, 2, 3, 6, 90, 91]; nội dung/trang theo từng chunk trong JSON | Nội dung phù hợp; chưa chứng minh VBT xuất bản chính thức | Chấp nhận bản tham chiếu; xác nhận FK và danh tính bản xuất bản. |
| vbt-cd3 | 100 | Tin học 3 – Cánh Diều; 3e929b83-486d-5d12-b7fa-52059993ba86 | sgk-cd3 PDF [1, 3, 5]; nội dung/trang theo từng chunk trong JSON | Nội dung phù hợp; chưa chứng minh VBT xuất bản chính thức | Chấp nhận bản tham chiếu; xác nhận FK và danh tính bản xuất bản. |
| sgk-ctst3 | 53 | Tin học 3 – Chân trời sáng tạo; edition thiếu trong seed | sgk-ctst3 PDF [1, 2, 5, 85, 86, 87]; nội dung/trang theo từng chunk trong JSON | Rõ lớp/bộ sách; chưa chốt lần in | Chấp nhận bản tham chiếu; xác nhận FK và danh tính bản xuất bản. |
| vbt-ctst3 | 100 | Tin học 3 – Chân trời sáng tạo; edition thiếu trong seed | sgk-ctst3 PDF [1, 2, 5, 85, 86, 87]; nội dung/trang theo từng chunk trong JSON | Nội dung phù hợp; chưa chứng minh VBT xuất bản chính thức | Chấp nhận bản tham chiếu; xác nhận FK và danh tính bản xuất bản. |
| vbt-kntt3 | 100 | Tin học 3 – Kết nối tri thức với cuộc sống; edition thiếu trong seed | sgk-kntt3 PDF [1, 2, 5, 77, 78]; nội dung/trang theo từng chunk trong JSON | Nội dung phù hợp; chưa chứng minh VBT xuất bản chính thức | Chấp nhận bản tham chiếu; xác nhận FK và danh tính bản xuất bản. |

Tất cả năm edition đề xuất để null. Mỗi DOCX tổng hợp giữ source_documents.lesson_id=null; mapping bài nằm ở từng chunk.

- vbt-cd4 — đối chiếu đại diện pdf-cd4-a-b3 PDF [2, 3, 4]: Header Bài 1: Em tập gõ hàng phím số; câu 12–15 phân biệt hàng phím số, phân công ngón và luyện gõ. Khớp SGK CD4 A2-B1 PDF 10–11 dù filename B3.
- vbt-cd5 — đối chiếu đại diện pdf-cd5-a-b1 PDF [2]: Header/URL Tin học 5 Cánh Diều; câu 1 học, giải trí, tìm ảnh phù hợp SGK CD5 PDF 7–8.
- vbt-cd3 — đối chiếu đại diện pdf-cd3-b1 PDF [2, 3, 4]: Header/URL Cánh Diều, lời dẫn CTST; bốn thành phần/chức năng phù hợp SGK CD3. Đánh giá chi tiết cho 7 nguồn ở warning_assessments.
- vbt-ctst3 — đối chiếu đại diện pdf-ctst3-b1 PDF [2]: Header/URL Chân trời sáng tạo; bài 1 phân biệt thông tin/quyết định theo thời tiết, thời khoá biểu, chào cô; phù hợp SGK CTST3 bài 1.
- vbt-kntt3 — đối chiếu đại diện pdf-kntt3-b1 PDF [2]: Header/URL Kết nối tri thức; câu 1 dạng thông tin trên thời khoá biểu. SGK KNTT3 B1 PDF 8 có ba dạng thông tin. Không nhầm với KU quyết định chỉ vì cùng B1.
- sgk-cd4: BẢN MẪU; trang 73 có ISBN 978-604-54-9416-5 và dòng nộp lưu chiểu 2022 nhưng các ô đăng ký còn trống. Không dùng làm năm edition đã xác nhận.
- sgk-cd5: BẢN MẪU GÓP Ý, watermark BlogTailieu; trang 2 nêu quyết định hội đồng năm 2023, trang 90 có dòng năm 2023 nhưng ô ISBN/đăng ký trống. VEPIC là đơn vị được nêu, chưa dùng thay tên NXB.
- sgk-kntt3: Trang 77 copyright 2022, ISBN 978-604-0-30703-3; ngày in còn trống. Chưa xác nhận năm của lần xuất bản cụ thể.
- sgk-cd3: Bìa BẢN MẪU; không suy năm xuất bản. Edition trong seed đã có bằng chứng pilot riêng.
- sgk-ctst3: BẢN MẪU; trang 85 ghi copyright 2021, ngày in còn trống. Trang 87 là quảng cáo website. Copyright không phải năm edition.

## 78 cảnh báo – 7 nguồn, 39 cặp

Có căn cứ nội dung phù hợp Cánh Diều và dấu hiệu lỗi mẫu nhãn website. Chưa xác thực VBT xuất bản chính thức; giữ nguyên cả 78 cảnh báo. Không có kết luận tự loại chunk.

- **pdf-cd3-b1** (8 chunk), PDF [2, 3, 4] ↔ SGK CD3 PDF [6, 7]: A1/A4/A5/A6 kiểm tra bốn bộ phận và chức năng; SGK trang 6 nêu cùng chức năng. CTST B1 là Thông tin và quyết định, không phải Các thành phần của máy tính.
- **pdf-cd3-a1-b2** (12 chunk), PDF [2, 3, 4] ↔ SGK CD3 PDF [9, 10]: A7–A12 phân loại bốn dạng máy và bộ phận tích hợp, phù hợp SGK Cánh Diều trang 8–9. CTST B2 là Xử lí thông tin.
- **pdf-cd3-a1-b3** (12 chunk), PDF [2, 3, 4, 5] ↔ SGK CD3 PDF [12, 13, 14]: A13/A15–A19 là nút chuột, cách cầm và thao tác; tương ứng SGK trang 11–13. Website A19 ghi dấu X bên trái; dataset đã sửa bên phải theo SGK, không sửa lại dataset.
- **pdf-cd3-a1-b4** (12 chunk), PDF [2, 3, 4] ↔ SGK CD3 PDF [14, 15]: A20–A25 khởi động, Start/Power/Shut down, chế độ chờ màn hình, biểu tượng. Khớp trình tự và mô tả SGK trang 13–14.
- **pdf-cd3-a1-b5** (12 chunk), PDF [2, 3, 4, 5, 6] ↔ SGK CD3 PDF [16, 17]: A26/A27/A29/A30/A31/A34 tư thế, ánh sáng, nghỉ sau 30 phút và an toàn điện; SGK trang 15–16. Website diễn đạt nhầm thời gian nghỉ ở A31; dataset đã sửa nghỉ 5–10 phút sau 30 phút dùng máy.
- **pdf-cd3-a2-b1** (10 chunk), PDF [2, 3, 4, 5] ↔ SGK CD3 PDF [18, 19]: A35–A39 dùng thông tin để quyết định, riêng A36 dùng giác quan đoán vật. Chủ đề A2 và vị trí bài khớp Cánh Diều; chủ đề này cũng có trong bộ khác nên nội dung chung không đủ chứng minh nguồn xuất bản.
- **pdf-cd3-a3-b2** (12 chunk), PDF [2, 3, 4] ↔ SGK CD3 PDF [28, 29]: A56–A61 đặt ngón hàng cơ sở, RapidTyping, Speed 34 WPM và Accuracy 94%. Hình kết quả 34/94 khớp SGK Cánh Diều trang 28; chuỗi bài A3 khớp mục lục.

## Catalog và quyết định cần người phụ trách

95 mục đã rà lại: 2 bộ sách, 4 edition, 21 chủ đề, 58 bài, 10 nguồn. Đây là thiếu so với seed; DB thật chưa được kiểm tra.
60 tổ hợp bài có tiêu đề/trang đề xuất từ mục lục SGK. Không nối chỉ bằng B1/B2. Mã D-B1 là mã dataset cho bài không đánh số trong SGK, cần duyệt quy ước mã.
NotebookLM CD4 A2 xếp gõ hàng số bài 3; file PDF tên B3 nhưng header PDF trang 2 và SGK PDF trang 10 đều ghi Bài 1. Đề xuất A2-B1; không tạo edition mới từ khác biệt tên file.
Các FK bắt buộc và trường còn thiếu được ghi cho từng CAT trong mapping_proposals.json. Ngoài 95 mục, có 4 đề xuất chủ đề cha: CD4 A/C/E và CD5 C; cần duyệt có giữ cấu trúc cha–con như seed hay không, parent_id là nullable.
Các KU mới chưa có mã chuẩn/UUID/concept FK/scope. Người phụ trách nội dung duyệt định nghĩa, ranh giới KU và phạm vi chunk; Backend đối chiếu catalog snapshot khi được phép.

## Duyệt theo nhóm

Mở [proposal_review.md](proposal_review.md). Mỗi nhóm có objective, bằng chứng SGK và danh sách ID áp dụng tách theo lớp/bộ/bài. Toàn văn, hash, parent/context, trang và ảnh nằm ở JSON.
44 chunk có nhiều mục tiêu: một số đã có vai trò đề xuất theo từng KU; phần chưa đủ căn cứ giữ null. Mỗi chunk tối đa một primary theo schema; chưa có vai trò được phê duyệt.
Cách phản hồi: proposal_key + scoped group hoặc danh sách chunk ID + KU chuẩn/định nghĩa cần sửa + vai trò + người duyệt/ngày. Không dùng câu “duyệt cả bài” để gán KU.

## Điều kiện trước Chặng 3

1. Duyệt bản sách tham chiếu và cách sử dụng nguồn lời giải web; bổ sung chứng cứ VBT nếu yêu cầu nguồn xuất bản chính thức.
2. Chốt mã/định nghĩa/concept/scope KU, primary/supporting và đúng danh sách chunk; duyệt riêng các chunk đa mục tiêu/ảnh/ngữ cảnh.
3. Có catalog snapshot hoặc DB thử nghiệm được cho phép; đối chiếu ID/FK, chủ đề cha và chống trùng edition có năm null trước khi tạo catalog.
4. Chốt nơi lưu ảnh/tài liệu và chính sách chỉ dùng dữ liệu đã duyệt. Chạy kiểm tra checksum/context/FK lại khi dữ liệu thay đổi.
5. Có sự đồng ý của người dùng mới triển khai import thử nghiệm. Bộ công cụ này không thực hiện import.

## Tái chạy và bàn giao

`python -B -X utf8 backend/scripts/propose_rag_mapping.py` kiểm tra, không ghi. Thêm `--write-reports` để xuất riêng phần bổ sung.
`python -B -X utf8 backend/scripts/test_week5_offline.py` chạy toàn bộ unittest offline, đặt thư mục tạm bên trong workspace, không nạp pytest conftest DB.
Xem [PROPOSAL_REPRODUCIBILITY.md](PROPOSAL_REPRODUCIBILITY.md): annotations và observations là đầu vào biên tập đã lưu trong repo; không chạy lại build_annotations.py/build_observations.py trong Windows Temp.
`proposal_handoff_manifest.json` liệt kê và băm cả bộ cũ lẫn phần bổ sung. Manifest cũ giữ nguyên để verifier cũ tiếp tục kiểm chứng.
Git đang để các file Tuần 5 untracked. View changes có thể không hiển thị đủ file chưa theo dõi/ignored; không dùng số file trong giao diện để đếm bàn giao. Không stage file nào.

## Giới hạn bằng chứng

- Đối chiếu danh tính sách và nội dung không tự xác nhận năm/lần xuất bản. Các bản mẫu cần người phụ trách chấp nhận làm edition tham chiếu.
- 73 nguồn manifest có 5 SGK, 5 DOCX đã lọc và 63 PDF lời giải; không dùng các trang web làm bằng chứng rằng đã kiểm tra VBT xuất bản chính thức.
- Toàn văn 653 chunk và 153 packet đã được đọc; các trang SGK làm căn cứ định nghĩa KU và toàn bộ trang liên quan của 7 nguồn cảnh báo đã xem trực quan. Không tuyên bố đã đọc lại từng trang của 63 PDF web trong lượt này.
- NotebookLM không có mã KU chuẩn trong các tài liệu đã tìm; không tự chuyển mô tả của NotebookLM thành catalog chuẩn.
