# Danh sách duyệt KU theo nội dung

Tất cả needs_review. ID g… là khoá đề xuất Backend, không phải mã KU chuẩn hoặc UUID.
Mỗi subset chỉ áp dụng đúng các chunk ID được liệt kê. Câu hỏi và lời giải là các ID riêng. Toàn văn nằm trong mapping_proposals.json#/chunks.
Phạm vi cố định: 3-CD, 3-CTST, 3-KNTT, 4-CD, 5-CD; 250 câu hỏi + 250 lời giải + 153 chunk SGK. Xem [MVP_SCOPE.md](MVP_SCOPE.md) và bảng rà 56 KU trong [mapping_proposals.md](mapping_proposals.md). Không thêm KU để bao phủ phần SGK chưa lấy mẫu.

Chất lượng và vai trò hiện hành: [mapping_quality_report.md](mapping_quality_report.md). Các nhận định trước đây về thiếu bằng chứng Caps Lock được bổ sung bằng đối chiếu PDF 31–32; annotation cũ được giữ như lịch sử, xem `quality_resolution` cho phương án hiện tại.

## Các chunk chưa đề xuất KU

- `1c9c3974-b367-5346-b23e-4fdff558a9a7` — vbt-cd3-A3-B4-A70 / solution: Chính sách đã duyệt: giữ nguyên lời giải và parent; không KU/vai trò độc lập, không dùng riêng làm hướng dẫn cho học sinh. RAG tương lai chỉ dùng kèm câu hỏi; chưa triển khai retrieval.
- `2502bf7c-9773-51bc-8fb6-6a717db1a956` — vbt-cd4-A2-B1-14 / solution: Chính sách đã duyệt: giữ nguyên lời giải và parent; không KU/vai trò độc lập, không dùng riêng làm hướng dẫn cho học sinh. RAG tương lai chỉ dùng kèm câu hỏi; chưa triển khai retrieval.
- `6be0f796-dbe3-537a-8508-9f31413cc2a0` — vbt-cd4-A2-B2-19 / solution: Chính sách đã duyệt: giữ nguyên lời giải và parent; không KU/vai trò độc lập, không dùng riêng làm hướng dẫn cho học sinh. RAG tương lai chỉ dùng kèm câu hỏi; chưa triển khai retrieval.
- `8d5733f1-b4cf-5187-a25b-c3ad4c84bd9c` — vbt-cd4-E1-B2-10 / solution: Shift có bằng chứng SGK trong MVP lớp 3 và lời giải web lớp 4; không chỉ xuất hiện trong lời giải VBT. Chưa xác nhận Shift trong SGK CD4 ở ngữ cảnh trang chiếu. Chủ nội dung quyết định có chấp nhận chứng cứ SGK lớp 3 cho kỹ năng nhập chữ hoa trong objective lớp 4 hay cần thêm chứng cứ cùng lớp/ngữ cảnh. Chưa cho phép tạo KU hoặc gán mapping; không kết luận Shift sai.
- `abbd5919-28e9-50bc-84f6-6f9341ece7fa` — vbt-cd4-E1-B2-10 / question: Shift có bằng chứng SGK trong MVP lớp 3 và lời giải web lớp 4; không chỉ xuất hiện trong lời giải VBT. Chưa xác nhận Shift trong SGK CD4 ở ngữ cảnh trang chiếu. Chủ nội dung quyết định có chấp nhận chứng cứ SGK lớp 3 cho kỹ năng nhập chữ hoa trong objective lớp 4 hay cần thêm chứng cứ cùng lớp/ngữ cảnh. Chưa cho phép tạo KU hoặc gán mapping; không kết luận Shift sai.
- `b89c1580-2d8b-5235-be81-50a96752bf2e` — vbt-cd4-E1-B2-13 / solution: Chính sách đã duyệt: giữ nguyên lời giải và parent; không KU/vai trò độc lập, không dùng riêng làm hướng dẫn cho học sinh. RAG tương lai chỉ dùng kèm câu hỏi; chưa triển khai retrieval.
- `c313c2ea-2d13-5a85-8d07-3baa111fd45a` — vbt-cd4-E1-B1-7 / solution: Chính sách đã duyệt: giữ nguyên lời giải và parent; không KU/vai trò độc lập, không dùng riêng làm hướng dẫn cho học sinh. RAG tương lai chỉ dùng kèm câu hỏi; chưa triển khai retrieval.
- `f0dc488c-ce19-5ea8-8989-1a9c6ccc1123` — vbt-cd4-E1-B3-16 / solution: Chính sách đã duyệt: giữ nguyên lời giải và parent; không KU/vai trò độc lập, không dùng riêng làm hướng dẫn cho học sinh. RAG tương lai chỉ dùng kèm câu hỏi; chưa triển khai retrieval.

## Các cặp có đề xuất khác nhau sau đọc riêng

- Question `a14c3806-8388-5743-9531-2cb9b0c5bc08`: g3-typing; solution `1c9c3974-b367-5346-b23e-4fdff558a9a7`: chưa có.
  Luyện gõ bài thơ và Enter. Chỉ nhắc tự gõ; không có lời giải kiến thức độc lập, không sao chép KU của câu hỏi.
- Question `e00a8f15-e5a2-5f0a-8858-2f2cc6a111bb`: g4-number-keys; solution `2502bf7c-9773-51bc-8fb6-6a717db1a956`: chưa có.
  Luyện chuỗi chữ/số có dấu cách. Lời giải chỉ tự thực hiện, không có KU độc lập.
- Question `dc043a76-76c9-5f4e-a917-d0fe85253a0c`: g4-fluency; solution `6be0f796-dbe3-537a-8508-9f31413cc2a0`: chưa có.
  Luyện gõ một bài thơ. Chỉ nhắc tự thực hiện; không gán KU độc lập.
- Question `81e49423-01b1-5fe3-b560-be32098cb5e7`: g3-typing-app, g3-typing; solution `810904cc-b7f2-5778-ae3d-f267e5cb218b`: g3-typing-app.
  Yêu cầu mở phần mềm và đặt tay đúng trên bàn phím. Chỉ hướng dẫn mở phần mềm, nhập tên/chọn Typing Lessons; không tự thêm KU đặt tay cho lời giải.
- Question `4ab7ea70-045d-52d4-a7a4-b5d781810627`: g4-slides, g4-slide-save; solution `b89c1580-2d8b-5235-be81-50a96752bf2e`: chưa có.
  Thêm trang, chèn ảnh và lưu; không hỏi định dạng chữ. Chỉ nhắc tự thực hành; không thừa hưởng KU từ câu hỏi hay tên bài.
- Question `6331eb47-d0f3-50fb-ba4c-a0b3c373bf8a`: g4-slides, g4-slide-save; solution `c313c2ea-2d13-5a85-8d07-3baa111fd45a`: chưa có.
  Tạo ba trang có nội dung/ảnh và lưu tệp. Chỉ nhắc tự thực hiện, không thừa hưởng hai KU câu hỏi.
- Question `6052baf8-b335-5bb1-848e-51d4c4e511f9`: g4-transition, g4-slide-save; solution `f0dc488c-ce19-5ea8-8989-1a9c6ccc1123`: chưa có.
  Áp dụng hiệu ứng chuyển trang và lưu. Chỉ nhắc tự thực hiện; không có hướng dẫn để gán hai KU độc lập.

## Các lưu ý nội dung cần duyệt

- `0b0488cd-f646-5455-a23a-ee51f82323f1` — vbt-kntt3-B3-6: Liệt kê chức năng tương ứng; loa nằm ngoài bốn bộ phận của objective seed, ghi ranh giới cần duyệt.
- `13e485db-2919-5082-bb35-c8b379ebdad5` — vbt-cd3-A2-B1-A36: Nói về giác quan tiếp nhận thông tin; khẳng định đoán hết vật cần người nội dung xem lại, không tự sửa.
- `a76f6331-c7a6-5002-9095-43d0004a1d61` — vbt-ctst3-B13-5: Chỉ biến đổi số học, liên hệ phân rã còn yếu; giữ ứng viên có cảnh báo ranh giới, không tự tạo KU Toán.
- `af2b6aff-443a-53ad-af64-2cf3c988c896` — vbt-ctst3-B8-3: Lời giải chỉ liệt kê thư mục, chưa thể hiện tên tệp; cần người phụ trách kiểm tra độ đầy đủ.

## G3_A_01 — Thông tin và quyết định

Nhận biết thông tin ảnh hưởng đến quyết định và hành động của con người.

37 chunk; KU đã có trong seed. Vai trò chưa được chọn.
Phục vụ MVP: 15 câu hỏi, 15 lời giải, 7 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 29, supporting 0, chưa đủ căn cứ 8. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a2-b1-information (sgk-cd3 PDF [18] / trang in [17]), SHA nội dung `4447870ede9260a4b0019414b8e544af8ea2e8bcfcfc7de0b9a69bca932dccdc`: Hằng ngày, chúng ta vẫn thường xuyên tiếp nhận thông tin và dựa vào thông tin để quyết định hành động.
- Căn cứ cd3-a2-b1-action (sgk-cd3 PDF [19] / trang in [18]), SHA nội dung `674a9cf5f3950489a453c262914b8d8485552f47d4907dbff63201028ba2586f`: Khi tiếp nhận được thông tin, em cần có quyết định đúng đắn và kịp thời. Nếu quyết định hành động không đúng đắn, không kịp thời có thể dẫn đến hậu quả không tốt.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A2-A2-B1 | 35c2e389-223e-54f1-934b-085fbe3b0852<br>37215a9b-21c1-5239-a350-d3dade119b58<br>38c50144-7370-52c0-a375-c10eadd4a49d<br>4206f9da-04e0-5853-92fd-d886cc72b618<br>7b41bc7c-7e51-5c2f-afc3-0fbc857e7594<br>9c65b31d-1240-5ff3-a78a-f0ae9c978773<br>a06e5bc8-9951-502a-974f-a642caab3f23<br>aceead91-c7c2-51b0-bd5c-c0d7326fce06<br>c527c2c0-e322-58ae-b582-6bb53f18f7c8<br>df213e3c-5349-56ee-90a6-9ac84c6eab51<br>f285c3df-82c4-5cbd-9be2-11d2af43051a |
| G3-CTST-A-B1 | 2ccf9570-1603-555c-985d-9453b4d6cbb3<br>6d3a617d-fbff-5677-b49a-8d230159a489<br>8c118425-3872-57aa-b36e-1b1e2e694302<br>8ce165e3-a68b-5747-9a6e-183e90a94512<br>a7d67451-e1ba-556c-9482-241853b5a911<br>b24a948a-59c5-5f47-ad41-52c2e6ae8d62<br>c91426a4-a05c-5607-85c8-a448ddfc5245<br>f22d574d-39b0-5768-bc94-acc48965473d |
| G3-KNTT-1-B1 | 142d0b36-6710-585b-8a79-c7d48fdeaa4e<br>230fabde-dd32-5f49-8436-7e617e5fe422<br>3e1ac371-a596-5e51-b6ec-41620cac6dea<br>44a51dae-257b-5f47-afbd-4a62586084e6<br>501a9158-f82b-5857-8dd4-00bb961d6bd2<br>575d454e-6f3d-537f-9801-c59497abc4a1<br>65b4c439-cce8-50e9-b76c-8b4079fa2f9b<br>68b5ceaa-4f21-5d72-9939-484e45465ec8<br>6dc1c15a-f0ac-55dd-870d-4f68b77768c9<br>7c091a15-dc91-5ad3-bd07-687e008d575e<br>84ba9a01-3d3b-5d56-853f-42926fe53bc0<br>89d78757-1602-5dd9-a15c-bd740c9c3b3a<br>8e6d92d7-2b65-5b38-ac00-9b64cd9d2364<br>a983b173-cda0-530b-a972-35511b61d1f3<br>cd0ddf7f-a3cd-5128-aca3-0612f80c326d<br>d48a3b55-5514-5f9e-bd69-aea484890664<br>d70fff61-0752-55b7-8554-10b3e23a16eb<br>d960d98f-bd10-5479-b091-753211e7c6f3 |

## G3_A_04 — Thành phần cơ bản của máy tính

Nhận biết thân máy, màn hình, bàn phím, chuột và chức năng cơ bản của chúng.

26 chunk; KU đã có trong seed. Vai trò chưa được chọn.
Phục vụ MVP: 10 câu hỏi, 10 lời giải, 6 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 16, supporting 0, chưa đủ căn cứ 10. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a1-b1-components (sgk-cd3 PDF [7] / trang in [6]), SHA nội dung `753cd0e9f6eacb77e5d57fcf2bf7645e4ea1293e10edbb18b8e4f26dc8e36c98`: Thân máy, bàn phím, chuột và màn hình là những thành phần cơ bản của máy tính. Máy tính thường có thêm loa để nghe được âm thanh như khi xem phim, nghe nhạc,...
- Căn cứ cd3-a1-b1-functions (sgk-cd3 PDF [7] / trang in [6]), SHA nội dung `1fec57fcc69231691308f7f1a67a1e1f274bfa5921e2f1836d31bdfc1e451ea0`: Các thành phần cơ bản của máy tính gồm: • Bàn phím có chức năng thu nhận thông tin. • Chuột có chức năng điều khiển máy tính. • Thân máy có chức năng lưu trữ, xử lí thông tin. • Màn hình có chức năng hiện thông tin ra.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A1-A1-B1 | 109266e0-2f5a-57bf-81ed-e4a8ea9122f0<br>223ca946-0036-575e-a22e-a18c84ebf5c3<br>310dbfc4-c3f7-5c77-b802-0a9db368e501<br>698c71c8-ef55-5303-8f63-fa9faa211908<br>939129e1-05af-5a91-bfc0-09fb0451efcf<br>b5a6b17d-e3f5-5606-9121-bfd6286a7de8<br>bca2ff3d-2edb-512e-8ea4-ec7d06cec327<br>e6c507ca-4beb-5f65-b0fc-2a799ee9a748<br>e9143142-e651-5455-a4c3-7a0f0593ba26<br>f744fbe9-8dfd-5f00-b949-35714b05afa2 |
| G3-CTST-A-B3 | b8d7395e-3f7c-56f5-b884-cf1c3ca5bd3d<br>e2ab7527-d94e-58cd-8dbb-3920742c9bf9 |
| G3-KNTT-1-B3 | 0b0488cd-f646-5455-a23a-ee51f82323f1<br>1a65f794-e922-572d-8c41-7000908c99a7<br>30fb9b4c-569c-5232-b617-43ced4b766dd<br>321002eb-aba9-5e88-a0a6-8e790c6823c4<br>43dfc3f0-ef42-56b3-85c9-df993cc3e796<br>4d5e2400-331a-563d-844c-95be14ccefa2<br>655128ad-7fe8-5766-9b26-2c1940ae5639<br>736d4ead-3c5a-5b97-a830-ad0a5440b63d<br>7bdf5bfa-89ee-5471-9f5b-87b10b535ead<br>8979e5a3-ba5b-54d9-9061-6d1a4295195a<br>8f60a6b1-5a99-5534-9b2a-1dad07ae1a78<br>92af74e2-5d11-5f10-b550-69d99d9b6087<br>cf6651b0-3e0f-589a-9057-92f503f259f4<br>d6908e4a-3194-5318-a311-6608c07ee6f2 |

## G3_F_01 — Công việc theo trình tự

Chia và sắp xếp một công việc thành các bước đúng thứ tự.

24 chunk; KU đã có trong seed. Vai trò chưa được chọn.
Phục vụ MVP: 9 câu hỏi, 9 lời giải, 6 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 19, supporting 0, chưa đủ căn cứ 5. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b12-steps (sgk-ctst3 PDF [70, 71] / trang in [69, 70]), SHA nội dung `0467cbfc67376940b2c24a54885ba188a3d9578b6fa8ca40dc31ef4cdcd0b2be`: Một số công việc hằng ngày được thực hiện theo từng bước, mỗi bước là một việc nhỏ hơn, các bước phải được sắp xếp thứ tự. Để tưới cây, thực hiện ba bước lần lượt: lấy bình, lấy nước, tưới nước cho cây.
- Căn cứ ctst3-b13-decomposition (sgk-ctst3 PDF [74] / trang in [73]), SHA nội dung `caa836aa409b80bcf655e6ce9181eb889856633fc96b15c6d63ecb116f812bf5`: Có thể chia một nhiệm vụ lớn thành những nhiệm vụ nhỏ hơn để dễ hiểu và dễ thực hiện hơn.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-F-B12 | 039e356b-2dc1-5332-acca-c1249d0d3b0e<br>0959446e-ca20-5cc2-a925-90212229da21<br>36fa4414-d987-575b-864e-cf36d64f6a93<br>3bebd182-5a8e-5849-aa20-2a35ba7fc1ae<br>7922d1b0-7ff6-5704-8754-adf21ebcda99<br>85dfcacf-e4ca-514f-9467-1a920a4bf559<br>9716ddfe-ecb1-505e-b81f-10d6558d6bf2<br>e3416581-5169-5b6b-a55f-27ebff407403 |
| G3-CTST-F-B13 | 0be5cb61-0397-5a76-85ec-345d210aa85b<br>115a0e7c-8685-54ec-a48e-6a8b1a764ce4<br>3ccba38d-aba2-58cb-a5c3-1bcecb34fb3f<br>57670cc6-e32e-540f-8d2c-e843cba0279c<br>7cb2e5aa-4180-5423-b28e-72dd80d0c937<br>852be591-e8e1-50f2-bc62-4885041a2d27<br>a76f6331-c7a6-5002-9095-43d0004a1d61<br>aeb4d29e-2ecc-598c-bea9-a0dce6340270<br>c6ccd0ad-2322-5ba7-8109-a8021e5248e4<br>efee6fa7-dd14-5bb8-8dd9-08177c66409e<br>f4e1b238-3687-50ce-99aa-73d7b254d157 |
| G3-CTST-F-B15 | 06489648-96e8-5484-8364-910a8ed2c12f<br>5c816d61-24f6-5fac-bb60-549553f583ee<br>b5cfb28f-89e8-55a9-9be3-4248d60ff396<br>c3925594-9006-5ec7-a8fd-bd47d2d100a2<br>cf8e1972-db90-5d4a-a2dc-2c6331be0d2a |

