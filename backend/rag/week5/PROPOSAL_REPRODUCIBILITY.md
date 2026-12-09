# Tái tạo bộ đề xuất Chặng 2

Bộ bổ sung này tiếp nối 20 file bàn giao trước. Không thay đổi verifier, dữ liệu Tuần 3, seed, trạng thái duyệt hoặc mapping đã xác nhận. Chỉ tạo báo cáo đề xuất cho người phụ trách duyệt.

## Phiên bản hiện hành: phản ánh quyết định chủ nội dung (artifact_version=3)

Đầu vào mới [stage2_review_decisions.json](stage2_review_decisions.json) ghi riêng `approved_policy`, `approved_definition`, `pending_evidence` và `mapping_not_approved`. Mọi mapping vẫn `review_status=needs_review`, `selected_role=null`, `ready_for_import=false`. Chấp thuận chính sách hoặc câu chữ định nghĩa không phê duyệt 524 primary, 15 supporting hay toàn bộ 653 chunk.

- Giữ nguyên `current_objective`: `g3-types`, `g3-internet`, `g4-fluency`, `g5-file-search`, `g5-info-task`, `g5-product`, `g5-software`.
- Thay đúng nguyên văn đã duyệt ở tầng đề xuất: `g3-desktop`, `g3-human-processing`, `g4-slides`. Chỉnh `proposal_annotations.json`, đồng bộ nhận xét chất lượng và hash objective; bổ sung ví dụ hát đã có trong SGK MVP làm anchor cho quá trình xử lí. Không đổi seed, mã, UUID hoặc danh sách KU ứng viên.
- Giữ `g5-organize` ở mức dự thảo; bốn lệnh New folder/Move to/Copy to/Delete vẫn thiếu căn cứ cho cả chunk. Giữ riêng `g3-slides`, hủy gộp vào `G3_F_01`.
- Sáu lời giải thực hành: chính sách giữ nguồn/parent và không KU độc lập đã được duyệt; không dùng riêng làm hướng dẫn học sinh. Đây là yêu cầu thiết kế RAG tương lai, chưa triển khai truy xuất.
- 10 hướng xử lý thận trọng cho 12 chunk: ghi trong hồ sơ quyết định và báo cáo, giữ nguyên nguồn và các vai trò null. Vị trí thật của 12 chunk là `mapping_quality_review.json#/additional_content_holds`; `content_review_findings.json` chứa 5 nhận xét KU seed và 7 nhận xét nguồn, giữ nguyên checksum. Không suy yêu cầu thành duyệt các mapping seed hay nguồn web.

Đã rà riêng 44 chunk liên quan ba định nghĩa mới, cập nhật objective hash và lý do từng liên kết sau đối chiếu. 42 chunk giữ vai trò; hai ghi nhớ bộ não `8c144683-e9bf-5b65-8540-805d2bc92b9a`, `9eb890ae-abec-5ef9-8f55-779144b311ad` chuyển primary → null do thiếu tình huống cụ thể theo objective mới. Ngoài nhóm này, chỉ ví dụ `g3-slides` `4adae84f-25c8-518b-836b-638fbb496297` được đọc lại sau hủy gộp: nội dung mở/nhập/lưu/F5 có căn cứ riêng, đề xuất null → primary. Không dùng số ứng viên hoặc quyết định giữ KU để tự gán vai trò.

| Chỉ số | Trước | Hiện hành |
|---|---:|---:|
| Chunk có primary đề xuất | 525 | 524 |
| Chunk có supporting đề xuất (giao với primary) | 15 | 15 |
| Chunk chưa có vai trò | 128 | 129 |
| Liên kết KU có vai trò null | 149 | 150 |
| Chunk nhiều KU | 44 | 44 |
| Chunk chưa có KU | 8 | 8 |

59 KU hiện có 56 định nghĩa giữ và 3 định nghĩa được cập nhật trong hồ sơ; không còn phương án gộp đang chờ thực hiện. Không có đánh giá vai trò thiếu/lỗi thời. Số 47/11/1 và 525/15/128 ở phần lịch sử bên dưới đã được thay thế bởi quyết định mới, không phải số liệu hiện hành.

