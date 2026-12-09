# Chất lượng mapping — Tuần 5 Chặng 2

Ngày 24/10/2026. 653 chunk / 5 nhóm MVP giữ nguyên. **needs_review; ready_for_import=false; dừng Chặng 2.**

## Logic vai trò đã sửa

Bỏ suy luận một ứng viên = primary. Vai trò nằm ở từng `knowledge_unit_roles[]`, đọc từ đánh giá riêng có hash/nội dung, objective, căn cứ SGK và ngữ cảnh. `role_proposal` ở cấp chunk luôn null; mọi `selected_role` vẫn null. Thiếu hoặc lỗi thời đánh giá → null kèm lý do; không kế thừa question → solution.
Schema chỉ quy định tối đa một primary/chunk và nhiều supporting, không bắt mọi chunk có KU. Chính sách đã được chủ nội dung duyệt: primary là mục tiêu chính chunk trực tiếp dạy/kiểm tra; supporting là kiến thức hỗ trợ; null khi thiếu bằng chứng, không phù hợp hoặc chưa xác định mục tiêu nổi trội. Không ép primary. Chấp thuận chính sách không phê duyệt bất kỳ liên kết KU–chunk nào.

| Kết quả đề xuất | Số chunk |
|---|---:|
| Có primary có căn cứ | 524 |
| Có supporting có căn cứ (giao với hàng primary) | 15 |
| Chưa đủ căn cứ đề xuất bất kỳ vai trò nào | 129 |
| Có vai trò nhưng còn liên kết KU chưa phân hạng | 1 |
| Solution chỉ mã ghép/nhãn Đ–S/vị trí, phụ thuộc ngữ cảnh | 26 |
| Đã phê duyệt | 0 |

Primary/supporting không biểu thị độ đúng của lời giải. Lời giải giải thích rõ có thể là primary; mã đáp án và lời nhắc tự thực hành không nhận vai trò độc lập. Nhóm đa mục tiêu ngang nhau giữ null.

## Rà 56 KU mới và 3 KU seed

Không phát hiện mục tiêu trùng nguyên văn bằng kiểm tra chuỗi. Điều này không chứng minh hết trùng nghĩa. 18 nhóm so sánh chuyên môn dưới đây bao phủ cả 59 định nghĩa; không thay catalog hoặc mã/UUID.
Hồ sơ hiện hành: 56 giữ, 3 đã thay định nghĩa ở tầng đề xuất, 0 phương án gộp. 47/11/1 là mốc lịch sử; không áp dụng cho phiên bản này.

## 12 quyết định KU đã phản ánh

| KU | Quyết định của chủ nội dung | Phê duyệt mapping |
|---|---|---|
| `g3-types` | Giữ nguyên current_objective, không áp dụng bản chỉnh cũ | Chưa duyệt |
| `g3-internet` | Giữ nguyên current_objective, không áp dụng bản chỉnh cũ | Chưa duyệt |
| `g4-fluency` | Giữ nguyên current_objective, không áp dụng bản chỉnh cũ | Chưa duyệt |
| `g5-file-search` | Giữ nguyên current_objective, không áp dụng bản chỉnh cũ | Chưa duyệt |
| `g5-info-task` | Giữ nguyên current_objective, không áp dụng bản chỉnh cũ | Chưa duyệt |
| `g5-product` | Giữ nguyên current_objective, không áp dụng bản chỉnh cũ | Chưa duyệt |
| `g5-software` | Giữ nguyên current_objective, không áp dụng bản chỉnh cũ | Chưa duyệt |
| `g3-desktop` | Thay đúng nguyên văn định nghĩa đã duyệt trong hồ sơ đề xuất | Chưa duyệt |
| `g3-human-processing` | Thay đúng nguyên văn định nghĩa đã duyệt trong hồ sơ đề xuất | Chưa duyệt |
| `g4-slides` | Thay đúng nguyên văn định nghĩa đã duyệt trong hồ sơ đề xuất | Chưa duyệt |
| `g5-organize` | Giữ định nghĩa cũ ở mức dự thảo; Move to/Copy to/Delete chờ chứng cứ | Chưa duyệt |
| `g3-slides` | Giữ KU riêng; hủy phương án gộp vào G3_F_01 | Chưa duyệt |

Ba định nghĩa thay thế:

- **g3-desktop**: Sử dụng các thao tác chuột để chọn, di chuyển biểu tượng, mở và đóng phần mềm trên màn hình nền theo tình huống trong SGK.
- **g3-human-processing**: Xác định thông tin con người tiếp nhận, việc bộ não xử lí thông tin đó và kết quả của quá trình xử lí trong các tình huống cụ thể.
- **g4-slides**: Khởi động phần mềm trình chiếu và tạo trang chiếu đơn giản bằng cách thêm trang, chọn bố cục phù hợp, nhập văn bản và chèn ảnh theo yêu cầu; phân biệt với thao tác lưu, định dạng và tạo hiệu ứng.

## Mapping trước/sau

| Số lượng | Trước | Sau |
|---|---:|---:|
| Chunk có primary | 525 | 524 |
| Chunk có supporting (giao primary) | 15 | 15 |
| Chunk chưa có vai trò | 128 | 129 |
| Liên kết KU có vai trò null | 149 | 150 |
| Chunk nhiều KU | 44 | 44 |
| Chunk chưa có KU | 8 | 8 |

Đã rà riêng 44 chunk chịu ảnh hưởng của ba định nghĩa; mọi objective hash được cập nhật sau đối chiếu nội dung/SGK. Danh sách KU ứng viên, nội dung nguồn và parent/context không thay đổi. Các thay đổi vai trò:

- `4adae84f-25c8-518b-836b-638fbb496297` / `g3-slides`: null → primary. KU g3-slides được giữ riêng theo quyết định chủ nội dung. Chính chunk nêu mở PowerPoint, nhập nội dung, lưu và F5, khớp objective riêng và SGK CTST3 PDF 71. Sau đọc riêng, đề xuất primary; không phải phê duyệt mapping hoặc suy từ số ứng viên.
- `8c144683-e9bf-5b65-8540-805d2bc92b9a` / `g3-human-processing`: primary → null. Chỉ gọi tên bộ não là bộ phận xử lí, không có tình huống hoặc thông tin đầu vào/kết quả như objective mới; hạ đề xuất về null, cần ngữ cảnh minh họa.
- `9eb890ae-abec-5ef9-8f55-779144b311ad` / `g3-human-processing`: primary → null. Nêu vai trò bộ não và hành động ở mức khái quát, thiếu tình huống cụ thể/đầu vào của objective mới; hạ về null, cần ví dụ kèm theo.

## So sánh ranh giới KU hiện hành

| Nhóm | Vấn đề | Phương án ngắn |
|---|---|---|
| K01 | Thông tin, quyết định, xử lí và điều kiện | Giữ các KU thông tin/quyết định. |
| K02 | Bộ phận, loại máy, thiết bị vào/ra | Giữ nguyên objective g3-types và seed; không tự mở rộng seed để bao loa. |
| K03 | Chuột và biểu tượng/cửa sổ | Đã cập nhật objective g3-desktop bằng nguyên văn đã duyệt; giữ ranh giới mục đích giao diện và cơ chế chuột. |
| K04 | Tắt máy và bảo vệ máy | Giữ theo lớp và độ sâu giải thích. |
| K05 | Sức khỏe và an toàn điện | Giữ hai KU; không chọn primary cho các bảng/tóm tắt cân bằng cả hai. |
| K06 | Bàn phím, đặt ngón, luyện phần mềm và lớp 4 | Giữ nguyên objective g4-fluency theo quyết định; không áp dụng định nghĩa thu hẹp cũ. |
| K07 | Ví dụ trình chiếu lớp 3 và chia việc | Đã hủy phương án gộp. |
| K08 | Truy cập Internet, cấu trúc web và tìm kiếm | Giữ nguyên objective g3-internet; không áp dụng đề xuất chỉnh cũ. |
| K09 | Nội dung web phù hợp qua các lớp | Giữ g3-web-safe/g4-web-safe theo yêu cầu lớp; g4-care chỉ xét hậu quả vận hành máy. |
| K10 | Phân loại, cây thư mục và thao tác | Giữ g5-organize ở mức dự thảo và giữ nguyên g5-file-search. |
| K11 | Nhận biết thông tin riêng và bảo vệ | Giữ ba KU. |
| K12 | Quyền dùng phần mềm và nội dung | Giữ ba phạm vi; g4-permission theo ví dụ phần mềm SGK, g5-copyright theo tình huống dùng/sao chép/chỉnh tác phẩm, g5-privacy theo dữ liệu riêng. |
| K13 | Trình chiếu: tạo, định dạng, lưu, chuyển trang | Đã thay objective g4-slides theo nguyên văn được duyệt; lưu, định dạng và hiệu ứng vẫn là mục tiêu riêng. |
| K14 | Lợi ích, chọn công cụ và tạo sản phẩm | Giữ nguyên objective g5-software và g5-product theo quyết định; hủy các đề xuất chỉnh cũ. |
| K15 | Mô tả nhiệm vụ, thông tin cần có và hợp tác | Giữ nguyên objective g5-info-task; không áp dụng bản chỉnh cũ. |
| K16 | Sao chép và di chuyển văn bản | Giữ hai KU, không gộp do cùng menu. |
| K17 | Định dạng chữ và ảnh | Giữ KU theo lớp và môi trường sản phẩm; ghi rõ phần Font lớp 5 là vận dụng/ôn trên Word, không tự nâng độ khó. |
| K18 | Scratch: tuần tự, bút, trang phục, lặp | Giữ năm KU. |

**Phương án gộp đã hủy:** giữ `g3-slides` riêng; chunk `4adae84f-25c8-518b-836b-638fbb496297` vẫn có cùng KU ứng viên. Primary mới là nhận định chuyên môn sau đọc riêng ví dụ mở/nhập/lưu/F5, chưa phải mapping được duyệt.
**Không gộp xuyên lớp chỉ vì thao tác giống:** bàn phím, Font, phần cứng, web, cây thư mục và tuần tự có yêu cầu/ngữ cảnh khác; một số câu lớp 4–5 chỉ ôn tập, không mặc định khó hơn lớp 3.

## Tám chunk chưa có KU

SGK Cánh Diều 4 PDF 31 (trang in 30) hướng dẫn Caps Lock; PDF 32 (trang in 31) nhắc lại trong Ghi nhớ. Hai trang không nêu Shift. Objective dự kiến đã được đồng ý về nội dung nhưng chưa cho phép tạo KU hoặc gán mapping; không gán vào Font chỉ vì cùng bài.

| Chunk ID | Loại | Phương án |
|---|---|---|
| `1c9c3974-b367-5346-b23e-4fdff558a9a7` | solution / vbt-cd3-A3-B4-A70 | Chính sách đã duyệt: giữ nguyên với parent, không KU độc lập, không dùng riêng làm hướng dẫn; chưa triển khai RAG. |
| `2502bf7c-9773-51bc-8fb6-6a717db1a956` | solution / vbt-cd4-A2-B1-14 | Chính sách đã duyệt: giữ nguyên với parent, không KU độc lập, không dùng riêng làm hướng dẫn; chưa triển khai RAG. |
| `6be0f796-dbe3-537a-8508-9f31413cc2a0` | solution / vbt-cd4-A2-B2-19 | Chính sách đã duyệt: giữ nguyên với parent, không KU độc lập, không dùng riêng làm hướng dẫn; chưa triển khai RAG. |
| `8d5733f1-b4cf-5187-a25b-c3ad4c84bd9c` | solution / vbt-cd4-E1-B2-10 | Chưa cho phép tạo KU/mapping; xem chứng cứ Shift và giới hạn liên lớp bên dưới. |
| `abbd5919-28e9-50bc-84f6-6f9341ece7fa` | question / vbt-cd4-E1-B2-10 | Chưa cho phép tạo KU/mapping; xem chứng cứ Shift và giới hạn liên lớp bên dưới. |
| `b89c1580-2d8b-5235-be81-50a96752bf2e` | solution / vbt-cd4-E1-B2-13 | Chính sách đã duyệt: giữ nguyên với parent, không KU độc lập, không dùng riêng làm hướng dẫn; chưa triển khai RAG. |
| `c313c2ea-2d13-5a85-8d07-3baa111fd45a` | solution / vbt-cd4-E1-B1-7 | Chính sách đã duyệt: giữ nguyên với parent, không KU độc lập, không dùng riêng làm hướng dẫn; chưa triển khai RAG. |
| `f0dc488c-ce19-5ea8-8989-1a9c6ccc1123` | solution / vbt-cd4-E1-B3-16 | Chính sách đã duyệt: giữ nguyên với parent, không KU độc lập, không dùng riêng làm hướng dẫn; chưa triển khai RAG. |

## Xác minh Shift từ nguồn MVP

Shift có bằng chứng SGK trong MVP lớp 3 và lời giải web lớp 4; không chỉ xuất hiện trong lời giải VBT. Chưa xác nhận Shift trong SGK CD4 ở ngữ cảnh trang chiếu.
Objective được đồng ý về nội dung: Sử dụng các phím phù hợp để nhập chữ hoa và chuyển đổi giữa chữ hoa, chữ thường khi soạn nội dung trang chiếu.

| Nguồn | Trang PDF / trang in | Bằng chứng và giới hạn |
|---|---|---|
| sgk-ctst3 (sgk) | [44] / [43] | Đọc trực quan toàn trang PDF 44, mục tạo/đổi tên/xoá thư mục; dòng lưu ý hướng dẫn Shift để viết chữ hoa. Đã có trong chunk SGK MVP lớp 3, không thêm chunk. Lớp 3 CTST, đặt tên thư mục; chưa phải SGK CD4 hoặc ngữ cảnh trang chiếu. Chunk `80d8b492-52fe-56f8-b20e-e6d38cbb1e38`. |
| sgk-cd4 (sgk) | [31, 32] / [30, 31] | Đọc lại toàn hai trang: Caps Lock và nhấn lại để về chữ thường; không có hướng dẫn Shift trên hai trang này. Không suy rằng toàn bộ SGK CD4 không có Shift. Chunk `f33bae5f-b9c6-5498-aa1f-b760fa3ee598`. |
| pdf-cd4-e-b2xxx (printed_web_solution_page) | [3] / [25] | Câu 10, lời giải trang web lưu PDF, nêu Caps Lock hoặc Shift khi gõ chữ hoa trên trang chiếu. Lời giải web cho VBT, không phải bằng chứng SGK hoặc xác thực VBT chính thức. Chunk `8d5733f1-b4cf-5187-a25b-c3ad4c84bd9c`. |

Đã rà chữ Shift/Caps Lock trong 653 chunk và xem trực quan các trang liên quan. Thử trích text 5 SGK và PDF lời giải không tìm được chữ Shift dù ảnh có chữ; không dùng kết quả text rỗng làm bằng chứng vắng mặt.

Chủ nội dung quyết định có chấp nhận chứng cứ SGK lớp 3 cho kỹ năng nhập chữ hoa trong objective lớp 4 hay cần thêm chứng cứ cùng lớp/ngữ cảnh. Chưa cho phép tạo KU hoặc gán mapping; không kết luận Shift sai.

## 10 hướng xử lý đã duyệt cho 12 chunk bất thường

Yêu cầu nêu content_review_findings.json; file đó thực tế có 5 nhận xét KU seed và 7 nhận xét nguồn. 10 nhóm được chỉ rõ trong yêu cầu khớp duy nhất 12 additional_content_holds trong mapping_quality_review.json. Không diễn giải thành phê duyệt 5 mapping seed hoặc 7 nguồn.

Chỉ phương án bảo toàn/xử lý thận trọng được duyệt. Không sửa lời giải, không duyệt KU hoặc role; lời giải thiếu ngữ cảnh vẫn phải đi kèm parent.

