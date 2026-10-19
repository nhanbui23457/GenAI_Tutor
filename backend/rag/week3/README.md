# Tuần 3 — Clean + Chunking MVP

Bản bàn giao ngày **18/10/2026** đạt **250/250 câu thực tế**, mỗi nhóm CD3, CTST3, KNTT3, CD4, CD5 có **50 câu**. `Dataset_MVP_Cleaned.json` có **653 chunk: 250 question + 250 solution + 153 SGK**. `complete=true` trong báo cáo MVP. Đây là phạm vi MVP đã thống nhất, không phải toàn bộ năm sách.

| Nhóm sách | Câu MVP | Chunk SGK hỗ trợ |
|---|---:|---:|
| Lớp 3 Cánh Diều | 50 | 33 |
| Lớp 3 Chân trời sáng tạo | 50 | 53 |
| Lớp 3 Kết nối tri thức | 50 | 22 |
| Lớp 4 Cánh Diều | 50 | 23 |
| Lớp 5 Cánh Diều | 50 | 22 |

## Đầu ra bàn giao

- [Dataset_MVP_Cleaned.json](output/Dataset_MVP_Cleaned.json): dùng cho MVP 250 câu, kèm 163 ảnh được tham chiếu.
- [Dataset_MVP_Grade3.json](output/Dataset_MVP_Grade3.json): 150 câu lớp 3, 408 chunk; giữ nguyên các bản ghi đã xác minh.
- [Dataset_Cleaned.json](output/Dataset_Cleaned.json): giữ cả kết quả lịch sử hợp lệ, **268 cặp + 164 SGK = 700 chunk**. Không dùng số 268 hoặc 700 để tính tiến độ MVP.
- [Bản đọc Markdown](output/Dataset_Cleaned.md), [validation corpus](output/validation_report.json), [validation MVP](output/mvp_validation_report.json), [kiểm thử](output/mvp_test_report.json), [tái tạo](output/reproducibility_report.json).
- [PROGRESS.md](PROGRESS.md), [CORRECTIONS.md](CORRECTIONS.md), [bàn giao GitHub](HANDOFF.md), [danh sách file commit chính xác](COMMIT_FILES.txt).

103 kiểm tra corpus và 45 kiểm thử (24 batch + 21 MVP) đã đạt. Exporter chỉ chấp nhận đúng 250 câu, mỗi bộ 50; thiếu một câu sẽ thất bại. Báo cáo cũ được vô hiệu hóa trước khi xuất và ghi `failed`, `complete=false` khi có lỗi, áp dụng cả CLI và lời gọi Python. Kiểm thử MVP từ chối câu trùng, nhầm số câu/lớp, đảo liên kết lời giải, thiếu SGK/ngữ cảnh/ảnh và validation cũ. Bộ dữ liệu được tái tạo trong thư mục đầu ra trống, so sánh checksum với bản bàn giao; kết quả chi tiết nằm trong báo cáo tái tạo.

## Nguồn và cơ chế sửa

`source_manifest.json` khóa **73 file nguồn: 5 Word + 68 PDF** bằng SHA-256. Năm báo cáo lỗi NotebookLM có checksum riêng trong `notebooklm_review.json`. Thư mục nguồn mặc định là `Các tệp quan trọng và sgk, vbt phải đọc của cả nhóm/` ở gốc repository, chứa `VBT/` và `sgk/`. Khi bàn giao qua Git, cung cấp các nguồn này riêng và giữ đúng đường dẫn tương đối trong manifest; không commit toàn bộ sách nguồn.

`review_selection.json` lưu 597 sửa chữ trước/sau, 7 chuyển vị trí hình, 30 khai báo phục hồi ảnh PDF và căn cứ trang. Word/PDF gốc không bị sửa. `retained_images` cho phép phục hồi một hình hỏng trong phần đề/lời giải mà vẫn giữ hình gốc khác thuộc cùng phần đó. 545 ảnh Word gốc được giữ trong corpus tại máy; tổng asset tái tạo là 574 (có ảnh trùng checksum).

`mvp_selection.json.questions` là danh sách 250 câu chính thức. `support_theory_keys` chỉ tới trích đoạn SGK đã xác minh cùng bộ sách; một bài luyện tập có thể dùng kiến thức từ các bài trước. `candidate_plan` là kế hoạch lịch sử, không phải danh sách câu cần làm thêm. NotebookLM chỉ là đầu mối rà soát; các đề xuất trái nguồn đã bị bác, các câu chưa đủ căn cứ không được tự duyệt.

## Metadata và liên kết

