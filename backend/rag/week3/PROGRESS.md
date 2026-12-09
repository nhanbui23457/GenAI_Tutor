# Tiến độ clean dữ liệu Tuần 3

## Chốt điều kiện đủ câu và ngữ cảnh — 18/10/2026

Đã sửa exporter: chỉ `passed` khi đủ **250 câu duy nhất, đúng 50 mỗi bộ**. Bỏ một câu độc lập bị từ chối ở cả CLI và `build()`; báo cáo được ghi `running/complete=false` trước khi đọc đầu vào, rồi `failed/complete=false` nếu có lỗi, không để thành công cũ gây hiểu nhầm.

Đã kiểm tra **10 câu phụ thuộc, 6 câu dùng lại 4 ảnh ngữ cảnh**. Metadata sẵn có đủ, không sửa dataset. Bổ sung đối chiếu metadata với selection để từ chối mất ảnh/liên kết; kiểm thử ảnh tồn tại, checksum và không đưa solution vào ngữ cảnh. Danh sách cụ thể và cách lấy đủ đề/ảnh: [CONTEXT_USAGE.md](CONTEXT_USAGE.md).

**103 kiểm tra corpus và 45 kiểm thử (24 batch + 21 MVP) đạt.** MVP vẫn 250 câu/653 chunk, SHA-256 `4cb281c200b219defddf6de1b4bb220982aeb85dea45f30862214cfc4f655924`; không xác minh lại hoặc sửa nội dung 250 câu. Checkpoint cũ giữ nguyên; bản kiểm thử cuối lưu riêng tại `checkpoints/mvp_250_final_checks_2026_10_18/`. Các báo cáo validation cũ đang mở trong IDE là lịch sử; dùng `output/validation_report.json`, `output/mvp_validation_report.json` và `output/mvp_test_report.json` cho trạng thái hiện hành.

Lúc bắt đầu đợt này đã có 236 đường dẫn được stage bởi người dùng. Không thay đổi index; cần stage lại theo `COMMIT_FILES.txt` đã cập nhật trước khi commit/push bản mới.

## Checkpoint chính thức 250 — 18/10/2026

**Hoàn thành phạm vi Clean + Chunking MVP Tuần 3 trước hạn 19/10:** CD3 **50/50**, CTST3 **50/50**, KNTT3 **50/50**, CD4 **50/50**, CD5 **50/50**. Tổng **250 câu**, mỗi câu có một question và một solution; cộng **153 chunk SGK** thành **653 chunk MVP**. `output/mvp_validation_report.json`: `passed`, `complete=true`.

- Lô cuối: **10 câu mới xác minh**, **2 mục NotebookLM xử lý và áp dụng**, 5 SGK, **+25 chunk**. Đã kiểm tra ảnh và các lệnh Scratch: bút vẽ, in hình, trang phục, thứ tự, lặp 10 lần và điều kiện dừng phím s. Bổ sung 4 khai báo phục hồi ảnh; giữ ảnh kết quả hoặc danh sách lệnh gốc đi kèm.
- QA cuối sửa thêm hai chỗ CD5 A-B2: ghép câu nhật kí bị ngắt sai và bỏ nối lặp bước Lưu vốn đã có trong lời giải khôi phục. Căn cứ PDF trang 3, lưu trong corrections/review_selection. Checkpoint 240 vẫn giữ nguyên để truy vết.
- **103 kiểm tra corpus + 36 kiểm thử đạt**. Tái tạo từ đầu ra trống bằng 5 CLI: 7 artifact giống từng byte, 574 asset đúng checksum. 200 câu MVP lớp 3–4 và SGK tương ứng giữ nguyên từng bản ghi; 545 ảnh Word gốc còn nguyên.
- Bản đầy đủ bảo toàn lịch sử: **268 cặp + 164 SGK = 700 chunk**; chỉ 250 cặp thuộc MVP. Toàn bộ 73 nguồn và 5 báo cáo NotebookLM khớp checksum.
- NotebookLM: tổng 216 mục, **60 đã xử lý trước, 45 áp dụng, 3 bác đề xuất trái nguồn, 108 còn chờ ngoài lựa chọn MVP**. Riêng CD5 đã áp dụng 14 mục qua bốn lô. Không suy ra câu đã xác minh chỉ vì không được báo lỗi.
- **Còn 0 câu cần xử lý trong MVP.** 9 câu cũ chưa đủ căn cứ và 397 tiêu đề chưa rà nằm ngoài phạm vi; không tính hoàn thành toàn sách. Chưa làm DB/API/embedding/retrieval, cá nhân hóa hoặc AI sinh câu hỏi.