| Nhóm / nội dung | Chunk ID | Vấn đề hoặc bằng chứng còn thiếu; xử lý |
|---|---|---|
| H01 — Loa và ranh giới G3_A_04/g3-io | `0b0488cd-f646-5455-a23a-ee51f82323f1` | Có liên kết Loa–âm thanh ngoài objective bốn bộ phận; giữ null chờ xử lý phạm vi seed/g3-io. |
| H01 — Loa và ranh giới G3_A_04/g3-io | `655128ad-7fe8-5766-9b26-2c1940ae5639` | Bài ghép có chức năng loa ngoài bốn bộ phận trong objective seed; cần chốt ranh giới với g3-io, không tự sửa seed. |
| H02 — Màn hình cảm ứng và g3-types/g3-io | `48eec557-a6a2-5e2f-83f1-8094ce547685` | Câu chỉ hỏi thiết bị có màn hình cảm ứng, chưa hỏi phân biệt chức năng vào/ra; cần duyệt ranh giới g3-types/g3-io. |
| H03 — Lời giải giác quan khẳng định quá mức | `13e485db-2919-5082-bb35-c8b379ebdad5` | Giải thích dùng giác quan nhưng kết luận đoán hết mọi vật mạnh hơn chứng cứ; chưa gán vai trò trước khi duyệt diễn đạt, không sửa dataset. |
| H04 — Tắt máy và bảo vệ máy tính | `1728ff1e-eb56-5c15-bdf9-794ac607d942` | Trộn tắt nguồn, giữ biểu tượng và bảo vệ thiết bị; một candidate g3-power chưa đủ đại diện toàn nội dung. |
| H05 — Cầm chuột và chọn phương án sai | `187952f9-3147-5d85-9b39-2208a0f52432` | Lời giải gọi một cách đặt ngón đúng là không đúng do diễn đạt mục 2; cần đọc câu hỏi để hiểu phép phủ định, không dùng độc lập. |
| H06 — Thoát phần mềm thiếu thao tác cụ thể | `79c7d50b-df08-5f3b-aa63-88c3776e288d` | Mục c chỉ nói nháy chuột để thoát, không chỉ nút đóng; chưa đủ hướng dẫn độc lập, không sao chép vai trò question. |
| H07 — New folder, Move to, Copy to, Delete | `2ce2b6d0-9478-51d0-9bf5-43caf923d7f5` | Bốn lệnh New folder/Move to/Copy to/Delete vượt căn cứ tạo và tổ chức cây của anchor lớp 5; giữ nguyên nguồn, giữ null, cần chứng cứ đầy đủ từng thao tác. Lời giải mã ghép phải đọc cùng câu hỏi. |
| H07 — New folder, Move to, Copy to, Delete | `7a8ffbad-c532-56b4-aaa5-8c5322c4f556` | Bốn lệnh New folder/Move to/Copy to/Delete vượt căn cứ tạo và tổ chức cây của anchor lớp 5; giữ nguyên nguồn, giữ null, cần chứng cứ đầy đủ từng thao tác. Lời giải mã ghép phải đọc cùng câu hỏi. |
| H08 — Phép tính minh họa chia nhiệm vụ | `a76f6331-c7a6-5002-9095-43d0004a1d61` | Chuỗi biến đổi số học không giải thích việc chia nhiệm vụ; chưa có căn cứ vai trò G3_F_01 độc lập. |
| H09 — Đoạn khuyến khích luyện gõ | `ceb80186-cae4-51fd-91dd-4357272df1b5` | Đoạn chỉ khuyến khích luyện và ghi kết quả; chưa dạy phân công ngón như objective g3-typing. Cần duyệt chuyển ứng viên sang luyện tập/phần mềm hoặc giữ ngữ cảnh. |
| H10 — Font kết hợp Caps Lock | `f33bae5f-b9c6-5498-aa1f-b760fa3ee598` | Chunk kết hợp Font với Caps Lock; không ép vào KU định dạng. Objective chữ hoa đã được đồng ý về nội dung nhưng chưa cho phép tạo KU/mapping; giữ null. |

## Quyết định còn cần người phụ trách

1. **Mapping theo ID:** chính sách và 12 lựa chọn KU đã phản ánh; từng primary/supporting/null vẫn chưa phê duyệt. Các nhóm ID bên dưới và JSON chứa lý do/hash/SGK; không duyệt cả bài hoặc mặc định duyệt 653 chunk.
2. **Cặp chữ hoa:** quyết định chấp nhận chứng cứ SGK lớp 3 cho ngữ cảnh lớp 4 hay yêu cầu chứng cứ cùng lớp; hai ID trong bảng tám chunk vẫn chưa được phép tạo KU/mapping.
3. **12 chunk bất thường:** giữ hướng xử lý đã duyệt; các khoảng trống chứng cứ/ranh giới ở bảng trên vẫn chặn phê duyệt mapping. Không yêu cầu duyệt lại chính sách bảo toàn nội dung.
4. **Hai ghi nhớ bộ não:** `8c144683-e9bf-5b65-8540-805d2bc92b9a`, `9eb890ae-abec-5ef9-8f55-779144b311ad` thiếu tình huống cụ thể theo định nghĩa mới; đề xuất giữ null và chỉ xem cùng ví dụ. Chưa thay context nguồn.
5. **Catalog/nguồn còn treo từ trước:** danh tính phiên bản sách/nguồn lời giải web, mã/concept/scope/FK chưa được quyết định trong lượt này; giữ nguyên catalog_proposals.json và 78 cảnh báo nguồn.

**Mức sẵn sàng:** đủ hồ sơ để trình duyệt mapping theo phạm vi và ID có căn cứ; chưa đủ để duyệt toàn bộ 653 chunk hoặc import. Sáu lời giải chung chung không bắt buộc phải có KU độc lập; bằng chứng còn thiếu được tách rõ, không ép bao phủ.

## Phân biệt kiểm tra và đánh giá

- Chương trình kiểm tra ID/hash, snapshot objective/SGK/context/ảnh, tối đa một primary và trạng thái chờ duyệt.
- Chính sách và ba định nghĩa đã được chủ nội dung duyệt; từng liên kết KU–chunk, vai trò và catalog vẫn chưa phê duyệt.
- Lượt cập nhật chỉ rà 44 chunk chịu ảnh hưởng của ba objective và một ví dụ hủy gộp; xem trực quan trang SGK/VBT liên quan Shift, không tuyên bố rà lại mọi PDF.
- Không dùng KU V1 hoặc NotebookLM cũ; những trích dẫn lịch sử trong hồ sơ cũ không phải căn cứ của đánh giá chất lượng này.

Tái chạy: `python -B -X utf8 backend/scripts/propose_rag_mapping.py`; kiểm thử: `python -B -X utf8 backend/scripts/test_week5_offline.py`. Manifest bổ sung băm đúng đầu vào biên tập và các báo cáo; checksum không phải phê duyệt.

<details>
<summary>Có primary: 524 chunk — danh sách ID để duyệt theo phạm vi</summary>

