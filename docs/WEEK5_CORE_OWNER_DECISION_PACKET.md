# Tuần 5 — Hồ sơ người phụ trách quyết định nguồn cho Retrieval Core

> **Ghi chú hiện trạng 2026-10-28:** nội dung biểu mẫu/JSON bên dưới được giữ ở mốc lập packet, không phải danh sách việc chưa làm hiện tại. Chính sách dùng VBT tham khảo đã được duyệt; model thật 19/19 và E2E PGlite RAM 123/123 PASS, đã có 449 vector. S02 có [đối chiếu trực tiếp mới](WEEK5_SOURCE_EDITION_EVIDENCE.md) đủ đề xuất CD3 làm tham chiếu nhưng vẫn `needs_review`, chưa duyệt binding. Không cần cấp lại quyền tải model/sinh vector đánh giá; các quyết định còn thiếu nằm trong [phương án import](WEEK5_IMPORT_READINESS.md). Không sửa packet JSON hoặc tự điền phản hồi người phụ trách.

**Chưa có binding nào được duyệt trong hồ sơ này.** Có 10 yêu cầu riêng S01–S10: một đề xuất binding có UUID cụ thể (S01), một đề nghị giữ lại (S02), tám đề xuất cơ sở tham chiếu đang thiếu UUID (S03–S10). Mọi phản hồi đang để trống, trạng thái `needs_review`, `ready_for_import=false`.

Bản có cấu trúc: [WEEK5_CORE_OWNER_DECISION_PACKET.json](WEEK5_CORE_OWNER_DECISION_PACKET.json). Chứng cứ chi tiết và đường dẫn file gốc: [bảng 10 nguồn](WEEK5_SOURCE_EDITION_EVIDENCE.md). Chỉ chuẩn bị quyết định nguồn–edition; giữ nguyên 449 primary, 11 supporting, 204 chunk ngoài phạm vi primary và 78 cảnh báo.

## 1. Chốt ý nghĩa edition tham chiếu và định danh

Đề nghị dùng edition tham chiếu gắn với một SGK có checksum cụ thể. Với VBT tổng hợp web, quyết định dùng chung chỉ xác nhận liên hệ tham khảo chương trình, không xác nhận cùng ấn bản/NXB. Phải duyệt từng source; duyệt một nhóm hoặc một SGK không tự duyệt VBT.

| Nhãn biểu mẫu | Nhóm / bản tham chiếu đề nghị | UUID đã có chứng cứ | Quyết định catalog cần làm rõ |
|---|---|---|---|
| E1 | Tin học 3 – Cánh Diều; SGK bản mẫu | `3e929b83-486d-5d12-b7fa-52059993ba86` | S01 có chuỗi checksum/pilot/seed; S02 chưa đủ căn cứ kế thừa. |
| E2 | Tin học 3 – Chân trời sáng tạo; SGK bản mẫu | Chưa có trong seed local | Chấp nhận bản tham chiếu hoặc giữ lại; cung cấp UUID catalog có chứng cứ nếu đã có. Nếu chưa có, quyết định riêng việc chuẩn bị catalog; chưa tạo record/UUID. |
| E3 | Tin học 3 – Kết nối tri thức; SGK chưa xác nhận lần xuất bản | Chưa có trong seed local | Chấp nhận bản tham chiếu hoặc giữ lại; cung cấp UUID catalog có chứng cứ nếu đã có. Nếu chưa có, quyết định riêng việc chuẩn bị catalog; chưa tạo record/UUID. |
| E4 | Tin học 4 – Cánh Diều; SGK bản mẫu | Chưa có trong seed local | Chấp nhận bản tham chiếu hoặc giữ lại; cung cấp UUID catalog có chứng cứ nếu đã có. Nếu chưa có, quyết định riêng việc chuẩn bị catalog; chưa tạo record/UUID. |
| E5 | Tin học 5 – Cánh Diều; SGK bản mẫu góp ý | Chưa có trong seed local | Chấp nhận bản tham chiếu hoặc giữ lại; cung cấp UUID catalog có chứng cứ nếu đã có. Nếu chưa có, quyết định riêng việc chuẩn bị catalog; chưa tạo record/UUID. |

E1–E5 là nhãn thảo luận, không phải catalog mới. Bốn nhóm E2–E5 chưa có UUID trong seed; chưa kiểm tra DB nên chưa kết luận chúng không tồn tại trên DB. Năm edition giữ null; các năm copyright/lưu chiểu hoặc quyết định hội đồng trong PDF chưa đủ để điền năm xuất bản. KNTT3 được ghi “chưa xác nhận lần xuất bản”, không tự gán là bản mẫu.

## 2. Quyết định riêng từng source

Chọn **duyệt binding cụ thể**, **chấp nhận cơ sở tham chiếu nhưng chờ UUID**, hoặc **giữ lại**. Một phản hồi chấp nhận cơ sở với UUID trống chưa mở được preflight. Nếu có UUID catalog có chứng cứ, người phụ trách có thể cung cấp UUID và quyết định binding cụ thể trong cùng phản hồi.

