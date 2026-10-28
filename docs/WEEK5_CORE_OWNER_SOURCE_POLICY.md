# Tuần 5 — Quyết định chính sách tham chiếu nguồn và việc còn thiếu

**Đã xác nhận chính sách, chưa duyệt binding.** Hồ sơ có cấu trúc: [WEEK5_CORE_OWNER_SOURCE_POLICY.json](WEEK5_CORE_OWNER_SOURCE_POLICY.json). Hồ sơ quyết định S01–S10 và toàn bộ dữ liệu/mapping trước đó giữ nguyên.

> Cho phép liên kết VBT tổng hợp với SGK cùng bộ sách khi nội dung đã được đối chiếu phù hợp. Đây là quan hệ tham chiếu học tập, không phải xác thực VBT xuất bản chính thức.

Chính sách này đã được người phụ trách xác nhận; không cần hỏi duyệt lại nguyên tắc dùng chung tham chiếu. Vẫn cần quyết định **riêng từng source UUID + checksum → edition UUID + chứng cứ**. Không tự chuyển S01–S10 thành approved, không nâng mức xác thực xuất bản, không đăng ký hồ sơ chính sách này làm hồ sơ phê duyệt binding trong preflight.

**S02 giữ `needs_review`:** `a4a6600f-40f2-548e-979e-2329f0ae8403`, SHA-256 `b9fda19e976dbb755320cac1d5fbfb4a4543d7cf0bd661b4712e7c72efad8a97`, do mâu thuẫn nhãn CD/CTST. Đọc trực tiếp ngày 2026-10-28 cho thấy nội dung A49–A55/A67–A70 có căn cứ đề xuất CD3 tham chiếu, đặc biệt A69 trỏ đúng trang in 29 và A70 khớp bài thơ trang 25 SGK CD3. [Chứng cứ mới](WEEK5_SOURCE_EDITION_EVIDENCE.md) không thay quyết định giữ nguồn; còn cần binding riêng. 16 primary vẫn được duyệt; giữ đủ 449 trong phương án import và nguyên 78 cảnh báo.

## UUID edition và chứng cứ còn thiếu

Catalog local chỉ có edition CD3 `3e929b83-486d-5d12-b7fa-52059993ba86`, trùng định danh pilot có checksum SGK. Đây là ứng viên S01; chứng cứ mới cho phép đề xuất cùng UUID làm tham chiếu S02, vẫn chưa duyệt binding nào. Không áp dụng ngầm cho S02 hoặc CD4/CD5; chưa xác minh UUID trên DB thật.

| Mục | Nhóm | UUID edition local | Chứng cứ đã có | Cần trước khi duyệt riêng |
|---|---|---|---|---|
| S03 / S04 | CTST lớp 3 | Chưa có | SGK bản mẫu, PDF 1/2/5/85–87; `pdf-ctst3-b1` trang 2, header/nội dung phù hợp SGK bài 1 | UUID/catalog đúng bản SGK tham chiếu; quyết định riêng cho SGK và DOCX web |
| S05 / S06 | KNTT lớp 3 | Chưa có | SGK PDF 1/2/5/77/78, ISBN nhưng lần xuất bản chưa xác nhận; `pdf-kntt3-b1` trang 2 đối chiếu SGK trang 8 | UUID/catalog và quan hệ đúng bản tham chiếu; quyết định riêng hai source, không suy năm edition từ copyright |
| S07 / S08 | CD lớp 4 | Chưa có | SGK bản mẫu PDF 1/2/5/73/74; `pdf-cd4-a-b3` trang 2–4 đối chiếu SGK trang 10–11 | UUID/catalog CD4 và quyết định riêng hai source; không dùng UUID CD3 |
| S09 / S10 | CD lớp 5 | Chưa có | SGK bản mẫu góp ý PDF 1/2/3/6/90/91; `pdf-cd5-a-b1` trang 2 đối chiếu SGK trang 7–8 | UUID/catalog CD5 đúng bản tham chiếu; chấp nhận tình trạng NXB/năm còn chưa rõ; quyết định riêng hai source |

“Chưa có” chỉ nói về seed hiện có, không khẳng định thiếu trên DB chưa được truy cập. UUID/source checksum đầy đủ và chứng cứ từng nguồn nằm trong JSON kèm theo và [packet S01–S10](WEEK5_CORE_OWNER_DECISION_PACKET.json). Không tạo UUID hoặc record catalog. Các quan sát đối chiếu được kế thừa từ hồ sơ Chặng 2, không mở lại rà 449 mapping.

## Đường thực hiện ngắn nhất

1. **Codex tự đọc catalog khi xác minh được môi trường đích:** quyền SELECT/READ ONLY đã có, còn thiếu bằng chứng đúng project là thử nghiệm. Người phụ trách chỉ cần xác nhận môi trường, không phải tự chạy SQL hay xuất snapshot. Nếu DB thiếu catalog, cần quyền bổ sung riêng; không dùng UUID tự đặt hoặc fixture. Giữ năm null khi chưa có căn cứ.
2. **Một lượt duyệt các binding cụ thể:** xử lý S01 và S03–S10 theo source/hash/UUID/evidence, không duyệt hàng loạt chỉ theo nhóm. S02 tiếp tục giữ; cần quyết định mới giải quyết mâu thuẫn trước khi chuẩn bị đủ 449 chunk. Không tự đổi scope xuống 433 hoặc đánh dấu preflight sẵn sàng.
3. **Tái sử dụng kết quả model/vector:** ONNX thật đã 19/19 PASS, 449 vector đã tạo và E2E PGlite RAM 123/123 PASS. Không tải/sinh lại hoặc chạy lại các bài đã đạt. Quyền sử dụng artifact đánh giá cho import chính thức còn riêng.
4. Khi có binding/catalog đích và quyền ghi cụ thể, Codex chạy preflight với 449 vector thực, diễn tập transaction rồi rollback, sau đó mới thực hiện lượt commit được cho phép theo [phương án import](WEEK5_IMPORT_READINESS.md). Không cần chờ KU–UUID/full catalog cho Retrieval Core; không giảm phạm vi để bỏ S02.

Trạng thái hiện tại: `ready_for_import=false`; chưa có binding mới được duyệt; không đổi trust registry, dataset, mapping, ảnh hoặc 78 cảnh báo.