`00772492-903a-56dc-bdf5-21e39444ae0d`, `00afa08a-d649-5564-b0d3-50151f23bfcf`, `00c9ea1a-4d5c-58f8-a142-5ac7b9b7f600`, `00defde4-dcea-592e-981a-3251f0d45ad9`, `01434112-00e2-5d0a-8d8d-4b317de97370`, `01e9c890-3aa6-515d-be49-0bab075695de`, `01f4e3d5-2f64-54d2-8643-c82024faa7a3`, `02445697-4c11-58be-b19c-df5f0e18c21a`, `03104267-0fe9-5163-8687-54e1b571cef4`, `035dc315-275c-520c-9919-1ca4c404cc9a`, `039e356b-2dc1-5332-acca-c1249d0d3b0e`, `03ca7ce6-7cfe-5559-a024-20f3dcda84c9`, `05169fe7-c751-574b-8c5b-66cea50baadf`, `05679273-4297-5d44-bb56-d5ac0a00c9ff`, `0635aadd-938d-5fe8-bfa5-b1afea7eb8e9`, `068d2960-a6a7-5c49-b1d2-a4c958753f05`, `06b8db32-b80a-5ea7-8db3-feb5d639b1c3`, `06eb36bd-3e12-5e96-879f-4cee0dd355db`, `078253b6-bdfd-58bb-9f08-492bea71b9c5`, `0801a0a9-e812-5c23-975f-e885e2e2bd2a`, `08b3605f-8223-5e50-825e-910793a08d87`, `08bb09f8-dd49-524b-9ef3-7befef6a6a43`, `091f45de-cb8a-5625-b56e-cc8c375b21f5`, `0959446e-ca20-5cc2-a925-90212229da21`, `096014d8-1b73-5e71-aa97-76d2673d1339`, `09755a70-4747-55bd-bda1-eaf4526ac5b5`, `09adca00-ac06-5b14-921b-06e0c513d54d`, `09b45c8c-acc3-5d9e-bc45-1eb7adfcdb4a`, `09ded4da-892d-594e-983d-5a3e2bcb9eb2`, `0a9e7d79-58dd-5a1e-9b92-b305b1af1ee7`, `0ba37271-fd80-57e7-9de3-5b274eacd6ef`, `0ba50d24-4ee8-5824-bca7-8ca7d4112d04`, `0bdf981e-0de4-5bf5-a8df-7a8fc166f758`, `0be5cb61-0397-5a76-85ec-345d210aa85b`, `0c3a83cb-d0fb-54c4-b83f-80c4cf4e58e5`, `0c432973-398d-5835-ae38-1833bbf658a7`, `0c5e591a-5abc-5fe5-b1aa-89b4db5bdb3b`, `0d8adb8b-1615-5792-8525-3577ba669a6f`, `0d9493b9-0967-512b-baeb-4c201387e367`, `0fa59607-b029-57fb-91d8-e26769dcd934`, `109266e0-2f5a-57bf-81ed-e4a8ea9122f0`, `115a0e7c-8685-54ec-a48e-6a8b1a764ce4`, `118067e8-dd3d-585a-831a-a1b18be160a1`, `1189ed4e-4909-5439-82f3-25f229699af0`, `11a772ee-0a3e-5634-85b7-83259db9fb35`, `123400a1-2730-55f0-8250-3717fa927e44`, `1263bf6e-90b3-5179-aaaf-e46f4f92bce0`, `1297332e-08fc-538e-b425-4eab6393dc21`, `1309cdaf-d3e9-5b0b-a364-f9f8fee72329`, `134f3b09-ca7d-5cd4-813b-4d20b6772405`, `13558422-5662-5e35-810f-d824e9bd1961`, `13642f8b-221d-5f6f-afd6-7ba68e438b40`, `142d0b36-6710-585b-8a79-c7d48fdeaa4e`, `1433dc26-f3bb-54e1-b88a-6b4cf40a0bd0`, `14933981-1c30-55e3-ba81-d203bafeec04`, `1540d4b5-e04f-56e6-a6e3-5bf7e81842c1`, `15820015-af5b-5400-841e-a81fa6cd44d0`, `161fb2c3-c420-53ea-b36f-1d40d6a76315`, `16d8e659-97e1-5294-a24c-ec133e5464a0`, `177379e4-293d-5ff4-880e-1d8f0558c9e9`, `17d998d0-7235-51bf-8ff5-0040e72ce5ad`, `18447295-8c6d-5170-be3b-b974b6362760`, `18818a30-2526-539a-9ef4-a0b05e2e00b5`, `190b62b1-e3b8-5e0a-a3f0-57f46156feef`, `19689101-520d-5710-a039-94cdaf31fa5a`, `1a2b9483-b066-5de3-85dc-7c14673598e9`, `1a5f8c25-5500-5303-ac29-b03ac342049d`, `1a65f794-e922-572d-8c41-7000908c99a7`, `1ac019b5-dac5-5eee-8a4e-3397954fed2b`, `1aeff74b-10b7-5899-ac6d-39d5c3d438f8`, `1b173599-43da-5eb5-ac73-b2d8b2fae5b5`, `1b5d0bc8-a34e-5b23-a270-795e497954ee`, `1d1e2e62-04dd-55a1-bb30-097e5bc7239c`, `1e64b9b3-00e4-5323-9ead-20c54a24ece1`, `1e917299-6843-5ee4-991b-3133f1b3a7f2`, `1e9ce2e5-b944-56c0-93fb-0f1d970594bf`, `1eb3d58e-21e9-587e-b613-7bcb7cc320e1`, `1f3d07e8-d359-5f20-a2ef-6eb06d4f6d6f`, `1f81e9e1-057a-59ea-a2d5-7a30e70821d8`, `207a6929-239c-5ae1-a700-9b1e72be8053`, `209e1e7e-8b98-5b78-8052-8297acda071f`, `20f77986-39ba-53a5-83ad-d6383d693276`, `21726f26-803c-5c48-96b2-dc3917a6955f`, `21edf344-c2e3-5a06-b778-71397969f3f3`, `223ca946-0036-575e-a22e-a18c84ebf5c3`, `22f5a0c1-7fee-5f7a-a0a1-b7bd7fdb2e86`, `230fabde-dd32-5f49-8436-7e617e5fe422`, `23590af4-8ef4-56f2-a452-54f399657805`, `23cc710b-0d5c-593e-8a48-b063f258bfdc`, `2419732c-d5bb-5362-abff-e516e45ea442`, `25426fe3-4b0a-533c-bf1a-e8c8d5e10498`, `26022bdd-a849-5f02-b27e-cab284c65acc`, `262e41b5-82aa-5b7c-bb5e-eb287a47f19d`, `26437b25-e891-5e16-87eb-3fe52a66565d`, `2788a89f-0ad2-5cbe-b419-0471ba57861b`, `278cd43c-c270-5224-9ae1-797199edbdbc`, `27cc1ba3-5040-5efd-ac28-f1d76cfa8a72`, `27dd0889-6470-5e97-b9ac-64829ac7bc4c`, `280b7ba5-d525-55c0-857a-67904beb0def`, `2883cba2-2fcc-5c93-9613-48025cf42062`, `28bdb5ac-a868-55da-9534-6b7d5302eaec`, `294e8d3c-d060-5f17-9402-8932d60c4b55`, `298f3c7b-8d9a-58d9-ab8f-c22be6c3fd78`, `2b9dc52a-ff06-55a8-af3e-bc4e59a6fa45`, `2bc546f8-cb35-59a5-a550-1de66903280b`, `2bcbfbf6-d3d0-553d-8927-8a49623e8042`, `2c724d73-6e4c-538b-bdca-f4b0d9661e71`, `2ccf9570-1603-555c-985d-9453b4d6cbb3`, `2fbcd34c-b9bd-52d2-a2c0-7b7e048b9626`, `2fc0aead-1d0d-5833-b2ad-26a2b4226778`, `2fef0d65-dbc1-5352-ae45-0f63bd5428bb`, `30b19561-1287-5dcc-8237-36fa25354962`, `30fb9b4c-569c-5232-b617-43ced4b766dd`, `310dbfc4-c3f7-5c77-b802-0a9db368e501`, `314ce625-681c-534f-9ef4-f8021f58bd8b`, `321002eb-aba9-5e88-a0a6-8e790c6823c4`, `325daafc-b6f0-567c-b5cc-94486d5c0e5a`, `3363eefa-205f-5e15-a689-e89534bd1061`, `3380b3c3-a622-598d-916a-5a452c46fe69`, `339af555-8910-532c-a8e4-d9fa31babbb8`, `33e46f04-9d79-5109-b37c-0efb5626721d`, `33efd3bd-3ab9-5268-b3eb-e5344be305ef`, `3413bbed-93a7-5bde-b311-6231953b239c`, `35ac49e3-7a8b-5a1a-a06c-3f9e38af6511`, `360e3a35-9b7b-5ebd-bc57-f8af14cb38d0`, `3661b3e9-3d21-5bd5-9125-0567d04ec44c`, `36fa4414-d987-575b-864e-cf36d64f6a93`, `37215a9b-21c1-5239-a350-d3dade119b58`, `37d1fae3-54a9-5c87-bf5e-a9991626adaf`, `37e6db26-b038-57a5-9441-177abe3ba91a`, `381bb59d-1fcc-5b64-9138-927d7671403a`, `38210ac0-576d-56d1-81f8-dfc7388f755f`, `38754262-1202-5132-95df-8eb78557ce04`, `387eebe3-caf4-59ec-a2e2-d342b73b6c64`, `38c50144-7370-52c0-a375-c10eadd4a49d`, `3bebd182-5a8e-5849-aa20-2a35ba7fc1ae`, `3ccba38d-aba2-58cb-a5c3-1bcecb34fb3f`, `3ce823bb-e6f5-5753-ac14-fa3a661d5682`, `3ce8991b-e462-5363-917c-f94b0480c51e`, `3da838d0-8dd8-571a-8095-4c01cc75c767`, `3de00102-70fd-5d50-b93f-8a5492af59d7`, `3dec3a58-c9a5-5e94-bc04-558460bdc7f5`, `3e6db09d-0dba-53a3-8c08-f03582c628ca`, `3ee97787-b222-5fdb-a58a-3bea1b4c017b`, `3f1d8895-bef2-5522-be24-eaf6f700103d`, `405c428e-58be-5927-9c6c-867b51d4d004`, `41c75da5-236d-589a-8195-96517d5e6f2d`, `4206f9da-04e0-5853-92fd-d886cc72b618`, `428f54cb-dd08-5a74-9afe-639772a8f242`, `42a5a4a1-cee9-529e-9841-e3d59c2e315d`, `430b6774-9655-5dc1-a3d1-d08484a9583d`, `4342eda5-80eb-50f5-b83d-0dca6c24f4bf`, `43a8e732-2cdc-550e-8d01-3fe2995b5bdb`, `43d4ee83-c617-5566-a56f-751a998c61e5`, `43dfc3f0-ef42-56b3-85c9-df993cc3e796`, `45c62d32-219b-5f1a-9f71-15e9f3bd372c`, `46479eaa-984d-5e67-9384-4c692e0f3783`, `46cf3f38-b2f8-5f3a-a29d-df2abac2e18b`, `4732351b-c655-5720-978c-6c8b80cf2682`, `47c0f4af-9581-56b1-b9fb-07115c86e1ac`, `4821b927-8328-598d-b2c6-113855a7a660`, `49751ce2-96bd-55a6-a2da-1a84c8afbb99`, `49b8dc5d-4215-5804-ac5f-7d548b51efd8`, `49df1b13-c7ae-5fb1-bf28-b39306e1f716`, `4a46845d-f222-5dda-a190-68e1d43a9e9c`, `4ab7ea70-045d-52d4-a7a4-b5d781810627`, `4ad0832d-28e0-5d9c-8720-76d5f29bc39a`, `4adae84f-25c8-518b-836b-638fbb496297`, `4b61598d-a6e9-5b93-8bfd-35527e29a0c7`, `4d74a317-c9de-5f50-8b89-ced6921785b5`, `4d7818cf-089f-5235-bf83-bcb3f7af015f`, `4e4ae7ca-9702-5ac0-acfe-49b3a03e5479`, `4e8dd0d3-25ca-5979-a77d-a776dd156d99`, `4eeb67df-0939-571b-95fe-d8488dc57051`, `4f1daff5-477a-54a8-844b-cd3615dffeb0`, `4fe4273e-7763-5ef5-aa84-3a8ed81c595e`, `4ff460d6-8119-5876-981f-603485236a43`, `4ff76a0a-fb40-55f9-98c4-b5d54115bc04`, `504852a7-76d1-5dab-bf62-1095ccba923a`, `514b6f31-5f0d-5f47-8dba-6ca4d867d09d`, `52149d2f-0ddb-5d2a-bc7a-2540f92693a5`, `5298a7cb-0007-5210-80bc-594e838a7c24`, `529a1222-41f0-57c9-b88d-a767da15df76`, `53ddcdd9-3ae9-528f-97e3-8b61a3621793`, `53e635d0-6f5c-536d-a263-c7abeb8fd869`, `54809ebb-ab94-5417-b142-8cca3bcab68c`, `5547502d-34c8-5d32-a6bd-030fd8b5c42a`, `5577dddd-35ee-564e-bd09-f08d169ef8bf`, `55863860-1633-50ef-a544-2c63a0a96f3d`, `569e64fa-faca-52ef-8385-6776d0298ecd`, `56c1b133-8a46-5aae-9257-5aa99ec9e0bb`, `575d454e-6f3d-537f-9801-c59497abc4a1`, `57670cc6-e32e-540f-8d2c-e843cba0279c`, `577d1ce5-4969-56eb-a9a4-a279de0516df`, `588c4406-57a9-5e73-90fa-8a9627d25a39`, `58a14f22-a41d-53d1-8d39-19104048f218`, `58bbd0a5-c45e-5f94-9e1e-133bb1978461`, `58ff4cb8-ea86-55f1-9ea3-0a53ec4c8b05`, `5916cbd7-082f-5423-bfae-c2210fd15581`, `594eb028-52eb-5e1e-9645-6051f23e3d67`, `59d3be91-5cb3-5131-a5fe-efbf82967090`, `59fdce50-e648-5578-9331-1324f5622943`, `5b5e5a2f-321c-5adc-b5bb-0dca7f0285b5`, `5bf2306e-ed97-5812-8fd1-0c918a5b4bad`, `5bfa16e8-62fe-535d-8d7f-4d0785fd3b85`, `5c729894-d8a6-5b69-aee5-42e548adb6ec`, `5c816d61-24f6-5fac-bb60-549553f583ee`, `5d717333-e97a-57a6-b48f-3472a21e6693`, `5e5abca5-ae72-5f06-90b5-aa4e79b0f9db`, `5f0af56f-eba5-5a48-b0c0-425dd6efdd74`, `6052baf8-b335-5bb1-848e-51d4c4e511f9`, `60585086-7f47-539e-a084-2932bdc42768`, `60ab2c03-1e22-50dc-bc20-72befc9e6ead`, `60caf43c-a633-5804-ac22-222518d55c78`, `61ff3111-8c79-5d64-879a-8551efaf5dbb`, `627e87d4-c1a5-58ff-8a3a-421cda58564d`, `6331eb47-d0f3-50fb-ba4c-a0b3c373bf8a`, `633cec35-29c8-5853-ac46-2624517790c8`, `63a9f683-bef4-5a74-b581-017decd8a497`, `63ec01ba-20a5-51c9-8a48-dea427ddcd34`, `64ae4346-44a2-598b-9499-cb1035073a96`, `65b4c439-cce8-50e9-b76c-8b4079fa2f9b`, `67208ad8-950d-5493-aca5-1fc80a58966f`, `67331538-b36c-51af-b09a-022e47b76655`, `683807fd-9586-5944-817d-48c1208b5ca2`, `68442768-f25a-5f03-ab49-89bf0ab17b54`, `68b5ceaa-4f21-5d72-9939-484e45465ec8`, `68d42d4a-4c1e-5e4d-9b2a-d491459692b7`, `695be0e5-ac56-58eb-9009-635376578326`, `69a7604f-22ea-5854-bb7e-225fc944fb22`, `6a458d08-ed59-5968-8f0a-fd1e0acfe2e0`, `6a50e4dd-0c96-5a82-8c8b-18eeadde5641`, `6a9e7a88-96f8-51ef-910e-ff02dc8bfb46`, `6aa82db1-440d-576a-8104-8c8da47e1e7c`, `6aade2b0-0aae-537c-8ee7-aabcbf881144`, `6afc56fe-53a0-5770-ae5e-b12406083f06`, `6b286a67-d7b4-5ac0-b5aa-b63b44d4b95c`, `6bcf37b8-928f-599e-a579-3d0af37f3937`, `6bd3e43e-4462-5d69-9327-02341fbc7a86`, `6c8ff180-aade-56ef-9626-483e1d45abcf`, `6cdb0431-cb6f-5241-aab9-4bf60bb8e4e7`, `6d39d0c3-3eb5-5ebc-ac9b-b4ca5a344add`, `6d3a617d-fbff-5677-b49a-8d230159a489`, `6dc1c15a-f0ac-55dd-870d-4f68b77768c9`, `6eba6a71-19d6-5f7e-b87a-450f6ab7b67b`, `6ed346df-88d0-5b88-8696-f775cf7ac67f`, `6ee7def9-4679-5ac0-a00c-abdc0d7fd0ce`, `6f0963a3-0d81-569c-a30a-9f1508f0f728`, `7023f734-487b-5a7c-86ee-3a93248f85af`, `709d9b5a-f453-5d30-9574-1876d785bf7d`, `71e2c40e-3532-5d4d-95de-4ebc5d7563ac`, `7233ea37-a43e-5708-a7a2-2c4c15388675`, `737fcccc-9623-5add-a012-57eb5bf29b0e`, `740f3756-fb12-5724-85cc-4ab75027206f`, `74b58c05-9233-5be4-a81b-2169ecb98365`, `75358f0d-fa5c-5188-a97a-b4db60a8b6c0`, `75c8e39b-8e49-587a-9ef0-34f53179762a`, `771202e7-8867-5ad6-875a-3350dbdd01e9`, `77780092-b571-5b36-be8e-4fe2bd9f0616`, `783d6c5c-bc8e-58f0-8be5-ce1c7c222d2a`, `78c194ea-8379-52f1-ac98-597ed21c3646`, `79079188-bbb8-5eec-9b8b-55c839cef8e3`, `7922d1b0-7ff6-5704-8754-adf21ebcda99`, `793bb944-e02a-5bbf-b1e4-3bc71ad9d3e4`, `7a0c314d-f069-51dd-ae8b-be207c6b918a`, `7a274bfd-166b-5971-9b0f-67d028ecc2fe`, `7a6ecf7d-5534-5811-873a-2c15c13c7735`, `7b41bc7c-7e51-5c2f-afc3-0fbc857e7594`, `7c9ace3b-6f1e-5264-9049-878ada91f52b`, `7cb2e5aa-4180-5423-b28e-72dd80d0c937`, `7dc0d4b8-a674-5737-8ae4-5f227983d3e8`, `7eb44656-01a8-565f-83eb-7889594ce852`, `7f28c6c4-2584-5145-948e-83f72e7bd117`, `80d8b492-52fe-56f8-b20e-e6d38cbb1e38`, `810904cc-b7f2-5778-ae3d-f267e5cb218b`, `8116aea2-edcf-584f-916b-5dfb3b978b69`, `8138e31d-80e8-521e-a3f0-d05f83b720cf`, `81983af2-df2b-5897-a8da-8249aa804266`, `81e49423-01b1-5fe3-b560-be32098cb5e7`, `82e89594-7238-5878-b2a4-0d008d8fd70a`, `8343d3b5-0438-533c-bff7-077c75980adc`, `83af2e45-f44a-5ac9-87ee-33759a1ce648`, `83f4ca67-7fd1-5a8f-9822-b8243897d7c7`, `84ba9a01-3d3b-5d56-853f-42926fe53bc0`, `84f6ba21-76a1-5fa4-b3cb-16b714765d3a`, `852be591-e8e1-50f2-bc62-4885041a2d27`, `856ed702-7d15-5fc7-8eac-fde71a459e5b`, `85bbfa69-bf8f-5b57-bab4-065215db2e15`, `85dfcacf-e4ca-514f-9467-1a920a4bf559`, `85ec81e9-ac1a-5c99-aa06-0d6cee9bdb74`, `87478b19-ecb2-59cd-8158-5e4591454287`, `87ab8296-09f4-5709-b4bd-6008fe963e19`, `883259d5-ad6f-560a-ae04-c0481ae28c45`, `8873406c-0c6f-5f5e-9201-c73528e8ff8d`, `89d78757-1602-5dd9-a15c-bd740c9c3b3a`, `8a8bcfdc-6cfc-5e5b-b075-d0da3c083a2b`, `8ba1c7bb-553f-51c2-a2a0-155e30dd9514`, `8bf1c782-8363-57aa-84e2-ba1b3c8abaeb`, `8bf81dc0-b29f-5682-bdf7-133a5160523f`, `8c118425-3872-57aa-b36e-1b1e2e694302`, `8c4e4a9c-0ad1-571b-932c-753ddb2fe867`, `8ca4cabd-78e1-5175-94a1-7167dd61f4cf`, `8ce165e3-a68b-5747-9a6e-183e90a94512`, `8dcd8bed-8806-57c6-813b-15c9977d3eb7`, `8e0fedf7-c5ac-5ae9-aead-35e2113ab150`, `8e2fa37d-84dc-5d36-acba-9080b6b129a9`, `8ea47f94-c561-55f6-9e56-80f8434c7fbd`, `8f38d6a3-755a-5059-a6a9-c3d3b7c41b22`, `8f60a6b1-5a99-5534-9b2a-1dad07ae1a78`, `907ea248-05ed-51d9-9e41-7faa5c189b3d`, `90af3398-a0bd-5fde-a26b-b83253cd121f`, `91183161-25c4-55ef-9824-d5a8ee4e4043`, `9155dca8-070c-5ac1-883d-bee7f22a05a1`, `91ed2937-91ae-54c5-9e55-7918f16418c8`, `922a219f-d228-5afd-b71e-59064ce0e7d0`, `92e86101-1001-510b-890b-758f761b96b4`, `941723f4-c2e9-5d16-a736-0bb16a8530ed`, `95a10eec-21dd-5a60-bd64-f3a57a898917`, `95a36620-74af-5e49-8ea2-4c76cb9ef66b`, `96674147-5a74-519b-b133-f6efba48a773`, `9716ddfe-ecb1-505e-b81f-10d6558d6bf2`, `97b16cac-0e9d-51dc-aefc-02ab3104901f`, `982ed069-8bfd-58c7-9aa9-2e944198976d`, `9a835bc6-a6b9-5a13-b0cb-a741019a3f94`, `9b305054-c194-56f8-a2e8-51ab0db8735e`, `9bb49057-43c4-57d5-9448-91532f622695`, `9c089be0-10a5-5638-a4b8-75ba1744f554`, `9c65b31d-1240-5ff3-a78a-f0ae9c978773`, `9c85f969-1b3c-5cb3-bc6e-fe56b5a04fd4`, `9c9d847e-8cf6-5b15-866c-5fab71a6de32`, `9d3e91c3-2849-53c0-8b43-3da4eb207d2f`, `9da8cf56-c337-5312-a667-c9b66a3de7ed`, `9df46de3-4c75-53b8-acc8-ac90a6ae0f3e`, `9e904cd4-d710-59bb-b7d2-ad56f72f3010`, `9f8c687d-f42f-5f7c-b2e8-30e5a91476c2`, `9f965eae-2493-5fe6-bc0b-9a555485fa99`, `a04356e5-9e5f-5bcf-8e26-c866d2a4296c`, `a0447f92-53d7-5092-930d-c0b2f25112cb`, `a0472165-3872-57df-94ac-8c4bd90fb49f`, `a06fa0c3-b45d-5bcb-b1b8-e6ffab98eddd`, `a07d7ecd-b84f-5e63-b86f-70324bf07869`, `a0dbeafb-6713-534b-8c85-e181dd19fd1d`, `a0ea8a74-ec84-524b-8c8b-7111cd2ec124`, `a14c3806-8388-5743-9531-2cb9b0c5bc08`, `a1a6e6fe-249c-5dc3-baca-515d0a5fb634`, `a22cc31a-ac8d-56c7-ac89-85c4dbb1b88b`, `a294ead7-c7ec-503b-92bf-7540f960b5d6`, `a3ba3de7-2d8c-572c-9f9d-a52a98d713fe`, `a4250384-4010-572f-8483-f61b41f0fe25`, `a4bb270d-1a8d-5dc0-be9a-c9d653b1711f`, `a53bbbf3-f898-50dc-8932-17a97e188b94`, `a541604e-2554-5af6-ae33-8120466c0595`, `a541cc5f-d284-58b9-bd31-68ede32b6aa1`, `a5520543-37a6-5cba-928c-624c395a8304`, `a5d3bc8e-741e-5459-b338-71eaa6a29b0b`, `a6446cbf-5b4b-505e-a79d-251e5fadb3ac`, `a64bfe13-1ae4-55b7-b1a5-5967f92f2aca`, `a658b4e0-54e8-593e-b158-15d838c995ec`, `a6cb5eef-f4f2-5b4b-9b5f-92dd9fa50e03`, `a713581b-446e-506a-b0c6-69440c127815`, `a7d67451-e1ba-556c-9482-241853b5a911`, `a9343a0b-7f24-569f-8ab7-a9b7d05c4fc7`, `a983b173-cda0-530b-a972-35511b61d1f3`, `aabf3cba-7c9f-56b8-ab15-5c4b17ad6d7f`, `ab19129c-05e9-56b3-a547-d089e8f765eb`, `aba9cf49-13c4-5cf1-a9d8-c3369702d2e2`, `ac38d2aa-3ec2-511b-a80c-8bcab40c3abb`, `aceead91-c7c2-51b0-bd5c-c0d7326fce06`, `acefa1fe-c17a-5738-94f6-c6533abe0549`, `ae5c9f66-2c6f-5f7a-97fa-16e4c0568b4a`, `ae95a0e8-1aae-5327-beb1-3599eb22dddf`, `aeb4d29e-2ecc-598c-bea9-a0dce6340270`, `afef338f-46f1-52e5-987d-22c706befb53`, `b006c2af-596b-5fc0-827a-ea03559727e7`, `b007acaf-7634-5032-a692-27c8859d8df2`, `b08013ee-85e6-5556-89c0-f7a7d8e740e9`, `b123eb80-aa0c-5787-8d2f-66edca8b8524`, `b13e42ad-d3dd-5f93-887d-47464da3fd3b`, `b1d5baba-73f5-5550-bcf7-0504bcfa8e72`, `b24a948a-59c5-5f47-ad41-52c2e6ae8d62`, `b2f49875-4b88-5f6c-b126-741c7e52362b`, `b3fe5757-5c06-552f-bcbd-bffe39691ae7`, `b40aaf22-3332-588d-aedd-db4edf7c0db0`, `b43c645a-bc77-5699-b5e3-29ebf92fc45e`, `b450e250-7f19-5701-b25e-09b4a779c9d3`, `b4f3eb84-e667-5dd9-a729-097d305046eb`, `b4f8b955-31bf-5c60-b406-75c1b4a1d808`, `b519321f-fa4e-55ae-9dd4-678012abf415`, `b51a3b66-a856-506d-9dab-81a2f0728ded`, `b5a6b17d-e3f5-5606-9121-bfd6286a7de8`, `b60fb601-6c1e-5f7c-a60e-241424409255`, `b62fb2bc-8064-5e97-953a-0c87a2c04ed2`, `b68b9e2c-0008-5e0b-8d16-5f112a015540`, `b6b8c82f-0f66-53ba-b0d9-d19b601c3ef2`, `b6ec8cb8-8dd2-5c01-b6d1-702b0a746661`, `b7c5faed-cbaa-5105-b6d5-3c4bc47e9423`, `b80d38aa-a26e-5d1e-9244-19ea99fb5b4e`, `b97baa17-91c1-5746-a150-c430b8c66951`, `b97f5e6f-d8a3-5c7a-8961-e828265b29f8`, `baa9c6b7-54a9-5923-aa07-a1690551abf8`, `bad87ada-fed3-5670-b702-b10e74ac34d5`, `bbc1c7d3-c4e9-5cfb-a102-74a645ecb2d2`, `bc0bb894-f6af-5e6b-b72a-00ea0eaca015`, `bc7059e8-6133-51e6-8f72-65cb02105aa3`, `bca2ff3d-2edb-512e-8ea4-ec7d06cec327`, `bf21ee6d-de0d-5661-ad30-0abfa3145696`, `bf94d798-3ff0-5177-8d84-3ec87aed0931`, `bf9580be-5a61-584a-ba55-65219b9cd3b8`, `bfbc11b8-f17a-5951-875d-1495d0ce9439`, `c1347cde-0b15-5260-b4bb-0196ab325f57`, `c1cf1313-7f51-5b12-bc5e-571b93763df9`, `c32fbf69-7e0f-598d-866a-769ab2e1cc5f`, `c44de7e9-2529-5732-99e5-c693e36053ae`, `c48db182-7854-5a40-aefe-bd8435b08bf1`, `c55390f7-e43f-5500-a2d4-255879a5cd00`, `c599d995-0a7b-5b2a-a86d-24fe0688478f`, `c5cb256c-ee87-5e79-8e70-3806ee38d22a`, `c5daa8a8-7a08-502c-8033-651adbfe6763`, `c6bee414-3bbf-52ab-ac56-9b1031397f0b`, `c6ccd0ad-2322-5ba7-8109-a8021e5248e4`, `c6db17c4-33e7-58bc-bdd2-b402f60fe2d7`, `c70adc1a-d3d0-5d72-b20a-b666fc7e6942`, `c776b390-751a-5a0c-8a2f-a23e58b835e1`, `c7ce50dc-5fea-57f2-9b06-a95864530aca`, `c91426a4-a05c-5607-85c8-a448ddfc5245`, `c9e8c3cc-b00d-5b16-9fe1-a052cffef448`, `cab0a1ab-f728-586e-85da-8ce06067d736`, `cb2a6276-0c8d-55d1-b9c1-5f96d92ed7db`, `cb344105-4e17-5fc8-b4f9-0b528313b72f`, `cbaec0c4-93a4-541a-83cc-fed9733f59aa`, `cbb9f716-945f-5e3a-ae9f-9c4f719d4899`, `cbdc4769-091b-5f1a-a7d9-5b6c260c1ba8`, `cd0ddf7f-a3cd-5128-aca3-0612f80c326d`, `cda52610-0833-5bf1-b67c-3657d945bfb3`, `cda59b3d-763d-554d-9fa1-a7882bf7ff72`, `ce77eaca-b748-5a10-b6ac-0ef94b686b9c`, `cee4bbe9-a502-5b9c-a328-a40b2eeca51a`, `cef12ce3-09e7-5ba2-9ede-08a40f872e38`, `cef464d4-2569-5849-b453-c507d8ba5a5c`, `cf6651b0-3e0f-589a-9057-92f503f259f4`, `cf8d548f-9641-52c5-8e21-e83bbc6c4268`, `d191f07b-995d-502e-a602-ba33695fd1b1`, `d1e24541-acb2-5ffa-bba0-e07db24e2fff`, `d21ae1d2-b902-5613-af2c-45c1121b0d5c`, `d227be92-e583-5d25-90f1-b243bfcec098`, `d26b1526-ac23-523c-9cc3-32ca68dce10a`, `d2f2bf83-494e-5b09-9048-83dabc479af8`, `d3ff532c-9a29-5074-a10d-26cb18564498`, `d4530bd4-39dd-5067-9f8c-4f5ad6292af0`, `d48a3b55-5514-5f9e-bd69-aea484890664`, `d6908e4a-3194-5318-a311-6608c07ee6f2`, `d70fff61-0752-55b7-8554-10b3e23a16eb`, `d82702a6-5f0f-568a-bcf7-c5fef225d818`, `d82c8103-be3f-5fdf-982f-2d42c7a313ba`, `d94a2d57-6b17-5dd6-8d57-06b39a5f1660`, `d960d98f-bd10-5479-b091-753211e7c6f3`, `da638b74-0820-5a38-a211-4bdb764a9275`, `dc012272-5c8b-5589-9d41-2d40d31e7cc2`, `dc043a76-76c9-5f4e-a917-d0fe85253a0c`, `dc220a14-2e32-51df-bf46-906a0b063050`, `dc38b91d-b564-5590-8479-ed47d5de3cb7`, `dd24dd2f-d9bc-5faf-a171-caa03c897db0`, `dde95a25-ef5c-5f73-89ed-e4d24e50ab3f`, `df213e3c-5349-56ee-90a6-9ac84c6eab51`, `e00a8f15-e5a2-5f0a-8858-2f2cc6a111bb`, `e09f8ad1-d195-5f55-9d08-7c4bfe3c29fe`, `e0c8aea2-01a1-5788-b26a-8c0cbd7cf99f`, `e0cd5cef-c294-5c4e-9127-41a69c970996`, `e1978143-3172-5ab5-9d48-4e91875c7cf7`, `e288407a-2f7c-5384-b55c-b0ae79375fc5`, `e2ab7527-d94e-58cd-8dbb-3920742c9bf9`, `e2b8e3b5-1d3f-53d9-9811-513efae4b430`, `e2e2a4f4-0733-555b-955e-b64b75513156`, `e3416581-5169-5b6b-a55f-27ebff407403`, `e456f0d1-13e1-5973-ac82-9a63d063d1cd`, `e4f9c69e-5eaf-5ff9-a394-0aa974da228e`, `e505ad4e-b2f4-5ff2-8ef7-56b38674d8bd`, `e553a8df-d69d-56a6-a6d6-49fd042942d2`, `e56f3b2a-1d6b-52e6-830c-a88334b8e890`, `e5972faf-39a7-5f85-abdc-5d283dadc4ff`, `e5a5b84b-af5b-534d-bd1c-bd3fe605d32e`, `e5a5bd04-9311-5828-9b7a-a01dbfbabb35`, `e6c507ca-4beb-5f65-b0fc-2a799ee9a748`, `e6c708ef-d92c-5fd9-ade5-67a360e52362`, `e7da2795-1a59-5651-b7b6-dd37abf45c7a`, `e9143142-e651-5455-a4c3-7a0f0593ba26`, `ea79393d-13ad-54f0-930f-75314a846bb1`, `eb7621ad-af89-5f25-a626-4ab181d0fbd5`, `ec174ef9-78d1-5b22-a276-9f279b54143f`, `ec556476-7c57-5cea-9fc0-d22f8cbb9b28`, `ed202f7e-4bdb-522e-9905-ea4f2a2333eb`, `ed7d83da-ac15-5f3d-b390-5a19129e6784`, `edb83cd0-f53f-50df-85d4-f2681649b247`, `ee213128-9448-572d-91f7-b39fa13255b5`, `ef8f3304-7dc6-5c7c-a369-798cd8860f14`, `ef9cd111-6f1f-5460-8a72-5a54646c1340`, `efee6fa7-dd14-5bb8-8dd9-08177c66409e`, `f04d8c50-d8ee-59fd-bdc0-2037bd962eb6`, `f05cb491-d248-5864-954a-2bb296afc265`, `f22d574d-39b0-5768-bc94-acc48965473d`, `f285c3df-82c4-5cbd-9be2-11d2af43051a`, `f3217d8f-c199-547c-857e-3a9c4661d894`, `f36ff76d-ee3a-5974-b93d-2b52d8ed9cd1`, `f372ddfb-f38b-50b6-9b2e-ebb9e233c352`, `f37dda58-5df9-5d13-a878-4751415da75f`, `f3b25189-b77e-5f8b-8ade-8ea2cf5cf222`, `f448f70e-9171-5884-897d-1e919519af6c`, `f4557725-971a-5c35-9460-7d56e912aacd`, `f4e1b238-3687-50ce-99aa-73d7b254d157`, `f548e5b9-7c8a-5a0e-87c0-3443a14249cc`, `f57203b4-ffac-5f88-8352-919fd5450a7c`, `f6368361-4330-5c28-8276-9d498fb5c69c`, `f6e30455-6e3c-5955-b803-a97eeebe80f3`, `f744fbe9-8dfd-5f00-b949-35714b05afa2`, `f7d7bb12-1a7d-5318-b516-ad0b895b8fb5`, `f88a55c5-4bb5-5b1d-9533-c36895316aa0`, `f8e0958d-6585-5d6f-9fd7-b40f4de7d9bf`, `fb28213f-b91c-5386-9a33-889a8cea829f`, `fbeb1393-0488-574f-bff5-efa509c5e2c9`, `fcab02d8-2d31-5af2-a667-0ecb6c9084b9`, `fee970bf-99ac-5527-82dc-83b5d9c51cd0`, `fefda859-3c6f-5ef8-a980-9e7b546af20f`, `ff82a067-2c2c-585e-84ff-76966f42fcce`, `ff96da7c-e525-5ad3-8319-906db07dbae4`