Các checkpoint CD5 đã lưu sau validation:

| Checkpoint | Câu CD5 | Tổng câu MVP | Chunk MVP | SGK MVP |
|---|---:|---:|---:|---:|
| 212 | 12 | 212 | 561 | 137 |
| 228 | 28 | 228 | 599 | 143 |
| 240 | 40 | 240 | 628 | 148 |
| 250 | 50 | 250 | 653 | 153 |

Đầu ra chính: [Dataset_MVP_Cleaned.json](output/Dataset_MVP_Cleaned.json), [kết quả validation](output/mvp_validation_report.json), [kiểm thử](output/mvp_test_report.json), [tái tạo](output/reproducibility_report.json). Checkpoint mới: `checkpoints/mvp_250_2026_10_18/`. [README](README.md) ghi cách dựng lại; [HANDOFF](HANDOFF.md) và `COMMIT_FILES.txt` chốt file cần đưa lên GitHub, loại file nguồn, cache, tạm và bí mật. Chưa tạo commit hoặc push.

## Lịch sử các đợt trước

Các nhãn “mới nhất”, “còn thiếu” và số liệu từ đây xuống là trạng thái tại thời điểm từng đợt; không thay thế checkpoint 250 ở trên.

**Mới nhất 18/10 — checkpoint 200:** CD3/CTST3/KNTT3/CD4 đều **50/50**, CD5 **0/50**. MVP **200/250 câu + 131 SGK = 531 chunk**; bản đầy đủ 578 chunk, **92 kiểm tra đạt**. Lô CD4 cuối thêm 14 câu và 6 SGK (+34 chunk); đã kiểm tra liên kết chuỗi thực hành xuyên bài với căn cứ nguồn rõ ràng. Checkpoint `checkpoints/mvp_200_2026_10_18/`. CD4 xử lý tổng 9 mục NotebookLM: áp dụng 8, bác 1 đề xuất nhầm câu. 150 câu lớp 3 giữ nguyên. **Còn 50 câu CD5, SGK hỗ trợ và kiểm thử cuối.**

**Mới nhất 18/10 — checkpoint 170:** CD3/CTST3/KNTT3 đều 50/50; CD4 **20/50**, CD5 **0/50**. Tổng **170/250**, 120 SGK, 460 chunk MVP; bản đầy đủ 507 chunk đạt 85 kiểm tra. Lô CD4 thêm 20 câu, 12 SGK, xử lý 5 mục NotebookLM (câu web độc hại phục hồi theo SGK đáp án 2/4, bác đề xuất 1/3/4). Checkpoint `checkpoints/mvp_170_2026_10_18/`; toàn bộ chunk MVP lớp 3 giữ nguyên. Còn 80 câu cùng SGK hỗ trợ và validation cuối.

**Checkpoint chính thức 18/10/2026 — MVP lớp 3 đã đạt 150/150:** CD3 50/50, CTST3 50/50, KNTT3 50/50; CD4 0/50, CD5 0/50. Tổng MVP 150/250 câu + 108 chunk SGK = 408 chunk. Lô 11 CTST3 đã đạt validation ở phiên trước; lô 8 câu cuối đã xuất và đạt kiểm tra trong phiên này. Bản đầy đủ 455 chunk (168 cặp + 119 SGK), **85 kiểm tra đạt**; toàn bộ 367 chunk trước MVP giữ nguyên từng bản ghi.

