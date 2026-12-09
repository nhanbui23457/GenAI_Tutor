# Bàn giao artifact Backend Tuần 5

## Vì sao Chặng 1 có 5 file nhưng View changes hiển thị 3?

Đã kiểm tra trực tiếp: **cả 5 file đều tồn tại, Git liệt kê là untracked và không file nào bị ignore**. Không có file bàn giao bị mất hoặc chỉ tồn tại trong ZIP. `git diff` thông thường không liệt kê nội dung file chưa theo dõi; dùng `git status --short --untracked-files=all` hoặc `git ls-files --others --exclude-standard backend` để kiểm kê.

Ba file mã/test/README là các file soạn bằng công cụ sửa file; hai báo cáo được sinh bởi lệnh chạy script. Điều này có thể giải thích chênh lệch nếu giao diện chỉ hiển thị thay đổi của lượt/công cụ sửa file, nhưng **chưa xác minh được chế độ View changes đang chọn và cơ chế ghi nhận của phiên trước**; không khẳng định đây là lỗi giao diện hoặc do ignore. Tài liệu [Code review của OpenAI](https://learn.chatgpt.com/docs/code-review?surface=app) phân biệt phạm vi Unstaged, Staged, Branch, Last turn; review uncommitted bao gồm untracked. Tài liệu không xác nhận nguyên nhân cụ thể của trường hợp 3/5 này.

Không stage file để làm chúng xuất hiện. Các ZIP/DOCX chưa theo dõi của người dùng giữ nguyên. Git status của chặng này cũng sẽ liệt kê các artifact Backend mới là untracked vì chưa được phép stage/commit.

## Danh sách đầy đủ

Đường dẫn dưới đây tương đối với gốc repository. Sau lượt rà soát bổ sung, `handoff_manifest.json` ghi số byte và SHA-256 của **19 file**, cộng chính manifest là **20 artifact**; manifest không tự hash chính nó. Hai báo cáo evidence_recheck chỉ được thêm khi đã sinh; `supplemental_recheck_status` cho biết snapshot đó passed, incomplete, stale hoặc failed. `integrity_status` của handoff chỉ mô tả chuẩn bị mapping/checksum; cần kiểm tra thêm `technical_checks_complete` và kết quả verifier của máy nhận.

| Phạm vi | File | Vai trò |
|---|---|---|
| Chặng 1 giữ nguyên | backend/scripts/audit_rag_mapping.py | Kiểm tra đầu vào, schema, seed, inventory |
| Chặng 1 giữ nguyên | backend/tests/week5/test_audit_rag_mapping.py | 31 kiểm thử ban đầu |
| Chặng 1 giữ nguyên | backend/rag/week5/mapping_audit.json | Báo cáo máy đọc, đủ 653 chunk |
| Chặng 1 giữ nguyên | backend/rag/week5/mapping_audit.md | Báo cáo đọc trực tiếp |
| Bổ sung hướng dẫn | backend/rag/week5/README.md | Cách chạy Chặng 1 và Chặng 2 |
| Chặng 2 mới | backend/scripts/prepare_rag_mapping.py | Tái sử dụng kiểm kê, tạo sidecar có căn cứ |
| Chặng 2 mới | backend/tests/week5/test_prepare_rag_mapping.py | Kiểm thử đối chiếu và an toàn ghi báo cáo |
| Chặng 2 mới | backend/rag/week5/evidence_policy.json | Pin checksum và phạm vi cảnh báo trích từ dữ liệu |
| Chặng 2 mới | backend/rag/week5/mapping_plan.json | Mapping riêng, registry evidence có locator/checksum |
| Chặng 2 mới | backend/rag/week5/catalog_proposals.json | Catalog thiếu, căn cứ, trường cần bổ sung |
| Chặng 2 mới | backend/rag/week5/manual_review.json | Đủ tập chunk trong 60 nhóm bài cần duyệt |
| Chặng 2 mới | backend/rag/week5/manual_review.md | Mục lục nhóm duyệt và 5 ứng viên KU |
| Chặng 2 mới | backend/rag/week5/stage2_report.md | Tổng hợp và điều kiện trước DB thử nghiệm |
| Chặng 2 mới | backend/rag/week5/HANDOFF.md | Danh sách bàn giao và giải thích Git |
| Chặng 2 mới | backend/rag/week5/handoff_manifest.json | Checksum của cả bộ hồ sơ; không tự hash |
| Rà soát Chặng 2 | backend/scripts/verify_rag_evidence.py | Kiểm tra toàn văn, nguồn file/ZIP, ảnh và hồ sơ duyệt |
| Rà soát Chặng 2 | backend/tests/week5/test_verify_rag_evidence.py | Kiểm thử hồi quy các điểm thiếu được phát hiện |
| Rà soát Chặng 2 | backend/rag/week5/content_review_findings.json | Nhận định đọc 5 chunk và 7 trang nguồn; chưa phải người phụ trách duyệt |
| Rà soát Chặng 2 | backend/rag/week5/evidence_recheck.json | Bằng chứng local, 7 nhóm nguồn, 153 gói đọc nội dung, UUID áp dụng |
| Rà soát Chặng 2 | backend/rag/week5/evidence_recheck.md | Báo cáo kỹ thuật và các quyết định còn chờ |

## Kiểm tra bàn giao độc lập với View changes

Tại gốc repository, lệnh sau chỉ đọc và đối chiếu file:

```powershell
@'
import hashlib, json
from pathlib import Path
p = Path('backend/rag/week5/handoff_manifest.json')
m = json.loads(p.read_bytes())
assert m['integrity_status'] == 'passed'
assert len(m['files']) == m['artifact_count_excluding_this_manifest'] == 19
assert p.as_posix() not in m['files']
assert m['supplemental_recheck_status'] == 'passed'
assert m['technical_checks_complete'] is True
for name, expected in m['files'].items():
    blob = Path(name).read_bytes()
    assert hashlib.sha256(blob).hexdigest() == expected['sha256'], name
    assert len(blob) == expected['bytes'], name
print('Verified', len(m['files']), 'files + handoff manifest')
print('Supplemental recheck:', m.get('supplemental_recheck_status'))
'@ | python -B -X utf8 -
```

Nếu sửa script/test/README sau khi sinh báo cáo, chạy lại `prepare_rag_mapping.py --write-reports` để cập nhật manifest. Nếu đầu vào nguồn hoặc checksum pin thay đổi, dừng lại đối chiếu lại; không sửa pin chỉ để bỏ qua lỗi. Một lần chạy lỗi với `--write-reports` thay tất cả output Chặng 2 bằng trạng thái thất bại; không ghi đè báo cáo Chặng 1. Nếu quá trình ghi bị ngắt giữa chừng, kiểm tra checksum bàn giao sẽ phát hiện bộ artifact không đồng nhất.

`evidence_policy.json` chỉ phân loại các cảnh báo đã trích nguyên văn; không có quyết định approved. Các báo cáo sinh tự động không phải nơi ghi quyết định người duyệt vì chạy lại sẽ thay chúng. Lượt tiếp theo cần lưu quyết định có người duyệt và căn cứ trong sidecar riêng sau khi được yêu cầu.

Sau khi sửa mã hoặc findings, chạy mapping `--write-reports` trước, rồi verifier `--write-reports` (lệnh trong README). Verifier đối chiếu cả nội dung báo cáo sinh lại với file đã giao, kiểm tra handoff, rồi bổ sung hai báo cáo rà soát và cập nhật checksum chung. Không sửa checksum pin để bỏ qua lỗi; không coi việc người dùng khôi phục thư mục nguồn là thay đổi dữ liệu do script thực hiện. ZIP theo lớp chỉ được đọc thành viên trong bộ nhớ khi thiếu file ở đường dẫn manifest, không giải nén/ghi/stage.

## Kết quả sửa hai lỗi kiểm toán độc lập

**Cổng nghiệm thu:** đã tái hiện trước khi sửa: source-root rỗng, 0/73 nguồn, technical_checks_complete=false nhưng passed/exit 0. Nguyên nhân là inspect() luôn trả passed và main() chỉ xét trường này. Nay inspect() suy ra passed/incomplete từ toàn bộ kiểm tra bắt buộc; main() trả 0/2/1 tương ứng passed/incomplete/failed. Thiếu nguồn, unit DOCX hay provenance ảnh được liệt kê với ID/đường dẫn trong missing_evidence. Lỗi checksum không được coi là thiếu nguồn. Cờ mapping vẫn needs_review, ready_for_import=false.

Khi ghi báo cáo, JSON/Markdown cũ được thay ngay cả khi incomplete/failed; handoff ghi riêng trạng thái bằng chứng local. Báo cáo passed của contract cũ hoặc có technical_checks_complete=false không được chấp nhận là nghiệm thu thành công. Bỏ sót file trong manifest cũng bị phát hiện trước inspection. Lỗi đầu vào mapping làm cả mapping và evidence reports thất bại, tránh giữ manifest passed cũ.

**Ảnh PDF:** pipeline Tuần 3 `extract_review_figures.py` lấy `page.images[].data` rồi lưu/check SHA. Trong pypdf 6.10.0 local, `_xobj_to_image` mở JPEG qua Pillow và gọi `img.save`, mặc định quality="keep"; `.data` không phải luôn là stream JPEG nguyên bản trong PDF. Thử trong bộ nhớ cách mã hóa JPEG mặc định khác tạo 26/26 file khác byte, MAE 0.4069–2.5826, khớp phạm vi hiện tượng được báo từ môi trường kiểm toán. Đây là phép mô phỏng cách mã hóa; **chưa chạy lại toàn bộ suite trên pypdf 5.9.0** và không cài phiên bản đó.

Verifier mới giữ kiểm tra hash asset và đối chiếu với figure_restorations gốc, gắn đúng SHA PDF/trang/XObject duy nhất; ghi object reference và hash DCT stream. Sau giải mã, pixel phải khớp tuyệt đối với JPEG gốc hoặc replay theo bảng lượng tử/subsampling của ảnh đã lưu. Không dùng MAE làm ngưỡng chấp nhận. Cả 26 ảnh thực tế đạt `jpeg_parameter_replay_exact_pixels`; 137 ảnh DOCX vẫn so byte. Không phát hiện bằng chứng ảnh Tuần 3 sai và không sửa/tái tạo ảnh.

Giới hạn: chỉ xử lý DCT JPEG 8-bit DeviceRGB/DeviceGray không mask/Decode; profile khác là thiếu bằng chứng. Replay còn phụ thuộc Pillow/JPEG codec; khác codec có thể cần điều tra riêng, không được nới ngưỡng tự động. Hash và pixel xác minh nguồn ảnh, không xác nhận tính chính thức của nhà xuất bản hoặc phê duyệt nội dung giáo dục.

## Kết quả chạy và phạm vi kiểm thử

Runtime thực tế: Python 3.12.14, pypdf 6.10.0, Pillow 12.3.0, JPEG 8.0, libjpeg-turbo 3.1.4.1. Không cài/nâng cấp dependency.

| Kiểm tra | Kết quả |
|---|---|
| unittest discover toàn bộ tests/week5 | **85 PASS; 0 FAIL, 0 ERROR, 0 SKIP**: 31 Chặng 1 + 23 mapping + 31 evidence |
| Mapping dry-run | Exit 0; các số mapping không đổi |
| Verifier nguồn local thật, không mock | Exit 0, passed; 73/73 nguồn (68 file trực tiếp + 5 PDF trong ZIP con), 68 số trang PDF |
| Toàn văn và DOCX | 653 chunk; 250/250 cặp DOCX; 10 câu có context |
| Ảnh | 164 lượt / 163 ảnh; 137 DOCX byte gốc + 26 PDF pixel replay, không thiếu provenance |
| CLI thật với thư mục tạm rỗng | Exit 2, incomplete, thiếu 73 nguồn; metadata 653 chunk vẫn đạt |
| CLI thật với một PDF đúng SHA, thiếu 72 nguồn | Exit 2, incomplete; xác minh 1/73 nguồn |
| CLI thật với bản sao PDF bị đổi checksum | Exit 1, failed; nêu đúng pdf-cd3-b1 |

Ba CLI kiểm tra nguồn thiếu/hỏng chỉ dùng thư mục tạm và chế độ dry-run; bytes báo cáo trong repository không đổi. Tests vòng đời ghi báo cáo chạy trong snapshot tạm, xác minh chuỗi passed → incomplete → failed → passed và toàn bộ hash handoff sau mỗi lần.

17 test mới tập trung vào: thiếu toàn bộ/một phần nguồn dù metadata đạt; thiếu provenance ảnh dù đủ nguồn; báo cáo cũ và contract cũ; lỗi input mapping; thiếu mục trong manifest; ảnh đúng/đổi pixel/hỏng/sai PDF/sai trang/sai XObject/tên mơ hồ/profile chưa hỗ trợ; JPEG khác quality, optimize, progressive; PDF trong ZIP con. Các test cổng nghiệm thu có fixture kiểm soát bước đọc nguồn nặng; kiểm tra nguồn local đầy đủ ở bảng trên là CLI thật, tách biệt và không mock. Test PDF/JPEG dùng fixture PDF thực được tạo trong bộ nhớ. Tests không cần nguồn riêng ngoài snapshot để chạy hồi quy.

`test_prepare_rag_mapping.py` hiện đã kiểm tra đúng tập HANDOFF_FILES, không còn kỳ vọng 14. Fixture chưa có recheck có 17 file cơ sở; bộ hồ sơ đã sinh có thêm 2 report, thành 19. Test bổ sung kiểm tra đúng tập 19 file, số byte/hash và không self-hash. Vì chưa có chính file test cũ trên máy kiểm toán để diff, chênh lệch 67/68 trước đó chỉ phù hợp với giả thuyết snapshot bị trộn; không khẳng định nguyên nhân ngoài bằng chứng này. Khi bàn giao phải gửi cả file test_prepare_rag_mapping.py hiện hành dù lượt sửa này không thay byte của nó.

## File của lượt sửa và bộ cần gửi kiểm toán

Không tạo thêm artifact ngoài danh sách 20 file đã có. Sửa thủ công 5 file:

- backend/scripts/verify_rag_evidence.py
- backend/scripts/prepare_rag_mapping.py
- backend/tests/week5/test_verify_rag_evidence.py
- backend/rag/week5/README.md
- backend/rag/week5/HANDOFF.md

Tái sinh 8 artifact: mapping_plan.json, manual_review.json, catalog_proposals.json, stage2_report.md, manual_review.md, evidence_recheck.json, evidence_recheck.md, handoff_manifest.json trong backend/rag/week5/. Hai Markdown stage2_report.md và manual_review.md giữ nguyên bytes vì số liệu mapping không đổi; 6 artifact còn lại thay đổi. Không sửa audit_rag_mapping.py, hai báo cáo Chặng 1, test_audit_rag_mapping.py, test_prepare_rag_mapping.py, evidence_policy.json hoặc content_review_findings.json.

Để tái kiểm toán, gửi **trọn 20 artifact trong bảng trên**, đặc biệt đủ 3 script, 3 file test và handoff_manifest.json; dùng cùng snapshot Backend hiện hành. Các đầu vào Tuần 3/schema/seed vẫn là bản nguyên trạng được liệt kê trong input_sha256 của mapping_plan và evidence_recheck. Kiểm tra nguồn cần thư mục SGK/VBT có bytes khớp source_manifest, hoặc ZIP con khớp SHA; không có nguồn thì kết quả đúng phải là incomplete. Không trộn báo cáo/test từ snapshot cũ. Không cần gửi Frontend hoặc System Prompt để kiểm tra phần sửa này.

Git vẫn ở nhánh backend. `git diff --stat` không có đầu ra vì toàn bộ artifact Tuần 5 chưa được theo dõi. `git status --short --untracked-files=all`:

```text
?? backend/rag/week5/HANDOFF.md
?? backend/rag/week5/README.md
?? backend/rag/week5/catalog_proposals.json
?? backend/rag/week5/content_review_findings.json
?? backend/rag/week5/evidence_policy.json
?? backend/rag/week5/evidence_recheck.json
?? backend/rag/week5/evidence_recheck.md
?? backend/rag/week5/handoff_manifest.json
?? backend/rag/week5/manual_review.json
?? backend/rag/week5/manual_review.md
?? backend/rag/week5/mapping_audit.json
?? backend/rag/week5/mapping_audit.md
?? backend/rag/week5/mapping_plan.json
?? backend/rag/week5/stage2_report.md
?? backend/scripts/audit_rag_mapping.py
?? backend/scripts/prepare_rag_mapping.py
?? backend/scripts/verify_rag_evidence.py
?? backend/tests/week5/test_audit_rag_mapping.py
?? backend/tests/week5/test_prepare_rag_mapping.py
?? backend/tests/week5/test_verify_rag_evidence.py
?? "data_pipeline/prompts/SYSTEM PROMPT V2.docx"
```

## Mapping và điều kiện tiếp theo

Số liệu không đổi: 653 chunk / 10 nguồn / 60 nhóm bài; source identity 653, edition 33, lesson 6, 5 KU ứng viên, KU approved 0, full-chain 0, 78 chunk có cảnh báo nguồn, 95 đề xuất catalog thiếu trong seed. Tất cả needs_review, ready_for_import=false; không sửa ready_for_retrieval. Không kết luận thiếu 95 hàng trong DB thật.

Phần sửa kỹ thuật hai vấn đề đã hoàn tất trên runtime local đã ghi. Chưa hoàn thành phê duyệt mapping. Cần duyệt 9 nhóm source–edition còn thiếu; 7 nhóm nhãn website cho 78 chunk; 2 nhóm ứng viên KU gồm đúng 2 và 3 chunk; tiếp tục đối chiếu KU cho các chunk còn lại theo 153 gói đọc (có giao nhau, không gán KU cả nhóm); xác nhận 95 đề xuất catalog và các FK bằng catalog được phép đối chiếu. Gói JSON chỉ rõ UUID áp dụng và bằng chứng, không tự sinh UUID hoặc chọn edition/KU.

Đủ hồ sơ để người phụ trách duyệt mapping tiếp và bên kiểm toán chạy lại. Chưa đủ điều kiện import thử nghiệm khi thiếu các quyết định này, đối chiếu catalog DB thử nghiệm được cho phép và sự đồng ý chuyển chặng. Không có import/migration/seed hay truy cập Supabase trong lượt này. Dừng ở Chặng 2.