</details>

<details>
<summary>Có supporting: 15 chunk — danh sách ID để duyệt theo phạm vi</summary>

`039e356b-2dc1-5332-acca-c1249d0d3b0e`, `06b8db32-b80a-5ea7-8db3-feb5d639b1c3`, `26437b25-e891-5e16-87eb-3fe52a66565d`, `47c0f4af-9581-56b1-b9fb-07115c86e1ac`, `4ab7ea70-045d-52d4-a7a4-b5d781810627`, `5f0af56f-eba5-5a48-b0c0-425dd6efdd74`, `6052baf8-b335-5bb1-848e-51d4c4e511f9`, `6331eb47-d0f3-50fb-ba4c-a0b3c373bf8a`, `77780092-b571-5b36-be8e-4fe2bd9f0616`, `8138e31d-80e8-521e-a3f0-d05f83b720cf`, `81e49423-01b1-5fe3-b560-be32098cb5e7`, `a53bbbf3-f898-50dc-8932-17a97e188b94`, `b2f49875-4b88-5f6c-b126-741c7e52362b`, `d1e24541-acb2-5ffa-bba0-e07db24e2fff`, `da638b74-0820-5a38-a211-4bdb764a9275`

</details>

<details>
<summary>Chưa có vai trò: 129 chunk — danh sách ID để duyệt theo phạm vi</summary>

`017e8b51-5a22-52f6-a052-ddf48718e2ee`, `01fb94c4-b7b2-5693-af1e-fa037b23fdb0`, `046eb582-bce9-51a9-a830-961362d88eff`, `058ab91a-52f3-5416-825c-cf9996de06c7`, `06489648-96e8-5484-8364-910a8ed2c12f`, `07f92736-2d6c-5cce-ad13-273cb76f1bc7`, `0b0488cd-f646-5455-a23a-ee51f82323f1`, `0d0f073f-c369-5c70-865e-176ac9179db5`, `0e88b4da-e0ba-50bb-b222-32fb238bab25`, `0f7f006e-c4ce-51a1-9fe0-1362c4ba92ba`, `0f9f0493-c00f-5934-b649-999a963d7a0d`, `10566b99-80bd-5642-8cc6-a6cfbabed16e`, `127eb9d6-c12e-55cb-b3bd-4179fb0366cd`, `12d517d9-a87a-58b2-8580-1ffbd1219642`, `13e485db-2919-5082-bb35-c8b379ebdad5`, `16ee0020-d6a2-5bde-9a53-1c7b22683c3c`, `1728ff1e-eb56-5c15-bdf9-794ac607d942`, `187952f9-3147-5d85-9b39-2208a0f52432`, `1c9c3974-b367-5346-b23e-4fdff558a9a7`, `1d2b47c4-5cec-55ff-815c-399e2a7337ee`, `1f7609e5-dc6f-5ad7-b75f-2a71a9a33d38`, `2502bf7c-9773-51bc-8fb6-6a717db1a956`, `260af9ba-fb57-5eef-9b6c-1989048f5249`, `2977d326-16a5-5d6e-8a9f-120200b90642`, `2c30e70b-5f76-55a4-8de5-a61b3f1b2bd4`, `2ce2b6d0-9478-51d0-9bf5-43caf923d7f5`, `30c60dac-9794-5a77-befc-dc4a35fd8527`, `346f7db4-cc9a-5e1f-be8b-8c34898c2c4c`, `35c2e389-223e-54f1-934b-085fbe3b0852`, `396555ba-f868-5812-9b6f-96b7c86b722d`, `3afba2c9-23a1-5a6b-82b1-70e492dcd088`, `3bbe9d38-f524-5e31-8c46-783ffef4bc88`, `3e1ac371-a596-5e51-b6ec-41620cac6dea`, `41007a6e-1a4c-5be3-8a13-08b6a520f1ad`, `44a51dae-257b-5f47-afbd-4a62586084e6`, `466a0ba6-62e8-5d02-91d7-0418187a75c3`, `47534936-e4d1-5d97-896f-61ae5ac82043`, `48eec557-a6a2-5e2f-83f1-8094ce547685`, `4d5e2400-331a-563d-844c-95be14ccefa2`, `4e99a8c7-b07e-5e83-a07b-d504d585c118`, `501a9158-f82b-5857-8dd4-00bb961d6bd2`, `52360a8b-7834-5d9e-88ea-3f7c3f5c19e0`, `5283edc7-e68a-508e-a34f-fcbbf4e900af`, `53cbf9d5-9672-5194-920b-81db0b75a837`, `54c80d4f-7dbc-54bd-b5f7-e859140fd3d4`, `56176841-7c0d-51c2-be71-21e23cdac1d1`, `5aa7fb30-8e63-5c51-bc56-4f5f284a1ea8`, `5d40fcaf-34c8-5295-8399-1544e52f8f48`, `61c6c8cf-5c1a-56e6-898a-d5cab5479df4`, `61d355c2-6010-5b1a-8bb1-83fd063d37de`, `655128ad-7fe8-5766-9b26-2c1940ae5639`, `65517336-684c-5aa4-ac9c-15422cf03fbf`, `6640cbea-8ab2-5b78-a0f1-d137f389b8bb`, `68370034-aaf7-55af-8fd3-6a9d906c320e`, `68576325-91a3-55eb-8278-187ff977d120`, `698c71c8-ef55-5303-8f63-fa9faa211908`, `6a89db13-d935-547e-86c3-c4fe87e05ed0`, `6be0f796-dbe3-537a-8508-9f31413cc2a0`, `6e1aff5f-bdf3-5f15-95ca-53f2cc063888`, `6eefd99c-c0a8-5b25-937f-0dedf79fa2d3`, `736d4ead-3c5a-5b97-a830-ad0a5440b63d`, `749b5b35-538c-5da6-a471-f9f823eedee2`, `76145271-6b07-5c8e-9bfc-8ebc194a0e66`, `79c7d50b-df08-5f3b-aa63-88c3776e288d`, `7a8ffbad-c532-56b4-aaa5-8c5322c4f556`, `7bdf5bfa-89ee-5471-9f5b-87b10b535ead`, `7c091a15-dc91-5ad3-bd07-687e008d575e`, `8979e5a3-ba5b-54d9-9061-6d1a4295195a`, `8ac29c70-6afe-5c18-8f65-e58fe93cbf5a`, `8c144683-e9bf-5b65-8540-805d2bc92b9a`, `8c6662a9-18f5-5476-9eeb-3cd84867e0dc`, `8cc4cc85-57d6-5d1c-a876-14d4b783fceb`, `8d5733f1-b4cf-5187-a25b-c3ad4c84bd9c`, `8e6d92d7-2b65-5b38-ac00-9b64cd9d2364`, `8f116a64-0ebe-5c0a-9f95-bb33c9225d0f`, `91d14002-aaf8-5e7c-a946-bcb0f07cda4e`, `92af74e2-5d11-5f10-b550-69d99d9b6087`, `939129e1-05af-5a91-bfc0-09fb0451efcf`, `959fb332-5810-58ff-9d3f-702b2058c8f5`, `95ea3961-5706-5388-a1bb-394eefe947ef`, `9a796d7d-73ff-58af-b0c8-0368416890a3`, `9c58b99d-4b53-5b9b-ba50-5f287b155d8a`, `9eb890ae-abec-5ef9-8f55-779144b311ad`, `a06e5bc8-9951-502a-974f-a642caab3f23`, `a63c6877-cba3-5e5b-bcfd-b232359cc86d`, `a6e5ad55-268d-57fa-b827-74f5db83f3e5`, `a76f6331-c7a6-5002-9095-43d0004a1d61`, `a9c6d525-9721-5149-8b44-9f214cdb6d6d`, `aa679112-fea2-56fc-8361-1475ee032d38`, `abbd5919-28e9-50bc-84f6-6f9341ece7fa`, `af26a523-c6db-5deb-9eb8-5364512f8807`, `af2b6aff-443a-53ad-af64-2cf3c988c896`, `b170d92b-03f6-5504-bb6c-c25328774938`, `b1825614-c78f-5dd3-bad7-e1e1579ecdc4`, `b5cfb28f-89e8-55a9-9be3-4248d60ff396`, `b89c1580-2d8b-5235-be81-50a96752bf2e`, `b8d7395e-3f7c-56f5-b884-cf1c3ca5bd3d`, `be3d2c0e-9091-5277-838c-73401e0f7a0f`, `bed21336-bfaa-51c5-b4f0-92dc0f1aecbb`, `c1eae9a3-8a90-5986-8c2f-9bcea7bf3f2d`, `c313c2ea-2d13-5a85-8d07-3baa111fd45a`, `c3925594-9006-5ec7-a8fd-bd47d2d100a2`, `c527c2c0-e322-58ae-b582-6bb53f18f7c8`, `ce6a976e-b580-57c0-aaf0-1472669337c9`, `ce8aeb6f-e105-571f-85d6-31a81b2a4581`, `ceb80186-cae4-51fd-91dd-4357272df1b5`, `cf8e1972-db90-5d4a-a2dc-2c6331be0d2a`, `d5ea8235-4909-567e-9517-59c4afaeddf4`, `d605ed6c-9f4d-598e-b0df-b2e5721fdfa8`, `d8985f09-61ce-5aa4-92ea-44bd8a0867ae`, `db00c247-ca1f-52df-999e-9958296139f4`, `dd1cf84f-f96e-5e06-b4ae-792e78496581`, `dea9ac3a-97ca-56a9-8e68-96f8ad0ff2ba`, `dee2f70e-f93b-5844-b9ea-8881e7bfbb07`, `e11732ae-8c73-519d-955d-55f63bd57daa`, `e6a0e233-2a4d-5dcc-946e-6ff7cab63433`, `eadee151-380a-5329-8c26-056c3aead2f0`, `ed1b6c07-45b0-53f5-86c6-65f70549fac4`, `f0dc488c-ce19-5ea8-8989-1a9c6ccc1123`, `f29b6675-613b-5b69-a1f5-b4025415d4ad`, `f2b6234b-4094-5d1a-86dc-dd548a5294d6`, `f33bae5f-b9c6-5498-aa1f-b760fa3ee598`, `f394de26-af95-5046-a35d-76c6575b2a43`, `f92cb8b5-8350-5e52-aae4-3415cb138406`, `faf195d8-53f5-585d-bcff-bd43fb39dda0`, `fb406a5c-5a70-559b-b977-452aa513bdff`, `fbfa3d10-f7e3-5a0c-b30c-bb6a8f90d683`, `fc921397-6327-5f37-9fc2-333601d6c820`, `fea21cb2-fd06-5748-8a97-7850ea8cc88a`

