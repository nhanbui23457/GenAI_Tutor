# Tuần 5 Chặng 1 Kiểm kê mapping RAG

Chặng này chỉ kiểm kê và đối chiếu offline. Script không import app/config, không đọc `.env`, không kết nối Database, không thực thi SQL, không tạo embedding và không gọi mạng. Chỉ dùng thư viện chuẩn Python 3.10+; không cần cài dependency.

Đầu vào là `Dataset_MVP_Cleaned.json`, các manifest/selection/báo cáo Tuần 3, schema 001, seed vertical slice, migration sửa F1 và manifest pilot. Dataset 700 chunk, dataset lớp 3, nguồn ZIP/DOCX và dữ liệu chưa theo dõi không được nhập thêm. Tất cả đầu vào được đọc nguyên trạng; checksum được ghi vào báo cáo.

## Chạy từ gốc repository

Chỉ kiểm tra và in tóm tắt, không ghi file:

```powershell
python -B backend/scripts/audit_rag_mapping.py
```

Xuất hai báo cáo mới thuộc Tuần 5:

```powershell
python -B backend/scripts/audit_rag_mapping.py --write-reports
```

Nếu Python của project không chạy được, runtime có sẵn trên máy này có thể dùng trực tiếp, không sửa môi trường:

```powershell
& "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe" -B -X utf8 backend/scripts/audit_rag_mapping.py --write-reports
```

- [mapping_audit.md](mapping_audit.md): tổng hợp, inventory nguồn/bài và việc còn thiếu.
- [mapping_audit.json](mapping_audit.json): đầy đủ 653 kết quả, ứng viên UUID, căn cứ, catalog thiếu, schema và checksum.
- Exit `0`: kiểm tra đầu vào hoàn tất; vẫn có thể `needs_review`. **Không có nghĩa được phép import.**
- Exit `1`: dữ liệu/checksum/cấu trúc không hợp lệ. Nếu có `--write-reports`, báo cáo thất bại thay báo cáo thành công cũ để tránh dùng kết quả lỗi thời.
- Chạy lại cùng đầu vào tạo báo cáo giống nhau; không dùng timestamp thay đổi theo mỗi lần chạy.

## Quy tắc xác nhận

1. Nguồn phải khớp UUID5 theo corpus/document key, checksum, tên file và loại tài liệu trong manifest. Chunk phải khớp nguồn, unit đã rà, lớp/bộ sách/chủ đề/bài và content hash.
2. `confirmed` chỉ là định danh offline, không phải `verification_status=verified`, không xác nhận hàng có trong DB thật. Seed chỉ là catalog khai báo. Migration 002 chỉ được đọc để kiểm tra seed đã chứa sửa F1, không được thực thi hoặc coi như migration ledger.
3. Edition được xác nhận khi có SHA-256 nguồn trùng anchor trong manifest pilot, cùng lớp/bộ sách và edition ID tường minh khớp catalog. Một edition ứng viên duy nhất theo lớp/bộ sách vẫn chưa đủ: không đoán năm xuất bản, không truyền edition từ SGK sang VBT khác checksum.
4. Lesson cần edition đã xác nhận và khóa ghép edition/chủ đề/mã bài duy nhất. Không ghép chỉ theo mã `A1-B1`, vì mã này xuất hiện ở nhiều lớp.
5. `lesson_knowledge_map` chỉ cung cấp ứng viên KU; không chứng minh quan hệ chunk–KU. Manifest MVP `support_theory_keys` là liên kết SGK hỗ trợ, không phải KU. Mapping KU tường minh còn phải khớp ID, lớp, trạng thái hoạt động, vai trò và catalog; mapping chưa duyệt không được nâng trạng thái.
6. Báo cáo giữ riêng xác nhận từng cấp và xác nhận toàn chuỗi. Không đổi cờ `ready_for_import`, `ready_for_retrieval`, `mapping_status`, nội dung hoặc ID trong dataset gốc. `ready_for_import` của báo cáo luôn `false` vì Chặng 1 không có thẩm quyền duyệt nhập dữ liệu.

## Kiểm thử

Dùng unittest để không nạp `backend/tests/conftest.py` của Tuần 4 và không khởi động fixture Database:

```powershell
python -B -m unittest discover -s backend/tests/retrieval -p "test_audit_rag_mapping.py" -v
```

Tests chạy logic thuần trong bộ nhớ và dùng bản sao đầu vào tại thư mục tạm khi kiểm tra CLI/báo cáo. Bao phủ inventory, bằng chứng checksum, edition/bài mơ hồ, mã bài trùng lớp, KU không được kế thừa, FK/UUID/ngữ cảnh, schema thay đổi, lỗi checksum và báo cáo cũ. Kiểm tra tính bất biến, tái tạo và chặn socket ở các lượt kiểm tra offline. Không thực thi các tests DB Tuần 4 trong chặng này.