Shift được xác minh trực quan tại SGK CTST3 PDF 44 / trang in 43, đã có trong chunk MVP `80d8b492-52fe-56f8-b20e-e6d38cbb1e38` (tạo/đặt tên thư mục). PDF lời giải web CD4 `pdf-cd4-e-b2xxx` trang 3, Câu 10 trang VBT 25, cũng nêu Shift khi nhập chữ hoa trên trang chiếu. SGK CD4 PDF 31–32 chỉ nêu Caps Lock trên các trang đã xem. Không kết luận toàn SGK CD4 thiếu Shift, không coi lời giải web là SGK; tìm text rỗng trên PDF ảnh không chứng minh vắng mặt. Objective chữ hoa đã được đồng ý về nội dung nhưng chưa cho phép tạo KU/mapping; chờ quyết định chấp nhận chứng cứ liên lớp/ngữ cảnh hoặc bổ sung chứng cứ phù hợp.

Quy trình tái lập vẫn là `propose_rag_mapping.py` + `review_rag_quality.py`, đọc JSON biên tập và hồ sơ quyết định trong repo. Lệnh dry-run, runner offline và `--write-reports` ở phần dưới không thay đổi. Không cần đọc attachment ngoài workspace, snapshot tạm hoặc chạy script biên tập. Bộ sinh kiểm tra hash, phân biệt nguồn SGK/lời giải web, chặn phê duyệt hoặc tạo mapping qua các quyết định chính sách.

Đã lưu snapshot trước sửa trong `tmp/week5_decisions/before/` và `before_sha256.json`; công cụ sửa một lần `tmp/week5_decisions/apply_owner_decisions.py` chỉ tuần tự hóa các lựa chọn tường minh, không phải runtime classifier và không thuộc đường tái lập. Hai script `tmp/week5_quality/author_review.py`, `complete_review.py` giữ nguyên, không chạy lại. Các file trong `tmp/` bị ignore và không phải đầu vào bàn giao bắt buộc; đầu vào chất lượng và hồ sơ quyết định trong `backend/rag/week5/` không bị ignore.

Manifest phiên bản 3 chứa **35 file có checksum + chính manifest = 36 file**, thêm hồ sơ quyết định. 20 artifact gốc, `catalog_proposals.json`, `content_review_findings.json`, nguồn/selection/dataset Tuần 3, seed và observations giữ nguyên; chỉ cập nhật các đầu vào/bộ sinh/kiểm thử/báo cáo bổ sung cần thiết. Dataset SHA-256: `4cb281c200b219defddf6de1b4bb220982aeb85dea45f30862214cfc4f655924`.

Xác nhận cuối phiên bản 3: **169 PASS, 0 FAIL, 0 ERROR**, chạy bằng `test_week5_offline.py` trong **63,457 giây**. Giữ 158 kiểm thử trước và bổ sung 11 regression tests về quyết định chủ nội dung, hash objective cũ, hủy merge, bảo toàn 12 cảnh báo, sáu lời giải và phân biệt chứng cứ Shift SGK/lời giải web. Dry-run hiện hành `passed`, đủ 73 nguồn local. 809 file nguồn/seed/script biên tập cũ trong snapshot bảo vệ và 19 file trong manifest gốc vẫn khớp checksum; manifest gốc cũng giữ nguyên. Kiểm thử cấu trúc/hash/trạng thái không thay thế đánh giá chuyên môn hoặc quyền duyệt mapping. Đủ hồ sơ trình duyệt mapping theo ID có căn cứ; chưa đủ duyệt toàn bộ hoặc import. Không triển khai Chặng 3.

## Lịch sử: phiên bản chất lượng mapping (artifact_version=2)

Đọc trước [mapping_quality_report.md](mapping_quality_report.md). Báo cáo ngắn có số lượng vai trò, 18 nhóm so sánh KU, phương án cho 8 chunk thiếu KU và các nhóm quyết định cần duyệt. ID đầy đủ được thu gọn trong các mục mở rộng; không cần đọc thủ công 653 chunk để xem các vấn đề.