Đã xử lý thêm 12 mục NotebookLM CTST3 liên quan MVP: áp dụng 11, bác 1 đề xuất sửa phép tính vốn đúng. Sổ 216 mục hiện có 60 đã xử lý từ trước, 23 áp dụng, 2 bác đề xuất và 131 còn chờ (gồm cả ngoài phạm vi MVP). 381 sửa chữ, 20 khai báo phục hồi hình PDF; không sửa Word gốc. Lớp 3 hoàn tất phạm vi 50 câu/bộ, không tuyên bố đã clean toàn sách. **Còn 100 câu CD4/CD5 cùng SGK hỗ trợ và kiểm tra cuối để đủ MVP Tuần 3.**

Đầu ra: `output/Dataset_MVP_Grade3.json`, `output/Dataset_MVP_Cleaned.json`, `output/mvp_validation_report.json`. Checkpoint: `checkpoints/mvp_grade3_150_2026_10_18/`. Các số dưới đây là lịch sử; chỉ số đầu trang và báo cáo validation hiện hành dùng cho tiến độ chính thức.

Cập nhật ngày 2026-10-17. **Phạm vi mới theo yêu cầu người dùng: MVP 250 câu, 50 câu mỗi nhóm sách; ưu tiên 150 câu lớp 3. Không tiếp tục làm sạch toàn bộ inventory. Hạn 19/10/2026.** Các số liệu toàn bộ sách ở phần lịch sử bên dưới không còn là mục tiêu bàn giao MVP.

**Checkpoint mới nhất:** bản đầy đủ có 140 cặp VBT + 87 đoạn SGK = **367 chunk**, đã đạt **77 kiểm tra**. Cả 300 chunk từ phiên cũ giữ nguyên từng bản ghi; xem `output/resume_preservation_check.json`. Đã lưu bản trước MVP tại `checkpoints/pre_mvp_2026_10_17/` (dataset, selection, manifest, corpus, inventory, NotebookLM và validation).

**MVP đã xuất:** CD3 **50/50**, CTST3 **22/50**, KNTT3 **50/50**, CD4 **0/50**, CD5 **0/50**. Tổng lớp 3 **122/150**; tổng MVP **122/250**, kèm 76 chunk SGK, tổng 320 chunk. `output/Dataset_MVP_Cleaned.json` và `output/Dataset_MVP_Grade3.json` giữ schema/ID cũ; validation subset đạt, `complete=false`. Không lấy số chunk làm số câu.

Lựa chọn có chủ đích trong `mvp_selection.json`: CD3 tập trung A1, A2-B1 và A3 (50 câu); KNTT Bài 1–5 bỏ hai bài gõ hàng phím lặp và hai bài khởi động/tắt máy lặp (50 câu). CTST tận dụng 22 câu đã đối chiếu Bài 1–5, đang bổ sung các bài Internet, sắp xếp, bảo vệ thông tin và giải quyết công việc. Chỉ xử lý lỗi NotebookLM liên quan các câu dự kiến chọn. Chưa bắt đầu xác minh CD4/CD5 vì ưu tiên lớp 3.

**Đợt 11 trước khi thu hẹp phạm vi:** thêm 26 câu bàn phím/Internet, giải quyết A31 bị che chữ, thêm 13 đoạn SGK; tăng 67 chunk. Tổng 287 sửa chữ, 7 chuyển hình Word, 16 hình PDF phục hồi; 31 nguồn và 561 asset (545 Word giữ nguyên). Năm báo cáo NotebookLM đã đọc đầy đủ, kể cả bản CD4 cập nhật. `notebooklm_review.json` ghi 216 mục chi tiết: 60 mục đã được xử lý trước/metadata đúng, 12 mục mới áp dụng, 1 đề xuất trái nguồn bị loại, 143 mục còn cần xử lý/kiểm tra vị trí/nguồn. Ghi chú ngoài bảng được giữ riêng; không lấy số tổng kết thiếu nhất quán trong báo cáo làm số lỗi thực tế. KNTT chỉ bao phủ Bài 1–3.

