# Quyết định mapping của người phụ trách — Tuần 5, Chặng 2

**Đã ghi nhận 449 primary và 11 supporting được người phụ trách phê duyệt. `ready_for_import=false`.**

Hồ sơ chính thức: `stage2_mapping_owner_decisions.json`. Mỗi bản ghi trong `link_decisions` gắn chunk_id, proposal_key, vai trò đề xuất, vai trò được chọn, trạng thái và hash liên kết gốc. Tổng 470 liên kết trong packet: 460 được duyệt, 10 chưa duyệt.

## Phạm vi và các trường hợp giữ lại

- 449 ID lấy đúng từ 458 ID packet trừ 9 ID tạm giữ; chỉ phê duyệt primary theo KU đã đề xuất.
- 11 supporting của 11 chunk D_MULTI được ghi riêng từng KU; không kế thừa vai trò primary.
- `e2ab7527-d94e-58cd-8dbb-3920742c9bf9`: primary được duyệt, nhưng liên kết `g3-types` vẫn null / needs_review. Vì vậy 448 chunk có toàn bộ liên kết trong packet được duyệt, 1 chunk được duyệt một phần.
- 204 chunk chưa được duyệt primary: 2 g5-software + 7 g5-organize + 58 cảnh báo nguồn + 8 ngoại lệ + 129 chưa có primary.
- Giữ nguyên 78 cảnh báo nguồn; chính sách nguồn A không xác thực xuất bản và không gỡ cảnh báo.

| Nhóm chờ duyệt | Số chunk |
|---|---:|
| held_software | 2 |
| held_organize | 7 |
| 58_source_primary_ids | 58 |
| 8_context_primary_ids | 8 |
| 129_null_ids | 129 |

Chín ID tạm giữ trong packet:
- `3da838d0-8dd8-571a-8095-4c01cc75c767` — held_software.
- `75c8e39b-8e49-587a-9ef0-34f53179762a` — held_software.
- `03104267-0fe9-5163-8687-54e1b571cef4` — held_organize.
- `118067e8-dd3d-585a-831a-a1b18be160a1` — held_organize.
- `4fe4273e-7763-5ef5-aa84-3a8ed81c595e` — held_organize.
- `5298a7cb-0007-5210-80bc-594e838a7c24` — held_organize.
- `5d717333-e97a-57a6-b48f-3472a21e6693` — held_organize.
- `a6cb5eef-f4f2-5b4b-9b5f-92dd9fa50e03` — held_organize.
- `f57203b4-ffac-5f88-8352-919fd5450a7c` — held_organize.

## Tính toàn vẹn và thứ tự hồ sơ

Packet, dataset Tuần 3, hồ sơ đề xuất phiên bản 3 và hồ sơ chốt phạm vi trước đó giữ nguyên byte. Các hồ sơ cũ mô tả trạng thái tại thời điểm lập; quyết định mới bổ sung phê duyệt đúng các liên kết được nêu trong hồ sơ riêng này. Không ghi đè đề xuất hoặc sửa định nghĩa KU. Không nhập DB, không Chặng 3, không API/mạng.
SHA-256 của quyết định: `a61b41e6dfb9ccf56dd2c7da593b6df0ececbbe2a589d92564f54b987217868a`.
SHA-256 packet: `da3c6e8dfaf28bea6f7bf39c21af85a68e5743f9f5bf9668bfa7ed49d39d59e7`.
SHA-256 dataset: `4cb281c200b219defddf6de1b4bb220982aeb85dea45f30862214cfc4f655924`.

## Tái lập offline

`python -B -X utf8 backend/scripts/review_owner_mapping_approval.py` kiểm tra mà không ghi. Thêm `--write-reports` chỉ tái tạo báo cáo JSON/Markdown và manifest bổ sung; không tạo hoặc sửa quyết định phê duyệt.
`python -B -X utf8 backend/scripts/test_week5_offline.py` chạy toàn bộ kiểm thử trong workspace.
Manifest bổ sung bao gồm toàn bộ 43 file của hồ sơ phạm vi trước đó và 5 file quyết định/kiểm tra/báo cáo mới (48 checksum, chưa tính chính manifest).

Kiểm tra chương trình chứng minh ID, KU, vai trò, hash và phạm vi khớp quyết định. Thẩm quyền phê duyệt chuyên môn là quyết định của người phụ trách; kiểm thử không tự phê duyệt hoặc đánh giá lại nội dung.