</details>

<details>
<summary>K01 — căn cứ quyết định và ID liên quan</summary>

KU: `G3_A_01`, `g3-info-forms`, `g3-human-processing`, `g3-device-processing`, `g3-condition`

Cùng tình huống có thể nhắc thông tin và quyết định nhưng yêu cầu nhận biết dạng thông tin, xác định bộ phận xử lí và diễn đạt Nếu–thì khác nhau.

Giữ các KU thông tin/quyết định. Đã cập nhật g3-human-processing theo nguyên văn chủ nội dung; bằng chứng tình huống hát bổ sung từ SGK MVP. Hai ghi nhớ chỉ nêu bộ não giữ vai trò null vì thiếu tình huống theo objective mới.

Chunk ID áp dụng: `05679273-4297-5d44-bb56-d5ac0a00c9ff`, `068d2960-a6a7-5c49-b1d2-a4c958753f05`, `078253b6-bdfd-58bb-9f08-492bea71b9c5`, `0801a0a9-e812-5c23-975f-e885e2e2bd2a`, `08b3605f-8223-5e50-825e-910793a08d87`, `09b45c8c-acc3-5d9e-bc45-1eb7adfcdb4a`, `0d0f073f-c369-5c70-865e-176ac9179db5`, `0fa59607-b029-57fb-91d8-e26769dcd934`, `13558422-5662-5e35-810f-d824e9bd1961`, `13642f8b-221d-5f6f-afd6-7ba68e438b40`, `13e485db-2919-5082-bb35-c8b379ebdad5`, `142d0b36-6710-585b-8a79-c7d48fdeaa4e`, `1540d4b5-e04f-56e6-a6e3-5bf7e81842c1`, `16ee0020-d6a2-5bde-9a53-1c7b22683c3c`, `1e9ce2e5-b944-56c0-93fb-0f1d970594bf`, `230fabde-dd32-5f49-8436-7e617e5fe422`, `2c724d73-6e4c-538b-bdca-f4b0d9661e71`, `2ccf9570-1603-555c-985d-9453b4d6cbb3`, `35ac49e3-7a8b-5a1a-a06c-3f9e38af6511`, `35c2e389-223e-54f1-934b-085fbe3b0852`, `360e3a35-9b7b-5ebd-bc57-f8af14cb38d0`, `37215a9b-21c1-5239-a350-d3dade119b58`, `38c50144-7370-52c0-a375-c10eadd4a49d`, `3e1ac371-a596-5e51-b6ec-41620cac6dea`, `4206f9da-04e0-5853-92fd-d886cc72b618`, `44a51dae-257b-5f47-afbd-4a62586084e6`, `49b8dc5d-4215-5804-ac5f-7d548b51efd8`, `4e8dd0d3-25ca-5979-a77d-a776dd156d99`, `4ff76a0a-fb40-55f9-98c4-b5d54115bc04`, `501a9158-f82b-5857-8dd4-00bb961d6bd2`, `575d454e-6f3d-537f-9801-c59497abc4a1`, `577d1ce5-4969-56eb-a9a4-a279de0516df`, `5aa7fb30-8e63-5c51-bc56-4f5f284a1ea8`, `63a9f683-bef4-5a74-b581-017decd8a497`, `63ec01ba-20a5-51c9-8a48-dea427ddcd34`, `65b4c439-cce8-50e9-b76c-8b4079fa2f9b`, `6640cbea-8ab2-5b78-a0f1-d137f389b8bb`, `68370034-aaf7-55af-8fd3-6a9d906c320e`, `68b5ceaa-4f21-5d72-9939-484e45465ec8`, `6a89db13-d935-547e-86c3-c4fe87e05ed0`, `6d39d0c3-3eb5-5ebc-ac9b-b4ca5a344add`, `6d3a617d-fbff-5677-b49a-8d230159a489`, `6dc1c15a-f0ac-55dd-870d-4f68b77768c9`, `6eefd99c-c0a8-5b25-937f-0dedf79fa2d3`, `737fcccc-9623-5add-a012-57eb5bf29b0e`, `75358f0d-fa5c-5188-a97a-b4db60a8b6c0`, `7b41bc7c-7e51-5c2f-afc3-0fbc857e7594`, `7c091a15-dc91-5ad3-bd07-687e008d575e`, `7eb44656-01a8-565f-83eb-7889594ce852`, `81983af2-df2b-5897-a8da-8249aa804266`, `8343d3b5-0438-533c-bff7-077c75980adc`, `84ba9a01-3d3b-5d56-853f-42926fe53bc0`, `89d78757-1602-5dd9-a15c-bd740c9c3b3a`, `8ba1c7bb-553f-51c2-a2a0-155e30dd9514`, `8c118425-3872-57aa-b36e-1b1e2e694302`, `8c144683-e9bf-5b65-8540-805d2bc92b9a`, `8ce165e3-a68b-5747-9a6e-183e90a94512`, `8e6d92d7-2b65-5b38-ac00-9b64cd9d2364`, `97b16cac-0e9d-51dc-aefc-02ab3104901f`, `9c65b31d-1240-5ff3-a78a-f0ae9c978773`, `9eb890ae-abec-5ef9-8f55-779144b311ad`, `a06e5bc8-9951-502a-974f-a642caab3f23`, `a4250384-4010-572f-8483-f61b41f0fe25`, `a64bfe13-1ae4-55b7-b1a5-5967f92f2aca`, `a7d67451-e1ba-556c-9482-241853b5a911`, `a983b173-cda0-530b-a972-35511b61d1f3`, `aceead91-c7c2-51b0-bd5c-c0d7326fce06`, `b24a948a-59c5-5f47-ad41-52c2e6ae8d62`, `b4f3eb84-e667-5dd9-a729-097d305046eb`, `b4f8b955-31bf-5c60-b406-75c1b4a1d808`, `b97baa17-91c1-5746-a150-c430b8c66951`, `c48db182-7854-5a40-aefe-bd8435b08bf1`, `c527c2c0-e322-58ae-b582-6bb53f18f7c8`, `c55390f7-e43f-5500-a2d4-255879a5cd00`, `c91426a4-a05c-5607-85c8-a448ddfc5245`, `cd0ddf7f-a3cd-5128-aca3-0612f80c326d`, `cda52610-0833-5bf1-b67c-3657d945bfb3`, `ce77eaca-b748-5a10-b6ac-0ef94b686b9c`, `d48a3b55-5514-5f9e-bd69-aea484890664`, `d5ea8235-4909-567e-9517-59c4afaeddf4`, `d70fff61-0752-55b7-8554-10b3e23a16eb`, `d960d98f-bd10-5479-b091-753211e7c6f3`, `dc012272-5c8b-5589-9d41-2d40d31e7cc2`, `df213e3c-5349-56ee-90a6-9ac84c6eab51`, `e0cd5cef-c294-5c4e-9127-41a69c970996`, `e288407a-2f7c-5384-b55c-b0ae79375fc5`, `e553a8df-d69d-56a6-a6d6-49fd042942d2`, `e5972faf-39a7-5f85-abdc-5d283dadc4ff`, `e5a5bd04-9311-5828-9b7a-a01dbfbabb35`, `f22d574d-39b0-5768-bc94-acc48965473d`, `f285c3df-82c4-5cbd-9be2-11d2af43051a`, `f88a55c5-4bb5-5b1d-9533-c36895316aa0`, `faf195d8-53f5-585d-bcff-bd43fb39dda0`

</details>

<details>
<summary>K02 — căn cứ quyết định và ID liên quan</summary>

KU: `G3_A_04`, `g3-types`, `g3-io`, `g4-hardware`

Tên loại máy không tự chứng minh năng lực phân loại; chức năng loa nằm ngoài bốn bộ phận trong seed. Lớp 4 thêm bên trong/ngoại vi và lưu trữ.

Giữ nguyên objective g3-types và seed; không tự mở rộng seed để bao loa. Các chunk loa/màn hình cảm ứng tiếp tục giữ null theo chính sách thận trọng đã duyệt.

Chunk ID áp dụng: `017e8b51-5a22-52f6-a052-ddf48718e2ee`, `0b0488cd-f646-5455-a23a-ee51f82323f1`, `109266e0-2f5a-57bf-81ed-e4a8ea9122f0`, `1297332e-08fc-538e-b425-4eab6393dc21`, `190b62b1-e3b8-5e0a-a3f0-57f46156feef`, `1a65f794-e922-572d-8c41-7000908c99a7`, `1e64b9b3-00e4-5323-9ead-20c54a24ece1`, `21726f26-803c-5c48-96b2-dc3917a6955f`, `223ca946-0036-575e-a22e-a18c84ebf5c3`, `22f5a0c1-7fee-5f7a-a0a1-b7bd7fdb2e86`, `30fb9b4c-569c-5232-b617-43ced4b766dd`, `310dbfc4-c3f7-5c77-b802-0a9db368e501`, `321002eb-aba9-5e88-a0a6-8e790c6823c4`, `37d1fae3-54a9-5c87-bf5e-a9991626adaf`, `38210ac0-576d-56d1-81f8-dfc7388f755f`, `3afba2c9-23a1-5a6b-82b1-70e492dcd088`, `43dfc3f0-ef42-56b3-85c9-df993cc3e796`, `46cf3f38-b2f8-5f3a-a29d-df2abac2e18b`, `48eec557-a6a2-5e2f-83f1-8094ce547685`, `4d5e2400-331a-563d-844c-95be14ccefa2`, `4e99a8c7-b07e-5e83-a07b-d504d585c118`, `4eeb67df-0939-571b-95fe-d8488dc57051`, `53cbf9d5-9672-5194-920b-81db0b75a837`, `54c80d4f-7dbc-54bd-b5f7-e859140fd3d4`, `5e5abca5-ae72-5f06-90b5-aa4e79b0f9db`, `61ff3111-8c79-5d64-879a-8551efaf5dbb`, `655128ad-7fe8-5766-9b26-2c1940ae5639`, `698c71c8-ef55-5303-8f63-fa9faa211908`, `6afc56fe-53a0-5770-ae5e-b12406083f06`, `71e2c40e-3532-5d4d-95de-4ebc5d7563ac`, `736d4ead-3c5a-5b97-a830-ad0a5440b63d`, `793bb944-e02a-5bbf-b1e4-3bc71ad9d3e4`, `7bdf5bfa-89ee-5471-9f5b-87b10b535ead`, `8979e5a3-ba5b-54d9-9061-6d1a4295195a`, `8f60a6b1-5a99-5534-9b2a-1dad07ae1a78`, `92af74e2-5d11-5f10-b550-69d99d9b6087`, `939129e1-05af-5a91-bfc0-09fb0451efcf`, `9b305054-c194-56f8-a2e8-51ab0db8735e`, `a541cc5f-d284-58b9-bd31-68ede32b6aa1`, `a63c6877-cba3-5e5b-bcfd-b232359cc86d`, `b006c2af-596b-5fc0-827a-ea03559727e7`, `b08013ee-85e6-5556-89c0-f7a7d8e740e9`, `b123eb80-aa0c-5787-8d2f-66edca8b8524`, `b13e42ad-d3dd-5f93-887d-47464da3fd3b`, `b5a6b17d-e3f5-5606-9121-bfd6286a7de8`, `b8d7395e-3f7c-56f5-b884-cf1c3ca5bd3d`, `b97f5e6f-d8a3-5c7a-8961-e828265b29f8`, `bca2ff3d-2edb-512e-8ea4-ec7d06cec327`, `bf94d798-3ff0-5177-8d84-3ec87aed0931`, `bf9580be-5a61-584a-ba55-65219b9cd3b8`, `c1eae9a3-8a90-5986-8c2f-9bcea7bf3f2d`, `cb344105-4e17-5fc8-b4f9-0b528313b72f`, `ce6a976e-b580-57c0-aaf0-1472669337c9`, `cf6651b0-3e0f-589a-9057-92f503f259f4`, `cf8d548f-9641-52c5-8e21-e83bbc6c4268`, `d21ae1d2-b902-5613-af2c-45c1121b0d5c`, `d6908e4a-3194-5318-a311-6608c07ee6f2`, `dea9ac3a-97ca-56a9-8e68-96f8ad0ff2ba`, `e2ab7527-d94e-58cd-8dbb-3920742c9bf9`, `e6c507ca-4beb-5f65-b0fc-2a799ee9a748`, `e9143142-e651-5455-a4c3-7a0f0593ba26`, `ee213128-9448-572d-91f7-b39fa13255b5`, `f548e5b9-7c8a-5a0e-87c0-3443a14249cc`, `f744fbe9-8dfd-5f00-b949-35714b05afa2`, `f7d7bb12-1a7d-5318-b516-ad0b895b8fb5`, `f8e0958d-6585-5d6f-9fd7-b40f4de7d9bf`, `fc921397-6327-5f37-9fc2-333601d6c820`

</details>

<details>
<summary>K03 — căn cứ quyết định và ID liên quan</summary>

KU: `g3-mouse`, `g3-desktop`