## Bàn giao sang Chặng 2

Danh sách thiếu trong seed không chứng minh thiếu trên Supabase. Bước tiếp theo cần duyệt catalog và mapping cụ thể: xác minh edition của từng nguồn, đối chiếu các bài/KU còn thiếu và xác định các bản ghi thực sự phải bổ sung. Có thể chuẩn bị bản kế hoạch mapping riêng sau khi có căn cứ; không nâng cờ hoặc sửa artifact Tuần 3. Chưa import, tạo embedding hoặc tích hợp API trong Chặng 1.

## Chặng 2 — đối chiếu catalog và chuẩn bị mapping có bằng chứng

Chặng 2 tái sử dụng `audit_rag_mapping.py` và kiểm tra báo cáo Chặng 1 khớp kết quả tính lại; không ghi đè hai báo cáo Chặng 1. Bổ sung selection pilot làm nguồn ứng viên KU, cùng `evidence_policy.json` ghi checksum pin và phạm vi các cảnh báo nguồn đã có trong repository. Không cài dependency và không cần `.env`.

```powershell
# Dry-run: chỉ in tóm tắt, không ghi file
python -B -X utf8 backend/scripts/prepare_rag_mapping.py
# Sinh sidecar/báo cáo riêng + manifest bàn giao
python -B -X utf8 backend/scripts/prepare_rag_mapping.py --write-reports
# Chạy cả kiểm thử Chặng 1 và 2, không nạp fixture DB
python -B -X utf8 -m unittest discover -s backend/tests/retrieval -p "test_*.py" -v
```

Exit 0 nghĩa kiểm tra dữ liệu hoàn tất, **không có nghĩa đủ điều kiện import**. Exit 1 nghĩa đầu vào không hợp lệ/lỗi thời; khi ghi báo cáo, tất cả output Chặng 2 chuyển sang trạng thái thất bại để không dùng mapping cũ. Việc thiếu file bàn giao hoặc lỗi quyền ghi sẽ khiến lệnh thất bại; kiểm tra lại manifest trước khi dùng báo cáo.

Trạng thái mỗi cấp mapping:

- `confirmed`: có định danh tường minh và dẫn chứng kiểm tra được; không đồng nghĩa approved.
- `candidate`: có ứng viên nhưng thiếu xác nhận edition hoặc liên hệ nội dung–KU.
- `missing`: thiếu catalog hoặc thiếu bằng chứng cấp chunk; `reason` ghi rõ trường hợp.
- `conflict`: có mâu thuẫn nguồn/khóa hoặc nhiều ứng viên cạnh tranh; không chọn bản ghi đầu tiên.

`needs_review` và `ready_for_import=false` vẫn giữ ở cấp toàn chunk. Bằng chứng dùng chung được lưu một lần trong `mapping_plan.json#/evidence`, mỗi mục có file, SHA-256, JSON pointer hoặc SQL row selector và giá trị gốc. Cùng nguồn/trang với một unit pilot chỉ tạo ứng viên KU; không chứng minh hai đoạn có cùng nội dung hoặc mục tiêu học tập. `lesson_context_candidate_ids` là ngữ cảnh từ seed, **không phải** KU đã gán cho chunk.

Đọc [stage2_report.md](stage2_report.md) để xem kết quả; duyệt theo [manual_review.md](manual_review.md) và các tập unit/chunk trong [manual_review.json](manual_review.json). [catalog_proposals.json](catalog_proposals.json) chỉ nêu khóa quan sát được và trường thiếu, không sinh SQL/UUID catalog mới; chưa biết số KU cần tạo. [HANDOFF.md](HANDOFF.md) liệt kê đủ file của cả hai chặng và cách xác minh checksum độc lập với View changes.

Quyết định người duyệt phải lưu riêng khi được yêu cầu, ghi rõ chunk ID/hash, KU/vai trò, căn cứ và người duyệt. Không sửa báo cáo sinh tự động thành approved rồi chạy lại. Chặng 2 chưa có importer, không chạy migration/seed, không đọc DB thật và không tự chuyển sang Chặng 3.

## Rà soát bổ sung Chặng 2 với tài liệu local

Mapping đã bổ sung kiểm tra toàn văn với reviewed selection (không chỉ hash tự khai báo), metadata ảnh/đoạn Word, giới hạn trang PDF, context cùng nguồn và căn cứ khi xuyên bài. Hồ sơ `manual_review.json` chứa `full_content` và ảnh bên cạnh excerpt. Các kiểm tra mapping vẫn chỉ dùng thư viện chuẩn; hai hàm đọc/chuẩn hóa từ pipeline Tuần 3 được tái sử dụng, không chạy pipeline hoặc sửa đầu ra Tuần 3.