Checkpoint batch sau đợt 11: 525 ứng viên còn lại, 7 lô, 19 kiểm tra/lô đạt, 2 cache hit và 3 cache miss đúng ba Word đã thay đổi. Có 9 câu cũ vẫn vướng; các câu ngoài lựa chọn MVP không còn bắt buộc phải giải quyết trong giai đoạn này. Bản Word nháp cũ không phải đầu ra bàn giao.

| Đợt | Phạm vi | Câu đã rà | Cặp đề–lời giải xuất | SGK trích thêm | Còn cần xử lý |
|---|---|---:|---:|---:|---|
| 1 | Bài đầu của CD3, CTST3, KNTT3 | 21 | 18 | 8 | CD A1-B1 A2/A3; KNTT B1 câu 12 |
| 2 | CD3 A1-B2: Những máy tính thông dụng | 6 | 4 | 3 | A8 thiếu hình; A9 hình bị cắt số chú thích |
| 3 | CD3 A1-B3: Em tập sử dụng chuột | 7 | 3 | 4 | A14 thiếu hình/mâu thuẫn lựa chọn; A16 hình bị cắt; A18/A19 lời giải nguồn cần kiểm tra |
| 4 | CD3 A1-B4: Em bắt đầu sử dụng máy tính | 6 | 5; bổ sung 2 cặp B3 | 4 | A21 thiếu Hình 2b/2c. Đã sửa lời giải A18/A19 của B3 theo SGK |
| 5 | CD3 A1-B5: Bảo vệ sức khỏe khi dùng máy tính | 9 | 2 | 4 | A27/A29/A34 thiếu hình; A28 lời giải không khớp hình; A31 thiếu lựa chọn; A32/A33 cần duyệt hướng dẫn an toàn |
| 6 | Bổ sung hình CD3 A1 từ ảnh nhúng PDF | 0 câu mới; kiểm lại 7 câu | Thêm 7 cặp A8/A9/A16/A21/A27/A29/A34 | 0 | Còn 7 câu A1 vướng chữ/nội dung; hình bổ sung mới áp dụng JSON/Markdown |
| 7 | CD3 A2-B1: Thông tin và quyết định | 5 | 2 (A36/A38) | 3 | A35/A37/A39 bị che chữ; đã giữ hình tủ điện, con mương và bổ sung hình trò chơi, đường tàu |
| 8 | CD3 A2-B2/B3/B4; CTST3 B2; KNTT3 B2; khôi phục A35/A37/A39 | 25 mới; rà lại 3 câu | Thêm 27 cặp: 24 mới + 3 khôi phục | 16 | A45 còn nghi vấn lời giải về điện thoại phát hiện trạng thái lái xe; tổng 9 câu giữ lại |
| 9 | CD3 A3-B1; CTST3 Bài 3; KNTT3 Bài 3 | 21 | Thêm 20 cặp | 15 | CTST B3 câu 2 thiếu hình/sai nhãn; tổng 10 câu giữ lại |
| 10 | CD3 A3-B2; CTST3/KNTT3 Bài 4 | 23 | Thêm 23 cặp | 17 | Tổng 10 câu cũ giữ lại |
| 11 | Tự động toàn bộ phần còn lại của năm Word, 8 lô | 551 xử lý tự động; 0 xác minh mới | 548 cặp ứng viên, tách riêng | 0 | 185 A, 363 B, 3 C; cả 551 chờ xác minh nội dung |

**Sau đợt 2:** rà 27 câu, xuất 22 cặp đề–lời giải và 11 đoạn SGK, tổng 55 chunk; giữ lại 5 câu. Có 32 sửa đổi chữ và 2 chuyển vị trí hình. Hai CLI đã chạy thành công và xác minh 12 file nguồn bằng SHA-256.

**Sau đợt 3:** rà 34 câu, xuất 25 cặp đề–lời giải và 15 đoạn SGK, tổng 65 chunk; giữ lại 9 câu. Có 47 sửa đổi chữ và 3 chuyển vị trí hình. Hai CLI đã chạy thành công, xác minh 13 file nguồn.