| Mục / source | Source UUID | SHA-256 đầy đủ | Edition / đề nghị | Chứng cứ và lý do cần quyết định |
|---|---|---|---|---|
| **S01** `sgk-cd3` (29 chunk) | `045cb68e-c50a-5c09-9440-ce5c9591804c` | `fa090ea85a6130df8ad20dfd43a7869d4580ee6a484a2e9bfc9d93659a15d592` | E1 / UUID hiện có phía trên. Có thể duyệt đúng binding hoặc giữ lại. | PDF 1, 3, 5 là bản mẫu; checksum trùng pilot; pilot ghi UUID E1 và seed có đúng ID. Chưa duyệt tính xuất bản/năm. |
| **S02** `vbt-cd3` (16 chunk) | `a4a6600f-40f2-548e-979e-2329f0ae8403` | `b9fda19e976dbb755320cac1d5fbfb4a4543d7cf0bd661b4712e7c72efad8a97` | Đề nghị giữ lại; UUID binding chưa đề xuất. | `pdf-cd3-b1` trang 2–4: nội dung bốn thành phần phù hợp SGK CD3 nhưng header CD/lời dẫn CTST. Nếu muốn dùng E1 làm tham chiếu, cần quyết định rõ cho DOCX này và mâu thuẫn trên; không tự kế thừa S01. |
| **S03** `sgk-ctst3` (51 chunk) | `b656843a-4c56-5f6b-8db7-6d0d6a3293c4` | `2395667ebf61e8531313bb0ca99fbd30ceccca642438c1299613d1b459d95996` | E2 / UUID chưa có. Chấp nhận bản tham chiếu hoặc giữ lại. | PDF 1, 2, 5, 85, 86, 87. BẢN MẪU; copyright 2021 không chốt năm edition. Cần UUID có chứng cứ trước khi duyệt binding. |
| **S04** `vbt-ctst3` (77 chunk) | `c4f5ea4b-f6db-5ad3-b2f1-de9cce527fa3` | `5ac251c95759211681fe784f1cf0025c6367c31cb9422d151b76ba0bf118a4e5` | E2 / UUID chưa có. Đề xuất chung tham chiếu với SGK, chờ quyết định riêng. | `pdf-ctst3-b1` PDF 2: Header/URL Chân trời sáng tạo; bài 1 phân biệt thông tin/quyết định theo thời tiết, thời khoá biểu, chào cô; phù hợp SGK CTST3 bài 1. Căn cứ liên hệ chương trình; chưa xác thực xuất bản. |
| **S05** `sgk-kntt3` (19 chunk) | `5c734bc1-7915-5314-b640-1713ad559da9` | `e9f8496178a1407cb6778e0ac23a11576943f8360a4a97c4b0ba643080d8c499` | E3 / UUID chưa có. Chấp nhận bản tham chiếu hoặc giữ lại. | PDF 1, 2, 5, 77, 78. ISBN đã quan sát; copyright 2022 và ngày in trống chưa xác nhận lần xuất bản. Cần UUID có chứng cứ trước khi duyệt binding. |
| **S06** `vbt-kntt3` (66 chunk) | `e5489e68-61cb-5831-85c0-b713c389de47` | `a4d9b94c60d0306cb2232f06d93a2e627aa3bc0d9feda5d873dc4e6c2bb0f16e` | E3 / UUID chưa có. Đề xuất chung tham chiếu với SGK, chờ quyết định riêng. | `pdf-kntt3-b1` PDF 2: Header/URL Kết nối tri thức; câu 1 dạng thông tin trên thời khoá biểu. SGK KNTT3 B1 PDF 8 có ba dạng thông tin. Không nhầm với KU quyết định chỉ vì cùng B1. Căn cứ liên hệ chương trình; chưa xác thực xuất bản. |
| **S07** `sgk-cd4` (21 chunk) | `1c82986f-e5b7-5abd-98e8-771776df4b77` | `6fb1075c9cbaa281adbab21e0b11dc27da0359ab20dc13c4f251e2e366c2850a` | E4 / UUID chưa có. Chấp nhận bản tham chiếu hoặc giữ lại. | PDF 1, 2, 5, 73, 74. BẢN MẪU; ISBN/dòng lưu chiểu 2022 nhưng đăng ký trống. Cần UUID có chứng cứ trước khi duyệt binding. |
| **S08** `vbt-cd4` (78 chunk) | `15b1c142-0534-563f-9b90-81f11fc3e76a` | `9a97aee313d92452d6eca5fea872c348b1876799b545bb9ea89432ec806ae54c` | E4 / UUID chưa có. Đề xuất chung tham chiếu với SGK, chờ quyết định riêng. | `pdf-cd4-a-b3` PDF 2, 3, 4: Header Bài 1: Em tập gõ hàng phím số; câu 12–15 phân biệt hàng phím số, phân công ngón và luyện gõ. Khớp SGK CD4 A2-B1 PDF 10–11 dù filename B3. Căn cứ liên hệ chương trình; chưa xác thực xuất bản. |
| **S09** `sgk-cd5` (20 chunk) | `2a5711c6-0f10-5966-af4a-fbe394c666ef` | `000fa7eddfda3f1ab69c4ac509287beae6101f92dff548442480673f0b54abc2` | E5 / UUID chưa có. Chấp nhận bản tham chiếu hoặc giữ lại. | PDF 1, 2, 3, 6, 90, 91. BẢN MẪU GÓP Ý, watermark; ISBN/đăng ký trống, NXB chưa rõ. Cần UUID có chứng cứ trước khi duyệt binding. |
| **S10** `vbt-cd5` (72 chunk) | `98fdc471-5fe3-5c10-997e-439e1915d8a6` | `a81ea66b29aaafefa8fe2c7c2c3baef5ab569a84b0c9c5ad1f95848d1eb29141` | E5 / UUID chưa có. Đề xuất chung tham chiếu với SGK, chờ quyết định riêng. | `pdf-cd5-a-b1` PDF 2: Header/URL Tin học 5 Cánh Diều; câu 1 học, giải trí, tìm ảnh phù hợp SGK CD5 PDF 7–8. Căn cứ liên hệ chương trình; chưa xác thực xuất bản. |

