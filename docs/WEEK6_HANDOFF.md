# Bàn giao Backend Tuần 6 — Practice A1–B1

Ngày 15/11/2026, Asia/Bangkok. Nhánh `recovery/week6-backend`.
HEAD nền: `b4ab6db9b3b83a4361dd6b1c16abedb1dd80777a`.

**Kết luận: PASS trong phạm vi backend local — 364/364 offline, 13/13 PostgreSQL;
0 failure, 0 error, 0 skipped.** Không có blocker trong phạm vi này.
Đối chiếu cuối: [verification.json](week6/acceptance-20261115/verification.json).
Không commit/push/merge hoặc tích hợp Frontend.
Bằng chứng được gắn với HEAD nền **và working tree**, vì các sửa đổi bàn giao
chưa commit. [Manifest](week6/acceptance-20261115/manifest.json) lưu SHA-256
từng file source/test/migration, fingerprint tổng và thời gian chạy UTC.

## Phạm vi nghiệm thu

Chỉ Practice A1–B1, Tin học lớp 3 Cánh Diều, lesson UUID
`91ebfa59-e661-5c7f-90db-696b8e6a781b`: 8 bài, 24 hint, plan 3/3/2,
policy `approved_a1b1_D01_D02_v1`. Giữ nguyên artifact nội dung đã duyệt.
Kế thừa B1–B7 và chạy regression; không làm lại các tầng đó, không mở rộng
bài học, không sửa frontend hoặc bật cờ triển khai.

## Ma trận PASS/FAIL/BLOCKER

| Hạng mục | Bằng chứng | Kết quả |
|---|---|---|
| Đúng 8 bài/24 hint, thứ tự và plan 3/3/2 | SQL đối chiếu từng ID/nội dung/review_status; tạo lại session không nhân bản catalog | PASS |
| Chấm đúng/sai cả 8 bài, retry và hoàn thành | HTTP/Auth thật, 16 attempts; reset quyền khi next; đủ 8 câu thì completed | PASS |
| D01 mở lời giải khi đúng | Kiểm tra show_answer/can_explain_solution và lời giải được duyệt | PASS |
| D02 và reveal tường minh | Cả hai thứ tự nhận H3; tối thiểu 3 attempts và sai sau H3; chưa reveal không lộ lời giải | PASS |
| Hint/rephrase không gọi provider trước quyền | Giao đủ 24 hint; rephrase giữ mức hint/attempt; kiểm tra input provider fake | PASS |
| Ownership, chống lộ đáp án | Auth thật hai tài khoản, GET/POST/history/replay, 401/404/422/409; kiểm tra field riêng tư và quyền role DB | PASS |
| Lưu, replay, tranh chấp và recovery | Service mới mỗi request, replay sau completion, hai worker chỉ lưu một attempt, recovery không gọi provider lại | PASS |
| Catalog/policy bị sửa hoặc thu hồi | GET/action/replay đều bị chặn; không trả lời giải cũ qua API Tuần 6 | PASS |
| Regression Tuần 6 hiện có | B1–B7, API, curriculum, approved practice, lesson bindings; SQL double/offline | PASS |
| Tiếng Việt | 23 file runtime/catalog/tài liệu; 8 prompt/24 hint và nội dung hiển thị đã đọc; Unicode NFC | PASS |

Gemini thật, Supabase thật, UI và triển khai production không thuộc đợt kiểm thử này.

## Thay đổi thực tế

1. Sửa lỗi mất dấu ở `backend/app/tutor_mock/curriculum_context.py`, khôi phục
   nhãn `Kiến thức bổ trợ:`. Đây là thay đổi duy nhất của mã
   ứng dụng; không đổi grader, reducer, policy, catalog hoặc schema.
2. Bổ sung suite `backend/tests/week6_postgres/` để nghiệm thu qua API chính,
   Auth thật và PostgreSQL native; không override danh tính/service của ứng dụng.
3. Bổ sung runner `backend/scripts/test_week6_final.py`, JUnit có metadata và
   manifest có hash. Runner tắt dotenv, xóa cấu hình kết nối/key kế thừa trong
   process con, dùng provider fake; adapter Gemini trong regression dùng SDK giả.
4. Sửa lỗi fixture phát hiện khi chạy lại: probe Unix socket có thể thấy server
   bootstrap trước lúc nó dừng. Probe mới dùng TCP của server PostgreSQL cuối,
   tránh lỗi kết nối lúc tạo role. Không sửa mã DB của ứng dụng vì lỗi này.
