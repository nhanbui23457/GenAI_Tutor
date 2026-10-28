# Bàn giao Tuần 3 — 18/10/2026

Sản phẩm chính: **250 câu, 50 mỗi nhóm sách; 653 chunk MVP**. Bản đầy đủ giữ lịch sử có 700 chunk. 103 kiểm tra corpus, 45 kiểm thử đạt; tái tạo thành công từ đầu ra trống. Exporter từ chối thiếu câu và vô hiệu hóa báo cáo thành công cũ khi có lỗi. Xem [README](README.md) để chạy lại và [CONTEXT_USAGE.md](CONTEXT_USAGE.md) để lấy đủ ngữ cảnh/ảnh của 10 câu phụ thuộc.

## File đưa lên GitHub

[COMMIT_FILES.txt](COMMIT_FILES.txt) liệt kê **từng đường dẫn cụ thể**, không dùng `git add .`. [handoff_manifest.json](handoff_manifest.json) ghi SHA-256 và kích thước để kiểm tra bản bàn giao.

- Base Code: prepare, build, inventory, trích ảnh, validator, exporter MVP; batch và các kiểm thử liên quan.
- Đầu vào tái tạo: bốn JSON manifest/selection/NotebookLM, 30 ảnh phục hồi PDF, ba dataset baseline được validator sử dụng.
- Đầu ra: dataset đầy đủ/MVP/lớp 3, Markdown, báo cáo validation/kiểm thử/tái tạo/QA và 170 asset thực sự được chunk tham chiếu.
- Tài liệu: README, PROGRESS, CORRECTIONS, file bàn giao này, requirements và manifest checkpoint 250. Checkpoint đầy đủ vẫn giữ tại máy; không nhân nhiều bản dataset lịch sử trên Git.

Các file nguồn DOCX/PDF và 5 báo cáo NotebookLM cần được chuyển riêng qua thư mục dùng chung của nhóm, đúng SHA-256 đã khóa. Git không chứa toàn bộ nguồn sách. Chạy prepare để tái tạo các asset gốc không được chunk sử dụng và các file trung gian trước khi chạy validation corpus.

## Loại khỏi commit này

Thư mục nguồn chung, `tmp/`, archive ZIP, `t3.txt`, bản Word nháp, cache, `output/batch/`, `Dataset_Candidates.json`, `Corpus_Prepared.json`, các bản báo cáo/checkpoint cũ không phục vụ kiểm thử, `.env`, khóa/token và credential.

Các thay đổi có sẵn ở `backend/.env.example` (đang bị xóa), `backend/README_BACKEND.md` và `docs/WORKFLOW_TV2.md` không nằm trong danh sách commit Tuần 3 này; không tự hoàn tác hoặc gộp chúng.

## Thao tác Git từ gốc repository

Danh sách được đối chiếu checksum và quy tắc ignore bằng các lệnh Git chỉ đọc. Khi bắt đầu đợt sửa cuối đã có 236 đường dẫn được stage bởi người dùng; phiên này không thay đổi index, không commit/push. Cần stage lại các thay đổi mới theo danh sách bên dưới, không commit ngay phần stage cũ. Lần kiểm tra `git add --dry-run` trước đó bị sandbox chặn tạo `index.lock`; không dùng lần đó làm bằng chứng đã stage. Khi bàn giao:

```powershell
git --literal-pathspecs add --pathspec-from-file=backend/rag/week3/COMMIT_FILES.txt
git --literal-pathspecs add --renormalize --pathspec-from-file=backend/rag/week3/COMMIT_FILES.txt
git diff --cached --stat
git diff --cached --check
git commit -m "Complete week 3 MVP clean and chunking for 250 reviewed questions"
```

Kiểm tra phần đã stage có sẵn của người dùng trước khi commit; lệnh trên không loại những file đã stage trước đó. Chọn remote/nhánh của nhóm rồi push theo quy trình hiện có. Không cần đưa dữ liệu ngoài MVP vào để đáp ứng nhiệm vụ này.

`.gitattributes` giữ nguyên byte các file bàn giao và mã dùng trong checksum. Cần lệnh `--renormalize` sau `add` để phần đã stage trước đó nhận lại đúng byte thay vì bản JSON bị đổi xuống dòng. Không bỏ kiểm tra checksum để khắc phục khác biệt này. Checkpoint kiểm thử cuối lưu riêng tại `checkpoints/mvp_250_final_checks_2026_10_18/`; checkpoint 250 trước đó vẫn giữ nguyên.

Các giới hạn đã thống nhất: không chứng nhận toàn bộ năm sách, không bàn giao Word cuối, không nạp DB hoặc xây chức năng luyện tập/cá nhân hóa/sinh câu hỏi. Phần luyện tập tuân theo tài liệu nhóm ở giai đoạn tích hợp.
