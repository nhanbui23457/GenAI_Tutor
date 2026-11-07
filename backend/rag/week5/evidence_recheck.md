# Rà soát kỹ thuật và hồ sơ duyệt Chặng 2

Kiểm tra nguồn local, đầy đủ content và ảnh; không truy cập DB, không thay cờ kiểm duyệt. Phần kỹ thuật chuẩn bị hồ sơ đã hoàn tất; phê duyệt mapping chưa hoàn tất.

Đã xác minh 73/73 checksum nguồn; 68 số trang PDF; 250 cặp câu hỏi/đáp án đối chiếu DOCX và corrections trong bộ nhớ.
Đối chiếu toàn văn 653 chunk với reviewed selection. Có 10 câu phụ thuộc ngữ cảnh. 164 lượt dùng / 163 ảnh duy nhất: hash, giải mã và nguồn ảnh đều đã kiểm tra.

## 78 cảnh báo nguồn: 39 cặp, 7 nhóm PDF Cánh Diều lớp 3

Cả 7 trang PDF số 2 đã được xem trực tiếp: đây là bản in website loigiaihay.com. Tiêu đề/breadcrumb và URL ghi Cánh Diều, nhưng lời dẫn dưới mã câu ghi Chân trời sáng tạo. Đây là bằng chứng mâu thuẫn nhãn của trang web; có cơ sở nghi lỗi mẫu lời dẫn, chưa đủ kết luận bản VBT xuất bản chính thức đã được xác thực hoặc chọn sai bộ sách thật.

| PDF | Chunk áp dụng | Phương án cần duyệt |
|---|---:|---|
| pdf-cd3-b1 | 8 | Giữ cảnh báo; người phụ trách chọn đối chiếu VBT chính thức hoặc chấp nhận nguồn lời giải web có giới hạn |
| pdf-cd3-a1-b2 | 12 | Giữ cảnh báo; người phụ trách chọn đối chiếu VBT chính thức hoặc chấp nhận nguồn lời giải web có giới hạn |
| pdf-cd3-a1-b3 | 12 | Giữ cảnh báo; người phụ trách chọn đối chiếu VBT chính thức hoặc chấp nhận nguồn lời giải web có giới hạn |
| pdf-cd3-a1-b4 | 12 | Giữ cảnh báo; người phụ trách chọn đối chiếu VBT chính thức hoặc chấp nhận nguồn lời giải web có giới hạn |
| pdf-cd3-a1-b5 | 12 | Giữ cảnh báo; người phụ trách chọn đối chiếu VBT chính thức hoặc chấp nhận nguồn lời giải web có giới hạn |
| pdf-cd3-a2-b1 | 10 | Giữ cảnh báo; người phụ trách chọn đối chiếu VBT chính thức hoặc chấp nhận nguồn lời giải web có giới hạn |
| pdf-cd3-a3-b2 | 12 | Giữ cảnh báo; người phụ trách chọn đối chiếu VBT chính thức hoặc chấp nhận nguồn lời giải web có giới hạn |

Danh sách UUID cụ thể nằm trong evidence_recheck.json/source_decision_groups. Mỗi quyết định chỉ áp dụng danh sách đó; SGK CD3 không phải nguồn gây nhãn mâu thuẫn dù được dùng hỗ trợ.

## 5 ứng viên KU sau khi đọc toàn văn

| Chunk ID | KU | Vai trò đề xuất | Kết luận nội dung |
|---|---|---|---|
| 4206f9da-04e0-5853-92fd-d886cc72b618 | G3_A_01 | primary (chưa duyệt) | Toàn văn nêu tiếp nhận thông tin rồi quyết định hành động; khớp trực tiếp quan hệ thông tin–quyết định của objective. |
| aceead91-c7c2-51b0-bd5c-c0d7326fce06 | G3_A_01 | primary (chưa duyệt) | Toàn văn giải thích quyết định hành động đúng đắn, kịp thời sau khi nhận thông tin và hậu quả nếu không phù hợp; hỗ trợ objective, có thêm khía cạnh thời điểm. |
| df213e3c-5349-56ee-90a6-9ac84c6eab51 | G3_A_01 | primary (chưa duyệt) | Toàn văn ghi nhớ nêu quyết định dựa vào thông tin thu nhận; khớp objective. Đây là chunk summary riêng, không thay quyền duyệt cho các câu VBT. |
| e6c507ca-4beb-5f65-b0fc-2a799ee9a748 | G3_A_04 | primary (chưa duyệt) | Toàn văn gọi đúng thân máy, bàn phím, chuột, màn hình; phù hợp phần nhận biết thành phần trong objective. Câu về loa dùng 'thường', đúng SGK; không biến loa thành thành phần cơ bản bắt buộc. |
| f744fbe9-8dfd-5f00-b949-35714b05afa2 | G3_A_04 | primary (chưa duyệt) | Toàn văn liệt kê chức năng của đủ bốn thành phần; khớp trực tiếp phần chức năng cơ bản trong objective. Không cần suy từ tên bài. |