Chọn/mở/di chuyển biểu tượng dùng cùng thao tác chuột nên nhiều chunk đồng ứng viên.

Đã cập nhật objective g3-desktop bằng nguyên văn đã duyệt; giữ ranh giới mục đích giao diện và cơ chế chuột. Vai trò từng liên kết vẫn chỉ là đề xuất.

Chunk ID áp dụng: `00772492-903a-56dc-bdf5-21e39444ae0d`, `01f4e3d5-2f64-54d2-8643-c82024faa7a3`, `046eb582-bce9-51a9-a830-961362d88eff`, `06b8db32-b80a-5ea7-8db3-feb5d639b1c3`, `187952f9-3147-5d85-9b39-2208a0f52432`, `1f7609e5-dc6f-5ad7-b75f-2a71a9a33d38`, `1f81e9e1-057a-59ea-a2d5-7a30e70821d8`, `209e1e7e-8b98-5b78-8052-8297acda071f`, `26437b25-e891-5e16-87eb-3fe52a66565d`, `27cc1ba3-5040-5efd-ac28-f1d76cfa8a72`, `2fef0d65-dbc1-5352-ae45-0f63bd5428bb`, `3f1d8895-bef2-5522-be24-eaf6f700103d`, `4d74a317-c9de-5f50-8b89-ced6921785b5`, `5bf2306e-ed97-5812-8fd1-0c918a5b4bad`, `5f0af56f-eba5-5a48-b0c0-425dd6efdd74`, `740f3756-fb12-5724-85cc-4ab75027206f`, `74b58c05-9233-5be4-a81b-2169ecb98365`, `77780092-b571-5b36-be8e-4fe2bd9f0616`, `783d6c5c-bc8e-58f0-8be5-ce1c7c222d2a`, `79c7d50b-df08-5f3b-aa63-88c3776e288d`, `8138e31d-80e8-521e-a3f0-d05f83b720cf`, `8e2fa37d-84dc-5d36-acba-9080b6b129a9`, `8f116a64-0ebe-5c0a-9f95-bb33c9225d0f`, `959fb332-5810-58ff-9d3f-702b2058c8f5`, `95a10eec-21dd-5a60-bd64-f3a57a898917`, `9a796d7d-73ff-58af-b0c8-0368416890a3`, `9a835bc6-a6b9-5a13-b0cb-a741019a3f94`, `9df46de3-4c75-53b8-acc8-ac90a6ae0f3e`, `b1d5baba-73f5-5550-bcf7-0504bcfa8e72`, `b2f49875-4b88-5f6c-b126-741c7e52362b`, `bed21336-bfaa-51c5-b4f0-92dc0f1aecbb`, `cef12ce3-09e7-5ba2-9ede-08a40f872e38`, `d605ed6c-9f4d-598e-b0df-b2e5721fdfa8`, `e6a0e233-2a4d-5dcc-946e-6ff7cab63433`, `ea79393d-13ad-54f0-930f-75314a846bb1`, `ed1b6c07-45b0-53f5-86c6-65f70549fac4`, `f394de26-af95-5046-a35d-76c6575b2a43`, `f3b25189-b77e-5f8b-8ade-8ea2cf5cf222`, `fcab02d8-2d31-5af2-a667-0ecb6c9084b9`

</details>

<details>
<summary>K04 — căn cứ quyết định và ID liên quan</summary>

KU: `g3-power`, `g4-care`

Có chung tình huống tắt nguồn, nhưng lớp 3 thực hiện trình tự còn lớp 4 giải thích việc đọc/ghi, phần mềm bị ngắt.

Giữ theo lớp và độ sâu giải thích. Không tạo thêm KU chỉ vì có nhiều ví dụ gây lỗi; những lời nhắc bảo vệ chung không được ép vào g3-power.

Chunk ID áp dụng: `09adca00-ac06-5b14-921b-06e0c513d54d`, `1728ff1e-eb56-5c15-bdf9-794ac607d942`, `1a2b9483-b066-5de3-85dc-7c14673598e9`, `1ac019b5-dac5-5eee-8a4e-3397954fed2b`, `1aeff74b-10b7-5899-ac6d-39d5c3d438f8`, `1e917299-6843-5ee4-991b-3133f1b3a7f2`, `1eb3d58e-21e9-587e-b613-7bcb7cc320e1`, `3661b3e9-3d21-5bd5-9125-0567d04ec44c`, `3ce8991b-e462-5363-917c-f94b0480c51e`, `4ad0832d-28e0-5d9c-8720-76d5f29bc39a`, `504852a7-76d1-5dab-bf62-1095ccba923a`, `7a274bfd-166b-5971-9b0f-67d028ecc2fe`, `7c9ace3b-6f1e-5264-9049-878ada91f52b`, `8f116a64-0ebe-5c0a-9f95-bb33c9225d0f`, `959fb332-5810-58ff-9d3f-702b2058c8f5`, `9c089be0-10a5-5638-a4b8-75ba1744f554`, `a04356e5-9e5f-5bcf-8e26-c866d2a4296c`, `a6e5ad55-268d-57fa-b827-74f5db83f3e5`, `aba9cf49-13c4-5cf1-a9d8-c3369702d2e2`, `b51a3b66-a856-506d-9dab-81a2f0728ded`, `bed21336-bfaa-51c5-b4f0-92dc0f1aecbb`, `c599d995-0a7b-5b2a-a86d-24fe0688478f`, `c70adc1a-d3d0-5d72-b20a-b666fc7e6942`, `c9e8c3cc-b00d-5b16-9fe1-a052cffef448`, `d605ed6c-9f4d-598e-b0df-b2e5721fdfa8`, `d94a2d57-6b17-5dd6-8d57-06b39a5f1660`, `dc38b91d-b564-5590-8479-ed47d5de3cb7`, `e6a0e233-2a4d-5dcc-946e-6ff7cab63433`, `ed202f7e-4bdb-522e-9905-ea4f2a2333eb`, `f05cb491-d248-5864-954a-2bb296afc265`, `f4557725-971a-5c35-9460-7d56e912aacd`, `f6368361-4330-5c28-8276-9d498fb5c69c`, `ff82a067-2c2c-585e-84ff-76966f42fcce`

</details>

<details>
<summary>K05 — căn cứ quyết định và ID liên quan</summary>

KU: `g3-health`, `g3-electric`

Cùng bài sử dụng máy tính an toàn nhưng tư thế/nghỉ và nguy cơ điện là hai mục tiêu độc lập.

Giữ hai KU; không chọn primary cho các bảng/tóm tắt cân bằng cả hai. Không gộp thành KU an toàn bao trùm.

Chunk ID áp dụng: `00afa08a-d649-5564-b0d3-50151f23bfcf`, `091f45de-cb8a-5625-b56e-cc8c375b21f5`, `12d517d9-a87a-58b2-8580-1ffbd1219642`, `2419732c-d5bb-5362-abff-e516e45ea442`, `314ce625-681c-534f-9ef4-f8021f58bd8b`, `387eebe3-caf4-59ec-a2e2-d342b73b6c64`, `3bbe9d38-f524-5e31-8c46-783ffef4bc88`, `466a0ba6-62e8-5d02-91d7-0418187a75c3`, `49751ce2-96bd-55a6-a2da-1a84c8afbb99`, `4e4ae7ca-9702-5ac0-acfe-49b3a03e5479`, `5916cbd7-082f-5423-bfae-c2210fd15581`, `60585086-7f47-539e-a084-2932bdc42768`, `60caf43c-a633-5804-ac22-222518d55c78`, `6a458d08-ed59-5968-8f0a-fd1e0acfe2e0`, `6e1aff5f-bdf3-5f15-95ca-53f2cc063888`, `6ed346df-88d0-5b88-8696-f775cf7ac67f`, `7023f734-487b-5a7c-86ee-3a93248f85af`, `8bf81dc0-b29f-5682-bdf7-133a5160523f`, `90af3398-a0bd-5fde-a26b-b83253cd121f`, `91183161-25c4-55ef-9824-d5a8ee4e4043`, `92e86101-1001-510b-890b-758f761b96b4`, `a294ead7-c7ec-503b-92bf-7540f960b5d6`, `aa679112-fea2-56fc-8361-1475ee032d38`, `c32fbf69-7e0f-598d-866a-769ab2e1cc5f`, `c5daa8a8-7a08-502c-8033-651adbfe6763`, `c7ce50dc-5fea-57f2-9b06-a95864530aca`, `cbb9f716-945f-5e3a-ae9f-9c4f719d4899`, `d8985f09-61ce-5aa4-92ea-44bd8a0867ae`, `e4f9c69e-5eaf-5ff9-a394-0aa974da228e`, `ec174ef9-78d1-5b22-a276-9f279b54143f`, `f2b6234b-4094-5d1a-86dc-dd548a5294d6`, `f37dda58-5df9-5d13-a878-4751415da75f`, `fbeb1393-0488-574f-bff5-efa509c5e2c9`

</details>

<details>
<summary>K06 — căn cứ quyết định và ID liên quan</summary>

KU: `g3-keyboard`, `g3-typing`, `g3-typing-app`, `g4-number-keys`, `g4-fluency`

Nhận diện hàng phím, phân công ngón và vận hành phần mềm luyện gõ dễ bị gộp. Một số câu lớp 4 chỉ ôn hàng cơ sở, không khó hơn lớp 3.

Giữ nguyên objective g4-fluency theo quyết định; không áp dụng định nghĩa thu hẹp cũ. Phân biệt nhận diện phím, phân công ngón và luyện phần mềm; một số câu lớp 4 là ôn tập.

Chunk ID áp dụng: `00defde4-dcea-592e-981a-3251f0d45ad9`, `01434112-00e2-5d0a-8d8d-4b317de97370`, `01e9c890-3aa6-515d-be49-0bab075695de`, `035dc315-275c-520c-9919-1ca4c404cc9a`, `05169fe7-c751-574b-8c5b-66cea50baadf`, `07f92736-2d6c-5cce-ad13-273cb76f1bc7`, `0c5e591a-5abc-5fe5-b1aa-89b4db5bdb3b`, `0d9493b9-0967-512b-baeb-4c201387e367`, `10566b99-80bd-5642-8cc6-a6cfbabed16e`, `134f3b09-ca7d-5cd4-813b-4d20b6772405`, `1433dc26-f3bb-54e1-b88a-6b4cf40a0bd0`, `16d8e659-97e1-5294-a24c-ec133e5464a0`, `1d1e2e62-04dd-55a1-bb30-097e5bc7239c`, `23590af4-8ef4-56f2-a452-54f399657805`, `26022bdd-a849-5f02-b27e-cab284c65acc`, `262e41b5-82aa-5b7c-bb5e-eb287a47f19d`, `2788a89f-0ad2-5cbe-b419-0471ba57861b`, `27dd0889-6470-5e97-b9ac-64829ac7bc4c`, `28bdb5ac-a868-55da-9534-6b7d5302eaec`, `2b9dc52a-ff06-55a8-af3e-bc4e59a6fa45`, `2bc546f8-cb35-59a5-a550-1de66903280b`, `2fbcd34c-b9bd-52d2-a2c0-7b7e048b9626`, `30c60dac-9794-5a77-befc-dc4a35fd8527`, `3413bbed-93a7-5bde-b311-6231953b239c`, `346f7db4-cc9a-5e1f-be8b-8c34898c2c4c`, `43d4ee83-c617-5566-a56f-751a998c61e5`, `45c62d32-219b-5f1a-9f71-15e9f3bd372c`, `47534936-e4d1-5d97-896f-61ae5ac82043`, `4a46845d-f222-5dda-a190-68e1d43a9e9c`, `4ff460d6-8119-5876-981f-603485236a43`, `52149d2f-0ddb-5d2a-bc7a-2540f92693a5`, `58bbd0a5-c45e-5f94-9e1e-133bb1978461`, `594eb028-52eb-5e1e-9645-6051f23e3d67`, `59fdce50-e648-5578-9331-1324f5622943`, `61d355c2-6010-5b1a-8bb1-83fd063d37de`, `65517336-684c-5aa4-ac9c-15422cf03fbf`, `67208ad8-950d-5493-aca5-1fc80a58966f`, `683807fd-9586-5944-817d-48c1208b5ca2`, `68442768-f25a-5f03-ab49-89bf0ab17b54`, `6a9e7a88-96f8-51ef-910e-ff02dc8bfb46`, `6aade2b0-0aae-537c-8ee7-aabcbf881144`, `6b286a67-d7b4-5ac0-b5aa-b63b44d4b95c`, `6bcf37b8-928f-599e-a579-3d0af37f3937`, `6cdb0431-cb6f-5241-aab9-4bf60bb8e4e7`, `6f0963a3-0d81-569c-a30a-9f1508f0f728`, `7233ea37-a43e-5708-a7a2-2c4c15388675`, `76145271-6b07-5c8e-9bfc-8ebc194a0e66`, `78c194ea-8379-52f1-ac98-597ed21c3646`, `7dc0d4b8-a674-5737-8ae4-5f227983d3e8`, `7f28c6c4-2584-5145-948e-83f72e7bd117`, `810904cc-b7f2-5778-ae3d-f267e5cb218b`, `81e49423-01b1-5fe3-b560-be32098cb5e7`, `82e89594-7238-5878-b2a4-0d008d8fd70a`, `856ed702-7d15-5fc7-8eac-fde71a459e5b`, `85bbfa69-bf8f-5b57-bab4-065215db2e15`, `8a8bcfdc-6cfc-5e5b-b075-d0da3c083a2b`, `8ac29c70-6afe-5c18-8f65-e58fe93cbf5a`, `8bf1c782-8363-57aa-84e2-ba1b3c8abaeb`, `8c4e4a9c-0ad1-571b-932c-753ddb2fe867`, `8c6662a9-18f5-5476-9eeb-3cd84867e0dc`, `8dcd8bed-8806-57c6-813b-15c9977d3eb7`, `9155dca8-070c-5ac1-883d-bee7f22a05a1`, `91d14002-aaf8-5e7c-a946-bcb0f07cda4e`, `91ed2937-91ae-54c5-9e55-7918f16418c8`, `922a219f-d228-5afd-b71e-59064ce0e7d0`, `95ea3961-5706-5388-a1bb-394eefe947ef`, `96674147-5a74-519b-b133-f6efba48a773`, `9c58b99d-4b53-5b9b-ba50-5f287b155d8a`, `a06fa0c3-b45d-5bcb-b1b8-e6ffab98eddd`, `a14c3806-8388-5743-9531-2cb9b0c5bc08`, `a9343a0b-7f24-569f-8ab7-a9b7d05c4fc7`, `aabf3cba-7c9f-56b8-ab15-5c4b17ad6d7f`, `ac38d2aa-3ec2-511b-a80c-8bcab40c3abb`, `ae5c9f66-2c6f-5f7a-97fa-16e4c0568b4a`, `ae95a0e8-1aae-5327-beb1-3599eb22dddf`, `b170d92b-03f6-5504-bb6c-c25328774938`, `b1825614-c78f-5dd3-bad7-e1e1579ecdc4`, `b3fe5757-5c06-552f-bcbd-bffe39691ae7`, `b519321f-fa4e-55ae-9dd4-678012abf415`, `cab0a1ab-f728-586e-85da-8ce06067d736`, `ceb80186-cae4-51fd-91dd-4357272df1b5`, `d227be92-e583-5d25-90f1-b243bfcec098`, `d2f2bf83-494e-5b09-9048-83dabc479af8`, `d3ff532c-9a29-5074-a10d-26cb18564498`, `d4530bd4-39dd-5067-9f8c-4f5ad6292af0`, `db00c247-ca1f-52df-999e-9958296139f4`, `dc043a76-76c9-5f4e-a917-d0fe85253a0c`, `e00a8f15-e5a2-5f0a-8858-2f2cc6a111bb`, `e1978143-3172-5ab5-9d48-4e91875c7cf7`, `e56f3b2a-1d6b-52e6-830c-a88334b8e890`, `eb7621ad-af89-5f25-a626-4ab181d0fbd5`, `ec556476-7c57-5cea-9fc0-d22f8cbb9b28`, `edb83cd0-f53f-50df-85d4-f2681649b247`, `f36ff76d-ee3a-5974-b93d-2b52d8ed9cd1`, `fb406a5c-5a70-559b-b977-452aa513bdff`, `fbfa3d10-f7e3-5a0c-b30c-bb6a8f90d683`, `fea21cb2-fd06-5748-8a97-7850ea8cc88a`

</details>

<details>
<summary>K07 — căn cứ quyết định và ID liên quan</summary>

KU: `G3_F_01`, `g3-slides`, `g3-task`, `g5-sequence`

g3-slides chỉ có một ví dụ thứ tự mở–nhập–lưu–trình chiếu ở B12; có nguy cơ chia nhỏ ví dụ thành một mục tiêu phần mềm không cần thiết.