## g3-benefits — Lợi ích của máy tính

Nêu ví dụ máy tính giúp học tập, giải trí và công việc trong đời sống.

1 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 0 câu hỏi, 0 lời giải, 1 chunk SGK. Chỉ có chunk SGK đã chọn; vẫn thuộc MVP.

Vai trò đề xuất: primary 1, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a1-b1-benefits (sgk-cd3 PDF [6] / trang in [5]), SHA nội dung `c8bb2ddbe93448c9eabef5f5c627c110acf083012a41a3083a5d220337311960`: Máy tính giúp con người làm được rất nhiều việc. Máy tính có thể giúp em vẽ hình, làm toán, xem ảnh, nghe nhạc, xem phim,...  Máy tính được sử dụng trong gia đình, trường học, văn phòng, nhà máy,...

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A1-A1-B1 | bf21ee6d-de0d-5661-ad30-0abfa3145696 |

## g3-classify — Sắp xếp để dễ tìm

Phân loại đối tượng theo đặc điểm, biểu diễn bằng sơ đồ cây và tìm theo từng nhóm.

7 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 2 câu hỏi, 2 lời giải, 3 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 7, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b7-classification (sgk-ctst3 PDF [37, 38] / trang in [36, 37]), SHA nội dung `13afbc23b6efeeacda193df9a234ee74577b16c93e6a4705ea1a127639a1ca76`: Việc tìm kiếm sẽ nhanh hơn nếu đồ vật, dữ liệu được phân loại, sắp xếp một cách hợp lí. Việc phân loại, sắp xếp các đồ vật được thực hiện phù hợp với yêu cầu, điều kiện cụ thể. Khi đã được phân loại, sắp xếp, để tìm đồ vật nào đó thì cần tìm đến ngăn chứa loại đó, sau đó dựa vào thứ tự sắp xếp để xác định vị trí đồ vật cần tìm.
- Căn cứ ctst3-b7-search-steps (sgk-ctst3 PDF [37] / trang in [36]), SHA nội dung `92b9e59e88a0224c14ef30cebe91b9557aad0bdfa922f77eb01cb6db121ece0d`: Các thẻ số và các thẻ chữ cái được phân loại; đối với mỗi loại lại được sắp xếp theo thứ tự. Để tìm một thẻ, trước tiên em cần xác định thẻ cần tìm là số hay chữ, sau đó tìm nó trong dãy đã được sắp xếp.
- Căn cứ ctst3-b7-tree (sgk-ctst3 PDF [38, 39] / trang in [37, 38]), SHA nội dung `05b501f62df6b05d0395438c1b115c5b527996d653c57f67cf9697b9c09cfc22`: Sơ đồ hình cây là một phương pháp để biểu diễn cách sắp xếp, phân loại. Ví dụ, tủ quần áo tương ứng với gốc cây; ba ngăn tủ tương ứng với ba nhánh: quần áo đi học, quần áo thể thao, quần áo ấm. Trong nhánh quần áo đi học có hai nhánh con là áo sơ mi và quần dài.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-C-B7 | 1309cdaf-d3e9-5b0b-a364-f9f8fee72329<br>5547502d-34c8-5d32-a6bd-030fd8b5c42a<br>627e87d4-c1a5-58ff-8a3a-421cda58564d<br>709d9b5a-f453-5d30-9574-1876d785bf7d<br>8ca4cabd-78e1-5175-94a1-7167dd61f4cf<br>9c9d847e-8cf6-5b15-866c-5fab71a6de32<br>dc220a14-2e32-51df-bf46-906a0b063050 |

## g3-condition — Công việc theo điều kiện

Diễn đạt và xác định hành động theo điều kiện bằng cấu trúc Nếu…thì… trong tình huống quen thuộc.

6 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 2 câu hỏi, 2 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 6, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b14-condition (sgk-ctst3 PDF [75, 77] / trang in [74, 76]), SHA nội dung `2b1eab224e1d1804b0b17f55b502a82675738e63aa50bc95747fc35feaccd695`: Sử dụng cách nói “Nếu ... thì ...” để thể hiện một việc được hay không được thực hiện tuỳ thuộc vào một điều kiện có được thoả mãn hay không. Ví dụ: Nếu trời nắng thì Lan cần mang mũ rộng vành. Nếu trời mưa thì Lan cần mang áo mưa.
- Căn cứ ctst3-b14-condition-examples (sgk-ctst3 PDF [76] / trang in [75]), SHA nội dung `f2a8281725039f3b435d13851985b41e397a56dc58afe44f6e96f7fbe6a09147`: Điều kiện: Đèn tín hiệu giao thông màu đỏ. Việc cần thực hiện: Người và phương tiện giao thông phải dừng lại. Điều kiện: Di chuyển đến trường bằng xe máy. Việc cần thực hiện: Em cần đội mũ bảo hiểm. Điều kiện: Trời rét. Việc cần thực hiện: Em cần mặc quần áo ấm.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-F-B14 | 078253b6-bdfd-58bb-9f08-492bea71b9c5<br>0801a0a9-e812-5c23-975f-e885e2e2bd2a<br>08b3605f-8223-5e50-825e-910793a08d87<br>1540d4b5-e04f-56e6-a6e3-5bf7e81842c1<br>360e3a35-9b7b-5ebd-bc57-f8af14cb38d0<br>7eb44656-01a8-565f-83eb-7889594ce852 |

## g3-desktop — Làm việc với biểu tượng và cửa sổ

Sử dụng các thao tác chuột để chọn, di chuyển biểu tượng, mở và đóng phần mềm trên màn hình nền theo tình huống trong SGK.

13 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 5 câu hỏi, 5 lời giải, 3 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 7, supporting 0, chưa đủ căn cứ 6. Trạng thái định nghĩa trong hồ sơ: definition_updated; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a1-b4-software (sgk-cd3 PDF [14] / trang in [13]), SHA nội dung `3c2117b3487ea9c0311fd456f40c356efb58e853970c4bff77a61f7cf526d5c4`: Trên màn hình nền, This PC là biểu tượng của phần mềm quản lí tệp. Em hãy nháy đúp chuột vào biểu tượng này để kích hoạt phần mềm.  Để đóng phần mềm, em nháy chuột vào dấu × ở góc trên bên phải của cửa sổ This PC.
- Căn cứ kntt3-b4-desktop-actions (sgk-kntt3 PDF [23, 24] / trang in [22, 23]), SHA nội dung `a02f2e10826ec4ef15caacbb7e9e4a6416ff9ec2e39131bd49cdfd546a6ab430`: Di chuyển chuột máy tính trên mặt bàn, quan sát sự di chuyển của con trỏ chuột trên màn hình nền. Nháy chuột vào một biểu tượng trên màn hình nền, quan sát sự thay đổi của biểu tượng trên màn hình nền. Nháy nút phải chuột vào một biểu tượng trên màn hình nền, quan sát sự thay đổi trên màn hình nền. Nháy chuột vào một biểu tượng trên màn hình nền, kéo thả chuột để di chuyển biểu tượng đó đến vị trí khác. Nháy đúp chuột vào biểu tượng Microsoft Word trên màn hình nền để mở cửa sổ phần mềm. Nháy chuột vào nút X ở góc trên, bên phải cửa sổ để đóng phần mềm.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A1-A1-B3 | 06b8db32-b80a-5ea7-8db3-feb5d639b1c3<br>77780092-b571-5b36-be8e-4fe2bd9f0616<br>8138e31d-80e8-521e-a3f0-d05f83b720cf<br>b2f49875-4b88-5f6c-b126-741c7e52362b |
| G3-CD-A1-A1-B4 | 8e2fa37d-84dc-5d36-acba-9080b6b129a9<br>8f116a64-0ebe-5c0a-9f95-bb33c9225d0f<br>959fb332-5810-58ff-9d3f-702b2058c8f5<br>bed21336-bfaa-51c5-b4f0-92dc0f1aecbb |
| G3-KNTT-1-B4 | 26437b25-e891-5e16-87eb-3fe52a66565d<br>5f0af56f-eba5-5a48-b0c0-425dd6efdd74<br>79c7d50b-df08-5f3b-aa63-88c3776e288d<br>d605ed6c-9f4d-598e-b0df-b2e5721fdfa8<br>e6a0e233-2a4d-5dcc-946e-6ff7cab63433 |

## g3-device-processing — Máy xử lí thông tin

Xác định thông tin thiết bị tiếp nhận và hành động của thiết bị sau khi xử lí trong ví dụ cụ thể.

18 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 7 câu hỏi, 7 lời giải, 4 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 16, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ kntt3-b2-machines (sgk-kntt3 PDF [11] / trang in [10]), SHA nội dung `f92d5f9564917505d6e49c393015f4a15a4c6937977603e50e4b447216706491`: Có nhiều thiết bị điện điều khiển được như ti vi, máy giặt, điều hoà nhiệt độ,... Con người điều khiển một thiết bị bằng cách cung cấp thông tin cho nó. Từ thông tin nhận được, thiết bị sẽ xử lí và thực hiện yêu cầu của người điều khiển.
- Căn cứ ctst3-b2-machines (sgk-ctst3 PDF [11] / trang in [10]), SHA nội dung `b4ce026b74cd949a60640c0f111ae46eeb5f8e72af2cd1de50a93010f7929488`: Ti vi nhận thông tin nút được bấm trên điều khiển để thực hiện mở, tắt, chuyển kênh, ... Máy tính nhận thông tin nút Play được chọn để phát bài hát. Có nhiều thiết bị khác như điều hoà, quạt điện, máy giặt, nồi cơm điện, ... nhận thông tin và thực hiện theo yêu cầu của người dùng.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-A-B2 | 13558422-5662-5e35-810f-d824e9bd1961<br>4ff76a0a-fb40-55f9-98c4-b5d54115bc04<br>6d39d0c3-3eb5-5ebc-ac9b-b4ca5a344add<br>b4f8b955-31bf-5c60-b406-75c1b4a1d808<br>c55390f7-e43f-5500-a2d4-255879a5cd00<br>e5a5bd04-9311-5828-9b7a-a01dbfbabb35 |
| G3-KNTT-1-B2 | 05679273-4297-5d44-bb56-d5ac0a00c9ff<br>0fa59607-b029-57fb-91d8-e26769dcd934<br>16ee0020-d6a2-5bde-9a53-1c7b22683c3c<br>577d1ce5-4969-56eb-a9a4-a279de0516df<br>63ec01ba-20a5-51c9-8a48-dea427ddcd34<br>75358f0d-fa5c-5188-a97a-b4db60a8b6c0<br>8343d3b5-0438-533c-bff7-077c75980adc<br>97b16cac-0e9d-51dc-aefc-02ab3104901f<br>cda52610-0833-5bf1-b67c-3657d945bfb3<br>d5ea8235-4909-567e-9517-59c4afaeddf4<br>dc012272-5c8b-5589-9d41-2d40d31e7cc2<br>e288407a-2f7c-5384-b55c-b0ae79375fc5 |

## g3-electric — An toàn điện khi dùng máy tính

Nhận biết hành vi có nguy cơ điện giật, cháy và thực hiện quy tắc an toàn điện được nêu trong SGK.

13 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 4 lời giải, 5 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 8, supporting 0, chưa đủ căn cứ 5. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a1-b5-electricity (sgk-cd3 PDF [17] / trang in [16]), SHA nội dung `1d986a88dfd587285327fd0cb3379c13ee3faad77658925b57e621cfb1893aec`: Quy tắc an toàn về điện: • Không chạm tay vào vật có điện để tránh bị điện giật. • Không được dùng kéo, dao hay đồ kim loại cắm vào ổ điện. • Không để vật chứa nước gần thiết bị sử dụng điện vì nếu vô tình bị đổ nước sẽ gây chập điện và cháy nổ.  Khi sử dụng máy tính, em cần thực hiện nghiêm túc các quy tắc an toàn về điện.
- Căn cứ kntt3-b3-electrical-safety-do (sgk-kntt3 PDF [17] / trang in [16]), SHA nội dung `d05a6ce62ca0bdff9b9144367755c1f7c94972327d7e971b86709bfc173e0933`: An toàn về điện khi sử dụng máy tính — NÊN: 1. Hỏi người lớn khi muốn bật hoặc tắt máy tính. 2. Thông báo cho người lớn khi các dây kết nối ngắt khỏi máy tính hay phát hiện dây điện, ổ cắm lỏng hoặc hở. 3. Dùng khăn mềm hoặc chổi phủi bụi để vệ sinh máy tính. 4. Giữ máy tính và khu vực xung quanh luôn sạch sẽ. 5. Sạc đầy pin điện thoại thông minh, máy tính bảng,... trước khi sử dụng.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A1-A1-B5 | 12d517d9-a87a-58b2-8580-1ffbd1219642<br>c32fbf69-7e0f-598d-866a-769ab2e1cc5f<br>f37dda58-5df9-5d13-a878-4751415da75f<br>fbeb1393-0488-574f-bff5-efa509c5e2c9 |
| G3-CTST-A-B4 | 466a0ba6-62e8-5d02-91d7-0418187a75c3<br>6a458d08-ed59-5968-8f0a-fd1e0acfe2e0<br>aa679112-fea2-56fc-8361-1475ee032d38 |
| G3-KNTT-1-B3 | 091f45de-cb8a-5625-b56e-cc8c375b21f5<br>5916cbd7-082f-5423-bfae-c2210fd15581<br>60585086-7f47-539e-a084-2932bdc42768<br>c5daa8a8-7a08-502c-8033-651adbfe6763<br>d8985f09-61ce-5aa4-92ea-44bd8a0867ae<br>f2b6234b-4094-5d1a-86dc-dd548a5294d6 |

## g3-files — Tệp, thư mục và cây thư mục

Nhận biết tệp, thư mục, ổ đĩa, quan hệ thư mục cha con và đường đi trên cây thư mục.

12 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 4 lời giải, 4 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 10, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b8-files-folders-drives (sgk-ctst3 PDF [40, 41, 42] / trang in [39, 40, 41]), SHA nội dung `0a89fa05494b59ea59ebacba7d1452f7905d23de6fa7a7880b8f2654b5a5e8b2`: Thông tin trong máy tính được lưu trữ thành các tệp (file). Các tệp được lưu trữ trong các thư mục (folder). Các thư mục được chứa trong ổ đĩa (drive). Trong máy tính có thể có nhiều ổ đĩa được đặt tên là (C:), (D:), (E:), ... Trong thư mục có thể chứa thư mục con và tệp.
- Căn cứ ctst3-b8-tree-path (sgk-ctst3 PDF [42, 43] / trang in [41, 42]), SHA nội dung `10f57d83ed439a200b898375a6c938e763ced69bb8f6a013d5aa86a8580ded64`: Sơ đồ hình cây biểu diễn việc lưu trữ tệp trong các ổ đĩa, thư mục được gọi là cây thư mục. Cây thư mục giúp dễ dàng hình dung việc tổ chức lưu trữ, sắp xếp thông tin trong máy tính. Ví dụ, để tìm tệp Tieng Viet 3: mở ổ đĩa (D:); mở thư mục Gia sach; mở thư mục Sach; tìm tệp Tieng Viet 3.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-C-B8 | 33e46f04-9d79-5109-b37c-0efb5626721d<br>396555ba-f868-5812-9b6f-96b7c86b722d<br>43a8e732-2cdc-550e-8d01-3fe2995b5bdb<br>58ff4cb8-ea86-55f1-9ea3-0a53ec4c8b05<br>5b5e5a2f-321c-5adc-b5bb-0dca7f0285b5<br>5bfa16e8-62fe-535d-8d7f-4d0785fd3b85<br>695be0e5-ac56-58eb-9009-635376578326<br>7a6ecf7d-5534-5811-873a-2c15c13c7735<br>9da8cf56-c337-5312-a667-c9b66a3de7ed<br>af2b6aff-443a-53ad-af64-2cf3c988c896<br>b6b8c82f-0f66-53ba-b0d9-d19b601c3ef2<br>f6e30455-6e3c-5955-b803-a97eeebe80f3 |

## g3-folder-ops — Thao tác thư mục

Thực hiện tạo, đổi tên và xoá thư mục theo hướng dẫn trong phần mềm quản lí tệp.