Hai chunk thành phần/chức năng khớp G3_A_04; ba chunk thông tin/quyết định/hành động khớp G3_A_01. Đã kiểm tra mã, ID, lớp 3, bài A1-B1/A2-B1, nguồn SGK và trang PDF 7/18/19 (trang in 6/17/18). Đây là đề xuất nội dung có căn cứ, không phải quyết định approved. Không gán KU cho các câu VBT hay chunk còn lại của bài.
Hai nhóm ku_decision_groups ghi đúng 5 UUID/hash áp dụng; 9 edition_decision_groups ghi UUID toàn bộ chunk thuộc từng nguồn còn chờ edition. Duyệt edition không đồng thời duyệt nội dung hoặc KU.

## Giảm công việc duyệt KU còn thiếu

Có 153 gói đọc theo từng trích đoạn SGK đã có trong MVP. Mỗi gói ghi toàn văn SGK, trang, chunk SGK và các UUID câu hỏi/đáp án được support_theory_keys trỏ tới. Bao phủ 653 chunk; gói có thể giao nhau. Đây không phải đề xuất tạo 153 KU và không tự coi các chunk trong gói cùng KU.

## Catalog và điều kiện trước chặng sau

95 đề xuất vẫn là thiếu trong seed: 2 bộ sách, 4 phạm vi edition, 21 chủ đề, 58 bài và 10 source. Chưa biết DB thật có thiếu các hàng này hay không. Không tạo UUID; edition_year nullable, không tự điền năm.
Catalog proposals đã bổ sung các cột bắt buộc thực sự theo schema (không có DEFAULT) và FK phụ thuộc cho đủ 95 mục. Cần tên bộ sách; edition gắn book_series/grade/title; chủ đề gắn edition/code/title; bài gắn chủ đề/code/title; source gắn edition/type/title/file_name. Các UUID catalog và mục tiêu KU mới cần căn cứ riêng.
Nguồn/edition/bài xác nhận định danh vẫn 653/33/6 chunk; edition CD3 ID và 2 lesson ID trong mapping_plan. KU được duyệt vẫn 0, đủ chuỗi vẫn 0. Cần người phụ trách duyệt 9 source–edition, 95 đề xuất catalog và KU theo nội dung/ID/role/hash; ghi người duyệt/căn cứ riêng. Sau đó kiểm tra snapshot PostgreSQL thử nghiệm được phép và chuẩn bị import ở chặng sau khi có đồng ý.

## Phạm vi kiểm tra và bản sửa

- Sửa phân loại nhiều edition ứng viên thành conflict; không chọn bản ghi đầu tiên.
- Bổ sung cổng toàn văn với reviewed selection, page bounds, context cùng nguồn/justification, metadata ảnh, source locator và vai trò KU pilot hợp lệ.
- Hồ sơ duyệt ghi đầy đủ content, ảnh, cảnh báo; giữ excerpt để tiện xem nhanh.
- Kiểm tra trực tiếp nguồn file/ZIP, DOCX corrections/ảnh trong bộ nhớ. Ảnh PDF gắn đúng SHA nguồn/trang/XObject, đọc JPEG stream gốc; so pixel tuyệt đối với bản gốc hoặc replay theo bảng lượng tử/subsampling của ảnh đã lưu. Không so byte tái mã hóa page.images và không dùng ngưỡng sai số; không sửa dữ liệu Tuần 3.
- Các bằng chứng và checksum chi tiết ở evidence_recheck.json; nhận định đọc nội dung ở content_review_findings.json. Không thay needs_review/ready_for_import.

## Điều kiện nghiệm thu kỹ thuật

Exit 0 / passed chỉ khi mọi kiểm tra bắt buộc hoàn tất; exit 2 / incomplete khi thiếu nguồn/provenance; exit 1 / failed khi checksum, cấu trúc hoặc nội dung sai. Cả ba không phê duyệt mapping.
Runtime của lần chạy: {"python": "3.12.14", "pypdf": "6.10.0", "Pillow": "12.3.0", "jpeg": "8.0", "libjpeg_turbo": "3.1.4.1"}.
PDF verifier hiện hỗ trợ DCT JPEG 8-bit DeviceRGB/DeviceGray không mask/Decode. Profile khác được đánh dấu incomplete. Replay còn phụ thuộc Pillow/JPEG codec; khác codec gây sai pixel phải được điều tra, không nới ngưỡng để PASS. Kiểm thử mô phỏng cách mã hóa khác không thay cho chạy thực tế trên mọi phiên bản pypdf.