Đã hủy phương án gộp. Giữ g3-slides riêng với objective hiện tại; không chuyển chunk sang G3_F_01. Ví dụ mở/nhập/lưu/F5 được đọc riêng để đề xuất primary, chưa phê duyệt mapping.

Chunk ID áp dụng: `039e356b-2dc1-5332-acca-c1249d0d3b0e`, `0635aadd-938d-5fe8-bfa5-b1afea7eb8e9`, `06489648-96e8-5484-8364-910a8ed2c12f`, `0959446e-ca20-5cc2-a925-90212229da21`, `096014d8-1b73-5e71-aa97-76d2673d1339`, `0be5cb61-0397-5a76-85ec-345d210aa85b`, `115a0e7c-8685-54ec-a48e-6a8b1a764ce4`, `19689101-520d-5710-a039-94cdaf31fa5a`, `36fa4414-d987-575b-864e-cf36d64f6a93`, `3bebd182-5a8e-5849-aa20-2a35ba7fc1ae`, `3ccba38d-aba2-58cb-a5c3-1bcecb34fb3f`, `47c0f4af-9581-56b1-b9fb-07115c86e1ac`, `4adae84f-25c8-518b-836b-638fbb496297`, `57670cc6-e32e-540f-8d2c-e843cba0279c`, `58a14f22-a41d-53d1-8d39-19104048f218`, `5c816d61-24f6-5fac-bb60-549553f583ee`, `6a50e4dd-0c96-5a82-8c8b-18eeadde5641`, `749b5b35-538c-5da6-a471-f9f823eedee2`, `7922d1b0-7ff6-5704-8754-adf21ebcda99`, `7cb2e5aa-4180-5423-b28e-72dd80d0c937`, `852be591-e8e1-50f2-bc62-4885041a2d27`, `85dfcacf-e4ca-514f-9467-1a920a4bf559`, `9716ddfe-ecb1-505e-b81f-10d6558d6bf2`, `a53bbbf3-f898-50dc-8932-17a97e188b94`, `a76f6331-c7a6-5002-9095-43d0004a1d61`, `aeb4d29e-2ecc-598c-bea9-a0dce6340270`, `b5cfb28f-89e8-55a9-9be3-4248d60ff396`, `c3925594-9006-5ec7-a8fd-bd47d2d100a2`, `c6ccd0ad-2322-5ba7-8109-a8021e5248e4`, `cf8e1972-db90-5d4a-a2dc-2c6331be0d2a`, `d1e24541-acb2-5ffa-bba0-e07db24e2fff`, `da638b74-0820-5a38-a211-4bdb764a9275`, `e11732ae-8c73-519d-955d-55f63bd57daa`, `e3416581-5169-5b6b-a55f-27ebff407403`, `efee6fa7-dd14-5bb8-8dd9-08177c66409e`, `f4e1b238-3687-50ce-99aa-73d7b254d157`, `fefda859-3c6f-5ef8-a980-9e7b546af20f`

</details>

<details>
<summary>K08 — căn cứ quyết định và ID liên quan</summary>

KU: `g3-internet`, `g4-web-info`, `g4-search`, `g5-website`

Mục tiêu g3-internet có cả nhận biết kho thông tin và thao tác truy cập; dễ kéo sang máy tìm kiếm và cấu trúc website.

Giữ nguyên objective g3-internet; không áp dụng đề xuất chỉnh cũ. Giữ khác biệt Internet lớp 3, tìm kiếm lớp 4 và website lớp 5.

Chunk ID áp dụng: `00c9ea1a-4d5c-58f8-a142-5ac7b9b7f600`, `039e356b-2dc1-5332-acca-c1249d0d3b0e`, `03ca7ce6-7cfe-5559-a024-20f3dcda84c9`, `06eb36bd-3e12-5e96-879f-4cee0dd355db`, `0d8adb8b-1615-5792-8525-3577ba669a6f`, `17d998d0-7235-51bf-8ff5-0040e72ce5ad`, `1a5f8c25-5500-5303-ac29-b03ac342049d`, `1b5d0bc8-a34e-5b23-a270-795e497954ee`, `278cd43c-c270-5224-9ae1-797199edbdbc`, `280b7ba5-d525-55c0-857a-67904beb0def`, `2883cba2-2fcc-5c93-9613-48025cf42062`, `3380b3c3-a622-598d-916a-5a452c46fe69`, `37e6db26-b038-57a5-9441-177abe3ba91a`, `38754262-1202-5132-95df-8eb78557ce04`, `3de00102-70fd-5d50-b93f-8a5492af59d7`, `405c428e-58be-5927-9c6c-867b51d4d004`, `428f54cb-dd08-5a74-9afe-639772a8f242`, `49df1b13-c7ae-5fb1-bf28-b39306e1f716`, `4f1daff5-477a-54a8-844b-cd3615dffeb0`, `56176841-7c0d-51c2-be71-21e23cdac1d1`, `56c1b133-8a46-5aae-9257-5aa99ec9e0bb`, `59d3be91-5cb3-5131-a5fe-efbf82967090`, `5d40fcaf-34c8-5295-8399-1544e52f8f48`, `60ab2c03-1e22-50dc-bc20-72befc9e6ead`, `7a0c314d-f069-51dd-ae8b-be207c6b918a`, `8116aea2-edcf-584f-916b-5dfb3b978b69`, `84f6ba21-76a1-5fa4-b3cb-16b714765d3a`, `85ec81e9-ac1a-5c99-aa06-0d6cee9bdb74`, `8cc4cc85-57d6-5d1c-a876-14d4b783fceb`, `8e0fedf7-c5ac-5ae9-aead-35e2113ab150`, `9d3e91c3-2849-53c0-8b43-3da4eb207d2f`, `a1a6e6fe-249c-5dc3-baca-515d0a5fb634`, `a5d3bc8e-741e-5459-b338-71eaa6a29b0b`, `ab19129c-05e9-56b3-a547-d089e8f765eb`, `afef338f-46f1-52e5-987d-22c706befb53`, `b40aaf22-3332-588d-aedd-db4edf7c0db0`, `b60fb601-6c1e-5f7c-a60e-241424409255`, `c6bee414-3bbf-52ab-ac56-9b1031397f0b`, `cbaec0c4-93a4-541a-83cc-fed9733f59aa`, `cda59b3d-763d-554d-9fa1-a7882bf7ff72`, `ce8aeb6f-e105-571f-85d6-31a81b2a4581`, `d26b1526-ac23-523c-9cc3-32ca68dce10a`, `d82c8103-be3f-5fdf-982f-2d42c7a313ba`, `dd24dd2f-d9bc-5faf-a171-caa03c897db0`, `e2b8e3b5-1d3f-53d9-9811-513efae4b430`, `e2e2a4f4-0733-555b-955e-b64b75513156`, `e456f0d1-13e1-5973-ac82-9a63d063d1cd`, `e505ad4e-b2f4-5ff2-8ef7-56b38674d8bd`, `ef8f3304-7dc6-5c7c-a369-798cd8860f14`, `f92cb8b5-8350-5e52-aae4-3415cb138406`

</details>

<details>
<summary>K09 — căn cứ quyết định và ID liên quan</summary>

KU: `g3-web-safe`, `g4-web-safe`, `g4-care`

Cùng nhắc trang xấu/virus nhưng lớp 3 chọn nội dung và nhờ người lớn, lớp 4 liên hệ nguy cơ đến bản thân, gia đình, thiết bị.

Giữ g3-web-safe/g4-web-safe theo yêu cầu lớp; g4-care chỉ xét hậu quả vận hành máy. Không sao chép danh mục nguy cơ cho toàn bộ các KU.

Chunk ID áp dụng: `01fb94c4-b7b2-5693-af1e-fa037b23fdb0`, `53ddcdd9-3ae9-528f-97e3-8b61a3621793`, `53e635d0-6f5c-536d-a263-c7abeb8fd869`, `56176841-7c0d-51c2-be71-21e23cdac1d1`, `5c729894-d8a6-5b69-aee5-42e548adb6ec`, `6ee7def9-4679-5ac0-a00c-abdc0d7fd0ce`, `83af2e45-f44a-5ac9-87ee-33759a1ce648`, `8cc4cc85-57d6-5d1c-a876-14d4b783fceb`, `982ed069-8bfd-58c7-9aa9-2e944198976d`, `b43c645a-bc77-5699-b5e3-29ebf92fc45e`, `b7c5faed-cbaa-5105-b6d5-3c4bc47e9423`, `bad87ada-fed3-5670-b702-b10e74ac34d5`, `c599d995-0a7b-5b2a-a86d-24fe0688478f`, `c5cb256c-ee87-5e79-8e70-3806ee38d22a`, `c70adc1a-d3d0-5d72-b20a-b666fc7e6942`, `dc38b91d-b564-5590-8479-ed47d5de3cb7`, `e7da2795-1a59-5651-b7b6-dd37abf45c7a`, `f372ddfb-f38b-50b6-9b2e-ebb9e233c352`

</details>

<details>
<summary>K10 — căn cứ quyết định và ID liên quan</summary>

KU: `g3-classify`, `g3-files`, `g3-folder-ops`, `g4-file-ops`, `g5-organize`, `g5-file-search`

g5-organize ôm thêm sao chép/xoá/di chuyển trong khi anchor hiện tại chủ yếu tạo và tổ chức cây; View trong g5-file-search là một kỹ năng phụ khác.

Giữ g5-organize ở mức dự thảo và giữ nguyên g5-file-search. Bốn lệnh New folder/Move to/Copy to/Delete chưa đủ căn cứ cho toàn bộ chunk lớp 5; giữ null, không tạo KU thay thế.

Chunk ID áp dụng: `03104267-0fe9-5163-8687-54e1b571cef4`, `0bdf981e-0de4-5bf5-a8df-7a8fc166f758`, `118067e8-dd3d-585a-831a-a1b18be160a1`, `123400a1-2730-55f0-8250-3717fa927e44`, `1309cdaf-d3e9-5b0b-a364-f9f8fee72329`, `20f77986-39ba-53a5-83ad-d6383d693276`, `298f3c7b-8d9a-58d9-ab8f-c22be6c3fd78`, `2ce2b6d0-9478-51d0-9bf5-43caf923d7f5`, `33e46f04-9d79-5109-b37c-0efb5626721d`, `396555ba-f868-5812-9b6f-96b7c86b722d`, `430b6774-9655-5dc1-a3d1-d08484a9583d`, `43a8e732-2cdc-550e-8d01-3fe2995b5bdb`, `4fe4273e-7763-5ef5-aa84-3a8ed81c595e`, `5298a7cb-0007-5210-80bc-594e838a7c24`, `5547502d-34c8-5d32-a6bd-030fd8b5c42a`, `5577dddd-35ee-564e-bd09-f08d169ef8bf`, `58ff4cb8-ea86-55f1-9ea3-0a53ec4c8b05`, `5b5e5a2f-321c-5adc-b5bb-0dca7f0285b5`, `5bfa16e8-62fe-535d-8d7f-4d0785fd3b85`, `5d717333-e97a-57a6-b48f-3472a21e6693`, `627e87d4-c1a5-58ff-8a3a-421cda58564d`, `695be0e5-ac56-58eb-9009-635376578326`, `6bd3e43e-4462-5d69-9327-02341fbc7a86`, `6c8ff180-aade-56ef-9626-483e1d45abcf`, `709d9b5a-f453-5d30-9574-1876d785bf7d`, `771202e7-8867-5ad6-875a-3350dbdd01e9`, `7a6ecf7d-5534-5811-873a-2c15c13c7735`, `7a8ffbad-c532-56b4-aaa5-8c5322c4f556`, `80d8b492-52fe-56f8-b20e-e6d38cbb1e38`, `8ca4cabd-78e1-5175-94a1-7167dd61f4cf`, `9c9d847e-8cf6-5b15-866c-5fab71a6de32`, `9da8cf56-c337-5312-a667-c9b66a3de7ed`, `a0472165-3872-57df-94ac-8c4bd90fb49f`, `a22cc31a-ac8d-56c7-ac89-85c4dbb1b88b`, `a6cb5eef-f4f2-5b4b-9b5f-92dd9fa50e03`, `acefa1fe-c17a-5738-94f6-c6533abe0549`, `af2b6aff-443a-53ad-af64-2cf3c988c896`, `b6b8c82f-0f66-53ba-b0d9-d19b601c3ef2`, `b80d38aa-a26e-5d1e-9244-19ea99fb5b4e`, `dc220a14-2e32-51df-bf46-906a0b063050`, `dee2f70e-f93b-5844-b9ea-8881e7bfbb07`, `f04d8c50-d8ee-59fd-bdc0-2037bd962eb6`, `f57203b4-ffac-5f88-8352-919fd5450a7c`, `f6e30455-6e3c-5955-b803-a97eeebe80f3`

</details>

<details>
<summary>K11 — căn cứ quyết định và ID liên quan</summary>

KU: `g3-personal`, `g3-protect`, `g5-privacy`

Nhận diện thông tin cá nhân không đồng nghĩa biết bảo vệ; lớp 5 còn yêu cầu tôn trọng dữ liệu của người khác.

Giữ ba KU. g3-personal dừng ở nhận biết/lưu trao đổi như ví dụ; g3-protect là ứng xử bảo vệ bản thân; g5-privacy là quyền truy cập/chia sẻ với sự cho phép của chủ thông tin.

Chunk ID áp dụng: `0a9e7d79-58dd-5a1e-9b92-b305b1af1ee7`, `0c3a83cb-d0fb-54c4-b83f-80c4cf4e58e5`, `0f7f006e-c4ce-51a1-9fe0-1362c4ba92ba`, `161fb2c3-c420-53ea-b36f-1d40d6a76315`, `1f3d07e8-d359-5f20-a2ef-6eb06d4f6d6f`, `46479eaa-984d-5e67-9384-4c692e0f3783`, `52360a8b-7834-5d9e-88ea-3f7c3f5c19e0`, `83f4ca67-7fd1-5a8f-9822-b8243897d7c7`, `87ab8296-09f4-5709-b4bd-6008fe963e19`, `8873406c-0c6f-5f5e-9201-c73528e8ff8d`, `bbc1c7d3-c4e9-5cfb-a102-74a645ecb2d2`, `c6db17c4-33e7-58bc-bdd2-b402f60fe2d7`, `c776b390-751a-5a0c-8a2f-a23e58b835e1`, `e09f8ad1-d195-5f55-9d08-7c4bfe3c29fe`, `eadee151-380a-5329-8c26-056c3aead2f0`

</details>

<details>
<summary>K12 — căn cứ quyết định và ID liên quan</summary>

KU: `g4-permission`, `g5-copyright`, `g5-privacy`

Có chung sự cho phép nhưng đối tượng phần mềm, tác phẩm và dữ liệu riêng tư khác nhau; câu D-B1-3 lớp 5 gồm nhiều mục tiêu ngang nhau.

Giữ ba phạm vi; g4-permission theo ví dụ phần mềm SGK, g5-copyright theo tình huống dùng/sao chép/chỉnh tác phẩm, g5-privacy theo dữ liệu riêng. Không chọn primary cho D-B1-3 chỉ theo số tiểu mục.

Chunk ID áp dụng: `09ded4da-892d-594e-983d-5a3e2bcb9eb2`, `0ba50d24-4ee8-5824-bca7-8ca7d4112d04`, `0e88b4da-e0ba-50bb-b222-32fb238bab25`, `0f7f006e-c4ce-51a1-9fe0-1362c4ba92ba`, `14933981-1c30-55e3-ba81-d203bafeec04`, `18818a30-2526-539a-9ef4-a0b05e2e00b5`, `294e8d3c-d060-5f17-9402-8932d60c4b55`, `55863860-1633-50ef-a544-2c63a0a96f3d`, `68d42d4a-4c1e-5e4d-9b2a-d491459692b7`, `95a36620-74af-5e49-8ea2-4c76cb9ef66b`, `9bb49057-43c4-57d5-9448-91532f622695`, `9e904cd4-d710-59bb-b7d2-ad56f72f3010`, `a6446cbf-5b4b-505e-a79d-251e5fadb3ac`, `c776b390-751a-5a0c-8a2f-a23e58b835e1`, `d82702a6-5f0f-568a-bcf7-c5fef225d818`, `eadee151-380a-5329-8c26-056c3aead2f0`, `f3217d8f-c199-547c-857e-3a9c4661d894`

</details>

<details>
<summary>K13 — căn cứ quyết định và ID liên quan</summary>

KU: `g4-slides`, `g4-slide-format`, `g4-slide-save`, `g4-transition`

