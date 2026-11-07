# Tuần 5 — Chứng cứ cho 10 liên kết nguồn–edition

Phạm vi: đúng 10 nguồn của 449 chunk có primary được duyệt. Đây là bảng chứng cứ để người phụ trách quyết định binding, chưa phải phê duyệt edition hoặc cấp phép import. Cả 10 `textbook_edition_id` trong dataset vẫn null; không tạo UUID.

Đã đọc lại byte của 10 file local và đối chiếu đủ SHA-256 với dataset, `evidence_recheck.json` và các file chứng cứ edition trong `mapping_plan.json`: **10/10 khớp**. Quan sát bìa/trang kế thừa từ `proposal_source_observations.json`; bổ sung ngày 2026-10-28 đã đọc trực tiếp DOCX S02 và các trang PDF liên quan bên dưới. Không mở lại rà mapping hoặc xác thực xuất bản bằng mạng. Chính sách dùng VBT tổng hợp làm tài liệu tham khảo đã được duyệt trong [hồ sơ chính sách](WEEK5_CORE_OWNER_SOURCE_POLICY.json); không xin duyệt lại chính sách.

Đường dẫn trong bảng tính từ thư mục `Các tệp quan trọng và sgk, vbt phải đọc của cả nhóm/` tại gốc repository. Số trang là trang PDF, đánh số từ 1. SHA-256 là của file nguồn, không phải của một chunk.