`mapping_quality_review.json` là đầu vào biên tập mới, đọc toàn văn 653 chunk và ghi nhận định riêng theo ID/hash, objective, SGK và ngữ cảnh. `review_rag_quality.py` kiểm tra các nhận định này; không phân loại tự động, không dùng số lượng ứng viên để suy `primary`, không kế thừa vai trò từ question sang solution. `chunks[].knowledge_unit_roles[]` chứa đề xuất cho từng KU; trường `role_proposal` cũ ở cấp chunk luôn null. Mọi `selected_role` vẫn null. Đánh giá riêng bị thiếu/lỗi thời dẫn tới null với lý do; bằng chứng sai hoặc quyết định đã phê duyệt làm kiểm tra thất bại.

Kết quả hiện tại: 525 chunk có primary đề xuất, 15 trong số đó đồng thời có supporting; 128 chunk chưa đủ căn cứ đề xuất vai trò nào; một chunk có primary nhưng còn liên kết KU chưa phân hạng. Trong 59 định nghĩa (56 mới + 3 seed), đề xuất 47 giữ, 11 chỉnh định nghĩa, 1 gộp (`g3-slides` vào seed `G3_F_01` cho đúng một chunk). Chưa áp dụng bất kỳ sửa catalog, candidate KU hoặc phê duyệt nào.

Sáu lời nhắc thực hành được đề xuất giữ theo parent, không cần KU độc lập. Hai chunk chữ hoa được ghi rõ Caps Lock có chứng cứ trực quan SGK CD4 PDF 31–32 (trang in 30–31); Shift không được xác nhận trên hai trang. Không ép chúng vào KU Font hoặc mượn KU lớp 3. Phương án objective nhập chữ hoa lớp 4 vẫn chờ duyệt, chưa tạo key/UUID/chunk mới.

Chương trình xác minh cấu trúc, checksum, phạm vi, snapshot và ràng buộc vai trò. Các quyết định giữ/chỉnh/gộp KU và tính nổi trội/hỗ trợ của mục tiêu là đánh giá chuyên môn chưa phê duyệt. 1.711 cặp objective được kiểm tra trùng chuỗi/ID chung chỉ là bước sàng lọc; 18 nhóm so sánh chuyên môn bao phủ 59 định nghĩa, không tuyên bố chương trình chứng minh tương đương ngữ nghĩa.

Không tìm lại hoặc đọc nguồn KU V1/NotebookLM cũ. Những trích dẫn cũ trong `proposal_source_observations.json` giữ nguyên như lịch sử, không dùng làm nguồn chuẩn của lượt rà chất lượng. Chạy mặc định chỉ kiểm tra 73 nguồn manifest; không mở lại sáu DOCX phụ cũ. `--secondary-root` được giữ để tương thích CLI nhưng bỏ qua, không tìm nguồn đã xóa.

Manifest phiên bản 2 có **34 file có checksum + chính manifest = 35 file**. Bốn file thêm so với mốc kiểm soát phạm vi: module chất lượng, regression tests, đầu vào biên tập chất lượng và báo cáo chất lượng. Cả 20 artifact bàn giao gốc, dataset/selection Tuần 3 và hai đầu vào biên tập trước giữ nguyên checksum. Các mốc 30/31 file và 130/137 tests ở dưới là lịch sử trước phiên bản chất lượng.

Kiểm thử phiên bản chất lượng ngày 24/10/2026: **158/158 unittest offline PASS** trong 63,254 giây (137 kiểm thử trước được giữ và cập nhật hợp đồng đầu ra, cộng 21 regression tests vai trò/chất lượng). Đã kiểm tra trường hợp một ứng viên thiếu đánh giá, solution có kiến thức độc lập, mã đáp án, đa mục tiêu, không sao chép vai trò qua cặp, bằng chứng lỗi thời, hai primary, selected_role trái phép, 59 định nghĩa và 8 chunk còn thiếu KU. Dry-run `passed`; chạy mặc định không ghi file, không gọi mạng/DB và không mở lại nguồn NotebookLM đã xóa. Kết quả tests chỉ xác nhận hợp đồng chương trình, không phê duyệt các nhận định chuyên môn.

## Lịch sử: bàn giao tiếp sau phiên bị gián đoạn (artifact_version=2)