Tạo trang là một quy trình nhiều thao tác; lưu đôi khi là yêu cầu phụ, nhưng có câu riêng hỏi quy trình lưu. Caps Lock không phải lệnh Font.

Đã thay objective g4-slides theo nguyên văn được duyệt; lưu, định dạng và hiệu ứng vẫn là mục tiêu riêng. Hai câu tạo trang có yêu cầu lưu giữ supporting cho KU lưu. Không dùng Font để lấp khoảng trống Caps Lock/Shift.

Chunk ID áp dụng: `058ab91a-52f3-5416-825c-cf9996de06c7`, `18447295-8c6d-5170-be3b-b974b6362760`, `1d2b47c4-5cec-55ff-815c-399e2a7337ee`, `2bcbfbf6-d3d0-553d-8927-8a49623e8042`, `30b19561-1287-5dcc-8237-36fa25354962`, `3dec3a58-c9a5-5e94-bc04-558460bdc7f5`, `42a5a4a1-cee9-529e-9841-e3d59c2e315d`, `4ab7ea70-045d-52d4-a7a4-b5d781810627`, `5283edc7-e68a-508e-a34f-fcbbf4e900af`, `588c4406-57a9-5e73-90fa-8a9627d25a39`, `6052baf8-b335-5bb1-848e-51d4c4e511f9`, `6331eb47-d0f3-50fb-ba4c-a0b3c373bf8a`, `64ae4346-44a2-598b-9499-cb1035073a96`, `69a7604f-22ea-5854-bb7e-225fc944fb22`, `79079188-bbb8-5eec-9b8b-55c839cef8e3`, `87478b19-ecb2-59cd-8158-5e4591454287`, `883259d5-ad6f-560a-ae04-c0481ae28c45`, `a0447f92-53d7-5092-930d-c0b2f25112cb`, `a0dbeafb-6713-534b-8c85-e181dd19fd1d`, `a541604e-2554-5af6-ae33-8120466c0595`, `a658b4e0-54e8-593e-b158-15d838c995ec`, `b62fb2bc-8064-5e97-953a-0c87a2c04ed2`, `baa9c6b7-54a9-5923-aa07-a1690551abf8`, `bc0bb894-f6af-5e6b-b72a-00ea0eaca015`, `dd1cf84f-f96e-5e06-b4ae-792e78496581`, `dde95a25-ef5c-5f73-89ed-e4d24e50ab3f`, `f29b6675-613b-5b69-a1f5-b4025415d4ad`, `f33bae5f-b9c6-5498-aa1f-b760fa3ee598`, `ff96da7c-e525-5ad3-8319-906db07dbae4`

</details>

<details>
<summary>K14 — căn cứ quyết định và ID liên quan</summary>

KU: `g3-benefits`, `g4-software`, `g5-software`, `g5-product`

g5-product đang lặp phần chọn phần mềm của g5-software; các ví dụ lợi ích lớp 5 có phần ôn lớp 3.

Giữ nguyên objective g5-software và g5-product theo quyết định; hủy các đề xuất chỉnh cũ. Khác biệt chọn công cụ/tạo sản phẩm vẫn cần xét ở từng chunk; không mặc định lớp 5 luôn khó hơn lớp 3.

Chunk ID áp dụng: `127eb9d6-c12e-55cb-b3bd-4179fb0366cd`, `207a6929-239c-5ae1-a700-9b1e72be8053`, `21edf344-c2e3-5a06-b778-71397969f3f3`, `260af9ba-fb57-5eef-9b6c-1989048f5249`, `2c30e70b-5f76-55a4-8de5-a61b3f1b2bd4`, `339af555-8910-532c-a8e4-d9fa31babbb8`, `381bb59d-1fcc-5b64-9138-927d7671403a`, `3da838d0-8dd8-571a-8095-4c01cc75c767`, `3e6db09d-0dba-53a3-8c08-f03582c628ca`, `54809ebb-ab94-5417-b142-8cca3bcab68c`, `6eba6a71-19d6-5f7e-b87a-450f6ab7b67b`, `75c8e39b-8e49-587a-9ef0-34f53179762a`, `941723f4-c2e9-5d16-a736-0bb16a8530ed`, `9f965eae-2493-5fe6-bc0b-9a555485fa99`, `a4bb270d-1a8d-5dc0-be9a-c9d653b1711f`, `a5520543-37a6-5cba-928c-624c395a8304`, `b6ec8cb8-8dd2-5c01-b6d1-702b0a746661`, `bc7059e8-6133-51e6-8f72-65cb02105aa3`, `bf21ee6d-de0d-5661-ad30-0abfa3145696`, `c1cf1313-7f51-5b12-bc5e-571b93763df9`, `cb2a6276-0c8d-55d1-b9c1-5f96d92ed7db`, `cbdc4769-091b-5f1a-a7d9-5b6c260c1ba8`, `fb28213f-b91c-5386-9a33-889a8cea829f`

</details>

<details>
<summary>K15 — căn cứ quyết định và ID liên quan</summary>

KU: `g3-task`, `g5-info-task`, `g5-share`

Mục tiêu nhiệm vụ/thông tin/hợp tác giao nhau nhưng không cùng động từ nhận thức.

Giữ nguyên objective g5-info-task; không áp dụng bản chỉnh cũ. Tiếp tục phân biệt yêu cầu thông tin của nhiệm vụ với lợi ích trao đổi/hợp tác.

Chunk ID áp dụng: `02445697-4c11-58be-b19c-df5f0e18c21a`, `0635aadd-938d-5fe8-bfa5-b1afea7eb8e9`, `06489648-96e8-5484-8364-910a8ed2c12f`, `096014d8-1b73-5e71-aa97-76d2673d1339`, `0f9f0493-c00f-5934-b649-999a963d7a0d`, `11a772ee-0a3e-5634-85b7-83259db9fb35`, `15820015-af5b-5400-841e-a81fa6cd44d0`, `19689101-520d-5710-a039-94cdaf31fa5a`, `25426fe3-4b0a-533c-bf1a-e8c8d5e10498`, `33efd3bd-3ab9-5268-b3eb-e5344be305ef`, `41c75da5-236d-589a-8195-96517d5e6f2d`, `529a1222-41f0-57c9-b88d-a767da15df76`, `67331538-b36c-51af-b09a-022e47b76655`, `68576325-91a3-55eb-8278-187ff977d120`, `6a50e4dd-0c96-5a82-8c8b-18eeadde5641`, `907ea248-05ed-51d9-9e41-7faa5c189b3d`, `a07d7ecd-b84f-5e63-b86f-70324bf07869`, `b450e250-7f19-5701-b25e-09b4a779c9d3`, `b5cfb28f-89e8-55a9-9be3-4248d60ff396`, `b68b9e2c-0008-5e0b-8d16-5f112a015540`, `c3925594-9006-5ec7-a8fd-bd47d2d100a2`, `c44de7e9-2529-5732-99e5-c693e36053ae`, `cef464d4-2569-5849-b453-c507d8ba5a5c`, `cf8e1972-db90-5d4a-a2dc-2c6331be0d2a`, `e5a5b84b-af5b-534d-bd1c-bd3fe605d32e`, `f448f70e-9171-5884-897d-1e919519af6c`, `fee970bf-99ac-5527-82dc-83b5d9c51cd0`, `fefda859-3c6f-5ef8-a980-9e7b546af20f`

</details>

<details>
<summary>K16 — căn cứ quyết định và ID liên quan</summary>

KU: `g5-copy`, `g5-move`

Cùng chọn khối và Paste nhưng một thao tác giữ bản gốc, một thao tác dời/xoá vị trí gốc.

Giữ hai KU, không gộp do cùng menu. Chọn khối là bước thành phần, không tạo KU thứ ba chỉ để bao phủ thao tác chung.

Chunk ID áp dụng: `09755a70-4747-55bd-bda1-eaf4526ac5b5`, `177379e4-293d-5ff4-880e-1d8f0558c9e9`, `2fc0aead-1d0d-5833-b2ad-26a2b4226778`, `4732351b-c655-5720-978c-6c8b80cf2682`, `514b6f31-5f0d-5f47-8dba-6ca4d867d09d`, `569e64fa-faca-52ef-8385-6776d0298ecd`, `633cec35-29c8-5853-ac46-2624517790c8`, `8ea47f94-c561-55f6-9e56-80f8434c7fbd`, `8f38d6a3-755a-5059-a6a9-c3d3b7c41b22`, `9f8c687d-f42f-5f7c-b2e8-30e5a91476c2`, `be3d2c0e-9091-5277-838c-73401e0f7a0f`, `d191f07b-995d-502e-a602-ba33695fd1b1`, `e0c8aea2-01a1-5788-b26a-8c0cbd7cf99f`, `e6c708ef-d92c-5fd9-ade5-67a360e52362`

</details>

<details>
<summary>K17 — căn cứ quyết định và ID liên quan</summary>

KU: `g4-slide-format`, `g5-font`, `g5-image`

Font ở lớp 4/5 có thao tác trùng, chưa chứng minh mức khó khác chỉ nhờ đổi phần mềm; g5-image gồm chèn và bố trí/viền.

Giữ KU theo lớp và môi trường sản phẩm; ghi rõ phần Font lớp 5 là vận dụng/ôn trên Word, không tự nâng độ khó. Giữ g5-image như quy trình đưa ảnh vào văn bản với hai mặt chèn/bố trí đã có chunk; chưa tách nhỏ vì mỗi nút định dạng.

Chunk ID áp dụng: `08bb09f8-dd49-524b-9ef3-7befef6a6a43`, `1d2b47c4-5cec-55ff-815c-399e2a7337ee`, `2bcbfbf6-d3d0-553d-8927-8a49623e8042`, `325daafc-b6f0-567c-b5cc-94486d5c0e5a`, `3363eefa-205f-5e15-a689-e89534bd1061`, `3ee97787-b222-5fdb-a58a-3bea1b4c017b`, `41007a6e-1a4c-5be3-8a13-08b6a520f1ad`, `4821b927-8328-598d-b2c6-113855a7a660`, `4b61598d-a6e9-5b93-8bfd-35527e29a0c7`, `61c6c8cf-5c1a-56e6-898a-d5cab5479df4`, `79079188-bbb8-5eec-9b8b-55c839cef8e3`, `87478b19-ecb2-59cd-8158-5e4591454287`, `a0dbeafb-6713-534b-8c85-e181dd19fd1d`, `a3ba3de7-2d8c-572c-9f9d-a52a98d713fe`, `a9c6d525-9721-5149-8b44-9f214cdb6d6d`, `b007acaf-7634-5032-a692-27c8859d8df2`, `b62fb2bc-8064-5e97-953a-0c87a2c04ed2`, `bc0bb894-f6af-5e6b-b72a-00ea0eaca015`, `bfbc11b8-f17a-5951-875d-1495d0ce9439`, `cee4bbe9-a502-5b9c-a328-a40b2eeca51a`, `dd1cf84f-f96e-5e06-b4ae-792e78496581`, `f29b6675-613b-5b69-a1f5-b4025415d4ad`, `f33bae5f-b9c6-5498-aa1f-b760fa3ee598`

</details>

<details>
<summary>K18 — căn cứ quyết định và ID liên quan</summary>

KU: `g5-sequence`, `g5-pen`, `g5-costume`, `g5-repeat`, `g5-until`

Cùng chương trình có Bút vẽ và thứ tự; dùng trang phục để minh hoạ lặp không biến KU trang phục thành trọng tâm. Lặp đếm và lặp điều kiện có yêu cầu dự đoán khác.

Giữ năm KU. Với câu sắp/sửa thứ tự chọn sequence primary, pen supporting khi đủ diễn giải; lời giải chỉ số lệnh vẫn null. Giữ repeat/until riêng, không ép chung KU lặp rộng hoặc gán costume tự động cho bài lặp.

Chunk ID áp dụng: `0ba37271-fd80-57e7-9de3-5b274eacd6ef`, `0c432973-398d-5835-ae38-1833bbf658a7`, `1189ed4e-4909-5439-82f3-25f229699af0`, `1263bf6e-90b3-5179-aaaf-e46f4f92bce0`, `1b173599-43da-5eb5-ac73-b2d8b2fae5b5`, `23cc710b-0d5c-593e-8a48-b063f258bfdc`, `2977d326-16a5-5d6e-8a9f-120200b90642`, `3ce823bb-e6f5-5753-ac14-fa3a661d5682`, `4342eda5-80eb-50f5-b83d-0dca6c24f4bf`, `47c0f4af-9581-56b1-b9fb-07115c86e1ac`, `4d7818cf-089f-5235-bf83-bcb3f7af015f`, `58a14f22-a41d-53d1-8d39-19104048f218`, `6aa82db1-440d-576a-8104-8c8da47e1e7c`, `749b5b35-538c-5da6-a471-f9f823eedee2`, `9c85f969-1b3c-5cb3-bc6e-fe56b5a04fd4`, `a0ea8a74-ec84-524b-8c8b-7111cd2ec124`, `a53bbbf3-f898-50dc-8932-17a97e188b94`, `a713581b-446e-506a-b0c6-69440c127815`, `af26a523-c6db-5deb-9eb8-5364512f8807`, `c1347cde-0b15-5260-b4bb-0196ab325f57`, `d1e24541-acb2-5ffa-bba0-e07db24e2fff`, `da638b74-0820-5a38-a211-4bdb764a9275`, `e11732ae-8c73-519d-955d-55f63bd57daa`, `ed7d83da-ac15-5f3d-b390-5a19129e6784`, `ef9cd111-6f1f-5460-8a72-5a54646c1340`

</details>

<details>
<summary>Các trường hợp nội dung cần giữ lại để duyệt</summary>

- `0b0488cd-f646-5455-a23a-ee51f82323f1`: Có liên kết Loa–âm thanh ngoài objective bốn bộ phận; giữ null chờ xử lý phạm vi seed/g3-io.
- `13e485db-2919-5082-bb35-c8b379ebdad5`: Giải thích dùng giác quan nhưng kết luận đoán hết mọi vật mạnh hơn chứng cứ; chưa gán vai trò trước khi duyệt diễn đạt, không sửa dataset.
- `1728ff1e-eb56-5c15-bdf9-794ac607d942`: Trộn tắt nguồn, giữ biểu tượng và bảo vệ thiết bị; một candidate g3-power chưa đủ đại diện toàn nội dung.
- `187952f9-3147-5d85-9b39-2208a0f52432`: Lời giải gọi một cách đặt ngón đúng là không đúng do diễn đạt mục 2; cần đọc câu hỏi để hiểu phép phủ định, không dùng độc lập.
- `2ce2b6d0-9478-51d0-9bf5-43caf923d7f5`: Bốn lệnh New folder/Move to/Copy to/Delete vượt căn cứ tạo và tổ chức cây của anchor lớp 5; giữ nguyên nguồn, giữ null, cần chứng cứ đầy đủ từng thao tác. Lời giải mã ghép phải đọc cùng câu hỏi.
- `48eec557-a6a2-5e2f-83f1-8094ce547685`: Câu chỉ hỏi thiết bị có màn hình cảm ứng, chưa hỏi phân biệt chức năng vào/ra; cần duyệt ranh giới g3-types/g3-io.
- `655128ad-7fe8-5766-9b26-2c1940ae5639`: Bài ghép có chức năng loa ngoài bốn bộ phận trong objective seed; cần chốt ranh giới với g3-io, không tự sửa seed.
- `79c7d50b-df08-5f3b-aa63-88c3776e288d`: Mục c chỉ nói nháy chuột để thoát, không chỉ nút đóng; chưa đủ hướng dẫn độc lập, không sao chép vai trò question.
- `7a8ffbad-c532-56b4-aaa5-8c5322c4f556`: Bốn lệnh New folder/Move to/Copy to/Delete vượt căn cứ tạo và tổ chức cây của anchor lớp 5; giữ nguyên nguồn, giữ null, cần chứng cứ đầy đủ từng thao tác. Lời giải mã ghép phải đọc cùng câu hỏi.
- `a76f6331-c7a6-5002-9095-43d0004a1d61`: Chuỗi biến đổi số học không giải thích việc chia nhiệm vụ; chưa có căn cứ vai trò G3_F_01 độc lập.
- `ceb80186-cae4-51fd-91dd-4357272df1b5`: Đoạn chỉ khuyến khích luyện và ghi kết quả; chưa dạy phân công ngón như objective g3-typing. Cần duyệt chuyển ứng viên sang luyện tập/phần mềm hoặc giữ ngữ cảnh.
- `f33bae5f-b9c6-5498-aa1f-b760fa3ee598`: Chunk kết hợp Font với Caps Lock; không ép vào KU định dạng. Objective chữ hoa đã được đồng ý về nội dung nhưng chưa cho phép tạo KU/mapping; giữ null.

</details>