- Định danh câu gồm nguồn, bài và số câu; `parent_question_id` liên kết đúng solution với question. Số câu được đếm bằng unit question duy nhất.
- `metadata` ghi lớp, bộ sách, chủ đề, bài học, SHA-256 nguồn, đoạn Word, trang PDF/trang in, ảnh và căn cứ kiểm tra.
- `context_unit_keys` / `context_question_ids` giữ tình huống dùng lại. Tham chiếu xuyên bài chỉ được chấp nhận cùng nguồn/chủ đề, hai câu đã xác minh và có `context_cross_lesson_justification`. MVP phải chứa đủ câu ngữ cảnh.
- Các phần SGK được trích có nội dung tự hiểu được và trang nguồn; không tuyên bố đã lấy toàn bộ SGK hoặc mọi hình/hoạt động của sách.
- `metadata.text_review_status=source_checked` xác nhận đối chiếu nội dung tại máy. Các trường schema `verification_status=needs_review`, `mapping_status=needs_review`, `lesson_id=null`, `ready_for_import=false`, `ready_for_retrieval=false` vẫn giữ vì chưa duyệt mapping DB/edition/KU ở giai đoạn sau. Đây không phải số câu MVP chưa xác minh. Không có embedding hoặc mapping DB giả.

MVP chỉ dùng câu có sẵn đã chọn theo tài liệu nhóm; không triển khai cá nhân hóa, AI sinh câu hỏi, API, DB hay retrieval trong Tuần 3.

**Câu có ngữ cảnh:** có 10 câu phụ thuộc, 6 câu dùng lại ảnh. [CONTEXT_USAGE.md](CONTEXT_USAGE.md) liệt kê từng câu và cách lấy đầy đủ question/ngữ cảnh/ảnh bằng metadata hiện có. `has_image=false` của câu chính không cho phép bỏ ảnh của câu ngữ cảnh. Metadata và toàn bộ 653 chunk được giữ nguyên sau đợt kiểm thử này.

## Tạo lại bằng Base Code

Python 3.10+; cài thư viện theo `requirements.txt` tại đây. Pipeline không đọc `.env`, không dùng mạng/DB. Từ gốc repository, sau khi đặt đủ nguồn theo checksum:

```powershell
python -m pip install -r backend/rag/week3/requirements.txt
python backend/scripts/extract_review_figures.py --manifest backend/rag/week3/source_manifest.json --selection backend/rag/week3/review_selection.json
python backend/scripts/prepare_corpus.py --manifest backend/rag/week3/source_manifest.json --selection backend/rag/week3/review_selection.json --output backend/rag/week3/output
python backend/scripts/build_rag_dataset.py --input backend/rag/week3/output/Corpus_Prepared.json --manifest backend/rag/week3/source_manifest.json --selection backend/rag/week3/review_selection.json --output backend/rag/week3/output
python backend/scripts/validate_reviewed_corpus.py
python backend/scripts/build_mvp_dataset.py
python -m unittest discover -s backend/scripts -p 'test_*.py' -v
```

Nếu nguồn nằm nơi khác, truyền `--source-root <thư-mục-chứa-VBT-và-sgk>` cho extract, prepare và validate. Không bỏ các đối số manifest/selection/output: chế độ mặc định cũ của prepare/build dành cho pilot. Khi checksum không khớp, cần kiểm tra đúng phiên bản nguồn, không bỏ cổng validation. Không dùng `--write-docx` cho bản bàn giao này; các Word nháp cũ chưa kiểm tra bố cục.

Ba dataset baseline trong `checkpoints/pre_mvp_2026_10_17/`, `checkpoints/mvp_grade3_150_2026_10_18/`, `checkpoints/mvp_200_2026_10_18/` được giữ để kiểm tra bảo toàn. Checkpoint 240 và 250 đầy đủ vẫn lưu tại máy. Bản commit chỉ cần manifest checkpoint 250 và ba baseline mà validator thực sự đọc.

Đợt chốt đủ câu/ngữ cảnh có checkpoint riêng `checkpoints/mvp_250_final_checks_2026_10_18/` và manifest đi kèm. `.gitattributes` giữ nguyên byte file bàn giao để Git không làm đổi checksum do chuẩn hóa xuống dòng; hướng dẫn cập nhật phần đã stage nằm trong [HANDOFF.md](HANDOFF.md).

Danh sách commit chứa đủ **170 asset được các chunk bản đầy đủ tham chiếu**, gồm 163 asset MVP. Asset gốc không dùng trong chunk, `Corpus_Prepared.json` và các bảng kiểm kê trung gian được tạo lại từ nguồn khi chạy prepare; không đưa các dữ liệu trung gian này lên Git. Trường `assets` của bản đầy đủ vẫn giữ danh mục 574 asset corpus lịch sử, nên cần chạy prepare trước khi kiểm tra toàn bộ corpus.

## Dữ liệu ngoài MVP

9 câu đã rà nhưng thiếu căn cứ và 397 tiêu đề câu chưa rà nằm ngoài MVP; không tính vào 250 câu. Nhật ký NotebookLM còn 108 mục chưa xử lý thuộc phần ngoài lựa chọn. Không tiếp tục xác minh các câu này trong Tuần 3 MVP. `Dataset_Candidates.json`, cache và checkpoint batch cũ chỉ hỗ trợ công việc tại máy, không phải dataset bàn giao và có thể chứa số liệu của lô trước.

`batch_corpus.py` và 24 kiểm thử của nó được giữ nguyên để tái sử dụng khi có phạm vi mới; không cần chạy batch trên phần ngoài MVP để dựng lại bản bàn giao.