4 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 1 câu hỏi, 1 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 4, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b8-create (sgk-ctst3 PDF [44, 46] / trang in [43, 45]), SHA nội dung `23daea0811a5113bc5ef12d95746029fe0377005b0977347955f1ff89ade4448`: Mở đến thư mục muốn tạo thư mục con trong đó, chọn thẻ Home, chọn nút lệnh New folder, gõ tên thư mục, gõ phím Enter. Nhấn phím Shift và gõ phím kí tự để viết chữ hoa.
- Căn cứ ctst3-b8-rename-delete (sgk-ctst3 PDF [45, 46] / trang in [44, 45]), SHA nội dung `f2025b1edb64582f8509d2dde38fb5ff4bac0cb37dcee94bb4c2d78806d99e54`: Đổi tên thư mục: Chọn thư mục muốn đổi tên, chọn thẻ Home, chọn nút lệnh Rename, gõ tên mới, gõ phím Enter. Xoá thư mục: Chọn thư mục muốn xoá, chọn thẻ Home, chọn nút lệnh Delete.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-C-B8 | 6c8ff180-aade-56ef-9626-483e1d45abcf<br>80d8b492-52fe-56f8-b20e-e6d38cbb1e38<br>a22cc31a-ac8d-56c7-ac89-85c4dbb1b88b<br>acefa1fe-c17a-5738-94f6-c6533abe0549 |

## g3-health — Tư thế và thời gian sử dụng máy tính

Nhận biết tư thế, khoảng cách, ánh sáng phù hợp và nghỉ giải lao khi sử dụng máy tính theo bài học.

23 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 9 câu hỏi, 9 lời giải, 5 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 18, supporting 0, chưa đủ căn cứ 5. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a1-b5-posture (sgk-cd3 PDF [16] / trang in [15]), SHA nội dung `fa8f83205e56836a0d2c67c2f192807dc713617a80ddcea35de37449b9b22b39`: Khi làm việc với máy tính, em cần điều chỉnh tư thế ngồi cho đúng như sau: • Lưng thẳng; • Đặt bàn phím thẳng giữa mắt và màn hình; • Hai bàn tay đặt nhẹ lên bàn phím, tay thả lỏng thoải mái; • Mắt ngang tầm màn hình và nên giữ khoảng cách tới màn hình từ 50 cm đến 80 cm; • Chỗ ngồi đủ ánh sáng, nguồn sáng không chiếu thẳng vào màn hình hoặc vào mắt.
- Căn cứ cd3-a1-b5-breaks (sgk-cd3 PDF [16] / trang in [15]), SHA nội dung `23f6b4a486c4528789ef3958b831e118a8c4fef29ea08268237826eefc59fda8`: Ngồi sai tư thế khi làm việc với máy tính có thể gây ra bệnh về cột sống và mắt. Dùng máy tính quá lâu sẽ gây hại về sức khoẻ như giảm thị lực, mỏi mệt. Sau mỗi lần sử dụng máy tính khoảng 30 phút, cần nghỉ giải lao từ 5 đến 10 phút.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A1-A1-B5 | 12d517d9-a87a-58b2-8580-1ffbd1219642<br>387eebe3-caf4-59ec-a2e2-d342b73b6c64<br>49751ce2-96bd-55a6-a2da-1a84c8afbb99<br>4e4ae7ca-9702-5ac0-acfe-49b3a03e5479<br>60caf43c-a633-5804-ac22-222518d55c78<br>6e1aff5f-bdf3-5f15-95ca-53f2cc063888<br>6ed346df-88d0-5b88-8696-f775cf7ac67f<br>8bf81dc0-b29f-5682-bdf7-133a5160523f<br>91183161-25c4-55ef-9824-d5a8ee4e4043<br>a294ead7-c7ec-503b-92bf-7540f960b5d6<br>c7ce50dc-5fea-57f2-9b06-a95864530aca<br>cbb9f716-945f-5e3a-ae9f-9c4f719d4899<br>e4f9c69e-5eaf-5ff9-a394-0aa974da228e |
| G3-CTST-A-B4 | 2419732c-d5bb-5362-abff-e516e45ea442<br>466a0ba6-62e8-5d02-91d7-0418187a75c3<br>aa679112-fea2-56fc-8361-1475ee032d38 |
| G3-KNTT-1-B4 | 00afa08a-d649-5564-b0d3-50151f23bfcf<br>314ce625-681c-534f-9ef4-f8021f58bd8b<br>3bbe9d38-f524-5e31-8c46-783ffef4bc88<br>7023f734-487b-5a7c-86ee-3a93248f85af<br>90af3398-a0bd-5fde-a26b-b83253cd121f<br>92e86101-1001-510b-890b-758f761b96b4<br>ec174ef9-78d1-5b22-a276-9f279b54143f |

## g3-human-processing — Con người xử lí thông tin

Xác định thông tin con người tiếp nhận, việc bộ não xử lí thông tin đó và kết quả của quá trình xử lí trong các tình huống cụ thể.

17 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 7 câu hỏi, 7 lời giải, 3 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 10, supporting 0, chưa đủ căn cứ 7. Trạng thái định nghĩa trong hồ sơ: definition_updated; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ kntt3-b2-brain (sgk-kntt3 PDF [11] / trang in [10]), SHA nội dung `ef3793ddf765dbb367eaea77b92f0a3265b22625962ff6c31cc528ac054b09f9`: Bộ não là nơi xử lí thông tin, tạo ra quyết định, điều khiển các suy nghĩ và hành động của con người.
- Căn cứ ctst3-b2-brain (sgk-ctst3 PDF [10] / trang in [9]), SHA nội dung `3461a272f79e880dd03d355d061bd36d901bf7a58fff62f84de92db56b90d3ee`: Não bộ của con người là một bộ phận xử lí thông tin.
- Căn cứ kntt3-b2-singing (sgk-kntt3 PDF [10] / trang in [9]), SHA nội dung `3c8ff65e28eebd278b66d36ba732a124830d3a6840c673113c060019e99eff4b`: Khi hát, mắt theo dõi lời bài hát, tai nghe tiếng nhạc, bộ não kết hợp chúng lại tạo nên hứng thú, chuyển thành câu hát. Thông tin được thu nhận là lời và nhạc bài hát. Những thông tin này được bộ não xử lí, chuyển thành cảm xúc và hành động (hát).

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-A-B2 | 6eefd99c-c0a8-5b25-937f-0dedf79fa2d3<br>8c144683-e9bf-5b65-8540-805d2bc92b9a<br>e553a8df-d69d-56a6-a6d6-49fd042942d2 |
| G3-KNTT-1-B2 | 0d0f073f-c369-5c70-865e-176ac9179db5<br>13642f8b-221d-5f6f-afd6-7ba68e438b40<br>1e9ce2e5-b944-56c0-93fb-0f1d970594bf<br>2c724d73-6e4c-538b-bdca-f4b0d9661e71<br>35ac49e3-7a8b-5a1a-a06c-3f9e38af6511<br>5aa7fb30-8e63-5c51-bc56-4f5f284a1ea8<br>6a89db13-d935-547e-86c3-c4fe87e05ed0<br>81983af2-df2b-5897-a8da-8249aa804266<br>9eb890ae-abec-5ef9-8f55-779144b311ad<br>c48db182-7854-5a40-aefe-bd8435b08bf1<br>e0cd5cef-c294-5c4e-9127-41a69c970996<br>e5972faf-39a7-5f85-abdc-5d283dadc4ff<br>f88a55c5-4bb5-5b1d-9533-c36895316aa0<br>faf195d8-53f5-585d-bcff-bd43fb39dda0 |

## g3-info-forms — Tiếp nhận và dạng thông tin

Nhận biết giác quan tiếp nhận thông tin và các dạng chữ, hình ảnh, âm thanh trong tình huống cụ thể.

19 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 8 câu hỏi, 8 lời giải, 3 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 12, supporting 0, chưa đủ căn cứ 7. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ kntt3-b1-forms (sgk-kntt3 PDF [8] / trang in [7]), SHA nội dung `979f64c2c459c2fc7541f04835d210acdacdb62d6b64e3877b9f682d1d541d0d`: Thông tin có trong mọi sự vật, hiện tượng quanh em và được nhận biết qua các giác quan. Có ba dạng thông tin thường gặp là dạng chữ, dạng hình ảnh và dạng âm thanh.
- Căn cứ ctst3-b2-forms (sgk-ctst3 PDF [9] / trang in [8]), SHA nội dung `585881ad5428a6d23882e597201cb49b4156a10e0ca8313bef21e0bc1a1b18c7`: Thông tin thường được thể hiện ở ba dạng: chữ, âm thanh, hình ảnh.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A2-A2-B1 | 13e485db-2919-5082-bb35-c8b379ebdad5<br>a4250384-4010-572f-8483-f61b41f0fe25 |
| G3-CTST-A-B2 | 068d2960-a6a7-5c49-b1d2-a4c958753f05<br>09b45c8c-acc3-5d9e-bc45-1eb7adfcdb4a<br>63a9f683-bef4-5a74-b581-017decd8a497<br>6640cbea-8ab2-5b78-a0f1-d137f389b8bb<br>8ba1c7bb-553f-51c2-a2a0-155e30dd9514<br>b4f3eb84-e667-5dd9-a729-097d305046eb |
| G3-KNTT-1-B1 | 3e1ac371-a596-5e51-b6ec-41620cac6dea<br>49b8dc5d-4215-5804-ac5f-7d548b51efd8<br>4e8dd0d3-25ca-5979-a77d-a776dd156d99<br>501a9158-f82b-5857-8dd4-00bb961d6bd2<br>68370034-aaf7-55af-8fd3-6a9d906c320e<br>737fcccc-9623-5add-a012-57eb5bf29b0e<br>7c091a15-dc91-5ad3-bd07-687e008d575e<br>8e6d92d7-2b65-5b38-ac00-9b64cd9d2364<br>a64bfe13-1ae4-55b7-b1a5-5967f92f2aca<br>b97baa17-91c1-5746-a150-c430b8c66951<br>ce77eaca-b748-5a10-b6ac-0ef94b686b9c |

## g3-internet — Thông tin và sử dụng Internet

Nêu loại thông tin có thể xem, nghe trên Internet; dùng trình duyệt truy cập địa chỉ để xem nội dung phù hợp.

12 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 4 lời giải, 4 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 9, supporting 1, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b6-weather (sgk-ctst3 PDF [31, 32] / trang in [30, 31]), SHA nội dung `1235c3a74a87a6492de50e5761a4fd1b2dbb2cc67a9fd13849a1bbd8b7ff9cfc`: 1. Khởi động trình duyệt web. 2. Gõ khituongvietnam.gov.vn vào ô địa chỉ rồi gõ phím Enter. 3. Nháy chuột vào hình ảnh đám mây tại tỉnh, thành phố muốn xem tin thời tiết. Có thể nháy chuột vào dấu cộng, dấu trừ để phóng to, thu nhỏ bản đồ.
- Căn cứ ctst3-b6-music (sgk-ctst3 PDF [33] / trang in [32]), SHA nội dung `c60ba93ee7f9c95d6d4e94be6142fcf16c0a692d76e947ee60bbc332cad191e1`: 1. Khởi động trình duyệt web. 2. Gõ thieunhivietnam.vn vào ô địa chỉ rồi gõ phím Enter. 3. Nháy chuột vào mục Thư viện. 4. Nháy chuột vào mục Bài hát của thiếu nhi. 5. Nháy chuột chọn một bài hát. 6. Nháy chuột vào nút Play để nghe bài hát. Để nghe được âm thanh, máy tính cần phải có loa hoặc dùng tai nghe.
- Căn cứ ctst3-b6-diversity (sgk-ctst3 PDF [34] / trang in [33]), SHA nội dung `619cf53ae4a90312bb6688c0bcb8c3781de591774d201ea7849cbc02159adb55`: Em có thể tìm thấy trên Internet những thông tin không có sẵn trên máy tính. Internet là kho thông tin khổng lồ, đa dạng, phong phú, thường xuyên được cập nhật. Thông tin trên Internet do nhiều tổ chức, cá nhân cung cấp. Thông tin này dành cho nhiều đối tượng khác nhau: trẻ em, người lớn, bác sĩ, kĩ sư, ... Không phải mọi thông tin trên Internet đều phù hợp với lứa tuổi của em. Một số thông tin không đúng, không tốt, thậm chí có tính chất bạo lực.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-B-B6 | 06eb36bd-3e12-5e96-879f-4cee0dd355db<br>37e6db26-b038-57a5-9441-177abe3ba91a<br>3de00102-70fd-5d50-b93f-8a5492af59d7<br>405c428e-58be-5927-9c6c-867b51d4d004<br>49df1b13-c7ae-5fb1-bf28-b39306e1f716<br>56176841-7c0d-51c2-be71-21e23cdac1d1<br>7a0c314d-f069-51dd-ae8b-be207c6b918a<br>8cc4cc85-57d6-5d1c-a876-14d4b783fceb<br>b60fb601-6c1e-5f7c-a60e-241424409255<br>cbaec0c4-93a4-541a-83cc-fed9733f59aa<br>e2e2a4f4-0733-555b-955e-b64b75513156 |
| G3-CTST-F-B12 | 039e356b-2dc1-5332-acca-c1249d0d3b0e |

## g3-io — Thiết bị đưa thông tin vào và ra

Phân biệt chức năng đưa thông tin vào, đưa thông tin ra; nhận biết màn hình cảm ứng có cả hai chức năng.

11 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 3 câu hỏi, 3 lời giải, 5 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 6, supporting 0, chưa đủ căn cứ 5. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b3-input-output (sgk-ctst3 PDF [14] / trang in [13]), SHA nội dung `7dd4f76f1c8b78b17de8f55c965d52cfb64cce3c7216d70fc74ea75c807f2522`: Chức năng của bàn phím, chuột là tiếp nhận thông tin vào máy tính. Vì vậy bàn phím và chuột được gọi là thiết bị vào. Chức năng của màn hình, loa là đưa thông tin ra. Vì vậy màn hình và loa được gọi là thiết bị ra.
- Căn cứ ctst3-b3-touchscreen (sgk-ctst3 PDF [15] / trang in [14]), SHA nội dung `8b5a90ee57c0278d153d85b13a65493c37ad8da509920a302f00199a3ccc8417`: Màn hình cảm ứng của điện thoại thông minh, máy tính bảng vừa có chức năng tiếp nhận thông tin vào, vừa có chức năng hiển thị thông tin ra.
- Căn cứ cd3-a1-b2-touchscreen (sgk-cd3 PDF [10] / trang in [9]), SHA nội dung `2bf538add893910f86ce073d75f1f2883f52d69132f6d96a1785a771ce0b2e19`: Máy tính bảng, điện thoại thông minh và một số loại máy tính khác có màn hình cảm ứng. Có thể điều khiển máy tính qua màn hình cảm ứng này bằng ngón tay hoặc bút cảm ứng. Khi cần, bàn phím ảo được kích hoạt, hiển thị luôn trên màn hình. Những loại màn hình này cũng là thiết bị tiếp nhận thông tin vào.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A1-A1-B2 | 017e8b51-5a22-52f6-a052-ddf48718e2ee<br>f548e5b9-7c8a-5a0e-87c0-3443a14249cc |
| G3-CTST-A-B3 | 1297332e-08fc-538e-b425-4eab6393dc21<br>61ff3111-8c79-5d64-879a-8551efaf5dbb<br>b97f5e6f-d8a3-5c7a-8961-e828265b29f8<br>c1eae9a3-8a90-5986-8c2f-9bcea7bf3f2d<br>cb344105-4e17-5fc8-b4f9-0b528313b72f<br>fc921397-6327-5f37-9fc2-333601d6c820 |
| G3-KNTT-1-B3 | 48eec557-a6a2-5e2f-83f1-8094ce547685<br>b13e42ad-d3dd-5f93-887d-47464da3fd3b<br>dea9ac3a-97ca-56a9-8e68-96f8ad0ff2ba |

## g3-keyboard — Khu vực và hàng phím

Xác định khu vực chính, các hàng phím, vị trí phím và hai phím có gờ F, J.