| Nguồn / source UUID | File local / SHA-256 đã kiểm tra | Chunk được duyệt | Chứng cứ danh tính / giới hạn | Đề xuất và phần cần xác nhận |
|---|---|---:|---|---|
| `sgk-cd3`<br>`045cb68e-c50a-5c09-9440-ce5c9591804c` | `sgk/SGK Tin học 3 CD.pdf`<br>`fa090ea85a6130df8ad20dfd43a7869d4580ee6a484a2e9bfc9d93659a15d592` | 29 | Quan sát tại PDF 1, 3, 5; Nhà xuất bản Đại học Sư phạm. Bìa BẢN MẪU; không suy năm xuất bản. Edition trong seed đã có bằng chứng pilot riêng. | Đề xuất tái sử dụng `3e929b83-486d-5d12-b7fa-52059993ba86`: file trùng checksum pilot, pilot chỉ rõ edition, seed có đúng ID. Cần chủ dự án xác nhận binding với bản tham chiếu này; năm vẫn null. |
| `vbt-cd3`<br>`a4a6600f-40f2-548e-979e-2329f0ae8403` | `VBT/VBT_Tin_hoc_3_Canh_Dieu_da_loc.docx`<br>`b9fda19e976dbb755320cac1d5fbfb4a4543d7cf0bd661b4712e7c72efad8a97` | 16 | Đọc trực tiếp `pdf-cd3-a3-b1` và `pdf-cd3-a3-b4`, PDF 2–4: header/breadcrumb/URL ghi CD, lời dẫn từng câu ghi CTST. Nội dung khớp SGK CD3 PDF 26/30/32 (trang in 25/29/31), có đối chứng CTST3 PDF 5/30. Chi tiết bên dưới. | Đã đủ căn cứ **đề xuất** CD3 `3e929b83-486d-5d12-b7fa-52059993ba86` làm tham chiếu học tập cho đúng checksum này, vẫn **needs_review**, chưa duyệt binding. Chưa chứng minh nhãn CTST là lỗi biên tập của nhà cung cấp; không xác thực VBT xuất bản chính thức. |
| `sgk-ctst3`<br>`b656843a-4c56-5f6b-8db7-6d0d6a3293c4` | `sgk/SGK Tin học 3 CTST.pdf`<br>`2395667ebf61e8531313bb0ca99fbd30ceccca642438c1299613d1b459d95996` | 51 | Quan sát tại PDF 1, 2, 5, 85, 86, 87; Nhà xuất bản Giáo dục Việt Nam. BẢN MẪU; trang 85 ghi copyright 2021, ngày in còn trống. Trang 87 là quảng cáo website. Copyright không phải năm edition. | Chưa có UUID edition tương ứng trong seed. Cần định danh catalog có chứng cứ và chấp nhận đúng bản tham chiếu; không suy năm xuất bản. |
| `vbt-ctst3`<br>`c4f5ea4b-f6db-5ad3-b2f1-de9cce527fa3` | `VBT/VBT_Tin_hoc_3_Chan_Troi_Sang_Tao_da_loc.docx`<br>`5ac251c95759211681fe784f1cf0025c6367c31cb9422d151b76ba0bf118a4e5` | 77 | DOCX đã lọc; nguồn tham khảo web `pdf-ctst3-b1`, PDF 2 theo hồ sơ quan sát. Chưa xác thực VBT xuất bản. | Chưa có UUID edition trong seed. Cần chủ dự án xác nhận nguồn tham khảo này được liên kết với edition nào; chính sách A chưa phê duyệt binding. |
| `sgk-kntt3`<br>`5c734bc1-7915-5314-b640-1713ad559da9` | `sgk/SGK Tin học 3 KNTT.pdf`<br>`e9f8496178a1407cb6778e0ac23a11576943f8360a4a97c4b0ba643080d8c499` | 19 | Quan sát tại PDF 1, 2, 5, 77, 78; Nhà xuất bản Giáo dục Việt Nam. Trang 77 copyright 2022, ISBN 978-604-0-30703-3; ngày in còn trống. Chưa xác nhận năm của lần xuất bản cụ thể. | Chưa có UUID edition tương ứng trong seed. Cần định danh catalog có chứng cứ và chấp nhận đúng bản tham chiếu; không suy năm xuất bản. |
| `vbt-kntt3`<br>`e5489e68-61cb-5831-85c0-b713c389de47` | `VBT/VBT_Tin_hoc_3_KNTT_da_doi_chieu_bo_sung.docx`<br>`a4d9b94c60d0306cb2232f06d93a2e627aa3bc0d9feda5d873dc4e6c2bb0f16e` | 66 | DOCX đã lọc; nguồn tham khảo web `pdf-kntt3-b1`, PDF 2 theo hồ sơ quan sát. Chưa xác thực VBT xuất bản. | Chưa có UUID edition trong seed. Cần chủ dự án xác nhận nguồn tham khảo này được liên kết với edition nào; chính sách A chưa phê duyệt binding. |
| `sgk-cd4`<br>`1c82986f-e5b7-5abd-98e8-771776df4b77` | `sgk/SGK Tin học 4 CD.pdf`<br>`6fb1075c9cbaa281adbab21e0b11dc27da0359ab20dc13c4f251e2e366c2850a` | 21 | Quan sát tại PDF 1, 2, 5, 73, 74; Nhà xuất bản Đại học Sư phạm. BẢN MẪU; trang 73 có ISBN 978-604-54-9416-5 và dòng nộp lưu chiểu 2022 nhưng các ô đăng ký còn trống. Không dùng làm năm edition đã xác nhận. | Chưa có UUID edition tương ứng trong seed. Cần định danh catalog có chứng cứ và chấp nhận đúng bản tham chiếu; không suy năm xuất bản. |
| `vbt-cd4`<br>`15b1c142-0534-563f-9b90-81f11fc3e76a` | `VBT/VBT_Tin_hoc_4_Canh_Dieu_da_loc.docx`<br>`9a97aee313d92452d6eca5fea872c348b1876799b545bb9ea89432ec806ae54c` | 78 | DOCX đã lọc; nguồn tham khảo web `pdf-cd4-a-b3`, PDF 2, 3, 4 theo hồ sơ quan sát. Chưa xác thực VBT xuất bản. | Chưa có UUID edition trong seed. Cần chủ dự án xác nhận nguồn tham khảo này được liên kết với edition nào; chính sách A chưa phê duyệt binding. |
| `sgk-cd5`<br>`2a5711c6-0f10-5966-af4a-fbe394c666ef` | `sgk/SGK Tin học 5 Cánh diều.pdf`<br>`000fa7eddfda3f1ab69c4ac509287beae6101f92dff548442480673f0b54abc2` | 20 | Quan sát tại PDF 1, 2, 3, 6, 90, 91; NXB chưa xác định. BẢN MẪU GÓP Ý, watermark BlogTailieu; trang 2 nêu quyết định hội đồng năm 2023, trang 90 có dòng năm 2023 nhưng ô ISBN/đăng ký trống. VEPIC là đơn vị được nêu, chưa dùng thay tên NXB. | Chưa có UUID edition tương ứng trong seed. Cần định danh catalog có chứng cứ và chấp nhận đúng bản tham chiếu; không suy năm xuất bản. |
| `vbt-cd5`<br>`98fdc471-5fe3-5c10-997e-439e1915d8a6` | `VBT/VBT_Tin_hoc_5_Canh_Dieu_da_loc.docx`<br>`a81ea66b29aaafefa8fe2c7c2c3baef5ab569a84b0c9c5ad1f95848d1eb29141` | 72 | DOCX đã lọc; nguồn tham khảo web `pdf-cd5-a-b1`, PDF 2 theo hồ sơ quan sát. Chưa xác thực VBT xuất bản. | Chưa có UUID edition trong seed. Cần chủ dự án xác nhận nguồn tham khảo này được liên kết với edition nào; chính sách A chưa phê duyệt binding. |