**Sau đợt 4:** rà 40 câu, xuất 32 cặp đề–lời giải và 19 đoạn SGK, tổng 83 chunk; giữ lại 8 câu. Có 61 sửa đổi chữ và 3 chuyển vị trí hình. Hai CLI chạy thành công, xác minh 14 file nguồn.

**Sau đợt 5:** đã rà toàn bộ 34 câu A1–A34 trong 5 bài chủ đề A1 của CD3. Cộng bài đầu CTST3 và KNTT3: rà 49 câu, xuất 34 cặp đề–lời giải và 23 đoạn SGK, tổng 91 chunk; giữ lại 15 câu. Có 82 sửa đổi chữ và 3 chuyển vị trí hình. Hai CLI chạy thành công, xác minh 15 file nguồn.

**Sau đợt 6–7:** rà tổng 54 câu, xuất 43 cặp và 26 đoạn SGK, tổng 112 chunk; giữ lại 11 câu. Có 86 sửa đổi chữ, 3 chuyển vị trí hình Word, 9 hình bổ sung từ PDF (7 câu A1 và 2 câu A2). Xác minh 16 nguồn bằng SHA-256; giữ đủ 545 ảnh Word, thêm 9 ảnh PDF thành 554 asset. Hình bổ sung có trang, tên ảnh nhúng và checksum, không phải hình được vẽ hoặc suy đoán lại.

**Sau đợt 8:** rà tổng 79 câu, xuất 70 cặp đề–lời giải và 42 đoạn SGK (28 CD, 7 CTST, 7 KNTT), tổng 182 chunk; giữ lại 9 câu. Có 132 sửa đổi chữ, 6 chuyển vị trí hình, 9 hình PDF bổ sung. Trong đợt này thêm 46 đoạn sửa chữ và hoàn thiện một sửa đổi cũ ở đoạn 309 CD3; tăng thêm 5 PDF VBT thành 21 nguồn. Giữ nguyên 545 ảnh Word và 9 ảnh PDF, tổng 554 asset.

A35/A37/A39/A41 khôi phục chữ bị che bằng bản văn trên chính trang nguồn ghi ở chân PDF; lưu URL, ngày kiểm và đoạn chữ xác nhận tại `supplemental_evidence`. A45 khôi phục được đề nhưng vẫn giữ lại do nội dung lời giải. A46/A47 có sửa lỗi nội dung theo SGK, ghi riêng căn cứ biên tập. CTST B2 chuyển hai bảng đã điền đáp án về lời giải, chuyển hình khóa cửa về câu 5. KNTT B2 câu 2/4/9 có `context_question_ids` liên kết tình huống ở câu trước; câu phụ thuộc sẽ bị giữ lại nếu câu gốc chưa xuất được.

**Sau đợt 9:** rà tổng 100 câu, xuất 90 cặp và 57 đoạn SGK (31 CD, 13 CTST, 13 KNTT), tổng 237 chunk; giữ lại 10 câu. Đợt này thêm 38 sửa đổi chữ, nâng tổng lên 170; giữ 6 chuyển hình, 9 ảnh PDF bổ sung và 554 asset. Manifest có 24 nguồn: 5 Word, 16 PDF VBT và 3 SGK lớp 3.

CD3 A49 bổ sung hai lựa chọn bị mất; A50/A51/A53 tách các chữ phím; A54 khôi phục bảng. CTST B3 câu 4 khôi phục dòng c về bút cảm ứng; câu 2 vẫn thiếu hình máy tính để bàn đầy đủ và hình điện thoại không khớp nhãn a/b. KNTT B3 câu 4 bỏ lựa chọn chuột không có trong đề; câu 7 chỉ chọn điện thoại thông minh trong bốn hình; câu 6/8 chép đủ 5/3 cặp nối. Câu 1 giữ ảnh đề, xuất lời giải bằng chữ có vị trí nhãn thay ảnh lời giải bị lật gương; ảnh gốc vẫn nằm trong corpus/assets. Các sửa nội dung này được ghi rõ căn cứ, không coi là sửa OCR thuần túy.

