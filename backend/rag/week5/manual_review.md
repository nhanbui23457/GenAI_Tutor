# Danh sách cần duyệt Chặng 2

Đọc trước stage2_report.md. Mọi quyết định vẫn needs_review. Đây là danh sách sinh tự động, không phải nơi lưu quyết định đã ký duyệt.
Evidence ID tra trong mapping_plan.json; mỗi ID dẫn tới file + checksum + JSON pointer/SQL selector + giá trị gốc.

## 1. Edition của nguồn

| Nguồn | Lớp / Bộ | Chunk | Edition | Evidence |
|---|---|---:|---|---|
| sgk-cd3 | 3 / CD | 33 | confirmed: exact_source_checksum_and_explicit_pilot_edition | EV00003, EV00004, EV00005, EV00006, EV00007, EV00008, EV00009, EV00010, EV00011, EV00012 |
| vbt-cd4 | 4 / CD | 100 | missing: edition_absent_from_seed | EV00005, EV00006, EV00013, EV00014 |
| sgk-cd4 | 4 / CD | 23 | missing: edition_absent_from_seed | EV00005, EV00006, EV00015, EV00016 |
| sgk-cd5 | 5 / CD | 22 | missing: edition_absent_from_seed | EV00005, EV00006, EV00017, EV00018 |
| sgk-kntt3 | 3 / KNTT | 22 | missing: edition_absent_from_seed | EV00005, EV00006, EV00019, EV00020 |
| vbt-cd5 | 5 / CD | 100 | missing: edition_absent_from_seed | EV00005, EV00006, EV00021, EV00022 |
| vbt-cd3 | 3 / CD | 100 | candidate: edition_identity_not_proven | EV00005, EV00006, EV00007, EV00008, EV00023, EV00024 |
| sgk-ctst3 | 3 / CTST | 53 | missing: edition_absent_from_seed | EV00005, EV00006, EV00025, EV00026 |
| vbt-ctst3 | 3 / CTST | 100 | missing: edition_absent_from_seed | EV00005, EV00006, EV00027, EV00028 |
| vbt-kntt3 | 3 / KNTT | 100 | missing: edition_absent_from_seed | EV00005, EV00006, EV00029, EV00030 |

## 2. Ưu tiên kiểm tra ứng viên KU

Cùng trang chỉ tạo ứng viên. Cần đọc nội dung chunk đối chiếu learning_objective; chưa gán role/primary.

| Unit | Chunk ID | KU ứng viên | Căn cứ |
|---|---|---|---|
| cd3-a2-b1-information | 4206f9da-04e0-5853-92fd-d886cc72b618 | G3_A_01 | EV00003, EV00009, EV00435, EV00437, EV00438, EV00439 |
| cd3-a2-b1-action | aceead91-c7c2-51b0-bd5c-c0d7326fce06 | G3_A_01 | EV00003, EV00009, EV00437, EV00438, EV00439, EV00891 |
| cd3-a2-b1-summary | df213e3c-5349-56ee-90a6-9ac84c6eab51 | G3_A_01 | EV00003, EV00009, EV00437, EV00438, EV00439, EV01056 |
| cd3-a1-b1-components | e6c507ca-4beb-5f65-b0fc-2a799ee9a748 | G3_A_04 | EV00003, EV00009, EV01083, EV01085, EV01086, EV01087, EV01088, EV01089, EV01090 |
| cd3-a1-b1-functions | f744fbe9-8dfd-5f00-b949-35714b05afa2 | G3_A_04 | EV00003, EV00009, EV01085, EV01086, EV01087, EV01088, EV01089, EV01090, EV01139 |

## 3. Đủ 60 nhóm bài theo lớp/bộ sách