Đã kiểm tra Git diff, các file untracked và nội dung đã lưu trước khi xuất lại. `mapping_quality_review.json` có đủ 653 đánh giá vai trò, 59 đánh giá định nghĩa, 18 nhóm so sánh và 8 trường hợp chưa có KU; file này **không bị `.gitignore` loại bỏ** và được băm trong manifest. `version=1` của JSON là phiên bản cấu trúc đầu vào biên tập; `artifact_version=2` của báo cáo/manifest là phiên bản bộ đầu ra chất lượng, không phải hai kết quả khác thời điểm.

Ba báo cáo Markdown đã được đối chiếu từng byte với hàm sinh tương ứng; các trường do `build()` tạo trong `mapping_proposals.json` khớp đầu vào hiện tại. Đối chiếu trực tiếp đầu ra vẫn cho 525 chunk có primary, 15 chunk có supporting (đều thuộc nhóm primary), 128 chunk chưa có vai trò và 1 chunk còn liên kết KU chưa phân hạng. 47 giữ / 11 chỉnh / 1 gộp là **phương án**, chưa thay đổi định nghĩa, mã KU hoặc UUID.

Chạy xác nhận cuối bằng `test_week5_offline.py`: **158 PASS, 0 FAIL, 0 ERROR**, 242,903 giây. Không sửa code hoặc đầu vào chất lượng trong lượt hoàn tất này. Dataset Tuần 3 vẫn có SHA-256 `4cb281c200b219defddf6de1b4bb220982aeb85dea45f30862214cfc4f655924`; đối chiếu snapshot bảo toàn và các checksum đầu vào đều khớp. Xuất lại bằng bộ sinh hiện tại để cập nhật checksum tài liệu này trong manifest; việc xuất báo cáo không phê duyệt vai trò hoặc phương án KU.

Hai script dưới đây được giữ nguyên trong workspace, không chạy lại hoặc xóa trong lượt bàn giao:

| Công cụ biên tập tạm | Byte | SHA-256 khi bàn giao |
|---|---:|---|
| `tmp/week5_quality/author_review.py` | 20385 | `ee9abe476d54786f23deeed32f3f42d941d820268e38edbd05510ccef3b0880f` |
| `tmp/week5_quality/complete_review.py` | 15478 | `57d86b35a2154be00f2894240a2447a7ff0cce456cedd6f279bd85814391d697` |

`author_review.py` tuần tự hóa các lựa chọn biên tập cố định và snapshot từ bản `mapping_proposals.json` có ở thời điểm biên tập thành đầu vào đánh giá vai trò. `complete_review.py` đọc đầu vào đó cùng báo cáo để bổ sung nhận định ranh giới KU, 8 trường hợp thiếu KU và 12 chunk cần giữ lại để duyệt nội dung. Đây là công cụ soạn đầu vào một lần, **không phải classifier lúc chạy hệ thống**; không tự tái tạo quá trình đọc và đánh giá chuyên môn. Chạy lại script đầu có thể ghi đè phần nhận định đã hoàn thiện bằng các danh sách còn trống, nên không thuộc quy trình tái lập báo cáo bên dưới.

Đầu vào chuẩn để tái lập kết quả là `mapping_quality_review.json` đã lưu, cùng annotations, observations và các nguồn có checksum. Bộ sinh kiểm tra đầu vào này rồi xuất báo cáo; không phụ thuộc hai script tạm hoặc cache ảnh. Hai script nằm dưới quy tắc `.gitignore: /tmp/`, được bảo toàn local và có checksum lịch sử ở bảng trên; chúng không nằm trong 34 artifact bắt buộc của manifest. Các file `.review_work/` cũng chỉ là ảnh/snapshot kiểm tra được giữ nguyên. Bộ bàn giao cần chuyển theo danh sách manifest, gồm đầu vào biên tập chất lượng; không chỉ lấy những file đã được Git theo dõi. Chưa stage, commit hoặc push.

## Phạm vi được xác nhận lại ngày 24/10/2026