**Sau đợt 10:** rà tổng 123 câu; xuất 113 cặp và 74 đoạn SGK (35 CD, 19 CTST, 20 KNTT), tổng 300 chunk. Có 230 sửa chữ, 7 chuyển hình, 9 ảnh PDF bổ sung và 554 asset. Manifest có 27 nguồn. Đã sửa nhãn biểu tượng, bảng gõ 15 ô, bảng thao tác chuột, đáp án bỏ sót và dẫn chiếu sai; chi tiết trong CORRECTIONS.md. 69 kiểm tra đạt; báo cáo đợt 9 lưu ở `validation_after_batch9.json`.

**Mốc tiếp theo:** dùng hàng chờ theo lô `output/batch/review_queue.json`, ưu tiên các mục lớp 3. Bắt đầu đối chiếu từ các câu ít dấu hiệu lỗi và xử lý nhóm nghi vấn theo loại lỗi; không khai báo lại từ đầu hoặc coi nhóm A là đã xác minh. Giải quyết CD A2/A3/A14/A28/A31/A32/A33/A45, KNTT B1 câu 12 và CTST B3 câu 2 khi có căn cứ. CD A3-B3 chưa có PDF riêng trong inventory ban đầu; Word đang nhảy từ A61 sang A67 nên cần kiểm tra phần thiếu, không coi kiểm kê tiêu đề là bằng chứng đủ sách.

**Kiểm tra sau đợt 5:** 35 kiểm tra đạt; 15 file gốc giữ nguyên checksum, 545 ảnh giữ nguyên bytes; các bản Word khớp sửa đổi và vị trí ảnh. Chạy lại cho cùng kết quả, pilot NotebookLM cũ không đổi.

**Kiểm tra sau đợt 6–7:** 38 kiểm tra đạt qua `validate_reviewed_corpus.py`, gồm đối chiếu lại 9 hình với ảnh nhúng PDF, nguồn/asset/checksum, liên kết đề–lời giải, loại câu còn vướng, các trường hợp dữ liệu bị thay đổi và chạy lại cho cùng JSON/Word. Báo cáo đợt 5 giữ tại `output/validation_after_a1.json`; báo cáo hiện tại ở `output/validation_report.json`. Bản Word có đủ 86 sửa chữ nhưng chưa chứa 9 hình bổ sung; render lại vẫn thiếu `soffice.exe`.

**Kiểm tra sau đợt 8:** 51 kiểm tra đạt. Xác minh 21 file gốc, 554 asset và 9 ảnh nhúng PDF; kiểm tra lại ảnh đáp án CTST, liên kết ngữ cảnh, inventory, chạy lại prepare/build cho cùng kết quả và các trường hợp dữ liệu sai. Pipeline đã sửa đường dẫn mặc định để nhận thư mục nguồn chung hiện tại. Validation chỉ xác nhận JSON/Markdown; ba Word nháp vẫn thuộc đợt 6–7 và được báo `stale`, không ghi đè trong đợt này.

**Kiểm tra sau đợt 9:** 59 kiểm tra đạt. Thêm kiểm tra các lựa chọn bàn phím, bảng A54, câu CTST còn vướng, dòng bút cảm ứng, lời giải ảnh lật gương, cặp nối KNTT và các lựa chọn có thật trong đề. Xác minh 24 file nguồn, đủ 554 asset, chạy lại prepare/build cho cùng JSON/Markdown. Báo cáo 51 kiểm tra đợt 8 được lưu tại `output/validation_after_batch8.json`; báo cáo hiện tại ở `output/validation_report.json`.

## Kiểm kê để tiếp tục

`output/question_inventory.json` ghi các tiêu đề câu tìm thấy trong năm Word, vị trí đoạn và trạng thái rà. Đây là hàng chờ, chưa phải số câu được xác thực trong sách chính thức; nhãn chủ đề/bài đọc từ Word có thể còn sai OCR.