Các đối chiếu VBT trên là quan sát cụ thể đã có trong hồ sơ Chặng 2, không chứng minh toàn bộ DOCX đồng nhất ấn bản. Đề xuất chung E2/E3/E4/E5 dựa trên nội dung/header và SGK đối chiếu, vẫn cần người phụ trách chấp nhận quan hệ tham khảo cho **từng source/hash**. Nguồn vẫn là học liệu web chưa xác thực xuất bản; không đổi `source_origin`, `verification_status` hoặc xóa cảnh báo.

Phản hồi gọn: `Sxx: lựa chọn; UUID edition (nếu duyệt binding cụ thể); chứng cứ/ghi chú hoặc lý do giữ`. Với S03–S10, ghi rõ dùng E2/E3/E4/E5 theo cơ sở đề nghị hay giữ lại; không coi tên nhóm là UUID. Nếu giữ bất kỳ source nào, preflight 449 chunk vẫn bị chặn cho đến khi giải quyết binding; không tự giảm tập 449 để né điều kiện.

Hồ sơ này có `kind=RETRIEVAL_CORE_SOURCE_EDITION_REVIEW_PACKET`, không phải hồ sơ quyết định được tin cậy bởi preflight. Sau phản hồi thực tế, chỉ các binding có đủ source/hash/UUID/evidence được duyệt cụ thể mới được ghi vào hồ sơ quyết định riêng và đăng ký path/hash theo quy trình đã có. Không tự biến lựa chọn đề nghị hoặc chuỗi tự khai báo thành quyền phê duyệt.

## 3. Checklist tiếp nhận multilingual-e5-small ONNX

- [ ] **M1 — Trước khi nhận:** xác nhận bên cung cấp, nguồn model, giấy phép, upstream commit 40 ký tự và nguồn/revision/cách export ONNX. Chưa có revision thực tế; không tự điền.
- [ ] **M2 — Trước khi nhận:** có danh mục `model.onnx`, `tokenizer.json`, `config.json`, `embedding_bundle.json`, cùng checksum được cung cấp qua nguồn đã xác minh. Hash không thay thế bằng chứng xuất xứ.
- [ ] **M3 — Sau khi được phép nhận, chưa inference:** kiểm tra SHA-256 thực tế, manifest/config, model `intfloat/multilingual-e5-small`, 384 chiều, 512 token; ONNX tự chứa trọng số, ưu tiên FP32, không custom op/shard ngoài.
- [ ] **M4 — Tokenizer:** cùng revision/config; đầy đủ special tokens/postprocessor/pad token; tiền tố `query: ` / `passage: `. Giới hạn 512 gồm tiền tố và special tokens; báo chunk quá dài, không cắt/chunk lại.
- [ ] **M5 — Chỉ sau quyền inference CPU riêng:** xác nhận graph/opset/IR chạy với `CPUExecutionProvider`; batch/sequence động; input int64; output `last_hidden_state [B,T,384]`; thử batch 1 và 8, masked mean pooling/L2, đo RAM/thời gian.
- [ ] **M6 — Sau quyền tạo vector và DB riêng:** đồng nhất profile query/document, tạo đúng 449 vector, kiểm tra nội dung/hash rồi mới chạy Retrieval thật. Không gộp quyền nhận model với quyền import.

Đã có bằng chứng từ lượt trước rằng dependency Windows/Python 3.13 import được và CPU provider có sẵn. Chưa có bằng chứng graph/model thật chạy được; các test embedding hiện dùng giả lập. Dự trù 1–2 GB đĩa, 2–4 GB RAM inference lô nhỏ và 2 luồng CPU là ước lượng, chưa benchmark model.

Người phụ trách cần xác nhận: cơ sở tham chiếu E1–E5; lựa chọn riêng S01–S10 với UUID có chứng cứ khi duyệt binding cụ thể; nguồn/gói model được phép tiếp nhận (M1–M2). Quyền tạo embedding thật và quyền DB/import vẫn là các quyết định sau đó. Chưa thực hiện bất kỳ thao tác nào trong các bước cần cấp quyền.