33 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 14 câu hỏi, 14 lời giải, 5 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 24, supporting 0, chưa đủ căn cứ 9. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a3-b1-keyboard-rows (sgk-cd3 PDF [27] / trang in [26]), SHA nội dung `d935abbf5b5894913469a1294b81953902079f913729985d35ce23375256be85`: Khu vực chính gồm có năm hàng phím: hàng phím số, hàng phím trên, hàng phím cơ sở, hàng phím dưới và hàng phím chứa phím cách (dùng để gõ dấu cách giữa các từ).
- Căn cứ cd3-a3-b1-keyboard-zones (sgk-cd3 PDF [26] / trang in [25]), SHA nội dung `ea8c8dfcd7e788afd854a647ad06ab77a899f13cf1e99f01006d09b1a542e87c`: Bàn phím thường có bốn khu vực: khu vực phím chức năng, khu vực chính, khu vực phím số và khu vực phím điều khiển. Khu vực chính giúp em gõ chữ, gõ số và gõ các kí hiệu.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A3-A3-B1 | 01434112-00e2-5d0a-8d8d-4b317de97370<br>01e9c890-3aa6-515d-be49-0bab075695de<br>0d9493b9-0967-512b-baeb-4c201387e367<br>1433dc26-f3bb-54e1-b88a-6b4cf40a0bd0<br>23590af4-8ef4-56f2-a452-54f399657805<br>2788a89f-0ad2-5cbe-b419-0471ba57861b<br>2b9dc52a-ff06-55a8-af3e-bc4e59a6fa45<br>58bbd0a5-c45e-5f94-9e1e-133bb1978461<br>6a9e7a88-96f8-51ef-910e-ff02dc8bfb46<br>78c194ea-8379-52f1-ac98-597ed21c3646<br>a9343a0b-7f24-569f-8ab7-a9b7d05c4fc7<br>aabf3cba-7c9f-56b8-ab15-5c4b17ad6d7f<br>ac38d2aa-3ec2-511b-a80c-8bcab40c3abb<br>e1978143-3172-5ab5-9d48-4e91875c7cf7<br>eb7621ad-af89-5f25-a626-4ab181d0fbd5<br>fbfa3d10-f7e3-5a0c-b30c-bb6a8f90d683<br>fea21cb2-fd06-5748-8a97-7850ea8cc88a |
| G3-CD-A3-A3-B4 | 6aade2b0-0aae-537c-8ee7-aabcbf881144<br>b1825614-c78f-5dd3-bad7-e1e1579ecdc4 |
| G3-CTST-A-B5 | 134f3b09-ca7d-5cd4-813b-4d20b6772405<br>30c60dac-9794-5a77-befc-dc4a35fd8527<br>43d4ee83-c617-5566-a56f-751a998c61e5<br>7f28c6c4-2584-5145-948e-83f72e7bd117<br>8c6662a9-18f5-5476-9eeb-3cd84867e0dc<br>d4530bd4-39dd-5067-9f8c-4f5ad6292af0<br>fb406a5c-5a70-559b-b977-452aa513bdff |
| G3-KNTT-1-B5 | 10566b99-80bd-5642-8cc6-a6cfbabed16e<br>91ed2937-91ae-54c5-9e55-7918f16418c8<br>95ea3961-5706-5388-a1bb-394eefe947ef<br>96674147-5a74-519b-b133-f6efba48a773<br>b170d92b-03f6-5504-bb6c-c25328774938<br>e56f3b2a-1d6b-52e6-830c-a88334b8e890<br>edb83cd0-f53f-50df-85d4-f2681649b247 |

## g3-mouse — Sử dụng chuột

Nhận biết nút chuột, cầm chuột đúng và thực hiện nháy, nháy đúp, nháy phải, di chuyển, kéo thả và cuộn.

33 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 12 câu hỏi, 12 lời giải, 9 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 20, supporting 6, chưa đủ căn cứ 7. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a1-b3-grip (sgk-cd3 PDF [12] / trang in [11]), SHA nội dung `15965d3f829bed0efa991ff2e56bebfebe574ad22b835c238a14ed50bd911fbf`: Cách cầm chuột bằng tay phải: • Đặt cả lòng bàn tay lên chuột và đặt nhẹ các ngón tay lên các nút chuột. • Ngón tay trỏ đặt ở nút chuột trái, ngón tay giữa đặt ở nút chuột phải. Các ngón tay còn lại đặt tự nhiên ở bên trái và bên phải chuột. • Bàn tay và cổ tay ở vị trí thẳng hàng. • Cử động nhưng không vẹo cổ tay khi di chuyển chuột.
- Căn cứ cd3-a1-b3-operations (sgk-cd3 PDF [13] / trang in [12]), SHA nội dung `74bebf573b67cfcab1644ded2750dbc5ab576abfb0dac0774afb62b6198a3ea4`: Năm thao tác cơ bản khi sử dụng chuột: nháy chuột, nháy đúp chuột, nháy chuột phải, di chuyển chuột và kéo thả chuột. Ngoài ra, còn có thêm thao tác lăn nút cuộn chuột.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A1-A1-B3 | 06b8db32-b80a-5ea7-8db3-feb5d639b1c3<br>187952f9-3147-5d85-9b39-2208a0f52432<br>1f81e9e1-057a-59ea-a2d5-7a30e70821d8<br>209e1e7e-8b98-5b78-8052-8297acda071f<br>4d74a317-c9de-5f50-8b89-ced6921785b5<br>5bf2306e-ed97-5812-8fd1-0c918a5b4bad<br>740f3756-fb12-5724-85cc-4ab75027206f<br>77780092-b571-5b36-be8e-4fe2bd9f0616<br>8138e31d-80e8-521e-a3f0-d05f83b720cf<br>9df46de3-4c75-53b8-acc8-ac90a6ae0f3e<br>b1d5baba-73f5-5550-bcf7-0504bcfa8e72<br>b2f49875-4b88-5f6c-b126-741c7e52362b<br>cef12ce3-09e7-5ba2-9ede-08a40f872e38<br>ed1b6c07-45b0-53f5-86c6-65f70549fac4<br>f394de26-af95-5046-a35d-76c6575b2a43<br>fcab02d8-2d31-5af2-a667-0ecb6c9084b9 |
| G3-CTST-A-B4 | 1f7609e5-dc6f-5ad7-b75f-2a71a9a33d38<br>27cc1ba3-5040-5efd-ac28-f1d76cfa8a72<br>2fef0d65-dbc1-5352-ae45-0f63bd5428bb<br>783d6c5c-bc8e-58f0-8be5-ce1c7c222d2a<br>9a796d7d-73ff-58af-b0c8-0368416890a3<br>9a835bc6-a6b9-5a13-b0cb-a741019a3f94 |
| G3-KNTT-1-B4 | 00772492-903a-56dc-bdf5-21e39444ae0d<br>01f4e3d5-2f64-54d2-8643-c82024faa7a3<br>046eb582-bce9-51a9-a830-961362d88eff<br>26437b25-e891-5e16-87eb-3fe52a66565d<br>3f1d8895-bef2-5522-be24-eaf6f700103d<br>5f0af56f-eba5-5a48-b0c0-425dd6efdd74<br>74b58c05-9233-5be4-a81b-2169ecb98365<br>79c7d50b-df08-5f3b-aa63-88c3776e288d<br>95a10eec-21dd-5a60-bd64-f3a57a898917<br>ea79393d-13ad-54f0-930f-75314a846bb1<br>f3b25189-b77e-5f8b-8ade-8ea2cf5cf222 |

## g3-personal — Thông tin cá nhân và gia đình

Nhận biết thông tin cá nhân, gia đình và việc lưu trữ, trao đổi chúng qua máy tính.

6 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 2 câu hỏi, 2 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 6, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b9-personal-family (sgk-ctst3 PDF [49] / trang in [48]), SHA nội dung `0c73d27dd8ea88391dc945fa0985ffba1ee99dd911d93080a9cdbfddd4e8af93`: Tên, ngày sinh, số điện thoại, ảnh chụp, kết quả học tập của em, ... là thông tin cá nhân. Ảnh chụp gia đình, kế hoạch đi du lịch, địa chỉ nhà ở, giờ giấc sinh hoạt của gia đình em, ... là thông tin gia đình. Thông tin cá nhân, gia đình có thể được lưu trữ và trao đổi nhờ máy tính.
- Căn cứ ctst3-b9-exchange (sgk-ctst3 PDF [49] / trang in [48]), SHA nội dung `b7868141d0f24409b6508a4238e0c2c923286e1df907b8809d2fc48dbad57cc8`: Thông tin cá nhân, gia đình có thể được trao đổi qua thư điện tử, qua tin nhắn.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-D-B9 | 0c3a83cb-d0fb-54c4-b83f-80c4cf4e58e5<br>1f3d07e8-d359-5f20-a2ef-6eb06d4f6d6f<br>83f4ca67-7fd1-5a8f-9822-b8243897d7c7<br>87ab8296-09f4-5709-b4bd-6008fe963e19<br>8873406c-0c6f-5f5e-9201-c73528e8ff8d<br>e09f8ad1-d195-5f55-9d08-7c4bfe3c29fe |

## g3-power — Khởi động và tắt máy

Thực hiện khởi động, tắt máy đúng cách; giải thích tác hại của thao tác sai đối với thiết bị và dữ liệu.

30 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 11 câu hỏi, 11 lời giải, 8 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 23, supporting 0, chưa đủ căn cứ 7. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a1-b4-startup (sgk-cd3 PDF [14] / trang in [13]), SHA nội dung `f1dca9f91d3f51990fde019f5b829fd128aa5efc0955d642b49592a58ef2a9b9`: Các bước khởi động máy tính: 1) Kiểm tra đã bật điện (cắm điện). 2) Nhấn nút nguồn trên thân máy tính. 3) Bật công tắc điện trên màn hình.
- Căn cứ cd3-a1-b4-shutdown (sgk-cd3 PDF [15] / trang in [14]), SHA nội dung `4832d621171c57724fc5230347a45fa1ee679db573c76df488aa8942ac22ec3a`: Các bước tắt máy tính: 1) Nháy chuột vào Start. 2) Nháy chuột vào Power. 3) Nháy chuột vào lệnh Shut down.  Không nên nhấn, giữ nút nguồn trên thân máy để tắt máy tính. Không ngắt nguồn điện để tắt máy tính. Đối với hầu hết các màn hình hiện nay, thao tác bật và tắt màn hình thường không cần thực hiện. Màn hình tự chuyển sang chế độ chờ với nguồn điện tiêu thụ không đáng kể.  Nếu khởi động và tắt máy tính không đúng cách, sẽ gây tổn hại cho thiết bị và thông tin trong máy tính.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A1-A1-B4 | 1ac019b5-dac5-5eee-8a4e-3397954fed2b<br>1aeff74b-10b7-5899-ac6d-39d5c3d438f8<br>3661b3e9-3d21-5bd5-9125-0567d04ec44c<br>3ce8991b-e462-5363-917c-f94b0480c51e<br>504852a7-76d1-5dab-bf62-1095ccba923a<br>8f116a64-0ebe-5c0a-9f95-bb33c9225d0f<br>959fb332-5810-58ff-9d3f-702b2058c8f5<br>9c089be0-10a5-5638-a4b8-75ba1744f554<br>a04356e5-9e5f-5bcf-8e26-c866d2a4296c<br>a6e5ad55-268d-57fa-b827-74f5db83f3e5<br>aba9cf49-13c4-5cf1-a9d8-c3369702d2e2<br>bed21336-bfaa-51c5-b4f0-92dc0f1aecbb<br>f05cb491-d248-5864-954a-2bb296afc265<br>f4557725-971a-5c35-9460-7d56e912aacd<br>ff82a067-2c2c-585e-84ff-76966f42fcce |
| G3-CTST-A-B4 | 1a2b9483-b066-5de3-85dc-7c14673598e9<br>1e917299-6843-5ee4-991b-3133f1b3a7f2<br>1eb3d58e-21e9-587e-b613-7bcb7cc320e1<br>b51a3b66-a856-506d-9dab-81a2f0728ded<br>c9e8c3cc-b00d-5b16-9fe1-a052cffef448<br>d94a2d57-6b17-5dd6-8d57-06b39a5f1660 |
| G3-KNTT-1-B4 | 09adca00-ac06-5b14-921b-06e0c513d54d<br>1728ff1e-eb56-5c15-bdf9-794ac607d942<br>4ad0832d-28e0-5d9c-8720-76d5f29bc39a<br>7a274bfd-166b-5971-9b0f-67d028ecc2fe<br>7c9ace3b-6f1e-5264-9049-878ada91f52b<br>d605ed6c-9f4d-598e-b0df-b2e5721fdfa8<br>e6a0e233-2a4d-5dcc-946e-6ff7cab63433<br>ed202f7e-4bdb-522e-9905-ea4f2a2333eb<br>f6368361-4330-5c28-8276-9d498fb5c69c |

## g3-protect — Bảo vệ thông tin cá nhân

Giữ bí mật mật khẩu, hạn chế chia sẻ thông tin riêng và xử lí yêu cầu đáng ngờ từ người lạ.

6 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 2 câu hỏi, 2 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 5, supporting 0, chưa đủ căn cứ 1. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b9-password (sgk-ctst3 PDF [50] / trang in [49]), SHA nội dung `73323a27c1f16b1bfbaa65babfe9842d33ad96301f943702cc257932a065405d`: Một số người có thói quen lấy họ và tên, ngày sinh của bản thân, địa chỉ nhà để đặt mật khẩu cho hộp thư điện tử, tài khoản mạng xã hội, điện thoại, máy tính. Lợi dụng điều này, kẻ xấu có thể đoán được mật khẩu và truy cập, sử dụng tài khoản, thiết bị của nạn nhân để làm những việc xấu (lấy cắp thông tin, mạo danh để nói xấu, hăm doạ người khác, phát tán thư rác, ...).
- Căn cứ ctst3-b9-protect (sgk-ctst3 PDF [50, 51] / trang in [49, 50]), SHA nội dung `a2f2b69304a2f7a3a460ff1ae763028c36e6cca5ae9192112d32a1d2b7e9a8df`: Không cung cấp thông tin của em, gia đình em cho người lạ. Kẻ xấu có thể sử dụng để làm ảnh hưởng đến an toàn của em và gia đình. Không nháy chuột vào liên kết web (link) do người lạ gửi. Kẻ xấu có thể tạo những trang web giả mạo, khai thác thông tin cá nhân để lừa đảo, gây hại cho em và gia đình.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-D-B9 | 0a9e7d79-58dd-5a1e-9b92-b305b1af1ee7<br>161fb2c3-c420-53ea-b36f-1d40d6a76315<br>46479eaa-984d-5e67-9384-4c692e0f3783<br>52360a8b-7834-5d9e-88ea-3f7c3f5c19e0<br>bbc1c7d3-c4e9-5cfb-a102-74a645ecb2d2<br>c6db17c4-33e7-58bc-bdd2-b402f60fe2d7 |

## g3-slides — Các bước tạo bài trình chiếu đơn giản

Thực hiện mở phần mềm, nhập nội dung, lưu và trình chiếu theo ví dụ trong SGK.

1 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 0 câu hỏi, 0 lời giải, 1 chunk SGK. Chỉ có chunk SGK đã chọn; vẫn thuộc MVP.

Vai trò đề xuất: primary 1, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b12-presentation-steps (sgk-ctst3 PDF [71] / trang in [70]), SHA nội dung `fb6bd5124d10fc144de11b46a6d7367b0098757225ca37019f3b09110013b398`: Nháy đúp chuột vào biểu tượng MS PowerPoint để khởi động phần mềm. Nhập nội dung vào trang trình chiếu và lưu tệp trình chiếu. Gõ phím F5 để trình chiếu.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-F-B12 | 4adae84f-25c8-518b-836b-638fbb496297 |

## g3-task — Mô tả nhiệm vụ và sự trợ giúp của máy tính

Nêu cái đã cho, việc cần làm, kết quả cần đạt; xác định phần việc có thể nhờ máy tính trợ giúp.

9 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 3 câu hỏi, 3 lời giải, 3 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 5, supporting 0, chưa đủ căn cứ 4. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b15-describe-task (sgk-ctst3 PDF [78, 80] / trang in [77, 79]), SHA nội dung `9c49693a51c6b841ed56218e03f0c34112b429872261de004e726af56a4aa7a2`: Em cần biết rõ nhiệm vụ trước khi thực hiện. Cụ thể là cần biết được những gì đã có trước, cần làm việc gì hay kết quả cần đạt được là gì. Một nhiệm vụ (hay công việc) có thể được mô tả bằng cách chỉ ra những gì đã có trước, những gì cần làm hay kết quả, sản phẩm cần tạo ra là gì.
- Căn cứ ctst3-b15-computer-use (sgk-ctst3 PDF [81] / trang in [80]), SHA nội dung `94594dba2dcc62551426bafffbfced5c5e1789f919c174affb268cc71628cbec`: Công việc chuẩn bị bài trình chiếu của Trung có thể chia thành hai việc nhỏ hơn. Việc 1: Xem lại nội dung đã học về các máy tính thông dụng và lên ý tưởng trình bày trên trang trình chiếu. Việc 2: Tạo bài trình chiếu trên máy tính. Trong hai việc nhỏ hơn này, Trung cần sử dụng máy tính để thực hiện việc 2.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-F-B15 | 0635aadd-938d-5fe8-bfa5-b1afea7eb8e9<br>06489648-96e8-5484-8364-910a8ed2c12f<br>096014d8-1b73-5e71-aa97-76d2673d1339<br>19689101-520d-5710-a039-94cdaf31fa5a<br>6a50e4dd-0c96-5a82-8c8b-18eeadde5641<br>b5cfb28f-89e8-55a9-9be3-4248d60ff396<br>c3925594-9006-5ec7-a8fd-bd47d2d100a2<br>cf8e1972-db90-5d4a-a2dc-2c6331be0d2a<br>fefda859-3c6f-5ef8-a980-9e7b546af20f |

## g3-types — Các loại máy tính

Phân biệt máy tính để bàn, xách tay, bảng và điện thoại thông minh; nhận biết cách bố trí các bộ phận của từng loại.