Mỗi nhóm có unit_subsets trong manual_review.json: câu hỏi/đáp án ghép theo unit, các chunk SGK giữ riêng; ghi full_content đầy đủ (excerpt chỉ để xem nhanh), content hash, ảnh, trang, cảnh báo và context. Các nhóm chỉ giúp duyệt cùng lúc, không chứng minh chung KU. Xem evidence_recheck.json để duyệt theo nguồn và các gói nội dung SGK dùng chung.

`conflict` ưu tiên hơn `missing` nếu cả hai cùng xảy ra; xem catalog_proposals để biết bài thiếu. KU cần đối chiếu ở tất cả các nhóm, không tự đề xuất một KU mới cho mỗi bài.

| Nhóm | Chunk | Tập unit | Lesson | KU có ứng viên / thiếu | Chunk có mâu thuẫn nguồn |
|---|---:|---:|---|---|---:|
| G3-CD-A1-A1-B1 | 11 | 7 | confirmed:3, conflict:8 | candidate:2, missing:9 | 8 |
| G3-CD-A1-A1-B2 | 15 | 9 | conflict:12, missing:3 | missing:15 | 12 |
| G3-CD-A1-A1-B3 | 16 | 10 | conflict:12, missing:4 | missing:16 | 12 |
| G3-CD-A1-A1-B4 | 16 | 10 | conflict:12, missing:4 | missing:16 | 12 |
| G3-CD-A1-A1-B5 | 16 | 10 | conflict:12, missing:4 | missing:16 | 12 |
| G3-CD-A2-A2-B1 | 13 | 8 | confirmed:3, conflict:10 | candidate:3, missing:10 | 10 |
| G3-CD-A3-A3-B1 | 17 | 10 | missing:17 | missing:17 | 0 |
| G3-CD-A3-A3-B2 | 16 | 10 | conflict:12, missing:4 | missing:16 | 12 |
| G3-CD-A3-A3-B3 | 4 | 4 | missing:4 | missing:4 | 0 |
| G3-CD-A3-A3-B4 | 9 | 5 | missing:9 | missing:9 | 0 |
| G3-CTST-A-B1 | 8 | 5 | missing:8 | missing:8 | 0 |
| G3-CTST-A-B2 | 15 | 10 | missing:15 | missing:15 | 0 |
| G3-CTST-A-B3 | 12 | 9 | missing:12 | missing:12 | 0 |
| G3-CTST-A-B4 | 16 | 11 | missing:16 | missing:16 | 0 |
| G3-CTST-A-B5 | 17 | 11 | missing:17 | missing:17 | 0 |
| G3-CTST-B-B6 | 14 | 9 | missing:14 | missing:14 | 0 |
| G3-CTST-C-B7 | 7 | 5 | missing:7 | missing:7 | 0 |
| G3-CTST-C-B8 | 16 | 11 | missing:16 | missing:16 | 0 |
| G3-CTST-D-B9 | 12 | 8 | missing:12 | missing:12 | 0 |
| G3-CTST-F-B12 | 9 | 6 | missing:9 | missing:9 | 0 |
| G3-CTST-F-B13 | 11 | 7 | missing:11 | missing:11 | 0 |
| G3-CTST-F-B14 | 6 | 4 | missing:6 | missing:6 | 0 |
| G3-CTST-F-B15 | 10 | 7 | missing:10 | missing:10 | 0 |
| G3-KNTT-1-B1 | 25 | 14 | missing:25 | missing:25 | 0 |
| G3-KNTT-1-B2 | 26 | 15 | missing:26 | missing:26 | 0 |
| G3-KNTT-1-B3 | 26 | 16 | missing:26 | missing:26 | 0 |
| G3-KNTT-1-B4 | 27 | 17 | missing:27 | missing:27 | 0 |
| G3-KNTT-1-B5 | 18 | 10 | missing:18 | missing:18 | 0 |
| G4-CD-A1-A1-B1 | 10 | 6 | missing:10 | missing:10 | 0 |
| G4-CD-A1-A1-B2 | 9 | 6 | missing:9 | missing:9 | 0 |
| G4-CD-A2-A2-B1 | 10 | 6 | missing:10 | missing:10 | 0 |
| G4-CD-A2-A2-B2 | 9 | 5 | missing:9 | missing:9 | 0 |
| G4-CD-B-B-B1 | 10 | 6 | missing:10 | missing:10 | 0 |
| G4-CD-B-B-B2 | 10 | 6 | missing:10 | missing:10 | 0 |
| G4-CD-C1-C1-B1 | 14 | 8 | missing:14 | missing:14 | 0 |
| G4-CD-C1-C1-B2 | 5 | 3 | missing:5 | missing:5 | 0 |
| G4-CD-C2-C2-B1 | 5 | 3 | missing:5 | missing:5 | 0 |
| G4-CD-D-D-B1 | 7 | 4 | missing:7 | missing:7 | 0 |
| G4-CD-E1-E1-B1 | 14 | 8 | missing:14 | missing:14 | 0 |
| G4-CD-E1-E1-B2 | 14 | 8 | missing:14 | missing:14 | 0 |
| G4-CD-E1-E1-B3 | 6 | 4 | missing:6 | missing:6 | 0 |
| G5-CD-A-A-B1 | 6 | 4 | missing:6 | missing:6 | 0 |
| G5-CD-A-A-B2 | 7 | 4 | missing:7 | missing:7 | 0 |
| G5-CD-A-A-B3 | 3 | 2 | missing:3 | missing:3 | 0 |
| G5-CD-B-B-B1 | 9 | 5 | missing:9 | missing:9 | 0 |
| G5-CD-B-B-B2 | 5 | 3 | missing:5 | missing:5 | 0 |
| G5-CD-C1-C1-B1 | 9 | 5 | missing:9 | missing:9 | 0 |
| G5-CD-C1-C1-B2 | 5 | 3 | missing:5 | missing:5 | 0 |
| G5-CD-C2-C2-B1 | 9 | 5 | missing:9 | missing:9 | 0 |
| G5-CD-C2-C2-B2 | 7 | 4 | missing:7 | missing:7 | 0 |
| G5-CD-D-D-B1 | 10 | 6 | missing:10 | missing:10 | 0 |
| G5-CD-E-E-B1 | 11 | 6 | missing:11 | missing:11 | 0 |
| G5-CD-E-E-B2 | 3 | 2 | missing:3 | missing:3 | 0 |
| G5-CD-E-E-B3 | 8 | 5 | missing:8 | missing:8 | 0 |
| G5-CD-E-E-B4 | 5 | 3 | missing:5 | missing:5 | 0 |
| G5-CD-F-F-B1 | 9 | 5 | missing:9 | missing:9 | 0 |
| G5-CD-F-F-B3 | 7 | 4 | missing:7 | missing:7 | 0 |
| G5-CD-F-F-B5 | 3 | 2 | missing:3 | missing:3 | 0 |
| G5-CD-F-F-B6 | 3 | 2 | missing:3 | missing:3 | 0 |
| G5-CD-F-F-B7 | 3 | 2 | missing:3 | missing:3 | 0 |

## 4. Cách trả quyết định ở bước sau

Với catalog: chỉ rõ proposal_id, định danh/tên chính thức, nguồn chứng minh, các FK phụ thuộc. Với mapping KU: liệt kê group_id, unit_key, chunk_id, content_sha256, KU ID/code, vai trò, căn cứ trang/nội dung và người duyệt/ngày duyệt. Cho phép duyệt một tập chunk đã liệt kê khi có căn cứ chung; không mặc định áp dụng cho toàn bộ group.
Nếu thiếu hoặc mâu thuẫn: giữ needs_review, nêu tài liệu cần bổ sung. Không sửa Dataset_MVP_Cleaned.json, không tự thay needs_review thành approved. Chương trình này chưa nhận hoặc thực thi quyết định duyệt.