[MVP_SCOPE.md](MVP_SCOPE.md) ghi quyết định Tuần 3: chỉ 3-CD, 3-CTST, 3-KNTT, 4-CD, 5-CD; mỗi nhóm 50 câu hỏi và 50 lời giải, cộng 153 chunk SGK đã chọn = 653 chunk. Lớp 4–5 CTST/KNTT ngoài phạm vi dù tài liệu sẵn có. Không lấy mẫu/clean/chunk lại hoặc xây KU bao phủ toàn bộ SGK.

Script bổ sung kiểm tra phạm vi, số lượng theo từng nhóm, 10 nguồn dataset và đúng 5 sách đối chiếu; mọi KU phải phục vụ ít nhất một chunk MVP. SHA-256 dataset được cố định độc lập với annotations để chặn việc đổi mẫu nhưng giữ nguyên số lượng. Mô hình dữ liệu vẫn hỗ trợ mở rộng trong công việc sau, không thực hiện ở lượt này.

Đã rà phạm vi 56 KU mới: 24 lớp 3, 14 lớp 4 CD, 18 lớp 5 CD; tất cả có chunk và căn cứ SGK trong MVP. `g3-benefits`/`g3-slides` chỉ phục vụ SGK đã lấy mẫu nên vẫn được giữ. Bảng số chunk từng KU được tái tạo trong `mapping_proposals.md`; ID/hash/căn cứ và số lượng nằm trong JSON. Không đổi định nghĩa hay annotation, không thêm KU; 8 chunk thiếu KU, 44 chunk đa mục tiêu và 78 cảnh báo vẫn chờ duyệt.

Ở mốc kiểm soát phạm vi, manifest bổ sung có **30 file có checksum + chính manifest = 31 file** (thêm tài liệu phạm vi). Đây là mốc lịch sử trước phiên bản chất lượng 34/35 file nêu trên. `handoff_manifest.json` và 20 artifact cũ giữ nguyên; mọi kết quả vẫn `needs_review`, `ready_for_import=false`, không thực hiện Chặng 3.

Kiểm tra ngày 24/10/2026: **137/137 unittest offline PASS** trong 47,567 giây, gồm 7 kiểm thử mới về phạm vi MVP. Dry-run đề xuất `passed`, đủ 73 nguồn manifest và 6 DOCX trích dẫn; không truy cập DB/mạng. Giữ nguyên checksum dataset, selection và hai đầu vào biên tập. Kết quả kiểm tra không thay thế phê duyệt nội dung.

## Kiểm tra các file Windows Temp

Đã đọc `build_annotations.py`, `build_observations.py`, cấu trúc `reading.json` và danh sách trang trong `anchors.json` của lượt trước. `reading.json` chứa bản sao dataset (đối chiếu bằng nhau hoàn toàn với repository), text/cache của 68 PDF truy cập trực tiếp và 10 DOCX. Đây là cache đọc, không phải dữ liệu chuẩn mới. 5 PDF khác được đọc từ thành viên ZIP có checksum khớp manifest; không giải nén hoặc sửa ZIP.

- `build_annotations.py` tạo bản nháp bằng các lựa chọn theo `unit_key`, rồi sao chép cùng KU cho question và solution. Cách này **không đủ làm bằng chứng kiểm tra độc lập**. Không đưa cơ chế đó vào công cụ bàn giao. Đã đọc riêng toàn văn 500 chunk question/solution, lưu ghi chú và danh sách đề xuất riêng cho từng ID. Những lời giải chỉ nhắc tự thực hành được để chưa có KU độc lập. Câu hỏi và lời giải có thể có danh sách khác nhau.
- `build_observations.py` tạo ghi chú bìa, mục lục, trang đối chiếu, nguồn web và trích đoạn NotebookLM. Kết quả cùng các bổ sung sau đó nằm trong `proposal_source_observations.json`. Không cần chạy lại script Temp để dùng những ghi chú này.
- Các giá trị trang cần dùng từ `anchors.json` đã nằm ở `books[].semantic_pages_visually_checked`. Trích đoạn DOCX, số đoạn và checksum đã lưu trong `secondary_sources`. Không cần sao chép cache PDF/text hoặc ảnh dựng tạm vào repo.
- SHA-256 của hai script tạo nháp và `reading.json` nằm trong `proposal_annotations.json#/authoring_provenance`, chỉ ghi lịch sử, không dùng để mở file Temp lúc chạy.
- `baseline.json` trong Temp là snapshot kiểm tra bảo toàn 371 file đã có, không phải đầu vào sinh mapping. Không di chuyển/xóa/sửa các file Temp của lượt trước. Không tạo thêm file ngoài workspace trong lượt hoàn thiện này.