5. Đưa [hợp đồng API hiện hành](WEEK6_API_CONTRACT.md) và hướng dẫn chạy vào
   repository; tài liệu cũ trong `tmp/week6_planning/` là lịch sử, không phải
   hợp đồng hiện hành. Không chỉnh các hồ sơ duyệt cũ hoặc suy đoán chữ bị mất.

## Bằng chứng và chạy lại

- [JUnit regression offline](week6/acceptance-20261115/offline.xml).
- [JUnit PostgreSQL/API/Auth](week6/acceptance-20261115/postgres.xml).
- [Manifest/hash source](week6/acceptance-20261115/manifest.json).
- [Manifest offline](week6/acceptance-20261115/offline-manifest.json) và
  [manifest PostgreSQL](week6/acceptance-20261115/postgres-manifest.json).
- [Xác minh HEAD/hash/JUnit/tài liệu và dọn container](week6/acceptance-20261115/verification.json).
- [Rà soát tiếng Việt](week6/acceptance-20261115/vietnamese-audit.json).
- [Phiên bản dependencies và kiểm tra phạm vi](week6/acceptance-20261115/environment-and-scope.json).
- [Log offline](week6/acceptance-20261115/offline.log) và
  [log PostgreSQL](week6/acceptance-20261115/postgres.log).

```powershell
backend/.venv/Scripts/python.exe -B backend/scripts/test_week6_final.py --output docs/week6/acceptance-20261115
```

Cần Docker và image local `pgvector/pgvector:0.8.2-pg17` cùng dependencies Python
đã cài. [Hướng dẫn đầy đủ](../backend/tests/week6_postgres/README.md).
JUnit chứa full HEAD, source_sha256, working_tree_dirty và provider; PostgreSQL
còn ghi version/image ID, network, migrations và xác nhận container đã bị xóa.
Runner báo FAIL nếu source/HEAD đổi trong lượt chạy hoặc có test lỗi/bỏ qua.
Hai manifest riêng có cùng HEAD và source_sha256, cùng
`source_unchanged_during_run=true`; verification đối chiếu lại với file hiện tại.

Container mới mỗi lượt, `network=none`, không publish port, dữ liệu tmpfs,
tự xóa bằng `--rm`. Dùng relay loopback chuyển byte SQL, không giả lập PostgreSQL.
Áp dụng migrations 001/003/004/005 trong DB mới; tạo role frontend NOLOGIN không
có quyền đọc bảng đáp án/hint/attempt/state/event. Chỉ seed catalog lesson tối
thiểu A1–B1. Không chạy seed sản phẩm hoặc migration 002 sửa mapping F1 ngoài phạm vi.

Lượt thăm dò PostgreSQL đạt 13 ca nhưng không dùng làm bằng chứng cuối vì
runner thay đổi trong lúc chạy. Lượt sau gặp lỗi setup fixture được giữ ở
`tmp/week6_final_20261115/startup_failure/` (ignored). Bảng trên chỉ sử dụng
JUnit cuối cùng trong thư mục bàn giao.
Lượt hoàn tất trước khi tiếp tục công việc được giữ nguyên trong
`tmp/week6_final_20261115/previous_completed/`. Lượt chốt chạy lại sau khi hoàn
thiện runner xuất hai manifest riêng và tài liệu, không sửa thêm nghiệp vụ.

## Giới hạn và tiếp nhận

Nghiệm thu này xác nhận backend local với provider fake, bao gồm cạnh tranh
hai worker và đọc lại bằng service mới. Không khẳng định đã kiểm thử restart
toàn process/server, tải lớn, Gemini thực, retrieval live hoặc frontend E2E.
Suite offline và suite PostgreSQL được báo riêng; không coi SQL double là
bằng chứng PostgreSQL native.

Practice approved vẫn mặc định tắt, chỉ được bật với `APP_ENV=test` và host
PostgreSQL loopback; production chưa được bật. Lesson RAG giữ các binding đã
duyệt hiện có và gate test; không bổ sung binding/nội dung. Các giới hạn này
không phải blocker cho phạm vi nghiệm thu local đã yêu cầu.

Frontend tích hợp theo `allowed_actions`, quyền lời giải và `state_after`.
Giữ nguyên UUID/body event khi mất phản hồi; GET khôi phục state, POST replay
kích hoạt recovery. Không tự chấm hoặc tự mở reveal. Chi tiết và hình dạng
request/response/lỗi nằm trong hợp đồng API đã liên kết.