23 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 8 câu hỏi, 8 lời giải, 7 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 15, supporting 0, chưa đủ căn cứ 8. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a1-b2-types (sgk-cd3 PDF [9] / trang in [8]), SHA nội dung `a93d62b5582b89dbfbd99d61cae7686e1e4b1c448c85a3f69f6d171e084fd8c2`: Có nhiều loại máy tính thông dụng khác nhau: máy tính để bàn, máy tính xách tay, máy tính bảng và điện thoại thông minh. Chúng được sử dụng phổ biến trong tất cả các hoạt động của đời sống và xã hội.
- Căn cứ kntt3-b3-portable-computers (sgk-kntt3 PDF [16] / trang in [15]), SHA nội dung `ddfad4e18b546ef76ff205d59eef721b8f9777df439c94f4445ae5fd639af615`: Các thiết bị như máy tính xách tay, điện thoại thông minh, máy tính bảng thường được thiết kế thuận tiện cho việc di chuyển nên các bộ phận như màn hình, bàn phím, chuột được gắn với thân máy. Máy tính xách tay có vùng cảm ứng chuột. Em có thể sử dụng chuột bằng cách di chuyển ngón tay trên đó.
- Căn cứ ctst3-b3-laptop (sgk-ctst3 PDF [13] / trang in [12]), SHA nội dung `62a37895c17bd0aa2f3e6c8314bdab88838aa73bdc31bb7f3fd64def851ed39a`: Máy tính xách tay nhỏ hơn, nhẹ hơn máy tính để bàn; bàn phím, vùng cảm ứng chuột gắn liền với thân máy; màn hình gắn với thân máy bằng bản lề, có thể mở ra, gập vào.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A1-A1-B2 | 017e8b51-5a22-52f6-a052-ddf48718e2ee<br>190b62b1-e3b8-5e0a-a3f0-57f46156feef<br>1e64b9b3-00e4-5323-9ead-20c54a24ece1<br>21726f26-803c-5c48-96b2-dc3917a6955f<br>38210ac0-576d-56d1-81f8-dfc7388f755f<br>3afba2c9-23a1-5a6b-82b1-70e492dcd088<br>46cf3f38-b2f8-5f3a-a29d-df2abac2e18b<br>4e99a8c7-b07e-5e83-a07b-d504d585c118<br>4eeb67df-0939-571b-95fe-d8488dc57051<br>54c80d4f-7dbc-54bd-b5f7-e859140fd3d4<br>71e2c40e-3532-5d4d-95de-4ebc5d7563ac<br>b08013ee-85e6-5556-89c0-f7a7d8e740e9<br>cf8d548f-9641-52c5-8e21-e83bbc6c4268<br>ee213128-9448-572d-91f7-b39fa13255b5 |
| G3-CTST-A-B3 | a63c6877-cba3-5e5b-bcfd-b232359cc86d<br>b006c2af-596b-5fc0-827a-ea03559727e7<br>b8d7395e-3f7c-56f5-b884-cf1c3ca5bd3d<br>d21ae1d2-b902-5613-af2c-45c1121b0d5c<br>e2ab7527-d94e-58cd-8dbb-3920742c9bf9<br>f7d7bb12-1a7d-5318-b516-ad0b895b8fb5 |
| G3-KNTT-1-B3 | a541cc5f-d284-58b9-bd31-68ede32b6aa1<br>bf94d798-3ff0-5177-8d84-3ec87aed0931<br>ce6a976e-b580-57c0-aaf0-1472669337c9 |

## g3-typing — Gõ bàn phím đúng ngón

Đặt tay đúng hàng cơ sở, dùng ngón được phân công gõ phím và đưa ngón về vị trí ban đầu.

34 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 13 câu hỏi, 11 lời giải, 10 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 23, supporting 1, chưa đủ căn cứ 10. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a3-b2-hand-position (sgk-cd3 PDF [28] / trang in [27]), SHA nội dung `cbd0e7c4ba7f53458d7ba83e7f34367082dc164ba901a102e7b0539d5840308c`: Tại hàng phím cơ sở, em cần đặt ngón trỏ trái và phải ở phím F và J (là hai phím có gờ). Các ngón còn lại bên tay trái đặt lên các phím A, S, D; bên tay phải đặt lên các phím K, L, ;. Đặt đúng các ngón tay trên hàng phím cơ sở sẽ giúp em thao tác gõ bàn phím nhanh và chính xác. Hai ngón tay cái đặt trên phím cách.
- Căn cứ cd3-a3-b3-fingers (sgk-cd3 PDF [30] / trang in [29]), SHA nội dung `b96024a41d05e1d0dfe449e8665b3df3d98e43fc08718b13eb76d0a485ba4bc7`: Tay trái: ngón trỏ gõ R, F, V, T, G, B; ngón giữa gõ E, D, C; ngón áp út gõ W, S, X; ngón út gõ Q, A, Z. Tay phải: ngón trỏ gõ Y, H, N, U, J, M; ngón giữa gõ I, K, dấu phẩy; ngón áp út gõ O, L, dấu chấm; ngón út gõ P, dấu chấm phẩy, dấu gạch chéo.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A3-A3-B2 | 2fbcd34c-b9bd-52d2-a2c0-7b7e048b9626<br>346f7db4-cc9a-5e1f-be8b-8c34898c2c4c<br>6f0963a3-0d81-569c-a30a-9f1508f0f728<br>76145271-6b07-5c8e-9bfc-8ebc194a0e66<br>9c58b99d-4b53-5b9b-ba50-5f287b155d8a<br>d2f2bf83-494e-5b09-9048-83dabc479af8<br>d3ff532c-9a29-5074-a10d-26cb18564498<br>f36ff76d-ee3a-5974-b93d-2b52d8ed9cd1 |
| G3-CD-A3-A3-B3 | 3413bbed-93a7-5bde-b311-6231953b239c<br>4ff460d6-8119-5876-981f-603485236a43<br>85bbfa69-bf8f-5b57-bab4-065215db2e15 |
| G3-CD-A3-A3-B4 | 035dc315-275c-520c-9919-1ca4c404cc9a<br>61d355c2-6010-5b1a-8bb1-83fd063d37de<br>7233ea37-a43e-5708-a7a2-2c4c15388675<br>8ac29c70-6afe-5c18-8f65-e58fe93cbf5a<br>a14c3806-8388-5743-9531-2cb9b0c5bc08<br>ceb80186-cae4-51fd-91dd-4357272df1b5 |
| G3-CTST-A-B5 | 16d8e659-97e1-5294-a24c-ec133e5464a0<br>27dd0889-6470-5e97-b9ac-64829ac7bc4c<br>68442768-f25a-5f03-ab49-89bf0ab17b54<br>6bcf37b8-928f-599e-a579-3d0af37f3937<br>9155dca8-070c-5ac1-883d-bee7f22a05a1<br>cab0a1ab-f728-586e-85da-8ce06067d736 |
| G3-KNTT-1-B5 | 07f92736-2d6c-5cce-ad13-273cb76f1bc7<br>10566b99-80bd-5642-8cc6-a6cfbabed16e<br>1d1e2e62-04dd-55a1-bb30-097e5bc7239c<br>52149d2f-0ddb-5d2a-bc7a-2540f92693a5<br>81e49423-01b1-5fe3-b560-be32098cb5e7<br>856ed702-7d15-5fc7-8eac-fde71a459e5b<br>8a8bcfdc-6cfc-5e5b-b075-d0da3c083a2b<br>95ea3961-5706-5388-a1bb-394eefe947ef<br>ae95a0e8-1aae-5327-beb1-3599eb22dddf<br>b170d92b-03f6-5504-bb6c-c25328774938<br>ec556476-7c57-5cea-9fc0-d22f8cbb9b28 |

## g3-typing-app — Luyện gõ với phần mềm

Chọn bài luyện, luyện gõ và đọc kết quả tốc độ, độ chính xác trong phần mềm của bài học.

17 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 6 câu hỏi, 6 lời giải, 5 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 15, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd3-a3-b2-rapidtyping (sgk-cd3 PDF [28, 29] / trang in [27, 28]), SHA nội dung `30c0bceb9edd07f454a5e0f40aa949a4ec5eacba0e495698a53d0740d9471956`: RapidTyping là phần mềm giúp em tập gõ 10 ngón trên bàn phím chính xác và nhanh hơn. Hướng dẫn chọn bài luyện tập: Bước 1. Nháy chuột vào EN 1. Introduction. Bước 2. Nháy chuột vào bài luyện (1. Basics - Lesson 1). Đặt các ngón tay đúng cách trên hàng phím cơ sở: mỗi ngón tay chỉ gõ các phím cùng màu tương ứng. Gõ đúng theo các chữ cái hiện ra trên màn hình. Giữa các chữ cái em gõ dấu cách (space).
- Căn cứ cd3-a3-b2-result (sgk-cd3 PDF [29] / trang in [28]), SHA nội dung `f6e69ca0faf781be09df98f33d36a715e1d29072089d43b151f040689b40d0fc`: Bạn Văn Giang tập gõ theo hướng dẫn. Khi kết thúc, phần mềm RapidTyping báo kết quả: - Tốc độ gõ (speed): 34 từ/phút (34 WPM). - Độ chính xác (accuracy): 94%.
- Căn cứ ctst3-b5-results (sgk-ctst3 PDF [30] / trang in [29]), SHA nội dung `9a495b0fdb11cffefb23703fb7d7f1533b9b50fff237018f2c233bc088d740f3`: Kết thúc bài luyện tập, phần mềm hiển thị kết quả về tốc độ, độ chính xác và độ trễ. Có thể chuyển sang bài tiếp theo hoặc luyện lại bài vừa thực hiện. Trong mức 1. Introduction, mục Basics, Lesson 1 luyện hàng phím cơ sở, Lesson 6 luyện hàng phím trên, Lesson 7 luyện hàng phím dưới. Nắm rõ và thành thạo quy tắc gõ bàn phím giúp gõ nhanh và chính xác.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CD-A3-A3-B2 | 05169fe7-c751-574b-8c5b-66cea50baadf<br>0c5e591a-5abc-5fe5-b1aa-89b4db5bdb3b<br>28bdb5ac-a868-55da-9534-6b7d5302eaec<br>47534936-e4d1-5d97-896f-61ae5ac82043<br>6b286a67-d7b4-5ac0-b5aa-b63b44d4b95c<br>7dc0d4b8-a674-5737-8ae4-5f227983d3e8<br>8bf1c782-8363-57aa-84e2-ba1b3c8abaeb<br>d227be92-e583-5d25-90f1-b243bfcec098 |
| G3-CD-A3-A3-B3 | 4a46845d-f222-5dda-a190-68e1d43a9e9c |
| G3-CTST-A-B5 | 594eb028-52eb-5e1e-9645-6051f23e3d67<br>683807fd-9586-5944-817d-48c1208b5ca2<br>6cdb0431-cb6f-5241-aab9-4bf60bb8e4e7<br>91d14002-aaf8-5e7c-a946-bcb0f07cda4e |
| G3-KNTT-1-B5 | 67208ad8-950d-5493-aca5-1fc80a58966f<br>810904cc-b7f2-5778-ae3d-f267e5cb218b<br>81e49423-01b1-5fe3-b560-be32098cb5e7<br>8c4e4a9c-0ad1-571b-932c-753ddb2fe867 |

## g3-web-safe — Nội dung Internet phù hợp

Nhận biết nội dung phù hợp lứa tuổi và nhờ người lớn hướng dẫn khi gặp nội dung không phù hợp.

5 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 2 câu hỏi, 2 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 3, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ ctst3-b6-appropriate (sgk-ctst3 PDF [35] / trang in [34]), SHA nội dung `1e3b2742d990f05752b2becbb6b3352abc6fc3a1553b004930ba273a533e6a73`: Phim kinh dị, bạo lực có thể làm em sợ hãi. Khi truy cập Internet, em cần được sự cho phép, hướng dẫn và đồng hành của thầy, cô giáo hoặc cha mẹ. Trên Internet có những thông tin không phù hợp với lứa tuổi của em.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G3-CTST-B-B6 | 56176841-7c0d-51c2-be71-21e23cdac1d1<br>5c729894-d8a6-5b69-aee5-42e548adb6ec<br>83af2e45-f44a-5ac9-87ee-33759a1ce648<br>8cc4cc85-57d6-5d1c-a876-14d4b783fceb<br>e7da2795-1a59-5651-b7b6-dd37abf45c7a |

## g4-care — Sử dụng và bảo vệ máy tính

Nhận biết thao tác hoặc phần mềm gây lỗi, hỏng thiết bị, mất dữ liệu; sử dụng máy tính đúng cách.

3 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 1 câu hỏi, 1 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 3, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-a1-b2-errors (sgk-cd4 PDF [9] / trang in [8]), SHA nội dung `b0e3a23ee393e56edad3b301e742bad3270a0530ab135af5ebe858a9ad2af271`: Tắt máy đột ngột có thể làm việc đọc, ghi trên ổ đĩa bị ngắt; phần mềm đang mở chưa được đóng lại, ổ đĩa có thể bị hư hại và phần mềm bị lỗi. Mở quá nhiều phần mềm hoặc thực hiện thao tác bất thường mà phần cứng không đáp ứng được có thể làm máy bị treo. Truy cập trang web độc hại có thể làm máy tính bị nhiễm virus, gây hỏng phần mềm, hoạt động chậm hoặc khởi động không dừng.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-A1-A1-B2 | c599d995-0a7b-5b2a-a86d-24fe0688478f<br>c70adc1a-d3d0-5d72-b20a-b666fc7e6942<br>dc38b91d-b564-5590-8479-ed47d5de3cb7 |

## g4-file-ops — Thao tác tệp và thư mục

Nhận biết và thực hiện tạo, xoá thư mục, đổi tên, xoá tệp; hiểu ảnh hưởng khi xoá thư mục chứa dữ liệu.

5 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 2 câu hỏi, 2 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 4, supporting 0, chưa đủ căn cứ 1. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-c2-b1-commands (sgk-cd4 PDF [21, 22] / trang in [20, 21]), SHA nội dung `34cd3ca396f1e7f7370c518123de80bfee0829919fac207010b493df77ecba33`: Để tạo thư mục: mở thư mục sẽ chứa thư mục mới, chọn lệnh New folder trên dải lệnh Home, gõ tên và gõ Enter. Để đổi tên: chọn tệp hoặc thư mục, chọn Rename, gõ tên mới rồi Enter. Để xóa: chọn tệp hoặc thư mục rồi chọn Delete. Khi xóa một thư mục thì mọi thư mục, tệp bên trong nó cũng bị xóa. Cần thận trọng, không xóa tệp hoặc thư mục khi chưa được phép.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-C2-C2-B1 | 430b6774-9655-5dc1-a3d1-d08484a9583d<br>6bd3e43e-4462-5d69-9327-02341fbc7a86<br>771202e7-8867-5ad6-875a-3350dbdd01e9<br>a0472165-3872-57df-94ac-8c4bd90fb49f<br>dee2f70e-f93b-5844-b9ea-8881e7bfbb07 |

## g4-fluency — Luyện gõ bàn phím đúng cách

Giải thích lợi ích gõ đúng cách, duy trì vị trí tay và luyện gõ đoạn văn để tăng tốc độ, độ chính xác.

8 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 3 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 8, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-a2-b2-benefits (sgk-cd4 PDF [12] / trang in [11]), SHA nội dung `2b65dd86a1f13caaea1bf06829fdd5ca5923179c0c429e1d49ab6ae9bfc5e0c9`: Gõ bàn phím đúng cách giúp gõ nhanh và chính xác mà không cần nhìn bàn phím, nhờ vậy tập trung được vào nội dung cần gõ. Chăm chỉ luyện tập gõ đúng cách trên các hàng phím giúp tăng tốc độ và nâng cao độ chính xác; tạo thói quen nhận biết đúng vị trí các phím và tăng khả năng tập trung.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-A2-A2-B2 | 00defde4-dcea-592e-981a-3251f0d45ad9<br>262e41b5-82aa-5b7c-bb5e-eb287a47f19d<br>2bc546f8-cb35-59a5-a550-1de66903280b<br>45c62d32-219b-5f1a-9f71-15e9f3bd372c<br>82e89594-7238-5878-b2a4-0d008d8fd70a<br>8dcd8bed-8806-57c6-813b-15c9977d3eb7<br>ae5c9f66-2c6f-5f7a-97fa-16e4c0568b4a<br>dc043a76-76c9-5f4e-a917-d0fe85253a0c |

## g4-hardware — Phần cứng máy tính

Nhận biết thiết bị bên trong, ngoại vi và chức năng cơ bản, kể cả lưu trữ mở rộng.