## Đầu vào biên tập và logic tái tạo

`proposal_annotations.json` là **đầu vào biên tập**: định nghĩa KU dự thảo, từng chunk ID/hash, KU ứng viên, ghi chú độc lập question/solution, lý do để trống và trạng thái chờ duyệt. Đây không phải kết quả phân loại tự động cần tái suy ra mỗi lần. Muốn thay đề xuất phải đọc lại nội dung/bằng chứng, cập nhật đúng bản ghi; không thay hash để vượt kiểm tra dữ liệu đã đổi.

`proposal_source_observations.json` là đầu vào bằng chứng bìa/mục lục/trang SGK, đánh giá 7 nguồn cảnh báo, 5 đối chiếu đại diện của DOCX lời giải và đề xuất cấu trúc chủ đề. NotebookLM chỉ hỗ trợ tìm chủ đề, không xác nhận edition/KU. Sai khác CD4 A2 được giải quyết theo tiêu đề SGK và chính header PDF web, không theo filename hoặc NotebookLM.

`backend/scripts/propose_rag_mapping.py` và `review_rag_quality.py` chứa logic cần chạy lại: tái dùng kiểm tra Chặng 1/2, xác minh checksum, ID/grade/series/page, kiểm tra ghi chú độc lập, ghép context theo FK, tạo nhóm duyệt với ID tường minh, rà catalog/vai trò và xuất báo cáo. Không dùng keyword classifier, không tự kế thừa KU/vai trò qua parent/unit/bài, không gọi mạng hoặc DB. Chứng minh byte/hash không đồng nghĩa phê duyệt tính đúng của mapping.

```powershell
python -B -X utf8 backend/scripts/propose_rag_mapping.py
python -B -X utf8 backend/scripts/test_week5_offline.py
python -B -X utf8 backend/scripts/propose_rag_mapping.py --write-reports
```

Nếu `python` chưa có trên PATH, thay bằng đường dẫn Python đang dùng; không cần cài dependency mới. Runner kiểm thử đặt mọi `tempfile` của unittest trong `backend/tests/week5/`, dọn đúng thư mục do runner tạo. Dùng runner này khi yêu cầu không tạo file ngoài workspace.

`--root` chọn repository; `--source-root` chọn thư mục tài liệu nguồn có cấu trúc theo manifest. Mặc định là thư mục nguồn hiện có của dự án. Từ phiên bản chất lượng, `--secondary-root` bỏ qua và không đọc nguồn NotebookLM/DOCX phụ cũ.

Thiếu nguồn manifest trả `incomplete`/2; sai dữ liệu/checksum trả `failed`/1; đầy đủ trả `passed`/0. Không có trạng thái nào tự biến mapping thành approved. Chạy mặc định không ghi. `--write-reports` ghi `mapping_proposals.json`, `mapping_proposals.md`, `proposal_review.md`, `mapping_quality_report.md` và `proposal_handoff_manifest.json`; file tạm khi ghi cũng ở thư mục Tuần 5. Kết quả ghi thất bại/incomplete không được giữ nhãn passed cũ.

## Bàn giao và giới hạn

Manifest bổ sung băm cả 20 file cũ và các file bổ sung; manifest cũ giữ nguyên. Git đang hiển thị phần lớn công việc Tuần 5 là untracked. `View changes` có thể gộp thư mục hoặc chỉ hiện một số file văn bản; đếm file bàn giao bằng manifest và `git status --short --untracked-files=all`, không bằng số thẻ giao diện. Không stage, commit hay thay nhánh.

