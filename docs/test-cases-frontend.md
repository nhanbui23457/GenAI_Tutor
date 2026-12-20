# Test case frontend: GenAI Tutor

Phạm vi: chỉ frontend (`frontend/src`). Test backend nằm ở `backend/tests/` và không thuộc tài liệu này.
Code test: `tests/frontend/`, cách chạy ở mục [Kiểm thử](../README.md#kiểm-thử) của README gốc. Cập nhật: 11/12/2026.

**Quy ước trạng thái:** ✅ Pass · ❌ Fail (bug frontend) · ⛔ Blocked by backend
**Loại:** Unit / Component (Vitest, jsdom, API mock) · E2E (Playwright, API giả lập trong trình duyệt)

## Tổng hợp

| Nhóm | Số case | ✅ | ❌ | ⛔ |
|---|---|---|---|---|
| Unit/Component (mới) | 76 | 76 | 0 | 0 |
| Unit/Component (có sẵn) | 60 | 60 | 0 | 0 |
| E2E | 150 | 150 | 0 | 0 |
| **Tổng** | **286** | **286** | **0** | **0** |

Luồng luyện tập với Tí Bot trên **backend thật** vẫn **⛔ blocked by backend**: API `/week6/sessions` chế độ practice trả 503 `practice_content_not_approved` vì DB thiếu câu hỏi đã duyệt. Phía frontend đã được kiểm tra trọn luồng (bắt đầu → sai/đúng, gợi ý → kết quả) với API giả lập mô phỏng `backend/app/tutor_mock/reducer.py`: E2E-ST-10 đến ST-13. E2E-LN-06 và LN-07 kiểm tra frontend báo đúng khi backend trả 503.

## Lưu ý về hành vi thực tế

- Khách chưa đăng nhập mở **bất kỳ** trang nào trong MainLayout (kể cả `/` và `/lessons/:grade`) đều bị đưa về `/about`, không phải `/login`. Trang công khai thật chỉ có `/about`, `/login`, `/register`.
- Form đăng ký **không có ô chọn lớp**. Chọn lớp nằm ở popup sau lần đăng nhập đầu (`GradePickerModal`) hoặc ở trang Hồ sơ.
- API quản trị giả lập có trạng thái (`tests/frontend/e2e/_admin-mock.mjs`): thêm / sửa / ẩn / xóa được lưu trong bộ nhớ của từng test, mô phỏng các quy tắc chính của `backend/app/api/routes/admin.py` (ẩn = is_active=false, sửa câu đã duyệt → về nháp, duyệt cần kiến thức chính + 3 gợi ý). Không ghi gì vào DB thật.
- API học sinh giả lập có trạng thái (`tests/frontend/e2e/_student-mock.mjs`): vở bài tập chấm theo đáp án, phiên luyện tập với Tí Bot (3 câu thay vì 8 câu như backend; frontend không cố định số câu), tiến độ và ôn luyện tính từ chính bài đã làm.
- Vở bài tập: câu **sắp xếp** được tính là "đã trả lời" ngay khi mở (thứ tự ban đầu coi như một câu trả lời), nên bộ đếm bắt đầu từ 1/6. Học sinh có thể nộp câu này mà chưa đụng vào. Không phải bug chặn, nhưng nên cân nhắc về trải nghiệm.
- Vở bài tập: nộp bị lỗi 5xx hoặc mất mạng thì nút "Nộp bài" bị khóa, chỉ còn "Kiểm tra lại bài đã gửi" (gửi lại cùng `event_id`), để không nộp trùng khi máy chủ có thể đã lưu.
- Luyện tập: nộp đáp án bị lỗi, bấm "Thử lại" sẽ gửi lại đúng đáp án vừa chọn, em không phải chọn lại.
- Không đăng ký được tài khoản admin. Để test admin, E2E tạo sẵn tài khoản admin trong API giả lập.
- Trang Quản lý học sinh: câu báo "Mật khẩu mới cần ít nhất 8 ký tự." không bao giờ hiện, vì ô mật khẩu có `minLength=8` nên trình duyệt chặn trước bằng cảnh báo mặc định. Không phải bug.

---

## 1. Đăng ký

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| UT-RG-01 | Mật khẩu ngắn | Mở /register | Điền form, submit | MK `1234567` | Báo "Mật khẩu cần có ít nhất 8 ký tự.", không gọi API | Component | P1 | ✅ |
| UT-RG-02 | MK xác nhận sai | Mở /register | Điền form, submit | `12345678` / `12345679` | Báo "Mật khẩu xác nhận chưa khớp." | Component | P1 | ✅ |
| UT-RG-03 | Thiếu họ tên | Mở /register | Tên toàn khoảng trắng | `"   "` | Báo "Vui lòng nhập họ và tên." | Component | P2 | ✅ |
| UT-RG-04 | Email trùng | API trả lỗi | Submit form hợp lệ | Email đã có | Hiện thông báo lỗi của máy chủ | Component | P1 | ✅ |
| UT-RG-05 | Đăng ký thành công | API OK | Submit, tên/email có khoảng trắng thừa | `"  Nguyễn Văn A "` | Gửi dữ liệu đã cắt khoảng trắng; chuyển /login kèm email và cờ `registered` | Component | P1 | ✅ |
| E2E-AU-01 | Đăng ký hợp lệ | Chưa đăng nhập | Điền form → Đăng ký | Email ngẫu nhiên | Về /login, email điền sẵn, hiện "Đăng ký thành công" | E2E | P1 | ✅ |
| E2E-AU-02 | Email đã tồn tại | Tài khoản có sẵn | Đăng ký lại cùng email | — | Báo "Email đã được sử dụng.", ở lại /register | E2E | P1 | ✅ |
| E2E-AU-03 | Chặn ở client | — | MK ngắn; MK không khớp | — | Có thông báo lỗi, không có request `POST /auth/register` | E2E | P2 | ✅ |

## 2. Đăng nhập / đăng xuất / phiên

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| UT-LG-01 | Thiếu trường | — | Submit khi email trống | — | "Vui lòng nhập đầy đủ email và mật khẩu.", không gọi login | Component | P1 | ✅ |
| UT-LG-02 | Sai mật khẩu | login reject | Submit | — | Hiện lỗi, ở lại /login, email đã trim | Component | P1 | ✅ |
| UT-LG-03 | Quay lại trang cũ | `state.from=/progress` | Đăng nhập đúng | — | Chuyển tới /progress | Component | P1 | ✅ |
| UT-LG-04 | Admin vào /admin | role admin | Đăng nhập | from=/progress | Chuyển tới /admin | Component | P1 | ✅ |
| UT-LG-05 | Sau đăng ký | `state.registered` | Mở /login | — | Email điền sẵn, có thông báo thành công | Component | P3 | ✅ |
| UT-LG-06 | Hết phiên | `expired=true` | Mở /login | — | Nhắc "Phiên đăng nhập đã hết hạn" | Component | P2 | ✅ |
| UT-LG-07 | Đã đăng nhập | Có student | Mở /login | — | Tự chuyển đi | Component | P3 | ✅ |
| UT-API-01…12 | Lớp gọi API (`lib/api.ts`) | — | Mock `fetch` | 401/409/418/422/500, lỗi mạng, JSON hỏng | Bearer token; hết hạn thì không gọi mạng; 401 thì đăng xuất (trừ nhập sai mật khẩu); câu báo lỗi đúng theo mã; bỏ phản hồi của tài khoản cũ | Unit | P1 | ✅ (15 test) |
| E2E-AU-04 | Sai mật khẩu | Tài khoản có sẵn | Đăng nhập sai | — | "Email hoặc mật khẩu không đúng." | E2E | P1 | ✅ |
| E2E-AU-05 | Backend tắt | API ngắt kết nối | Đăng nhập | — | "Không kết nối được máy chủ…" | E2E | P1 | ✅ |
| E2E-AU-06 | Chọn lớp lần đầu | Hồ sơ chưa có lớp | Đăng nhập → chọn Lớp 4 | — | Popup chọn lớp → /lessons/4; gửi `PATCH /profile` | E2E | P1 | ✅ |
| E2E-AU-07 | Đã có lớp | Hồ sơ lớp 3 | Đăng nhập | — | Vào thẳng /lessons/3, không hỏi lớp | E2E | P1 | ✅ |
| E2E-AU-08 | Đăng xuất | Đã đăng nhập | Menu tài khoản → Đăng xuất | — | Về **/login**; không mở lại được trang riêng | E2E | P1 | ✅ |
| E2E-AU-09 | Giữ phiên khi F5 | Đã đăng nhập | Tải lại trang | — | Vẫn đăng nhập | E2E | P2 | ✅ |
| E2E-AU-10 | Đổi MK sai | /profile | Nhập sai MK hiện tại | — | "Mật khẩu hiện tại không đúng.", vẫn đăng nhập | E2E | P2 | ✅ |
| E2E-AU-11 | Đổi MK đúng | /profile | Đổi MK → đăng nhập lại bằng MK mới | — | Về **/login** với thông báo "Đã đổi mật khẩu"; MK mới đăng nhập được | E2E | P1 | ✅ |

## 3. Phân quyền

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| UT-GD-01…04 | RequireAuth | — | Các trạng thái loading / chưa đăng nhập / lỗi / đã đăng nhập | — | Trạng thái chờ; chuyển /login giữ `from`; nút Thử lại / Đăng nhập lại; hiện nội dung | Component | P1 | ✅ |
| UT-AU-01…04 | AuthProvider giữ phiên | — | Có / chưa có tài khoản lưu trong tab; máy chủ chậm, mất mạng, 401 | — | Có tài khoản lưu thì hiện trang ngay; mất mạng vẫn giữ đăng nhập; lần đầu mở tab vẫn chờ máy chủ; đăng xuất / hết phiên thì xóa tài khoản lưu | Component | P1 | ✅ |
| UT-AC-01…06 | Mã tự động (`lib/adminCodes.ts`) | — | — | Mã chữ, số, Cánh Diều `A1-B2`, CTST/KNTT `B7` | Gợi ý mã kế tiếp theo kiểu mã của bộ sách; không gợi ý mã đã có trong cả bộ sách (không phân biệt hoa thường) | Unit | P1 | ✅ |
| UT-GD-05…09 | RequireAdmin | — | Học sinh; admin OK; admin bị 403; lỗi mạng; trang dữ liệu mẫu | — | Học sinh bị chặn, không gọi API; 403 bị chặn; lỗi mạng thì cho thử lại; có dòng cảnh báo dữ liệu mẫu | Component | P1 | ✅ |
| UT-RT-01…08 | `homeFor` / `afterLoginPath` | — | — | `//evil`, `https://…`, `/login`, `/admin` | Không chuyển ra URL ngoài; học sinh không bị đưa vào /admin; admin luôn về /admin | Unit | P1 | ✅ (13 test) |
| E2E-GD-01 | Khách vào trang riêng | Chưa đăng nhập | Mở 7 trang riêng | `/`, `/lessons/3`, `/progress`… | Về /about | E2E | P1 | ✅ |
| E2E-GD-02 | Khách vào admin | Chưa đăng nhập | Mở /admin/students | — | Về /about | E2E | P1 | ✅ |
| E2E-GD-03 | Quay lại sau đăng nhập | Chưa đăng nhập | /progress → Đăng nhập | — | Về đúng /progress | E2E | P1 | ✅ |
| E2E-GD-04 | Học sinh vào admin | Học sinh | Mở 4 trang /admin* | — | "Bạn không có quyền…"; không gọi API `/admin/*` | E2E | P1 | ✅ |
| E2E-GD-05 | Menu học sinh | Học sinh | Mở menu tài khoản | — | Không có mục "Quản trị" | E2E | P2 | ✅ |
| E2E-GD-06 | Token hết hạn | Đã đăng nhập | Sửa hạn token về quá khứ → F5 | — | Bị đăng xuất, token bị xóa | E2E | P1 | ✅ |
| E2E-AD-06 | Admin bị hạ quyền | role admin, `/auth/admin` trả 403 | Mở /admin/students | — | Bị chặn | E2E | P1 | ✅ |

## 4–5. Duyệt bài, học bài, luyện tập

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| E2E-LN-01 | Chủ đề theo bộ sách | Lớp 3 | Mở /lessons/3 → tab "Kết nối tri thức" | 2 bộ sách | Chủ đề đổi theo bộ; URL có `series=KNTT` | E2E | P1 | ✅ |
| E2E-LN-02 | Tìm kiếm | /lessons/3 | Gõ "phần mềm" / từ không có | — | Lọc đúng; không có kết quả thì có nút xóa từ khóa | E2E | P2 | ✅ |
| E2E-LN-03 | Vào chủ đề | /lessons/3 | Xem chủ đề → mở bài 1 | — | "Đã học 0/2 bài", bài ghi "Chưa học", mở /learn/:id | E2E | P1 | ✅ |
| E2E-LN-04 | Trang học bài | — | Mở /learn/lesson-a1-1 | — | Hiện tên bài, nội dung, nút "Em sẵn sàng làm bài"; tạo phiên Tí Bot | E2E | P1 | ✅ |
| E2E-LN-05 | Bài không tồn tại | — | Mở /learn/khong-co-bai | — | "Không tìm thấy bài học" | E2E | P2 | ✅ |
| E2E-LN-06 | Bài chưa có câu luyện tập | `practice_lesson_id=null` | Mở /practice | — | Nút "Bắt đầu luyện tập" bị khóa, gợi ý vở bài tập | E2E | P1 | ✅ (luồng thật ⛔) |
| E2E-LN-07 | Backend trả 503 | Tạo phiên practice trả 503 | Bấm Bắt đầu luyện tập → bấm lại → thầy cô duyệt xong rồi bấm lại | — | Báo cho học sinh "Bài này đang được thầy cô chuẩn bị câu hỏi luyện tập…" (không có chữ kỹ thuật), không chấm giả; nút không kẹt ở "Đang bắt đầu…", bấm lại gửi yêu cầu mới; khi đã có câu thì vào được trang luyện tập | E2E | P1 | ✅ (luồng thật ⛔) |
| E2E-LN-07b | Khóa nút khi đang tải | Bài chưa có câu luyện tập; tải nội dung bài chậm 1,5 giây | Mở trang luyện tập, bấm Bắt đầu ngay | — | Nút khóa ngay từ đầu, không gửi yêu cầu tạo phiên, không báo lỗi; tải xong hiện "đang được thầy cô chuẩn bị" | E2E | P1 | ✅ |
| E2E-ST-01 | Xem kiến thức | Học sinh lớp 3 | Mở /learn/lesson-a1-1 → Quay lại chủ đề | — | Hiện nội dung soạn sẵn (tiêu đề "Ghi nhớ"); về /lessons/3/A1 | E2E | P1 | ✅ |
| E2E-ST-02 | Bài chưa có nội dung | curriculum không có content_md | Mở bài → Em sẵn sàng làm bài | — | "Nội dung bài học chưa được cập nhật"; vẫn sang được trang luyện tập | E2E | P2 | ✅ |
| E2E-ST-03 | Hỏi gia sư trong bài | — | Tìm hiểu thêm với gia sư → gửi câu hỏi → Ẩn khung | "Chuột dùng để làm gì?" | Lời chào theo tên bài; có trả lời; set_context lớp 3 + bộ CD; ẩn được khung | E2E | P1 | ✅ |
| E2E-ST-04 | Vở bài tập trống | Bài A1-B2 chưa có câu | Mở vở bài tập | — | "Bài này chưa có câu hỏi vở bài tập trên web" | E2E | P3 | ✅ |
| E2E-ST-04b | Khóa vở bài tập | Bài A1-B2 chưa có câu | Mở trang luyện tập | — | Thẻ "Luyện vở bài tập" bị khóa, báo bài chưa có câu, không có link | E2E | P2 | ✅ |
| E2E-ST-05 | Vở bài tập: làm đúng | 6 câu đủ dạng (chọn 1, chọn nhiều, sắp xếp, nối, điền, tự luận) | Luyện tập → Luyện vở bài tập → trả lời đủ → Nộp bài → Xem lời giải câu 1 | Điền "  Bàn Phím " | Nộp bài khóa tới khi đủ 6/6; "Đúng 6" (câu tự luận do Tí Bot chấm 9/10); hiện "Tí Bot chấm" và lời nhận xét; lời giải hiện; đã nộp thì không sửa được; gửi đúng thứ tự sắp xếp và cặp nối | E2E | P1 | ✅ |
| E2E-ST-05b | Tí Bot chưa chấm được | ai-grade trả lỗi lần đầu | Nộp bài → Nhờ Tí Bot chấm lại → tải lại trang | — | Báo "Đã lưu bài làm. Tí Bot chưa chấm được câu này."; chấm lại thì có điểm; tải lại không chấm lần nữa | E2E | P1 | ✅ |
| E2E-ST-06 | Vở bài tập: làm sai + F5 | — | Câu 1 chọn sai → Nộp → tải lại trang | — | "Đúng 5"; câu 1 "Chưa đúng"; F5 vẫn "Đã nộp bài", giữ đáp án đã chọn | E2E | P1 | ✅ |
| E2E-ST-07 | Vở bài tập: lỗi 500 | submit trả 500 | Nộp → Kiểm tra lại bài đã gửi | — | Báo lỗi; bài làm còn nguyên; Nộp bài bị khóa; kiểm tra lại thì nộp xong | E2E | P1 | ✅ |
| E2E-ST-08 | Vở bài tập: mất mạng | submit bị ngắt kết nối | Nộp → Kiểm tra lại bài đã gửi | — | Không nộp trùng; gửi lại cùng event_id | E2E | P1 | ✅ |
| E2E-ST-09 | Bài đã học | — | Nộp đủ vở bài tập → mở trang chủ đề | — | "Đã học 1/2 bài", bài có nhãn "✓ Đã học" | E2E | P2 | ✅ |
| E2E-ST-10 | Luyện tập trọn bài | Bài có câu đã duyệt | Học bài → Em sẵn sàng → Bắt đầu → câu 1 sai 2 lần rồi đúng → câu 2 → câu 3 sắp xếp → kết quả → Xem tiến độ | — | Chưa mở gợi ý nào; sai lần 1 mở mức 1, sai lần 2 mở mức 2, mức 3 vẫn khóa; đúng hiện đáp án + giải thích; kết quả 3 câu / đúng ngay 2 / thử lại 1 / 5 lượt / 67% "Làm tốt lắm!" | E2E | P1 | ✅ |
| E2E-ST-10b | Luyện tập khi máy chủ chậm | Mỗi thao tác lưu lên máy chủ chậm 1,5 giây | Chọn sai → bấm lại đúng lựa chọn đó → chọn đáp án đúng | — | Dưới 0,5 giây đã hiện "Chưa đúng" + gợi ý mức 1 (trang tự chấm bằng mã băm đáp án, không có dòng "đang chấm"); bấm lại lựa chọn vừa sai không tính thêm lần sai; chọn đúng hiện "Chính xác!" ngay; máy chủ nhận đủ 2 lần nộp theo thứ tự rồi hiện lời giải thích | E2E | P1 | ✅ |
| E2E-ST-10c | Luyện tập: hàng số câu 1–8 | Bài có câu đã duyệt | Chưa trả lời bấm "Câu tiếp theo" → câu 2 làm sai → bấm số 3 → bấm số 1 làm đúng → "Câu tiếp theo" | — | Sang câu khác được khi chưa xong; ô số đổi màu/nhãn "chưa làm" → "đang làm" → "đã đúng"; "Câu tiếp theo" nhảy tới câu chưa xong kế tiếp; quay lại câu 2 vẫn còn gợi ý mức 1; "Đã xong 1/3 câu"; 4 lần `go_to` | E2E | P1 | ✅ |
| E2E-ST-10e | Luyện tập: chuyển câu khi máy chủ chậm | Làm đúng câu 1; máy chủ chậm 1,5 giây | Bấm "Câu tiếp theo" | — | Hiện "Đang mở câu 2…" suốt lúc chờ, không hiện lại câu 1 và nút "Câu tiếp theo"; mở câu 2 với đúng 1 lần `go_to` | E2E | P1 | ✅ |
| E2E-ST-10d | Luyện tập: nộp bài sớm | Làm đúng câu 1, còn 2 câu | Bấm "Nộp bài" → "Làm tiếp" → bấm lại "Nộp bài" → "Nộp bài" | — | Hộp hỏi "Em còn 2 câu chưa làm xong"; Làm tiếp thì ở lại, chưa gửi gì; Nộp bài gửi `finish_practice` một lần, sang trang kết quả: "Đã hoàn thành 1/3 câu", "Chưa làm xong 2 câu", tỉ lệ 33% (câu chưa xong tính là chưa đạt) | E2E | P1 | ✅ |
| E2E-ST-11 | Luyện tập dở dang | Làm xong câu 1 rồi rời đi | Mở /progress → bấm phiên luyện tập | — | "1/3 câu", nhãn "Đang học"; mở lại đúng câu đang làm, đi tiếp được câu 2 | E2E | P1 | ✅ |
| E2E-ST-12 | Luyện tập: lỗi khi nộp | events trả 500 một lần | Chọn đáp án → Thử lại | — | Trang vẫn hiện "Chính xác!" ngay; báo lỗi lưu; Thử lại gửi lại đáp án đã chọn, máy chủ lưu xong thì hiện lời giải thích | E2E | P2 | ✅ |
| E2E-ST-13 | Kết quả không có phiên | — | Mở /practice/result trực tiếp → Học bài tiếp theo | — | "Chưa có kết quả luyện tập"; về trang chủ đề | E2E | P3 | ✅ |
| UT (có sẵn) | LessonKnowledge, WorkbookPractice, exerciseForm, lessonSections | — | — | — | Xem các file trong `tests/frontend/unit` | Component | P1 | ✅ |

## 6. Gia sư AI (/ai-tutor)

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| E2E-AI-01 | Mở trang | Học sinh "Bé Na" | Mở /ai-tutor | — | "Chào Na!…", có câu gợi ý, lịch sử trống | E2E | P1 | ✅ |
| E2E-AI-02 | Gửi câu hỏi | — | Gõ và gửi | — | Hiện câu hỏi và trả lời; lần đầu gửi kèm lớp 3 (`set_context`) | E2E | P1 | ✅ |
| E2E-AI-03 | Câu gợi ý | Vừa mở trang | Bấm "Internet là gì?" ngay khi nút bật | — | Gửi đúng câu đó | E2E | P2 | ✅ |
| UT-TS-01 | Không khởi tạo lại phiên | Phiên vừa tạo | URL nhận `session_id` của chính phiên đó → gửi tin | — | Không gọi lại API phiên; `act()` gửi được | Unit | P2 | ✅ |
| UT-TS-02 | Thử lại | Phiên đã mở | Gọi `retry()` | — | Vẫn tải lại phiên từ máy chủ | Unit | P2 | ✅ |
| UT-TS-03, 04 | Phiên luyện tập cũ không dùng được | Phiên cũ trên URL | Tải phiên trả 409 `practice_outdated` / `data_revision_conflict`; hoặc lỗi mạng | — | 409: tự tạo phiên luyện tập mới (mã phiên khách mới), không báo lỗi; lỗi khác: báo lỗi, không tạo phiên | Unit | P1 | ✅ (3 test) |
| UT-IC-01…09 | Chấm ngay trên trang (`lib/instantCheck.ts`) | — | Mã băm tham chiếu tính bằng `domain.answer_digest()` | 5 dạng câu; cặp nối đảo thứ tự; chữ thừa khoảng trắng / hoa thường / tổ hợp | Băm giống hệt backend; đáp án khác hoặc câu khác ra mã khác | Unit | P1 | ✅ (9 test) |
| E2E-AI-04 | Lịch sử + F5 | — | Gửi → F5 | — | Cuộc trò chuyện có trong lịch sử, tên theo câu đầu; F5 vẫn còn tin nhắn | E2E | P1 | ✅ |
| E2E-AI-05 | Cuộc trò chuyện mới | Đã có 1 cuộc | Bấm "Cuộc trò chuyện mới" → mở lại cuộc cũ | — | Khung trống; mở lại thấy tin cũ | E2E | P2 | ✅ |
| E2E-AI-06 | Lỗi máy chủ | `/events` trả 500 | Gửi câu hỏi | — | "Dịch vụ tạm thời không khả dụng…", có nút Thử lại | E2E | P1 | ✅ |
| E2E-AI-07 | Ô nhập rỗng | — | Bấm Gửi khi trống | — | Không gửi request | E2E | P3 | ✅ |
| UT-CH-01 | Khung chat ẩn thao tác backend | Phiên học bài có "Thao tác: ready_for_practice" + "Backend đã xử lý thao tác." | Mở khung chat (Tìm hiểu thêm với gia sư) | — | Không hiện "Em sẵn sàng làm bài" và "Backend đã xử lý thao tác."; hiện lời chào | Component | P1 | ✅ |
| UT-CH-02 | Vẫn hiện hội thoại thật | Có set_context + một câu hỏi/trả lời | Mở khung chat | — | Hiện câu hỏi và câu trả lời; ẩn thao tác đặt ngữ cảnh | Component | P1 | ✅ |
| UT-CH-03 | Đọc to | Câu trả lời thật rồi tới thao tác ẩn | Bấm nút loa | — | Đọc câu trả lời thật gần nhất, không đọc "Backend đã xử lý thao tác." | Component | P2 | ✅ |
| UT-CH-04 | Nguồn SGK | Câu trả lời dùng 3 đoạn cùng một sách (trang 12, 10, 12–13) | Mở khung chat | — | Dưới câu trả lời có "Nguồn: SGK Tin học 3 Cánh Diều, trang 10, 12–13" | Component | P1 | ✅ |
| UT-CH-05 | Không có nguồn | Câu trả lời không dùng SGK, hoặc tin nhắn cũ | Mở khung chat | — | Không có dòng "Nguồn" | Component | P2 | ✅ |
| E2E-SM-01 | Lịch sử dài | 22 cuộc trò chuyện | Mở /ai-tutor → Xem thêm | — | Hiện 20 cuộc mới nhất; Xem thêm tải cuộc cũ, hết thì ẩn nút | E2E | P2 | ✅ |
| E2E-SM-02 | Mở cuộc cũ | 1 cuộc có tin nhắn | Bấm cuộc trong lịch sử | — | Hiện đúng tin nhắn cũ | E2E | P2 | ✅ |
| E2E-SM-02b | Mở cuộc cũ, F5 khi máy chủ chậm | Đã đăng nhập | Bấm cuộc cũ; F5 khi `/auth/me` chưa trả lời | — | Mở cuộc cũ không tải lại trang; F5 vẫn hiện trò chuyện ngay, không kẹt "Đang kiểm tra đăng nhập…" | E2E | P1 | ✅ |
| E2E-SM-03 | Lỗi tải lịch sử | /week6/sessions trả 500 | Mở trang → chờ ổn định → Thử lại | — | Vẫn mở cuộc trò chuyện mới, gõ hỏi được; báo lỗi trong khung lịch sử; Thử lại tải được | E2E | P2 | ✅ |
| E2E-SM-04 | Theo lớp đã chọn | — | Hồ sơ chọn Lớp 5 → hỏi gia sư | — | set_context gửi lớp 5 | E2E | P2 | ✅ |
| E2E-SM-04b | Mở cuộc gần nhất | 2 cuộc đã hỏi (cũ hơn, gần nhất) | Mở /ai-tutor; mở tab mới, đăng nhập lại, mở /ai-tutor | — | Cả 2 tab hiện tin nhắn cuộc gần nhất, URL đúng `session_id`, mục đó được đánh dấu; không tạo cuộc mới | E2E | P1 | ✅ |
| E2E-SM-04c | Về cuộc gần nhất từ menu | 2 cuộc đã hỏi | Mở cuộc cũ → bấm menu "Gia sư của em" | — | Hiện cuộc gần nhất, không còn tin nhắn cuộc cũ | E2E | P2 | ✅ |
| E2E-SM-04d | Cuộc mới bỏ dở | 1 cuộc đã hỏi | "Cuộc trò chuyện mới" → sang Tiến độ → menu "Gia sư của em" | — | Cuộc mới là khung trống; mở lại vào cuộc đã hỏi; lịch sử chỉ 1 mục | E2E | P2 | ✅ |
| E2E-SM-04e | Đổi tên cuộc trò chuyện | 1 cuộc "Tên cũ" | Đổi tên → Hủy; Đổi tên → Esc; tên trống; Lưu "  Ôn tập bàn phím  " → F5 | — | Hủy/Esc không gửi; tên trống không Lưu được; lưu tên đã bỏ khoảng trắng, còn sau F5; tin nhắn không đổi | E2E | P1 | ✅ |
| E2E-SM-04f | Đổi tên lỗi máy chủ | PATCH tên trả 500 | Đổi tên → Lưu → hết lỗi → Lưu | — | Báo lỗi, giữ ô nhập và tên đang gõ; lần sau lưu được | E2E | P2 | ✅ |
| UT (có sẵn) | api.stream, MarkdownMessage | — | — | — | Stream và hiển thị markdown | Unit | P2 | ✅ |

## 7. Tiến độ, ôn tập, hồ sơ

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| E2E-LN-08 | Tiến độ rỗng | Chưa làm bài | Mở /progress | — | "Chưa có câu luyện tập nào" | E2E | P2 | ✅ |
| E2E-LN-09 | Ôn luyện | — | Mở /review | — | Không có thông báo lỗi | E2E | P3 | ✅ |
| E2E-LN-10 | Đổi lớp | /profile | Chọn Lớp 5 → "Bài học của em" | — | Về /lessons/5; gửi `PATCH /profile` | E2E | P2 | ✅ |
| E2E-LN-11 | Đổi tên | /profile | Sửa tên → Lưu | "Na Siêu Nhân" | Tên mới hiện trên thanh tiêu đề | E2E | P3 | ✅ |
| E2E-SM-05 | Ôn luyện trống | Chưa làm bài | Mở /review → Chọn bài để học | — | "Em chưa luyện tập bài nào"; về /lessons/3 | E2E | P2 | ✅ |
| E2E-SM-06 | Ôn luyện: VBT sai | VBT sai 1 câu | Mở /review → 📒 Vở bài tập | — | Thẻ "Còn 1 câu vở bài tập làm sai", "4/5 câu"; mở đúng vở bài tập | E2E | P1 | ✅ |
| E2E-SM-07 | Ôn luyện: bỏ dở | Luyện tập xong 1/3 câu | Mở /review → Luyện lại | — | "Chưa làm xong bài luyện tập"; mở trang luyện tập | E2E | P1 | ✅ |
| E2E-SM-08 | Ôn luyện: xem đáp án / bài vững | 1 bài xem đáp án, 1 bài làm tốt | Mở /review | — | "Phải xem đáp án 1 câu"; bài kia ở "Bài em đã vững" | E2E | P2 | ✅ |
| E2E-SM-09 | Ôn luyện: tất cả tốt | Luyện tập + VBT đều đúng | Mở /review | — | Lời khen "Tuyệt vời!…"; có mục bài đã vững | E2E | P3 | ✅ |
| E2E-SM-10 | Kiến thức còn yếu | Điểm yếu lớp 3 và lớp 4 | Mở /review → Luyện câu gợi ý | — | Chỉ hiện điểm yếu lớp 3: "Cần ôn lại", 1/4 lần đúng, 25%; mở vở bài tập của bài | E2E | P1 | ✅ |
| E2E-SM-11 | Ôn luyện: thiếu dữ liệu | /workbook/progress lỗi | Mở /review | — | Trang vẫn mở, báo "Một phần kết quả… chưa tải được" | E2E | P2 | ✅ |
| E2E-SM-12 | Ôn luyện: lỗi tải | /learning-sessions lỗi | Mở /review → Thử lại | — | Báo lỗi; Thử lại thành công | E2E | P2 | ✅ |
| E2E-SM-13 | Tiến độ: số liệu | Luyện tập 3/3 + VBT sai 1 | Mở /progress | — | 9 câu đã luyện, 88% đúng, 1/3 bài, 1 bài luyện xong; bảng kết quả đúng từng dòng | E2E | P1 | ✅ |
| E2E-SM-14 | Tiến độ: hoạt động gần đây | 1 phiên luyện tập xong, 1 cuộc chat | Bấm từng mục | — | "3/3 câu · Hoàn thành" → trang kết quả; cuộc chat → /ai-tutor đúng phiên | E2E | P2 | ✅ |
| E2E-SM-15 | Chuỗi ngày học | Có học hôm nay | Mở /progress | — | Chuỗi ngày học = 1 | E2E | P3 | ✅ |
| E2E-SM-16 | Tiến độ: lỗi tải | /learning-sessions lỗi | Mở /progress → Thử lại | — | Báo lỗi; Thử lại hiện số liệu | E2E | P2 | ✅ |
| E2E-SM-16b | Tiến độ: cuộc trò chuyện chưa hỏi | Mở Gia sư 2 lần không hỏi | Mở /progress; hỏi 1 câu → mở lại /progress | — | "Phiên học" = 0, sau khi hỏi = 1 | E2E | P1 | ✅ |
| E2E-SM-17 | Hồ sơ: thông tin | — | Mở /profile | — | Tên, "Học sinh", Lớp 3 (được chọn), email, ngày tham gia hôm nay | E2E | P2 | ✅ |
| E2E-SM-18 | Hồ sơ: tên trống | — | Sửa tên → để trống → Lưu → Hủy | — | "Em nhập tên nhé."; Hủy giữ tên cũ | E2E | P2 | ✅ |
| E2E-SM-19 | Hồ sơ: lưu tên lỗi | PATCH /profile 500 | Sửa tên → Lưu | "Na Nhí Nhảnh" | Báo "Đã lưu tên trên máy này (chưa lưu được lên máy chủ)."; tên mới hiện, tên gốc ghi "(gốc)" | E2E | P2 | ✅ |
| E2E-SM-20 | Hồ sơ: đổi MK sai | — | Nhập lại không khớp; MK mới trùng MK cũ | — | Báo đúng 2 lỗi; không gửi request | E2E | P2 | ✅ |
| E2E-SM-21 | Hồ sơ: thành tích | VBT đã nộp, có học hôm nay | Mở /profile | — | Câu đã luyện 6, bài đã học 1, chuỗi 1 ngày | E2E | P3 | ✅ |
| E2E-SM-22 | Hồ sơ: đổi lớp | — | Chọn Lớp 4 → mở /review | — | "Tin học lớp 4"; Chọn bài để học → /lessons/4 | E2E | P2 | ✅ |
| UT (có sẵn) | progress, review, profileSync, useSavedGrade | — | — | — | Tính tiến độ, ôn tập, đồng bộ lớp | Unit | P2 | ✅ |

## 8. Quản trị

E2E-AD-06 (admin bị hạ quyền) nằm ở mục 3. Phân quyền.

### Chung (`admin.mjs`)

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| E2E-AD-01 | Admin đăng nhập | Tài khoản admin | Đăng nhập | — | Vào /admin, "Xin chào, Cô Quản Trị!", không hỏi lớp | E2E | P1 | ✅ |
| E2E-AD-02 | Tổng quan | — | Mở /admin | — | Có số liệu; gọi topics/lessons/students; không lỗi | E2E | P2 | ✅ |
| E2E-AD-02b | Tổng quan: học sinh chưa chọn lớp | 3 học sinh: lớp 3, lớp 5, chưa chọn lớp | Mở /admin | — | Có dòng "Chưa chọn lớp" (— — 1); "Tổng cộng" học sinh = ô "học sinh" = 3 | E2E | P2 | ✅ |
| E2E-AD-02c | Tổng quan: mọi em đã chọn lớp | 1 học sinh lớp 4 | Mở /admin | — | Không có dòng "Chưa chọn lớp"; "Tổng cộng" học sinh = 1 | E2E | P2 | ✅ |
| E2E-AD-07 | Admin đăng xuất | Admin | Bấm Đăng xuất ở thanh bên | — | Về /login | E2E | P1 | ✅ |
| E2E-AD-08 | Menu quản trị | Admin | Bấm lần lượt Chủ đề / Câu hỏi / Học sinh / Tổng quan | — | Đúng URL và tiêu đề từng trang | E2E | P2 | ✅ |

### 8a. Học sinh (`admin.mjs`)

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| E2E-AD-03 | Học sinh | 2 học sinh | Mở /admin/students → tìm "Thu Hà" | — | Lọc đúng | E2E | P2 | ✅ |
| E2E-AD-09 | Lọc / sắp xếp học sinh | 3 HS: lớp 3, lớp 4 (đã khóa, học 5 bài), chưa chọn lớp | Lọc Lớp 4, Chưa chọn lớp, Đã khóa → Xóa bộ lọc → sắp theo "Học nhiều bài nhất" | — | Số "Hiển thị x / 3" đúng; HS học nhiều nhất lên đầu | E2E | P2 | ✅ |
| E2E-AD-10 | Mục "Chưa bắt đầu học" | 1 HS chưa học bài nào | Bấm tên HS trong mục | — | Mở hộp chi tiết của HS đó | E2E | P3 | ✅ |
| E2E-AD-11 | Không còn ghi chú giáo viên | 1 HS | Mở chi tiết học sinh | — | Không có ô "Ghi chú của giáo viên", nút "Lưu ghi chú"; thẻ học sinh không hiện ghi chú | E2E | P3 | ✅ |
| E2E-AD-12 | Khóa / mở khóa tài khoản | 1 HS | Khóa (Hủy rồi Đồng ý) → đăng xuất → HS đăng nhập → mở khóa → đăng nhập lại | — | Hủy thì không gửi; khóa xong có 🔒; HS bị từ chối đăng nhập; mở khóa thì vào được | E2E | P1 | ✅ |
| E2E-AD-13 | Đặt lại mật khẩu | 1 HS | Nhập 3 ký tự → Đặt; nhập mật khẩu 11 ký tự → Đặt → HS đăng nhập bằng mật khẩu cũ rồi mới | abc / MatKhauMoi9 | Dưới 8 ký tự trình duyệt chặn, không gửi; mật khẩu cũ bị từ chối, mật khẩu mới vào được | E2E | P1 | ✅ |
| E2E-AD-14 | Lỗi tải danh sách HS | API trả 500 | Mở /admin/students → Thử lại | — | Báo lỗi; Thử lại hiện danh sách | E2E | P2 | ✅ |
| E2E-AD-15 | Lỗi khi khóa tài khoản | PATCH trả 500 | Khóa tài khoản | — | Báo lỗi trong hộp chi tiết; vẫn ở trạng thái chưa khóa | E2E | P2 | ✅ |

### 8b. Chủ đề và bài học (`admin-content.mjs`; AD-04 ở `admin.mjs`)

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| E2E-AD-04 | Chủ đề | — | /admin/lessons → Lớp 3 → tìm "Giải quyết" | — | Lọc đúng chủ đề | E2E | P2 | ✅ |
| E2E-AC-01 | Chọn lớp | Admin | /admin/lessons → Xem chủ đề Lớp 3 | — | "3 chủ đề · 4 bài học", đủ chủ đề 2 bộ sách | E2E | P2 | ✅ |
| E2E-AC-02 | Lọc bộ sách | — | Bấm Kết nối tri thức → Tất cả bộ sách | — | Chỉ hiện chủ đề KNTT, rồi hiện lại đủ | E2E | P3 | ✅ |
| E2E-AC-03 | Thêm chủ đề | Lớp 3 | + Thêm chủ đề → tên, bộ sách → xem mã và thứ tự tự điền → Lưu | Đạo đức số / KNTT | Mã tự điền "G", thứ tự "3"; thẻ mới hiện ngay; POST đúng textbook_edition_id | E2E | P1 | ✅ |
| E2E-AC-04 | Thêm chủ đề: mã sai | — | Nhập mã có dấu cách, ký tự lạ | A 3! | Báo "Mã chủ đề chỉ gồm…"; không gửi request | E2E | P2 | ✅ |
| E2E-AC-05 | Thêm chủ đề: mã trùng | — | Nhập mã A1 (đã có) → Lưu → Dùng mã tự động | A1 | Báo ngay "Mã này đã dùng cho …"; Lưu thì báo trong form, không gửi request; nút Dùng mã tự động điền mã chưa dùng | E2E | P2 | ✅ |
| E2E-AC-06 | Sửa chủ đề | — | Sửa → đổi tên → Lưu | — | Không có ô mã / bộ sách; tên mới hiện; PATCH đúng body | E2E | P1 | ✅ |
| E2E-AC-07 | Ẩn chủ đề: hủy | — | Ẩn → Hủy ở hộp xác nhận | — | Không gửi DELETE, thẻ giữ nguyên | E2E | P2 | ✅ |
| E2E-AC-08 | Ẩn / khôi phục chủ đề | — | Ẩn → kiểm tra danh mục HS → Hiện cả mục đã ẩn → Khôi phục | — | Bài của chủ đề biến khỏi danh mục HS; nhãn "Đã ẩn"; khôi phục thì HS thấy lại | E2E | P1 | ✅ |
| E2E-AC-09 | Lỗi tải chủ đề | API trả 500 | Mở lớp 3 → Thử lại | — | Báo lỗi; Thử lại hiện danh sách | E2E | P2 | ✅ |
| E2E-AC-10 | Danh sách bài học | — | Xem bài học → tìm "thành phần" → ← Danh sách chủ đề | — | Lọc đúng; quay lại được | E2E | P2 | ✅ |
| E2E-AC-11 | Thêm bài học | Chủ đề A1 | + Thêm bài học → xem mã tự điền → tên, nội dung Markdown → Lưu | A1-B3 (tự điền), thứ tự 3 | Bài hiện kèm tóm tắt nội dung; POST đúng body; HS thấy bài mới | E2E | P1 | ✅ |
| E2E-AC-12 | Thêm bài: mã sai / trùng | — | Mã "A1 B9" rồi "f1-b1" (mã của chủ đề khác) | — | Báo lỗi định dạng (không gửi); mã trùng trong cả bộ sách (không phân biệt hoa thường) báo "Mã bài … đã dùng cho bài …" | E2E | P2 | ✅ |
| E2E-AC-13 | Tài liệu tham khảo | — | Nhập mã A1-B1 → Chèn đoạn trích | — | Nội dung có tiêu đề đoạn và "> Nguồn: SGK, tr. 4–5" | E2E | P2 | ✅ |
| E2E-AC-14 | Đóng form đang soạn | — | Gõ tên → Hủy (từ chối) → Đóng (đồng ý) | — | Hỏi "Bỏ các thay đổi chưa lưu?"; từ chối giữ form, đồng ý thì đóng | E2E | P2 | ✅ |
| E2E-AC-15 | Sửa bài + ảnh bìa | — | Sửa → đổi tên → tải ảnh PNG → Lưu | bia.png | Ô mã bị khóa; có ảnh xem trước; PATCH có cover_image_path | E2E | P1 | ✅ |
| E2E-AC-16 | Ảnh bìa sai định dạng | — | Chọn file GIF | bia.gif | Báo "Ảnh phải là PNG, JPG hoặc WEBP."; không tải lên | E2E | P2 | ✅ |
| E2E-AC-17 | Xem bài | Bài có content_md | Xem → Sửa bài học | — | Hiện nội dung đã soạn, "chưa gắn đơn vị kiến thức"; nút Sửa mở form | E2E | P2 | ✅ |
| E2E-AC-18 | Ẩn / khôi phục bài | — | Ẩn → Hiện cả bài đã ẩn → Khôi phục | — | Bài biến khỏi danh mục HS rồi xuất hiện lại; PATCH is_active=true | E2E | P1 | ✅ |
| E2E-AC-19 | Lỗi lưu bài | POST trả 500 | Lưu bài mới | — | Lỗi hiện trong form; dữ liệu đã nhập còn nguyên | E2E | P2 | ✅ |
| E2E-AC-20 | Đổi thứ tự bằng ↑ ↓ | Lớp 3 | Bấm ↓ ở chủ đề đầu, ↑ ở bài thứ hai | — | Chủ đề và bài đổi chỗ, số thứ tự `#N` cập nhật; nút ở đầu / cuối bị khóa; gọi `POST …/move` | E2E | P1 | ✅ |

### 8c. Câu hỏi luyện tập và Vở bài tập (`admin-questions.mjs`; AD-05 ở `admin.mjs`)

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| E2E-AD-05 | Câu hỏi | — | Mở /admin/questions | — | Hiện "Quản lý câu hỏi", không lỗi JS | E2E | P3 | ✅ |
| E2E-AQ-01 | Điều hướng câu hỏi | Admin | Lớp 3 → Máy tính và em → Bài 1 | — | Hiện 2 loại: luyện tập / Vở bài tập; URL có lesson | E2E | P2 | ✅ |
| E2E-AQ-02 | Danh sách luyện tập | 2 câu (nháp, đã duyệt) | Mở Câu hỏi luyện tập | — | Nhãn Bản nháp / Đã duyệt; Câu hỏi = 2, Đã duyệt = 1, Học sinh luyện với Tí Bot = Chưa mở; tiến độ Thông hiểu 1/3, báo cần thêm câu từng mức | E2E | P2 | ✅ |
| E2E-AQ-03 | Thêm trắc nghiệm + duyệt | — | Mức độ, kiến thức, đề, 3 lựa chọn, đáp án B, giải thích, 3 gợi ý → Lưu → Duyệt | — | POST đúng options/answer_key; PUT 3 gợi ý; Bản nháp → Đã duyệt; "Luyện được" tăng lên 2 | E2E | P1 | ✅ |
| E2E-AQ-04 | Dạng Đúng / Sai | — | Chọn ❌ Sai → Lưu | — | answer_key boolean false | E2E | P1 | ✅ |
| E2E-AQ-05 | Dạng Điền đáp án | — | Nhập đáp án | Bàn phím | answer_key short_text | E2E | P1 | ✅ |
| E2E-AQ-06 | Dạng Sắp xếp thứ tự | — | Nhập 3 bước | — | answer_key ordering S1,S2,S3 | E2E | P1 | ✅ |
| E2E-AQ-07 | Dạng Nối cặp | — | Nhập 2 cặp | — | answer_key matching L1-R1, L2-R2 | E2E | P1 | ✅ |
| E2E-AQ-08 | Dạng Kéo thả | — | Nhập 2 thẻ | — | answer_key ordering | E2E | P2 | ✅ |
| E2E-AQ-09 | Dạng Tình huống | — | Nhập 2 lựa chọn | — | answer_key single_choice A | E2E | P2 | ✅ |
| E2E-AQ-10 | Dạng Chọn hình | — | Tải ảnh cho lựa chọn A, nhập emoji cho B | chuot.png | Có ảnh xem trước; image_options có link ảnh và emoji | E2E | P2 | ✅ |
| E2E-AQ-11 | Kiểm tra form câu hỏi | — | Lưu khi thiếu đề / 1 lựa chọn / 1 gợi ý | — | Báo đúng 3 lỗi; không gửi request | E2E | P1 | ✅ |
| E2E-AQ-12 | Duyệt câu thiếu gợi ý | Câu nháp chưa có gợi ý | Bấm Duyệt | — | Báo "Câu hỏi cần đủ ba gợi ý."; vẫn Bản nháp | E2E | P1 | ✅ |
| E2E-AQ-13 | Sửa câu đã duyệt | — | Sửa → đổi đề → Lưu | — | Không đổi được dạng câu; đáp án cũ được nạp; về Bản nháp; PATCH không có question_type | E2E | P1 | ✅ |
| E2E-AQ-13b | Sửa câu: gợi ý đã lưu | Câu có 3 gợi ý g1, g2, g3 | Sửa → đổi đề → Lưu | — | 3 ô gợi ý điền sẵn g1, g2, g3; không đổi gợi ý thì không gọi PUT /hints | E2E | P1 | ✅ |
| E2E-AQ-14 | Xem câu | — | Bấm Xem | — | Đánh dấu đáp án đúng; có giải thích | E2E | P3 | ✅ |
| E2E-AQ-15 | Lọc / tìm câu | — | Lọc Đúng / Sai; tìm "gõ chữ" | — | Lọc đúng | E2E | P3 | ✅ |
| E2E-AQ-16 | Xóa câu | — | Xóa → Hủy, rồi Xóa → Đồng ý | — | Hủy không gửi; đồng ý thì câu biến mất, số câu còn 1 | E2E | P1 | ✅ |
| E2E-AQ-17 | Danh sách Vở bài tập | 1 câu nguồn | Mở Câu hỏi Vở bài tập | — | Nhãn "Dữ liệu nguồn", "Chấm tự động" | E2E | P2 | ✅ |
| E2E-AQ-18 | Thêm câu Vở bài tập | — | Không có ô kiến thức / gợi ý; lưu thiếu giải thích, rồi đủ | — | Báo thiếu giải thích; lưu qua /admin/workbook/questions; nhãn "Admin biên soạn" | E2E | P1 | ✅ |
| E2E-AQ-19 | Sửa câu VBT do admin tạo | — | Tạo câu Điền đáp án → Sửa đáp án | — | Form nạp đáp án cũ; PATCH /admin/workbook/questions/:id đúng | E2E | P1 | ✅ |
| E2E-AQ-20 | Sửa câu nguồn | — | Sửa đề, sửa lựa chọn b, chọn b là đáp án → Lưu thay đổi | — | PATCH source-questions có đề mới, rule.answer=[b] | E2E | P1 | ✅ |
| E2E-AQ-21 | Xem câu nguồn | — | Xem → Sửa nội dung | — | Hiện nguồn; mở form sửa | E2E | P3 | ✅ |
| E2E-AQ-22 | Gắn kiến thức câu VBT | — | Chọn kiến thức → chọn "Chưa gắn" | ku-2 | PUT knowledge rồi DELETE knowledge | E2E | P2 | ✅ |
| E2E-AQ-23 | Xóa câu nguồn | — | Xóa → Đồng ý | — | Câu biến mất; gọi DELETE source-questions | E2E | P2 | ✅ |
| E2E-AQ-24 | Lỗi lưu câu | POST trả 500 | Lưu câu Đúng / Sai | — | Lỗi trong form; dữ liệu còn nguyên | E2E | P2 | ✅ |
| UT (có sẵn) | QuestionManager | — | — | — | Form câu hỏi | Component | P2 | ✅ |

## 9. Chuyển hướng, 404

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| E2E-GD-07 | URL cũ | Học sinh | Mở `/lessons/computer-parts?lesson_id=…` (+ `/exercises`, không id) | — | → /learn/:id, /learn/:id/practice, /lessons/3 | E2E | P2 | ✅ |
| E2E-GD-08 | Alias admin | Admin | /students, /admin/grades | — | → /admin/students, /admin | E2E | P3 | ✅ |
| E2E-GD-09 | 404 | Học sinh | Mở đường dẫn lạ → "Về trang học tập" | — | Trang 404 → /lessons/3 | E2E | P2 | ✅ |
| E2E-GD-10 | Lớp sai | — | Mở /lessons/9 | — | → / | E2E | P3 | ✅ |

## 10. Responsive và lỗi console

| ID | Chức năng | Tiền điều kiện | Các bước | Dữ liệu | Kết quả mong đợi | Loại | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|---|---|---|
| E2E-GD-11-desktop | Không cuộn ngang | 1280px | Mở 8 trang chính | — | `scrollWidth ≤ innerWidth` | E2E | P2 | ✅ |
| E2E-GD-11-mobile | Không cuộn ngang | 375px | Mở 8 trang chính | — | `scrollWidth ≤ innerWidth` | E2E | P1 | ✅ |
| E2E-GD-12 | Menu mobile | 375px | Mở menu tài khoản | — | Có Bài học / Gia sư / Tiến độ / Ôn luyện | E2E | P2 | ✅ |
| (mọi E2E) | Lỗi JavaScript | — | Ghi `pageerror` suốt mỗi case | — | Không có lỗi; có lỗi thì case fail | E2E | P1 | ✅ |