10 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 4 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 9, supporting 0, chưa đủ căn cứ 1. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-a1-b1-hardware (sgk-cd4 PDF [6] / trang in [5]), SHA nội dung `074c1eae585465c63a69758890eedbb133fb795ea39ab22ae8ad76f0bedea765`: Phần cứng là những thiết bị của máy tính ở bên trong và bên ngoài thân máy. Thân máy cũng được xem là một thiết bị phần cứng. Các thiết bị phần cứng bên ngoài thân máy được gọi là thiết bị ngoại vi. Các thiết bị ngoại vi giúp máy tính tiếp nhận, đưa ra thông tin hoặc mở rộng khả năng lưu trữ. Ví dụ: máy in bổ sung chức năng in thông tin ra giấy; modem bổ sung chức năng nhận và gửi thông tin trong mạng máy tính.
- Căn cứ cd4-a1-b1-internal (sgk-cd4 PDF [7] / trang in [6]), SHA nội dung `50b5d4a70dd207cae6fef862ee7f0180c47c1795f5bcc8d27e5516b35775d9b1`: Bộ vi xử lí thực hiện các tính toán, xử lí thông tin. Bộ nhớ ngoài lưu trữ thông tin. Bộ nhớ trong chứa thông tin lấy từ bộ nhớ ngoài để tính toán, xử lí. Bảng mạch chính kết nối các thiết bị với nhau. Bộ nguồn cung cấp điện cho máy tính hoạt động.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-A1-A1-B1 | 22f5a0c1-7fee-5f7a-a0a1-b7bd7fdb2e86<br>37d1fae3-54a9-5c87-bf5e-a9991626adaf<br>53cbf9d5-9672-5194-920b-81db0b75a837<br>5e5abca5-ae72-5f06-90b5-aa4e79b0f9db<br>6afc56fe-53a0-5770-ae5e-b12406083f06<br>793bb944-e02a-5bbf-b1e4-3bc71ad9d3e4<br>9b305054-c194-56f8-a2e8-51ab0db8735e<br>b123eb80-aa0c-5787-8d2f-66edca8b8524<br>bf9580be-5a61-584a-ba55-65219b9cd3b8<br>f8e0958d-6585-5d6f-9fd7-b40f4de7d9bf |

## g4-number-keys — Gõ hàng phím số

Nhận biết hàng phím số, ngón tay phụ trách và gõ số đúng cách rồi trở về hàng cơ sở.

9 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 3 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 7, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-a2-b1-fingers (sgk-cd4 PDF [10] / trang in [9]), SHA nội dung `4b79edd48baf2ecaf9811d1637758a9847cae73e83575fd7ecff2bf104e1cd19`: Tay trái: ngón út gõ 1, ngón áp út gõ 2, ngón giữa gõ 3, ngón trỏ gõ 4 và 5. Tay phải: ngón út gõ 0, ngón áp út gõ 9, ngón giữa gõ 8, ngón trỏ gõ 6 và 7. Cần đặt đúng vị trí các ngón tay trên hàng phím cơ sở khi gõ các phím trên hàng phím số.
- Căn cứ cd4-a2-b1-steps (sgk-cd4 PDF [11] / trang in [10]), SHA nội dung `2d6b154bdf59dbff958b5c9cf8114a0d5641fa2aec6ae5273369793f5862b61d`: Luôn đặt các ngón tay đúng vị trí trên hàng phím cơ sở. Khi cần gõ các phím ở hàng phím số, các ngón tay đưa lên gõ đúng phím số được phân công. Sau khi gõ xong, đặt các ngón tay về lại đúng vị trí trên hàng phím cơ sở.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-A2-A2-B1 | 26022bdd-a849-5f02-b27e-cab284c65acc<br>59fdce50-e648-5578-9331-1324f5622943<br>65517336-684c-5aa4-ac9c-15422cf03fbf<br>922a219f-d228-5afd-b71e-59064ce0e7d0<br>a06fa0c3-b45d-5bcb-b1b8-e6ffab98eddd<br>b3fe5757-5c06-552f-bcbd-bffe39691ae7<br>b519321f-fa4e-55ae-9dd4-678012abf415<br>db00c247-ca1f-52df-999e-9958296139f4<br>e00a8f15-e5a2-5f0a-8858-2f2cc6a111bb |

## g4-permission — Tôn trọng quyền sử dụng phần mềm

Phân biệt phần mềm miễn phí và có phí theo ví dụ SGK; tôn trọng điều kiện và sự cho phép sử dụng.

7 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 3 câu hỏi, 3 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 6, supporting 0, chưa đủ căn cứ 1. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-d-b1-permission (sgk-cd4 PDF [27, 28] / trang in [26, 27]), SHA nội dung `1887d8f27a3e82026f1ce4641faf656fe035ac69a2f2055e6a694dc8d63f8915`: Có phần mềm được sử dụng miễn phí và có phần mềm phải trả phí để được sử dụng. Chỉ được sử dụng phần mềm khi đã được cho phép. Đối với phần mềm không miễn phí, cần mua bản quyền trước khi sử dụng. Dùng phần mềm không có bản quyền là không tôn trọng quyền tác giả. Ví dụ trong SGK: RapidTyping, Mouse Skills là phần mềm miễn phí; Windows 10 và Microsoft Office 365 là phần mềm không miễn phí.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-D-D-B1 | 0e88b4da-e0ba-50bb-b222-32fb238bab25<br>14933981-1c30-55e3-ba81-d203bafeec04<br>18818a30-2526-539a-9ef4-a0b05e2e00b5<br>294e8d3c-d060-5f17-9402-8932d60c4b55<br>55863860-1633-50ef-a544-2c63a0a96f3d<br>68d42d4a-4c1e-5e4d-9b2a-d491459692b7<br>9bb49057-43c4-57d5-9448-91532f622695 |

## g4-search — Tìm kiếm thông tin trên Internet

Chọn từ khoá, dùng trình duyệt và máy tìm kiếm, xem kết quả và tìm hình ảnh theo nhiệm vụ.

19 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 8 câu hỏi, 8 lời giải, 3 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 17, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-c1-b1-search (sgk-cd4 PDF [17, 18] / trang in [16, 17]), SHA nội dung `8316c472d4eebb1dde53ddd7daa2fcf4ae49bdf8ab6aedcc0097ff5b4a753084`: Máy tìm kiếm là phần mềm dùng để tìm kiếm thông tin trên Internet. Muốn tìm thông tin, cần sử dụng trình duyệt Internet để truy cập trang web có máy tìm kiếm. Từ khóa là từ hoặc cụm từ thể hiện nội dung thông tin muốn tìm. Máy tìm kiếm trả về danh sách các trang web chứa thông tin liên quan đến từ khóa.
- Căn cứ cd4-c1-b1-steps (sgk-cd4 PDF [18] / trang in [17]), SHA nội dung `4372932c45298ef28f16c6bf7202f2590c4f7fa17e29503ef036bd8268436021`: Bước 1: Khởi động trình duyệt Internet. Bước 2: Truy cập vào trang web có máy tìm kiếm. Bước 3: Nhập từ khóa vào ô tìm kiếm. Bước 4: Gõ phím Enter để bắt đầu tìm kiếm, sau đó lựa chọn kết quả. Cần xác định từ khóa phù hợp với thông tin muốn biết.
- Căn cứ cd4-c1-b2-images (sgk-cd4 PDF [19, 20] / trang in [18, 19]), SHA nội dung `f156d67c148f59e823f1fded27f1841d5fd61493dbb3413de5150dd62c9da34d`: Từ khóa cần phù hợp với thông tin muốn biết. Kết quả tìm kiếm trên Internet có thể là văn bản, hình ảnh hoặc video. Để tìm hình ảnh: khởi động trình duyệt, truy cập máy tìm kiếm, nhập từ khóa rồi gõ Enter; chọn mục Hình ảnh để xem các hình ảnh tìm được. Có thể nháy chuột vào một kết quả để xem ảnh rõ hơn.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-C1-C1-B1 | 00c9ea1a-4d5c-58f8-a142-5ac7b9b7f600<br>03ca7ce6-7cfe-5559-a024-20f3dcda84c9<br>0d8adb8b-1615-5792-8525-3577ba669a6f<br>1a5f8c25-5500-5303-ac29-b03ac342049d<br>278cd43c-c270-5224-9ae1-797199edbdbc<br>280b7ba5-d525-55c0-857a-67904beb0def<br>3380b3c3-a622-598d-916a-5a452c46fe69<br>4f1daff5-477a-54a8-844b-cd3615dffeb0<br>a1a6e6fe-249c-5dc3-baca-515d0a5fb634<br>cda59b3d-763d-554d-9fa1-a7882bf7ff72<br>d82c8103-be3f-5fdf-982f-2d42c7a313ba<br>dd24dd2f-d9bc-5faf-a171-caa03c897db0<br>e2b8e3b5-1d3f-53d9-9811-513efae4b430<br>f92cb8b5-8350-5e52-aae4-3415cb138406 |
| G4-CD-C1-C1-B2 | 8e0fedf7-c5ac-5ae9-aead-35e2113ab150<br>9d3e91c3-2849-53c0-8b43-3da4eb207d2f<br>ab19129c-05e9-56b3-a547-d089e8f765eb<br>b40aaf22-3332-588d-aedd-db4edf7c0db0<br>ce8aeb6f-e105-571f-85d6-31a81b2a4581 |

## g4-slide-format — Định dạng văn bản trên trang chiếu

Chọn văn bản để định dạng phông, cỡ, kiểu, màu và dấu đầu dòng trên trang chiếu.

10 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 4 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 6, supporting 0, chưa đủ căn cứ 4. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-e1-b2-format (sgk-cd4 PDF [31] / trang in [30]), SHA nội dung `84f2575c5425dffe7f0a999843bc063a4209a7b7e38891cbba104114bf33f1dc`: Trước khi định dạng, kéo thả chuột để chọn khối văn bản cần định dạng. Các lệnh trong nhóm Font trên dải lệnh Home cho phép thay đổi phông chữ, kích thước chữ, màu chữ và kiểu chữ. B là in đậm, I là in nghiêng, U là gạch chân. Để gõ chữ hoa, nhấn Caps Lock; khi đèn Caps Lock sáng, chữ gõ vào là chữ hoa. Nhấn Caps Lock lần nữa để chuyển về chữ thường.
- Căn cứ cd4-e1-b2-bullets (sgk-cd4 PDF [32] / trang in [31]), SHA nội dung `509d120254c01892b5ee0ba444dfa4ef7420da9109a3fc4ea3ecda9b93256ec2`: Các dấu đầu dòng thường dùng để liệt kê nội dung của một danh sách. Chọn khối văn bản cần trình bày, chọn thẻ Home, nhóm Paragraph, chọn Bullets để mở danh sách dấu đầu dòng; nháy chọn một kiểu dấu đầu dòng. Chọn None để hủy dấu đầu dòng.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-E1-E1-B2 | 1d2b47c4-5cec-55ff-815c-399e2a7337ee<br>2bcbfbf6-d3d0-553d-8927-8a49623e8042<br>79079188-bbb8-5eec-9b8b-55c839cef8e3<br>87478b19-ecb2-59cd-8158-5e4591454287<br>a0dbeafb-6713-534b-8c85-e181dd19fd1d<br>b62fb2bc-8064-5e97-953a-0c87a2c04ed2<br>bc0bb894-f6af-5e6b-b72a-00ea0eaca015<br>dd1cf84f-f96e-5e06-b4ae-792e78496581<br>f29b6675-613b-5b69-a1f5-b4025415d4ad<br>f33bae5f-b9c6-5498-aa1f-b760fa3ee598 |

## g4-slide-save — Lưu bài trình chiếu

Lưu bài trình chiếu vào vị trí và tên tệp được yêu cầu.

6 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 1 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 3, supporting 3, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-e1-b3-save (sgk-cd4 PDF [34] / trang in [33]), SHA nội dung `1c972526111e21b91fa78219e771d27b074348bfaf2eacc3bd57e89d677c9855`: Để lưu tệp trình chiếu vào thư mục: chọn Save trên bảng chọn File; chọn Browse; chọn This PC và thư mục lưu tệp; đặt tên cho tệp; chọn Save. Lưu tệp đúng thư mục giúp tìm kiếm và quản lí tệp cho các lần sử dụng tiếp theo.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-E1-E1-B1 | 6331eb47-d0f3-50fb-ba4c-a0b3c373bf8a |
| G4-CD-E1-E1-B2 | 4ab7ea70-045d-52d4-a7a4-b5d781810627 |
| G4-CD-E1-E1-B3 | 42a5a4a1-cee9-529e-9841-e3d59c2e315d<br>6052baf8-b335-5bb1-848e-51d4c4e511f9<br>64ae4346-44a2-598b-9499-cb1035073a96<br>ff96da7c-e525-5ad3-8319-906db07dbae4 |

## g4-slides — Tạo và bố trí trang chiếu

Khởi động phần mềm trình chiếu và tạo trang chiếu đơn giản bằng cách thêm trang, chọn bố cục phù hợp, nhập văn bản và chèn ảnh theo yêu cầu; phân biệt với thao tác lưu, định dạng và tạo hiệu ứng.

14 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 7 câu hỏi, 5 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 12, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: definition_updated; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-e1-b1-start (sgk-cd4 PDF [29] / trang in [28]), SHA nội dung `1b83ba85314c3faf938f8b3599fb5fa4f0fe0f6f7f40223030966d794de1e886`: Có thể kích hoạt phần mềm trình chiếu bằng biểu tượng hoặc bảng chọn Start. Với giao diện trong SGK: nháy chuột chọn Start, chọn thư mục Microsoft Office rồi chọn PowerPoint. Để ra khỏi phần mềm, nháy chuột vào nút X ở góc phải phía trên cửa sổ phần mềm.
- Căn cứ cd4-e1-b1-layout (sgk-cd4 PDF [30] / trang in [29]), SHA nội dung `deaa3fcaf6608cef487d2a2f714b4a737577dabb62d0778b6c501a7c221d526c`: Bài trình chiếu có hai kiểu trang chiếu chính: trang đầu và trang nội dung. Trang đầu giới thiệu chung nên sử dụng bố cục Title Slide; trang nội dung chọn bố cục phù hợp. Để chèn trang chiếu: chọn Home, chọn New Slide rồi chọn kiểu bố cục. Để chèn ảnh: chọn biểu tượng Pictures trên trang chiếu, chọn thư mục chứa ảnh, chọn ảnh và nháy Insert. Cũng có thể dùng lệnh Pictures trên dải lệnh Insert.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-E1-E1-B1 | 058ab91a-52f3-5416-825c-cf9996de06c7<br>18447295-8c6d-5170-be3b-b974b6362760<br>30b19561-1287-5dcc-8237-36fa25354962<br>3dec3a58-c9a5-5e94-bc04-558460bdc7f5<br>5283edc7-e68a-508e-a34f-fcbbf4e900af<br>6331eb47-d0f3-50fb-ba4c-a0b3c373bf8a<br>69a7604f-22ea-5854-bb7e-225fc944fb22<br>883259d5-ad6f-560a-ae04-c0481ae28c45<br>a0447f92-53d7-5092-930d-c0b2f25112cb<br>a541604e-2554-5af6-ae33-8120466c0595<br>a658b4e0-54e8-593e-b158-15d838c995ec<br>baa9c6b7-54a9-5923-aa07-a1690551abf8<br>dde95a25-ef5c-5f73-89ed-e4d24e50ab3f |
| G4-CD-E1-E1-B2 | 4ab7ea70-045d-52d4-a7a4-b5d781810627 |

## g4-software — Phần mềm và quan hệ với phần cứng

Nêu chức năng phần mềm và giải thích phần mềm điều khiển phần cứng để thực hiện công việc.

6 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 2 câu hỏi, 2 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 5, supporting 0, chưa đủ căn cứ 1. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-a1-b2-relationship (sgk-cd4 PDF [8] / trang in [7]), SHA nội dung `cb3ff67fe0f835d1b95d1f873f1f836e64aba27c7beeabf21b2307dfa76048e1`: Phần mềm và phần cứng có mối quan hệ phụ thuộc lẫn nhau. Phần mềm thực hiện được chức năng của mình nhờ phần cứng. Phần cứng hoạt động được nhờ hướng dẫn của phần mềm. Ví dụ, phần mềm trình chiếu tạo bài trình chiếu nhờ có phần cứng; phần cứng trợ giúp tạo bài trình chiếu nhờ hướng dẫn của phần mềm trình chiếu.
- Căn cứ cd4-a1-b2-software (sgk-cd4 PDF [8] / trang in [7]), SHA nội dung `92baf9f5a58cd48e88adb7ff5dbd699a32b63cdfd42c0016817f1fc86cf985f4`: Các biểu tượng phần mềm ở Hình 1 lần lượt là Scratch, PowerPoint, Word, Google Chrome và UniKey. Đây lần lượt là phần mềm lập trình trực quan, trình chiếu, soạn thảo văn bản, duyệt web và gõ tiếng Việt có dấu.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-A1-A1-B2 | 260af9ba-fb57-5eef-9b6c-1989048f5249<br>54809ebb-ab94-5417-b142-8cca3bcab68c<br>6eba6a71-19d6-5f7e-b87a-450f6ab7b67b<br>a5520543-37a6-5cba-928c-624c395a8304<br>b6ec8cb8-8dd2-5c01-b6d1-702b0a746661<br>fb28213f-b91c-5386-9a33-889a8cea829f |

## g4-transition — Hiệu ứng chuyển trang chiếu

Chọn và áp dụng hiệu ứng chuyển giữa các trang chiếu theo yêu cầu.