`verify_rag_evidence.py` kiểm tra nguồn thực tế và dùng `pypdf`, `Pillow` đã có trên runtime kiểm tra; không tự cài dependency. Không gọi OCR/LLM hay mở URL. Nếu Python đang dùng thiếu các thư viện này, dùng runtime có sẵn đã nêu ở trên; checker sẽ báo lỗi thiếu module rõ ràng.

```powershell
python -B -X utf8 backend/scripts/prepare_rag_mapping.py --write-reports
python -B -X utf8 backend/scripts/verify_rag_evidence.py
python -B -X utf8 backend/scripts/verify_rag_evidence.py --write-reports
```

Mặc định đọc thư mục nguồn chung đã khai báo ở Tuần 3. Có thể truyền `--source-root <thư-mục-chứa-VBT-và-sgk>`. Ưu tiên file đúng đường dẫn manifest; nếu thiếu, tìm thành viên PDF/DOCX trong ZIP dưới thư mục nguồn theo SHA-256 chính xác. File hiện hữu sai checksum gây lỗi, không bị che bằng một bản ZIP khác. Không giải nén hay sửa nguồn.

Checker kiểm tra 73 nguồn, số trang PDF; replay corrections và di chuyển ảnh trong bộ nhớ để đối chiếu 250 cặp DOCX; kiểm tra hash/giải mã 163 ảnh. 137 ảnh DOCX được so byte với ảnh gốc. Với 26 ảnh JPEG phục hồi từ PDF, checker đối chiếu metadata với figure_restorations đã có, SHA-256 PDF, trang, tên và đường dẫn XObject duy nhất, rồi đọc DCT stream trực tiếp. Pixel phải khớp tuyệt đối với JPEG gốc hoặc bản replay dùng bảng lượng tử và subsampling của ảnh đã lưu. Cách này không phụ thuộc byte do `page.images[].data` tái mã hóa và không dùng ngưỡng sai số pixel. Đổi byte asset vẫn phải khớp SHA-256 đã ghi trong dữ liệu reviewed; checker không cho phép tự tái tạo ảnh Tuần 3.

Hiện hỗ trợ JPEG DCT 8-bit DeviceRGB/DeviceGray không mask/Decode; profile khác trả thiếu bằng chứng. Replay còn phụ thuộc Pillow/JPEG codec. Nếu codec khác tạo pixel khác, phải điều tra, không nới ngưỡng để PASS. JSON ghi phiên bản runtime, hash stream PDF, hash pixel, tham số JPEG và XObject của từng ảnh PDF; không coi thử nghiệm mô phỏng cách mã hóa là chạy thật nhiều phiên bản thư viện.

Đọc báo cáo [evidence_recheck.md](evidence_recheck.md) và [evidence_recheck.json](evidence_recheck.json). Verifier contract 2 có ba kết quả kỹ thuật:

| integrity_status | Exit | Ý nghĩa |
|---|---:|---|
| passed | 0 | Đủ nguồn và hoàn tất tất cả kiểm tra bắt buộc |
| incomplete | 2 | Thiếu nguồn hoặc provenance bắt buộc; JSON ghi nguồn, unit DOCX và asset/chunk ID còn thiếu |
| failed | 1 | Checksum, dữ liệu hoặc kiểm tra nội dung không hợp lệ |

Cả ba giữ mapping `needs_review`, `ready_for_import=false`. `technical_checks_complete=true` chỉ nói đủ kiểm tra kỹ thuật local; quyết định người phụ trách vẫn chưa có. Khi có `--write-reports`, cả JSON và Markdown cũ đều được thay bằng kết quả mới, kể cả incomplete/failed, rồi cập nhật handoff. Nếu không có cờ này, không ghi đè báo cáo; phải xem exit code của lần chạy hiện tại.

Trong handoff, `integrity_status` mô tả chuẩn bị mapping/checksum bộ hồ sơ; `supplemental_recheck_status` và `technical_checks_complete` mới cho biết nghiệm thu nguồn local. Không chấp nhận báo cáo passed của contract cũ hoặc technical_checks_complete=false. Sau khi sửa đầu vào có hash, kết quả cũ trở thành stale và cần chạy lại verifier. Hash bộ hồ sơ không chứng minh nguồn vẫn tồn tại trên một máy khác: máy nhận cần chạy verifier với source-root riêng.

Nhận định đối chiếu nội dung/trang ở [content_review_findings.json](content_review_findings.json) được khóa theo content hash, KU objective và trang nguồn; tất cả vẫn `needs_review`.

7 nhóm nguồn nêu đúng UUID của 78 chunk cần xử lý nhãn website. 153 gói đọc bám theo trích SGK/support_theory_keys hiện có để giảm số lần đọc trùng; có giao nhau và không tạo 153 KU hay gán chung KU cho cả gói. Chỉ hai tập 2 và 3 chunk SGK đang có căn cứ nội dung cho hai KU hiện có; vai trò primary là đề xuất chưa duyệt.