Chứng cứ tái sử dụng SGK CD3: [mapping_plan.json](../backend/rag/week5/mapping_plan.json), `sources[document_key=sgk-cd3].edition`, các mục `EV00003`–`EV00012`; [pilot/source_manifest.json](../backend/rag/pilot/source_manifest.json) ghi checksum PDF và `textbook_edition_id`; [seed SQL](../backend/db/seeds/001_vertical_slice.sql) chứa UUID edition. Trạng thái `confirmed` kỹ thuật trong mapping plan không thay thế quyết định của chủ dự án. Chỉ sử dụng định danh catalog và chứng cứ PDF/pilot; không dùng nội dung seed cũ làm nguồn kiến thức.

Các nguồn kiểm tra còn lại: [dataset](../backend/rag/week3/output/Dataset_MVP_Cleaned.json) → `source_documents`; [source manifest](../backend/rag/week3/source_manifest.json) → `documents`; [quan sát nguồn](../backend/rag/week5/proposal_source_observations.json) → `books` và `solution_source_observations`; [chính sách nguồn A](../backend/rag/week5/stage2_scope_owner_decisions.json) → `source_policy_A`.

Quyết định tối thiểu còn thiếu: xác nhận từng `source_document_id → textbook_edition_id` kèm checksum và vị trí chứng cứ. Nguyên tắc dùng edition SGK tham chiếu cho học liệu web đã được chấp thuận; thiếu quyết định từng liên kết cụ thể. Nếu catalog mục tiêu chưa có edition cần dùng, cần quyền chuẩn bị catalog riêng. Không gán nguồn là xuất bản chính thức, không tự điền năm/NXB, không xóa 78 cảnh báo. Hồ sơ binding chỉ được preflight công nhận sau khi người phụ trách xác nhận và đăng ký đúng path/hash theo cơ chế đã có.

## Kết luận S01–S10 — 2026-10-28

“Đủ nhận diện” dưới đây nghĩa là có căn cứ chọn nhóm sách/bản tham chiếu, không đồng nghĩa nguồn xuất bản chính thức hoặc binding đã được duyệt. Các cặp SGK/VBT vẫn là **hai quyết định source riêng**. CD3 trong cột seed là UUID `3e929b83-486d-5d12-b7fa-52059993ba86`.

| Mục | Nguồn / số chunk | Căn cứ nhận diện và edition đề xuất | Binding người phụ trách | UUID edition trong seed local | UUID xác minh DB thật |
|---|---|---|---|---|---|
| S01 | SGK CD3 / 29 | Đủ nhận diện CD3 bản mẫu; checksum pilot khớp | Chưa duyệt | Có: CD3 | Chưa xác minh |
| S02 | VBT CD3 / 16 | Nội dung đủ đề xuất CD3 tham chiếu; nhãn CD/CTST còn mâu thuẫn | **needs_review**, chưa duyệt | Có ứng viên CD3; không tự gán | Chưa xác minh |
| S03 | SGK CTST3 / 51 | Đủ nhận diện CTST3 bản mẫu; năm edition chưa xác nhận | Chưa duyệt | Chưa có CTST3 | Chưa xác minh |
| S04 | VBT CTST3 / 77 | Nhãn web/bài 1 phù hợp SGK CTST3; học liệu tham khảo | Chưa duyệt | Chưa có CTST3 | Chưa xác minh |
| S05 | SGK KNTT3 / 19 | Đủ nhận diện KNTT3/ISBN; lần xuất bản chưa xác nhận | Chưa duyệt | Chưa có KNTT3 | Chưa xác minh |
| S06 | VBT KNTT3 / 66 | Nhãn web/thông tin ba dạng phù hợp SGK KNTT3; tham khảo | Chưa duyệt | Chưa có KNTT3 | Chưa xác minh |
| S07 | SGK CD4 / 21 | Đủ nhận diện CD4 bản mẫu/ISBN; không suy năm edition | Chưa duyệt | Chưa có CD4 | Chưa xác minh |
| S08 | VBT CD4 / 78 | Nội dung hàng phím số phù hợp SGK CD4 PDF 10–11; tham khảo | Chưa duyệt | Chưa có CD4 | Chưa xác minh |
| S09 | SGK CD5 / 20 | Đủ nhận diện CD5 bản mẫu góp ý; NXB/năm chưa xác nhận | Chưa duyệt | Chưa có CD5 | Chưa xác minh |
| S10 | VBT CD5 / 72 | Nhãn/nội dung máy tính hỗ trợ học tập phù hợp SGK CD5 PDF 7–8; tham khảo | Chưa duyệt | Chưa có CD5 | Chưa xác minh |