2 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 1 câu hỏi, 0 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 2, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-e1-b3-transitions (sgk-cd4 PDF [33] / trang in [32]), SHA nội dung `75378dae3003dce7c791e407def54c2c1317127154741472f7258a3233b8dc0a`: Để tạo hiệu ứng chuyển trang: chọn trang chiếu, chọn dải lệnh Transitions, chọn một kiểu hiệu ứng chuyển trang. Để bỏ hiệu ứng: chọn trang chiếu, chọn Transitions rồi chọn None. Hiệu ứng giúp bài trình chiếu hấp dẫn hơn, nhưng không nên sử dụng quá nhiều vì dễ gây mất tập trung.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-E1-E1-B3 | 588c4406-57a9-5e73-90fa-8a9627d25a39<br>6052baf8-b335-5bb1-848e-51d4c4e511f9 |

## g4-web-info — Thông tin trên trang web

Nhận biết chữ, ảnh, âm thanh, video, siêu liên kết và vai trò liên kết trên trang web.

10 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 4 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 9, supporting 0, chưa đủ căn cứ 1. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-b-b1-information (sgk-cd4 PDF [13] / trang in [12]), SHA nội dung `81a3926934a57b919db7e2ce5cbdca18d8efd2dcfa5fa7b1ea53c4ffc2732d14`: Thông tin trên Internet thường được truy cập thông qua các trang web. Các loại thông tin chính trên trang web dễ nhận biết là văn bản, hình ảnh, âm thanh và video. Video kết hợp các loại thông tin này.
- Căn cứ cd4-b-b1-hyperlink (sgk-cd4 PDF [14] / trang in [13]), SHA nội dung `84bca074451acf357373b8ddea3d009cc03c914bc8291cc2ecece8e1f80bfa27`: Một đối tượng trên trang web, ví dụ văn bản hay hình ảnh, có thể chứa một liên kết, gọi đầy đủ là siêu liên kết. Khi di chuyển chuột vào đối tượng chứa liên kết, con trỏ chuột biến thành hình bàn tay. Nếu nháy chuột vào liên kết, sẽ mở ra một trang web mới. Siêu văn bản chứa nhiều loại thông tin như văn bản, âm thanh, hình ảnh, video và các siêu liên kết. Trang web là siêu văn bản.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-B-B-B1 | 1b5d0bc8-a34e-5b23-a270-795e497954ee<br>38754262-1202-5132-95df-8eb78557ce04<br>59d3be91-5cb3-5131-a5fe-efbf82967090<br>5d40fcaf-34c8-5295-8399-1544e52f8f48<br>60ab2c03-1e22-50dc-bc20-72befc9e6ead<br>8116aea2-edcf-584f-916b-5dfb3b978b69<br>a5d3bc8e-741e-5459-b338-71eaa6a29b0b<br>c6bee414-3bbf-52ab-ac56-9b1031397f0b<br>e456f0d1-13e1-5973-ac82-9a63d063d1cd<br>e505ad4e-b2f4-5ff2-8ef7-56b38674d8bd |

## g4-web-safe — Trang web không phù hợp

Nhận biết nội dung và nguy cơ của trang web không phù hợp lứa tuổi; tránh truy cập và nhờ người lớn.

10 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 4 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 9, supporting 0, chưa đủ căn cứ 1. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd4-b-b2-address (sgk-cd4 PDF [15] / trang in [14]), SHA nội dung `b66ba5463332be8de040172c0c35a2918da2b051ff091542f932b775aafd62a5`: Thanh địa chỉ của phần mềm duyệt web chứa địa chỉ trang web đang mở. Dựa vào tên hoặc địa chỉ trang web, có thể đoán thông tin trên trang thuộc chủ đề, lĩnh vực nào và có phù hợp với mình không, từ đó quyết định nên hay không nên truy cập.
- Căn cứ cd4-b-b2-harm (sgk-cd4 PDF [16] / trang in [15]), SHA nội dung `19b9010f37d2258f3c54bfd17a14bff204f8bd15fbd35def6e7bdda3de02ee2c`: Trang có trò chơi, phim, ảnh bạo lực có thể lôi cuốn và khiến em vô tình làm theo hành vi không đúng mực. Cố tình xem nội dung xấu như phim, ảnh, phần mềm độc hại là hành vi sai trái và có nguy cơ làm máy nhiễm virus. Thông tin chỉ dành cho người lớn có thể khiến em bị bắt nạt hoặc lừa đảo. Nội dung giả mạo, yêu cầu tiết lộ thông tin cá nhân hoặc làm điều nguy hiểm có thể gây hại cho bản thân và gia đình. Không nên cố tình truy cập trang web không phù hợp lứa tuổi.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G4-CD-B-B-B2 | 01fb94c4-b7b2-5693-af1e-fa037b23fdb0<br>53ddcdd9-3ae9-528f-97e3-8b61a3621793<br>53e635d0-6f5c-536d-a263-c7abeb8fd869<br>6ee7def9-4679-5ac0-a00c-abdc0d7fd0ce<br>982ed069-8bfd-58c7-9aa9-2e944198976d<br>b43c645a-bc77-5699-b5e3-29ebf92fc45e<br>b7c5faed-cbaa-5105-b6d5-3c4bc47e9423<br>bad87ada-fed3-5670-b702-b10e74ac34d5<br>c5cb256c-ee87-5e79-8e70-3806ee38d22a<br>f372ddfb-f38b-50b6-9b2e-ebb9e233c352 |

## g5-copy — Chọn và sao chép khối văn bản

Chọn khối văn bản, dùng Copy và Paste một hoặc nhiều lần để soạn thảo hiệu quả.

11 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 5 câu hỏi, 5 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 10, supporting 0, chưa đủ căn cứ 1. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-e-b1-copy (sgk-cd5 PDF [29, 30] / trang in [27, 28]), SHA nội dung `33f30ee98afd1ac93c3c7cd1661329295ea6571951e0fa4be060ba9242159d5a`: Muốn sao chép một khối văn bản, cần chọn khối văn bản đó. Dùng lệnh Copy để ghi nhớ khối văn bản; đưa con trỏ soạn thảo đến vị trí cần nhận bản sao rồi dùng Paste. Khi cùng một cụm từ xuất hiện nhiều lần, có thể Copy cụm từ một lần và Paste vào các vị trí cần thiết, sau đó soạn thảo phần nội dung còn lại. Dùng Save để lưu văn bản sau khi cập nhật.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-E-E-B1 | 09755a70-4747-55bd-bda1-eaf4526ac5b5<br>177379e4-293d-5ff4-880e-1d8f0558c9e9<br>2fc0aead-1d0d-5833-b2ad-26a2b4226778<br>4732351b-c655-5720-978c-6c8b80cf2682<br>569e64fa-faca-52ef-8385-6776d0298ecd<br>633cec35-29c8-5853-ac46-2624517790c8<br>8f38d6a3-755a-5059-a6a9-c3d3b7c41b22<br>9f8c687d-f42f-5f7c-b2e8-30e5a91476c2<br>be3d2c0e-9091-5277-838c-73401e0f7a0f<br>e0c8aea2-01a1-5788-b26a-8c0cbd7cf99f<br>e6c708ef-d92c-5fd9-ade5-67a360e52362 |

## g5-copyright — Tôn trọng tác giả nội dung

Nhận biết sự cho phép sử dụng, sao chép, sửa đổi và ghi nguồn theo tình huống giáo dục trong SGK.

9 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 4 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 7, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-d-b1-copyright (sgk-cd5 PDF [26, 27] / trang in [24, 25]), SHA nội dung `7e28413b0963e38f05a0df69e7ef6780fc23e90256ee9d175e8914e3c4777211`: Bản quyền nội dung thông tin là quyền quyết định ai được sử dụng, sao chép, thay đổi nội dung thông tin đó. Muốn sử dụng nội dung có bản quyền, cần được người có bản quyền cho phép theo các điều kiện sử dụng. SGK cũng nêu có những trường hợp ngoại lệ theo quy định: ví dụ trích dẫn một đoạn văn để tham khảo, học hỏi, cần ghi rõ nguồn, tên tác giả và tác phẩm. Không được suy ra rằng chỉ cần ghi nguồn thì mọi cách sử dụng đều được phép. Cần không đồng tình với việc sao chép bài làm hoặc sản phẩm của người khác khi chưa được phép.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-D-D-B1 | 09ded4da-892d-594e-983d-5a3e2bcb9eb2<br>0ba50d24-4ee8-5824-bca7-8ca7d4112d04<br>0f7f006e-c4ce-51a1-9fe0-1362c4ba92ba<br>95a36620-74af-5e49-8ea2-4c76cb9ef66b<br>9e904cd4-d710-59bb-b7d2-ad56f72f3010<br>a6446cbf-5b4b-505e-a79d-251e5fadb3ac<br>d82702a6-5f0f-568a-bcf7-c5fef225d818<br>eadee151-380a-5329-8c26-056c3aead2f0<br>f3217d8f-c199-547c-857e-3a9c4661d894 |

## g5-costume — Trang phục nhân vật Scratch

Nhận biết, thêm, xoá, chọn và đổi trang phục cho nhân vật Scratch.

7 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 3 câu hỏi, 3 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 6, supporting 0, chưa đủ căn cứ 1. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-f-b3-costumes (sgk-cd5 PDF [55, 56] / trang in [53, 54]), SHA nội dung `a1732f9ddc0c2592010f679aff07c41c3fac98e639d73e82a88367410813f370`: Trong Scratch, mỗi hình ảnh thể hiện một nhân vật được gọi là một trang phục. Một nhân vật có thể có nhiều trang phục; có thể thêm, xoá bớt hoặc chọn trang phục trong mục Trang phục. Trong nhóm Hiển thị, lệnh Chuyển sang trang phục đổi nhân vật sang trang phục được chọn; lệnh Trang phục kế tiếp đổi sang trang phục tiếp theo. Kết hợp đổi trang phục với lệnh đợi hợp lí có thể tạo hoạt hình đơn giản.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-F-F-B3 | 0c432973-398d-5835-ae38-1833bbf658a7<br>1b173599-43da-5eb5-ac73-b2d8b2fae5b5<br>23cc710b-0d5c-593e-8a48-b063f258bfdc<br>9c85f969-1b3c-5cb3-bc6e-fe56b5a04fd4<br>a713581b-446e-506a-b0c6-69440c127815<br>af26a523-c6db-5deb-9eb8-5364512f8807<br>ef9cd111-6f1f-5460-8a72-5a54646c1340 |

## g5-file-search — Tìm tệp và cách hiển thị

Dùng Search trong phần mềm quản lí tệp để tìm, mở tệp và nhận biết các cách hiển thị danh sách.

7 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 3 câu hỏi, 3 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 7, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-c2-b2-search (sgk-cd5 PDF [23, 24, 25] / trang in [21, 22, 23]), SHA nội dung `a6f87287e7acf051fb330bae098932420904614497354d3c1741487eb2129bbe`: Trong phần mềm quản lí tệp, chọn ổ đĩa hoặc thư mục cần tìm; nhập tên tệp hoặc thư mục vào ô Search rồi nhấn Enter. Khi có kết quả, chọn đúng tệp và nháy đúp chuột hoặc nhấn Enter để mở. Dải lệnh View cho phép thay đổi cách hiển thị danh sách tệp, thư mục. Các lựa chọn trong hình SGK có Large icons, Small icons, List và Details.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-C2-C2-B2 | 0bdf981e-0de4-5bf5-a8df-7a8fc166f758<br>123400a1-2730-55f0-8250-3717fa927e44<br>20f77986-39ba-53a5-83ad-d6383d693276<br>298f3c7b-8d9a-58d9-ab8f-c22be6c3fd78<br>5577dddd-35ee-564e-bd09-f08d169ef8bf<br>b80d38aa-a26e-5d1e-9244-19ea99fb5b4e<br>f04d8c50-d8ee-59fd-bdc0-2037bd962eb6 |

## g5-font — Định dạng kí tự

Chọn văn bản và dùng nhóm Font để định dạng phông, cỡ, màu, đậm, nghiêng, gạch chân.

5 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 2 câu hỏi, 2 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 3, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-e-b4-font (sgk-cd5 PDF [36, 37] / trang in [34, 35]), SHA nội dung `7d7a34b4995cc1d7b7c0302ad0caf7d75e9f12bf10ca374cd5c0c0c601469733`: Các lệnh định dạng kí tự thuộc nhóm Font của dải lệnh Home. Có thể chọn phông chữ, cỡ chữ, màu chữ và các kiểu chữ đậm, nghiêng, gạch chân. Để định dạng, chọn khối văn bản rồi chọn lệnh định dạng. Lệnh có dấu mũi tên cho phép mở danh sách để chọn. Có thể áp dụng nhiều lệnh định dạng lên một khối văn bản để trình bày đẹp, dễ nhìn và nhấn mạnh nội dung cần thiết.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-E-E-B4 | 08bb09f8-dd49-524b-9ef3-7befef6a6a43<br>325daafc-b6f0-567c-b5cc-94486d5c0e5a<br>41007a6e-1a4c-5be3-8a13-08b6a520f1ad<br>a9c6d525-9721-5149-8b44-9f214cdb6d6d<br>cee4bbe9-a502-5b9c-a328-a40b2eeca51a |

## g5-image — Chèn và bố trí ảnh trong văn bản

Chèn ảnh, chọn khung viền, bố trí và thay đổi kích thước ảnh trong phiên bản Word được minh hoạ.

8 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 3 câu hỏi, 3 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 7, supporting 0, chưa đủ căn cứ 1. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-e-b3-border (sgk-cd5 PDF [33, 34] / trang in [31, 32]), SHA nội dung `76d04f5c384ecad9cbf97b86fda8b1e8edbe818e6bd2ab2e2fa7cec87187981f`: Để tạo khung viền trong phiên bản Word minh hoạ ở SGK: chọn ảnh, chọn Format trong Picture Tools, chọn Picture Border, chọn màu cho đường viền, chọn Weight rồi chọn độ dày đường viền. Có thể thay đổi kích thước, vị trí của ảnh để trình bày phù hợp và lưu kết quả.
- Căn cứ cd5-e-b3-insert-layout (sgk-cd5 PDF [34, 35] / trang in [32, 33]), SHA nội dung `0476b0468d03deec69db896e327c23cad50700e435c45ae9f82940cab0155f2c`: Trong phiên bản Word minh hoạ ở SGK, chọn Insert, trong nhóm Illustrations chọn Online Pictures. Gõ từ khoá tìm kiếm và nhấn Enter. Chọn ảnh rồi chọn Insert để chèn ảnh. Để bố trí ảnh, chọn ảnh, chọn biểu tượng Layout Options và kiểu phù hợp, ví dụ Square. Có thể kéo các điểm mốc để thay đổi kích thước, di chuyển ảnh đến vị trí mong muốn và lưu tệp.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-E-E-B3 | 3363eefa-205f-5e15-a689-e89534bd1061<br>3ee97787-b222-5fdb-a58a-3bea1b4c017b<br>4821b927-8328-598d-b2c6-113855a7a660<br>4b61598d-a6e9-5b93-8bfd-35527e29a0c7<br>61c6c8cf-5c1a-56e6-898a-d5cab5479df4<br>a3ba3de7-2d8c-572c-9f9d-a52a98d713fe<br>b007acaf-7634-5032-a692-27c8859d8df2<br>bfbc11b8-f17a-5951-875d-1495d0ce9439 |

## g5-info-task — Thông tin để giải quyết nhiệm vụ

Xác định thông tin cần có, còn thiếu và nguồn thu thập; chọn thông tin hữu ích cho nhiệm vụ.

14 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 6 câu hỏi, 6 lời giải, 2 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 12, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-c1-b1-information (sgk-cd5 PDF [17, 18] / trang in [15, 16]), SHA nội dung `0d7e99c72e14985d1f6e76c7e80cfc0523dbf4f65cc442775d902619d35e729e`: Để giải quyết một nhiệm vụ, cần có đủ thông tin để hiểu rõ nhiệm vụ và biết cách thực hiện. Khi thiếu thông tin, cần tìm kiếm và thu thập thêm. Có thể tìm thông tin từ sách báo, Internet hoặc trao đổi với người khác. Ví dụ, muốn tính thể tích bể cá hình hộp chữ nhật, cần biết công thức tính thể tích và số đo chiều dài, chiều rộng, chiều cao của bể.
- Căn cứ cd5-c1-b2-selection (sgk-cd5 PDF [19, 20] / trang in [17, 18]), SHA nội dung `32bf43608c076eefe681726370dbb5f6674b1be0cbb183b7028d84b508195687`: Khi giải quyết một vấn đề, cần tìm kiếm thông tin và chọn thông tin phù hợp với nhiệm vụ. Không phải mọi thông tin tìm được đều hữu ích. Có thể trao đổi, hợp tác với người khác và tìm từ nhiều nguồn để có thêm thông tin, chọn cách giải quyết vấn đề. Thông tin đã tìm cần được xem xét, chọn lọc trước khi sử dụng.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-C1-C1-B1 | 15820015-af5b-5400-841e-a81fa6cd44d0<br>33efd3bd-3ab9-5268-b3eb-e5344be305ef<br>41c75da5-236d-589a-8195-96517d5e6f2d<br>529a1222-41f0-57c9-b88d-a767da15df76<br>67331538-b36c-51af-b09a-022e47b76655<br>68576325-91a3-55eb-8278-187ff977d120<br>c44de7e9-2529-5732-99e5-c693e36053ae<br>cef464d4-2569-5849-b453-c507d8ba5a5c<br>f448f70e-9171-5884-897d-1e919519af6c |
| G5-CD-C1-C1-B2 | 0f9f0493-c00f-5934-b649-999a963d7a0d<br>25426fe3-4b0a-533c-bf1a-e8c8d5e10498<br>a07d7ecd-b84f-5e63-b86f-70324bf07869<br>b450e250-7f19-5701-b25e-09b4a779c9d3<br>fee970bf-99ac-5527-82dc-83b5d9c51cd0 |