| Sách | Mục câu trong Word | Đã rà | Cặp đã xuất | Giữ lại | Chưa rà |
|---|---:|---:|---:|---:|---:|
| CD3 | 154 | 61 | 53 | 8 | 93 |
| CTST3 | 101 | 17 | 16 | 1 | 84 |
| KNTT3 | 147 | 45 | 44 | 1 | 102 |
| CD4 | 141 | 0 | 0 | 0 | 141 |
| CD5 | 131 | 0 | 0 | 0 | 131 |
| Tổng | 674 | 123 | 113 | 10 | 551 |

## Việc chưa hoàn tất

- Phần còn lại lớp 3; sau đó mới đến CD lớp 4–5.
- SGK mới trích chọn phần chữ; chưa bao phủ toàn bộ hoạt động và hình của từng bài.
- Word là bản sao nháp từ đợt 6–7, chưa có sửa đổi đợt 8–10; chưa chèn 9 hình bổ sung và chưa kiểm tra bố cục bằng ảnh trang do thiếu `soffice.exe` trong môi trường render.
- Các chunk chỉ để duyệt tại máy. Chưa xác minh mapping DB, chưa nạp Supabase, embedding hoặc retrieval.

Chi tiết: [nhật ký sửa](CORRECTIONS.md), [dataset](output/Dataset_Cleaned.md), [các câu giữ lại](output/review_report.json).


## Chuyển sang xử lý theo lô — 2026-10-16

Đã đọc lại WorkFlow: TV2/Nguyễn Thị Hải Yến, sheet lịch tuần ô D4 là “Tiền xử lý dữ liệu (Clean, Chunking)”, F4 là “Dataset_Cleaned.json + Base Code”. Điểm nghẽn trước đây là khai báo/đối chiếu từng câu bằng tay; prepare/build chạy vài giây, không phải nguyên nhân chính của 2–3 ngày rà tài liệu.

Đã thêm `backend/scripts/batch_corpus.py` và `test_batch_corpus.py`, tái sử dụng corpus/asset đã có. Xử lý 551 mục chưa rà trong 8 lô tối đa 75 mục, theo thứ tự lớp 3 rồi CD4/CD5. Giữ 123 mục đã chọn và 300 chunk đã đối chiếu, không tái duyệt hoặc thay bằng dữ liệu tự động. Bước batch chưa xác minh thêm nội dung nào.

| Sách | Mục tự động mới | A: chưa thấy bất thường cấu trúc | B: nghi vấn | C: cách ly | Đã đối chiếu và xuất / inventory Word |
|---|---:|---:|---:|---:|---:|
| vbt-cd3 | 93 | 48 | 43 | 2 | 53/154 (34.42%) |
| vbt-ctst3 | 84 | 29 | 54 | 1 | 16/101 (15.84%) |
| vbt-kntt3 | 102 | 0 | 102 | 0 | 44/147 (29.93%) |
| vbt-cd4 | 141 | 63 | 78 | 0 | 0/141 (0.0%) |
| vbt-cd5 | 131 | 45 | 86 | 0 | 0/131 (0.0%) |

Trạng thái thực tế:

- 674/674 tiêu đề Word đã được xử lý ở mức cấu trúc (123 đã rà trước/đợt 10, 551 qua công cụ mới). Đây không phải 100% nội dung sách đã xác minh.
- 113 cặp đã đối chiếu nguồn và được chấp nhận vào tập duyệt tại máy; còn 561 mục chưa đạt mức này: 551 ứng viên mới và 10 câu đã rà nhưng còn vướng. Không có câu bị xóa bỏ vĩnh viễn.
- 548 cặp ứng viên A/B tạo 1.096 chunk riêng: 548 question, 548 solution. Ba mục C lưu đầy đủ trong checkpoint/hàng chờ, chưa xuất thành cặp. Hai mục CD3 đoạn 1215/1218 thiếu ranh giới lời giải; CTST3 đoạn 743 có placeholder câu hỏi.
- Dataset đã đối chiếu: 49 theory, 20 summary, 5 example, 113 question, 113 solution = 300 chunk. Không lấy 1.096 chunk ứng viên cộng vào số này.
- 69 kiểm tra pipeline đã đối chiếu đạt; 24 kiểm thử hồi quy công cụ lô đạt; 19 ràng buộc dữ liệu đạt trên từng lô trong 8 lô, không lỗi. Phát hiện hai nhóm có thể lộ đáp án/hình sai vẫn yêu cầu rà; validation không chứng nhận kiến thức chính xác.
- Cache theo checksum nguồn/nội dung/cấu hình/mã parser; kiểm checksum nguồn và asset trước mỗi lần chạy. Chạy lại không giải nén Word và không ghi lại các tệp dữ liệu không đổi. Thời gian cold/warm và số tệp giữ nguyên được ghi ở `output/batch/benchmark.json`; đây là thời gian máy, chưa gồm đối chiếu thủ công.
- Các PDF VBT mẫu đợt 10 có 0 ký tự ở trang 2 khi trích text; OCR Windows hiện chỉ có en-US. Không dùng kết quả OCR tiếng Anh để xác nhận tiếng Việt. Nguồn ảnh vẫn cần đối chiếu trực quan hoặc OCR tiếng Việt có kiểm chứng.

Các việc bắt buộc còn lại để bàn giao Tuần 3: xác minh 551 ứng viên, giải quyết hoặc xác định rõ phạm vi loại trừ cho 10 câu vướng; bổ sung và rà phần SGK còn lại của năm sách; kiểm tra độ phủ so với nguồn (bao gồm chỗ CD3 A62–A66 đang thiếu trong Word), hình/bảng/ngữ cảnh và duyệt dataset cuối. Chưa đạt tiêu chí bàn giao Tuần 3. Mapping DB chưa có căn cứ được giữ null; không cần làm API, embedding hay retrieval để đóng phần tiền xử lý.

Xem [báo cáo lô](output/batch/QUALITY_REPORT.md), [hàng chờ](output/batch/review_queue.json), [dataset ứng viên](output/batch/Dataset_Candidates.json) và [dataset đã đối chiếu](output/Dataset_Cleaned.md).


### Số đo và checkpoint của lần chạy theo lô

Lần parser chưa có cache phù hợp: 2.807 giây; lần dùng cache: 1.242 giây. Cả năm tài liệu trúng cache, 25 tệp dữ liệu/checkpoint giữ nguyên byte và mtime; không ghi lại tệp không đổi. Đây là số đo một lần tại máy, không phải tốc độ xác minh nội dung.

| Lô | Mục tự động | A | B | C | Xác minh/chấp nhận mới | Chunk ứng viên | Kiểm tra đạt/lỗi | Giây kiểm tra + checkpoint (cold) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 75 | 38 | 37 | 0 | 0/0 | 150 | 19/0 | 0.0407 |
| 2 | 75 | 29 | 43 | 3 | 0/0 | 144 | 19/0 | 0.0410 |
| 3 | 75 | 10 | 65 | 0 | 0/0 | 150 | 19/0 | 0.0413 |
| 4 | 75 | 14 | 61 | 0 | 0/0 | 150 | 19/0 | 0.0389 |
| 5 | 75 | 32 | 43 | 0 | 0/0 | 150 | 19/0 | 0.0479 |
| 6 | 75 | 34 | 41 | 0 | 0/0 | 150 | 19/0 | 0.0374 |
| 7 | 75 | 27 | 48 | 0 | 0/0 | 150 | 19/0 | 0.0444 |
| 8 | 26 | 1 | 25 | 0 | 0/0 | 52 | 19/0 | 0.0282 |

Ba mục C được cách ly vì hai mục thiếu ranh giới lời giải và một mục chỉ có placeholder đề; không xóa nguồn. Thời gian mỗi checkpoint chưa gồm bước đọc/kiểm nguồn và parse chung.