Tổng **449**; không giảm xuống 433. Seed chỉ có `book_series` CD (`fc3ac377-ae73-545d-b3c6-5bd1e893aa6d`) và edition CD3. Thiếu trong seed: **2 bộ sách CTST/KNTT và 4 edition CTST3/KNTT3/CD4/CD5**; không khẳng định thiếu trong DB thật chưa kiểm tra. Migration 001 định nghĩa schema, migration 002 sửa curriculum F1, không cung cấp bốn edition này. Không tái sử dụng UUID edition fixture RAM; không chạy toàn bộ seed cũ để nạp corpus.

## S02: đối chiếu trực tiếp nhãn, nội dung và xuất xứ

DOCX S02 mang tên CD3 và tổ chức theo Chủ đề A3. Đối chiếu provenance có sẵn cho thấy đúng 16 primary thuộc hai bài: **12 chunk A49–A55** (`pdf-cd3-a3-b1`) và **4 chunk A67–A70** (`pdf-cd3-a3-b4`). Đây là kiểm tra nhận diện nguồn, không thay đổi KU/role. Mẫu `pdf-cd3-b1` trước đây chỉ cảnh báo mâu thuẫn; lần này đọc đúng hai tài liệu chứa 16 chunk.

| Chứng cứ đọc trực tiếp | Quan sát | Ý nghĩa / giới hạn |
|---|---|---|
| `pdf-cd3-a3-b1`, PDF 2–4 | Tiêu đề “Em làm quen với bàn phím”, breadcrumb A3 và URL đều CD; lời dẫn A49–A55 lại ghi CTST | Mâu thuẫn nằm trong bản in web, không chỉ tên DOCX; chưa có đính chính từ nhà cung cấp |
| `pdf-cd3-a3-b4`, PDF 2–4 | Tiêu đề “Cùng thi đua gõ phím”, breadcrumb/URL CD; lời dẫn A67–A70 ghi CTST | Cùng kiểu mâu thuẫn ngay trên bài có 4 primary được duyệt |
| SGK CD3 PDF 26/30/32, trang in 25/29/31 | A3 có đúng các bài trên. A69 trong PDF web trỏ trang in 29: CD3 có hình bàn phím/ngón tay tô màu. A70 dùng bài thơ trong SGK CD3 trang 25 | Căn cứ cụ thể cho **quan hệ tham chiếu CD3**, mạnh hơn việc chỉ trùng chủ đề bàn phím |
| SGK CTST3 PDF 5/30, trang in 4/29 | Mục lục là Bài 5 “Tập gõ bàn phím”, không phải chuỗi A3 Bài 1/Bài 4; trang in 29 là kết quả/lựa chọn bài trong RapidTyping, không phải hình tô màu được A69 dẫn | Đối chứng hỗ trợ đề xuất CD3; không chứng minh mọi nội dung bàn phím chỉ thuộc một bộ |
| DOCX S02, A69/A70 | A70 còn bài thơ tương ứng; A69 bị OCR thành “trang 9”, trong PDF gốc là “trang 29” | Dẫn trang dựa trên ảnh PDF gốc; **không sửa DOCX/chunk** hoặc xóa cảnh báo OCR |

Checksum hai PDF web đã đối chiếu với source manifest: `pdf-cd3-a3-b1` = `4b5107566628c2e283748df5bc8d16d3b6bafbe9255038323a208d67e09e1636`; `pdf-cd3-a3-b4` = `ad56321b5b79dc190976b2b471a6aa060363be5fa2415d311e4368c520477c03`. SHA của SGK/DOCX ở bảng đầu. Đường dẫn gốc và bản sao PDF nguyên byte để xem nằm trong `tmp/week5_import_prep/direct_source_index.json`; ảnh trang trong `tmp/pdfs/week5-source-binding/`. Không gọi website hoặc tạo ảnh thay thế tài liệu.

**Kết luận:** có thể trình duyệt riêng S02 → CD3 trên cơ sở tham chiếu học tập; vẫn giữ quyết định tạm giữ hiện hành. Còn thiếu **quyết định binding cho đúng source UUID + checksum S02 → UUID CD3**, chấp nhận mâu thuẫn nhãn đã ghi nhận. Không thiếu một lần duyệt lại chính sách dùng học liệu web. Nếu muốn kết luận VBT là ấn bản chính thức hoặc xác nhận nhãn CTST là lỗi của nhà cung cấp, cần bản xuất bản/đính chính có thẩm quyền; các file hiện có chưa cung cấp bằng chứng đó, và việc này không phải điều kiện mới áp đặt cho chính sách tham khảo đã duyệt.

Phương án nạp đủ 449 và các quyền còn thiếu: [WEEK5_IMPORT_READINESS.md](WEEK5_IMPORT_READINESS.md).