95 đề xuất catalog là thiếu so với seed, chưa biết DB thật. Bốn chủ đề cha bổ sung là lựa chọn cấu trúc cần duyệt, không tự tạo bản ghi. Các định nghĩa KU mới là dự thảo về độ chia nhỏ kiến thức; chưa có mã chuẩn, concept FK, scope hay UUID mới. Không gán một KU cho tất cả chunk của bài. Các câu trả lời nhãn ngắn cần question/ảnh, còn lời giải chung chung không có kiến thức được để thiếu KU; không cố đạt đủ 653 đề xuất.

Danh tính họ sách được đối chiếu trực tiếp; bản mẫu và năm/lần xuất bản cụ thể vẫn cần quyết định. 73 nguồn manifest truy cập được không đồng nghĩa có 73 tài liệu SGK/VBT chính thức: chúng gồm 5 SGK, 5 DOCX đã lọc và 63 PDF lời giải website. Chưa có bằng chứng để gọi các PDF lời giải là bản VBT do nhà xuất bản phát hành. Giữ nguyên 78 cảnh báo, tất cả needs_review và ready_for_import=false. Dừng ở Chặng 2.

## Kết quả hoàn thiện tại máy local ngày 23/10/2026

- 45 kiểm thử bổ sung PASS; toàn bộ **130/130 kiểm thử PASS** (85 cũ + 45 mới), chạy bằng `test_week5_offline.py` trong 44,410 giây. Python 3.12.14; không cài dependency. Tests kiểm tra tính nhất quán và chặn suy diễn không có bằng chứng; không thay thế duyệt chuyên môn.
- Dry-run kiểm tra 73 nguồn manifest và 6 DOCX trích dẫn: passed; không thiếu nguồn tại các vị trí hiện có. Kiểm thử riêng chặn đọc Windows Temp và chặn socket vẫn tái tạo được báo cáo từ repository + nguồn gốc.
- Đã rà 653 chunk, gồm 500 question/solution đọc riêng và 153 đoạn SGK đã đối chiếu trước đó. 645 chunk có ứng viên: 87 liên quan KU seed, 569 liên quan KU dự thảo, giao nhau 11. Có 56 định nghĩa mới đề xuất, 59 nhóm duyệt, 44 chunk nhiều mục tiêu.
- 8 chunk chưa có KU đề xuất: 6 lời giải chỉ nhắc tự thực hành và cặp hỏi/đáp Caps Lock/Shift chưa khớp objective có bằng chứng. Bảy cặp có danh sách question/solution khác nhau. Các ID, toàn văn và lý do có trong báo cáo JSON và danh sách duyệt.
- 9 nhóm edition, 60 tổ hợp bài và 95 đề xuất thiếu so với seed được đối chiếu; thêm 4 đề xuất chủ đề cha tách riêng. Không tạo UUID, năm edition hay mã KU chuẩn mới. Nguồn/edition/lesson xác nhận vẫn 653/33/6; KU approved và full-chain vẫn 0.

Ba file nháp đã có được hoàn thiện: `backend/scripts/propose_rag_mapping.py`, `proposal_annotations.json`, `proposal_source_observations.json`.

Bảy file bàn giao mới:

1. `backend/scripts/test_week5_offline.py` — chạy tests và giữ fixture trong workspace.
2. `backend/tests/week5/test_propose_rag_mapping.py` — 45 kiểm thử mới.
3. `PROPOSAL_REPRODUCIBILITY.md` — tài liệu này.
4. `mapping_proposals.json` — toàn văn, context/ảnh, ứng viên KU, 250 cặp, catalog và căn cứ.
5. `mapping_proposals.md` — bảng nguồn–edition, cảnh báo và điều kiện tiếp theo.
6. `proposal_review.md` — các quyết định cần duyệt, nhóm KU và ID cụ thể.
7. `proposal_handoff_manifest.json` — 29 file có checksum + chính manifest, tổng 30 file bàn giao (20 cũ + 10 bổ sung).

Phần kỹ thuật chuẩn bị đề xuất Chặng 2 đã hoàn tất. Phê duyệt mapping chưa hoàn tất: cần chủ nội dung quyết định phiên bản sách/nguồn lời giải web, độ chia KU và các trường còn thiếu, vai trò primary/supporting; cần catalog snapshot được cho phép để chốt FK. Chưa đủ điều kiện import và chưa chuyển Chặng 3.