## g5-move — Xoá và di chuyển khối văn bản

Chọn khối để xoá hoặc dùng Cut, Paste chuyển khối đến vị trí đích.

3 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 1 câu hỏi, 1 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 3, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-e-b2-move (sgk-cd5 PDF [31, 32] / trang in [29, 30]), SHA nội dung `88a75672baa04f0fac1cf027d694aaaf2d86520c1fa4a7a6f0a46698a37ccd42`: Để xoá một khối văn bản, chọn khối văn bản rồi nhấn Delete. Để di chuyển khối văn bản, chọn khối cần di chuyển, dùng Cut, đưa con trỏ soạn thảo đến vị trí đích và dùng Paste. Khi đổi vị trí các khối văn bản, cần xác định đúng khối và vị trí đích. Lưu tệp sau khi chỉnh sửa.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-E-E-B2 | 514b6f31-5f0d-5f47-8dba-6ca4d867d09d<br>8ea47f94-c561-55f6-9e56-80f8434c7fbd<br>d191f07b-995d-502e-a602-ba33695fd1b1 |

## g5-organize — Tổ chức cây thư mục

Sắp xếp tệp, thư mục theo nội dung hợp lí; thực hiện tạo, di chuyển, sao chép, xoá để tổ chức dữ liệu.

9 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 4 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 7, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-c2-b1-folders (sgk-cd5 PDF [21, 22] / trang in [19, 20]), SHA nội dung `1395cdf406bd6978a8caf6788c2eddb87778be1fad81e79381a62822048939db`: Tổ chức, sắp xếp tệp và thư mục hợp lí giúp tìm kiếm nhanh chóng. Cần xem xét nội dung để đặt tệp và thư mục vào vị trí phù hợp. Để tạo thư mục, chọn vị trí chứa thư mục mới, chọn New folder, gõ tên thư mục và nhấn Enter. Có thể tạo các thư mục con bên trong thư mục đã tạo để hình thành cây thư mục.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-C2-C2-B1 | 03104267-0fe9-5163-8687-54e1b571cef4<br>118067e8-dd3d-585a-831a-a1b18be160a1<br>2ce2b6d0-9478-51d0-9bf5-43caf923d7f5<br>4fe4273e-7763-5ef5-aa84-3a8ed81c595e<br>5298a7cb-0007-5210-80bc-594e838a7c24<br>5d717333-e97a-57a6-b48f-3472a21e6693<br>7a8ffbad-c532-56b4-aaa5-8c5322c4f556<br>a6cb5eef-f4f2-5b4b-9b5f-92dd9fa50e03<br>f57203b4-ffac-5f88-8352-919fd5450a7c |

## g5-pen — Bút vẽ trong Scratch

Nhận biết lệnh Bút vẽ và kết hợp với chuyển động để vẽ nét, in hình; dự đoán kết quả.

11 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 5 câu hỏi, 5 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 4, supporting 4, chưa đủ căn cứ 3. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-f-b1-pen (sgk-cd5 PDF [50, 51] / trang in [48, 49]), SHA nội dung `64ff5d3ee38839bffdf8d85fc40343f7dd82c2cf356e4bfe9f7e2e50d1341d46`: Có thể thêm nhóm Bút vẽ bằng nút Thêm phần mở rộng. Xoá tất cả xoá các hình và đường đã vẽ trên vùng Sân khấu. In hình in hình ảnh của nhân vật tại vị trí hiện tại. Đặt bút làm nhân vật vẽ lại vết di chuyển; Nhấc bút làm nhân vật di chuyển mà không vẽ. Kết hợp các lệnh Bút vẽ và Chuyển động theo thứ tự phù hợp để vẽ hình đơn giản.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-F-F-B1 | 1189ed4e-4909-5439-82f3-25f229699af0<br>2977d326-16a5-5d6e-8a9f-120200b90642<br>4342eda5-80eb-50f5-b83d-0dca6c24f4bf<br>47c0f4af-9581-56b1-b9fb-07115c86e1ac<br>6aa82db1-440d-576a-8104-8c8da47e1e7c<br>a53bbbf3-f898-50dc-8932-17a97e188b94<br>d1e24541-acb2-5ffa-bba0-e07db24e2fff<br>da638b74-0820-5a38-a211-4bdb764a9275<br>ed7d83da-ac15-5f3d-b390-5a19129e6784 |
| G5-CD-F-F-B5 | 749b5b35-538c-5da6-a471-f9f823eedee2<br>e11732ae-8c73-519d-955d-55f63bd57daa |

## g5-privacy — Tôn trọng thông tin riêng tư

Nhận biết thông tin riêng tư và không truy cập, chia sẻ, sử dụng thông tin của người khác khi chưa được phép.

3 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 1 câu hỏi, 1 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 1, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-d-b1-privacy (sgk-cd5 PDF [28] / trang in [26]), SHA nội dung `80574b2d9a53c9301caea46f57571f1690f052aa34042cecd466be28fd89eb47`: Thư, nhật kí, mật khẩu là những thông tin có tính riêng tư. Cần tôn trọng sự bảo mật và tính riêng tư của thông tin; không cố tình xem, tiết lộ, sử dụng thông tin riêng tư của người khác khi chưa được người đó đồng ý. Không cố tình truy cập thông tin được bảo mật khi không được phép. Cần thể hiện sự không đồng tình với các hành động sai trái trong truy cập và sử dụng thông tin.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-D-D-B1 | 0f7f006e-c4ce-51a1-9fe0-1362c4ba92ba<br>c776b390-751a-5a0c-8a2f-a23e58b835e1<br>eadee151-380a-5329-8c26-056c3aead2f0 |

## g5-product — Tạo sản phẩm số theo ý tưởng

Chọn phần mềm và thực hiện các bước tạo, lưu sản phẩm số phục vụ học tập hoặc đời sống.

5 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 2 câu hỏi, 2 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 5, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-a-b2-products (sgk-cd5 PDF [9, 10] / trang in [7, 8]), SHA nội dung `1dfa197138dc52361466064d2666c10c0eedadc278be2949e100d4a689fdf21b`: Có thể tạo sản phẩm số theo ý tưởng của bản thân bằng phần mềm phù hợp. Ví dụ tạo bài trình chiếu: kích hoạt PowerPoint và tạo tệp mới; tạo trang tiêu đề ghi chủ đề, tên người trình bày; tạo các trang nội dung; tạo trang kết thúc có lời cảm ơn và hình ảnh phù hợp. Sau đó lưu tệp vào thư mục của em và đặt tên cho tệp.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-A-A-B2 | 207a6929-239c-5ae1-a700-9b1e72be8053<br>9f965eae-2493-5fe6-bc0b-9a555485fa99<br>bc7059e8-6133-51e6-8f72-65cb02105aa3<br>c1cf1313-7f51-5b12-bc5e-571b93763df9<br>cbdc4769-091b-5f1a-a7d9-5b6c260c1ba8 |

## g5-repeat — Lặp với số lần biết trước

Nhận biết khối lặp, số lần lặp và kết quả thực hiện nhóm lệnh được lặp trong Scratch.

3 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 1 câu hỏi, 1 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 3, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-f-b6-repeat (sgk-cd5 PDF [63, 64] / trang in [61, 62]), SHA nội dung `998b953842649c16d2e0dd8beceee4bac6c6c99625ab63f1d768eb0bab389100`: Cấu trúc lặp với số lần biết trước mô tả công việc được lặp lại với số lần cho trước. Trong nhóm Điều khiển của Scratch, lệnh Lặp lại thực hiện khối lệnh đặt bên trong với số lần được chỉ định. Có thể thay số lần lặp bằng một số tự nhiên khác phù hợp với yêu cầu.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-F-F-B6 | 1263bf6e-90b3-5179-aaaf-e46f4f92bce0<br>4d7818cf-089f-5235-bf83-bcb3f7af015f<br>c1347cde-0b15-5260-b4bb-0196ab325f57 |

## g5-sequence — Cấu trúc tuần tự trong Scratch

Sắp xếp, dự đoán và sửa thứ tự các lệnh Scratch trong chương trình tuần tự.

7 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 3 câu hỏi, 3 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 5, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-f-b5-sequence (sgk-cd5 PDF [61, 62] / trang in [59, 60]), SHA nội dung `c0130247d6009abe6e0d89755710cb25a517413cd62a274b706ff604aa270a2d`: Cấu trúc tuần tự thể hiện thứ tự các bước của công việc: mỗi bước được thực hiện sau khi bước trước hoàn thành, không bỏ qua bước nào. Trong một khối lệnh Scratch có cấu trúc tuần tự, các lệnh được ghép liên tiếp và thực hiện từ trên xuống dưới. Thay đổi thứ tự lệnh có thể làm thay đổi kết quả của chương trình.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-F-F-B1 | 47c0f4af-9581-56b1-b9fb-07115c86e1ac<br>a53bbbf3-f898-50dc-8932-17a97e188b94<br>d1e24541-acb2-5ffa-bba0-e07db24e2fff<br>da638b74-0820-5a38-a211-4bdb764a9275 |
| G5-CD-F-F-B5 | 58a14f22-a41d-53d1-8d39-19104048f218<br>749b5b35-538c-5da6-a471-f9f823eedee2<br>e11732ae-8c73-519d-955d-55f63bd57daa |

## g5-share — Hợp tác và chia sẻ thông tin

Nêu lợi ích hợp tác tìm kiếm và chọn phương tiện trao đổi, chia sẻ thông tin.

5 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 2 câu hỏi, 2 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 5, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-b-b2-cooperation (sgk-cd5 PDF [15, 16] / trang in [13, 14]), SHA nội dung `a253679d706e4048f7b6cee7e1e4faff1e8d5e41d852a166d41d489e83eeb770`: Khi trao đổi, hợp tác để tìm kiếm và chia sẻ thông tin, có thể tìm được nhanh và nhiều thông tin phù hợp. Thiết bị nhớ, ổ đĩa ngoài, thư điện tử hoặc các ứng dụng giao tiếp trực tuyến là các phương tiện giúp trao đổi thông tin.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-B-B-B2 | 02445697-4c11-58be-b19c-df5f0e18c21a<br>11a772ee-0a3e-5634-85b7-83259db9fb35<br>907ea248-05ed-51d9-9e41-7faa5c189b3d<br>b68b9e2c-0008-5e0b-8d16-5f112a015540<br>e5a5b84b-af5b-534d-bd1c-bd3fe605d32e |

## g5-software — Chọn phần mềm và lợi ích máy tính

Chọn phần mềm phù hợp sản phẩm hoặc kĩ năng muốn luyện; nêu lợi ích của việc sử dụng máy tính thành thạo.

11 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 4 lời giải, 3 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 9, supporting 0, chưa đủ căn cứ 2. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-a-b1-benefits (sgk-cd5 PDF [7, 8] / trang in [5, 6]), SHA nội dung `87afcd6b523a9ddc5e8b8b535c3cb554dc902d4c2bb7da33585c0dcc28ea7a65`: Máy tính giúp em học tập, giải trí, tìm kiếm, trao đổi thông tin và hợp tác với bạn bè. Máy tính cũng giúp học và rèn luyện các kĩ năng như gõ bàn phím, sử dụng chuột, soạn thảo văn bản, tạo bài trình chiếu. Sử dụng phần mềm máy tính có thể tạo các sản phẩm số; nhờ máy tìm kiếm có thể tìm những thông tin thú vị và bổ ích.
- Căn cứ cd5-a-b1-software (sgk-cd5 PDF [9] / trang in [7]), SHA nội dung `33143213c0dc484506f05aadacd9ef116ab0c1816e3dc05997687a000a8651a1`: PowerPoint dùng để tạo bài trình chiếu. Mouse Skills giúp luyện tập sử dụng chuột. Word dùng để soạn thảo văn bản. RapidTyping giúp luyện gõ bàn phím. Chọn phần mềm phù hợp với sản phẩm muốn tạo hoặc kĩ năng cần luyện tập.
- Căn cứ cd5-a-b3-skills (sgk-cd5 PDF [11, 12] / trang in [9, 10]), SHA nội dung `325179c25b0ade2d30b38a45a7afabce732fa032143ed283aff96484cf1e4ee4`: Biết sử dụng máy tính thành thạo hơn giúp em làm được nhiều việc hơn và có nhiều sản phẩm tốt hơn. Ngoài những kiến thức đã học như soạn thảo văn bản tiếng Việt và chèn ảnh, cần tìm hiểu thêm về phần mềm để trình bày văn bản đẹp hơn. Sử dụng được nhiều phần mềm giúp tạo nhiều loại sản phẩm; ví dụ biết phần mềm trình chiếu và phần mềm tạo video từ ảnh có sẵn sẽ tạo được sản phẩm hấp dẫn hơn.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-A-A-B1 | 2c30e70b-5f76-55a4-8de5-a61b3f1b2bd4<br>381bb59d-1fcc-5b64-9138-927d7671403a<br>3da838d0-8dd8-571a-8095-4c01cc75c767<br>3e6db09d-0dba-53a3-8c08-f03582c628ca<br>75c8e39b-8e49-587a-9ef0-34f53179762a<br>cb2a6276-0c8d-55d1-b9c1-5f96d92ed7db |
| G5-CD-A-A-B2 | 127eb9d6-c12e-55cb-b3bd-4179fb0366cd<br>941723f4-c2e9-5d16-a736-0bb16a8530ed |
| G5-CD-A-A-B3 | 21edf344-c2e3-5a06-b778-71397969f3f3<br>339af555-8910-532c-a8e4-d9fa31babbb8<br>a4bb270d-1a8d-5dc0-be9a-c9d653b1711f |

## g5-until — Lặp đến khi có điều kiện dừng

Xác định điều kiện đúng sai và khi nào khối Lặp lại cho đến khi dừng trong Scratch.

3 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 1 câu hỏi, 1 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 3, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-f-b7-until (sgk-cd5 PDF [66, 67] / trang in [64, 65]), SHA nội dung `4206a48a9cb5a5a86fd30b5e9f4b4713fdfcf658e0908d9035f8af551d15cb79`: Cấu trúc lặp có điều kiện mô tả các hành động được thực hiện lặp lại cho đến khi điều kiện dừng được thoả mãn. Trong Scratch, lệnh Lặp lại cho đến khi thuộc nhóm Điều khiển dùng một biểu thức điều kiện để kiểm tra việc dừng lặp. Biểu thức điều kiện có giá trị đúng hoặc sai; ví dụ kiểm tra một phím có được bấm hay không.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-F-F-B7 | 0ba37271-fd80-57e7-9de3-5b274eacd6ef<br>3ce823bb-e6f5-5753-ac14-fa3a661d5682<br>a0ea8a74-ec84-524b-8c8b-7111cd2ec124 |

## g5-website — Tìm thông tin trên website

Nhận biết thành phần website và dùng bảng chọn hoặc công cụ tìm kiếm nội bộ để tìm thông tin.

9 chunk; định nghĩa mới đề xuất, cần duyệt catalog. Vai trò chưa được chọn.
Phục vụ MVP: 4 câu hỏi, 4 lời giải, 1 chunk SGK. Chỉ áp dụng các ID bên dưới.

Vai trò đề xuất: primary 9, supporting 0, chưa đủ căn cứ 0. Trạng thái định nghĩa trong hồ sơ: keep; catalog và mapping chưa được phê duyệt/áp dụng.

- Căn cứ cd5-b-b1-components (sgk-cd5 PDF [13, 14] / trang in [11, 12]), SHA nội dung `228d223531e19d10f2117269315eccf434293b0cb36e8dbe4a4a60dd0a6d4215`: Các thành phần thường có trên website là tên, địa chỉ website và bảng chọn nội dung; ngoài ra có thể có công cụ tìm kiếm. Bảng chọn nội dung phân loại thông tin theo chủ đề, giúp tìm kiếm thuận lợi. Để tìm thông tin, nháy chuột vào các siêu liên kết phù hợp trên bảng chọn nội dung hoặc sử dụng công cụ tìm kiếm bằng cách nhập từ khóa rồi nháy Tìm kiếm.

| Lớp / bộ / chủ đề / bài | Chunk ID áp dụng |
|---|---|
| G5-CD-B-B-B1 | 17d998d0-7235-51bf-8ff5-0040e72ce5ad<br>2883cba2-2fcc-5c93-9613-48025cf42062<br>428f54cb-dd08-5a74-9afe-639772a8f242<br>56c1b133-8a46-5aae-9257-5aa99ec9e0bb<br>84f6ba21-76a1-5fa4-b3cb-16b714765d3a<br>85ec81e9-ac1a-5c99-aa06-0d6cee9bdb74<br>afef338f-46f1-52e5-987d-22c706befb53<br>d26b1526-ac23-523c-9cc3-32ca68dce10a<br>ef8f3304-7dc6-5c7c-a369-798cd8860f14 |

