# Kiểm thử Tuần 5 trên máy clone mới

Chạy từ gốc repository sau khi cài dependency Python của backend, dependency test
trong `backend/requirements-test.txt` và NumPy (`numpy>=1.26,<3`, cùng giới hạn
trong `backend/requirements-embedding.txt`). Unit test không cần tải model,
ONNX Runtime, tokenizer thật, Node/PGlite hoặc kết nối Database.

```powershell
python -B backend/scripts/test_week5_offline.py
```

Hai bộ test importer/runner có thể chạy riêng:

```powershell
python -B -m unittest discover -s tests/backend/modules/retrieval -p test_development_import.py -v
python -B -m unittest discover -s tests/backend/modules/retrieval -p test_retrieval_e2e_runner.py -v
```

`retrieval_unit_fixtures.py` đọc dataset và quyết định đã duyệt trong repository,
nhưng dùng vector đơn vị tổng hợp trong RAM. Test importer thay đầu vào model và
snapshot bằng fixture tạm; vẫn thực thi các điều kiện kiểm tra quyền, checksum,
xung đột, thứ tự cha–con, toàn vẹn vector và bảo toàn bản ghi cũ. Không ghi fixture
vào trust registry, không xuất payload để import và không kết nối Database.
Đây là PASS unit/offline, không phải bằng chứng model hay truy xuất ngữ nghĩa.

Test DPAPI chỉ chạy trên Windows; nền tảng khác báo SKIP có lý do. Các test khác
tự tạo thư mục tạm trong workspace, không cần thư mục `tmp` có dữ liệu từ trước.

## Kiểm tra artifact thật theo yêu cầu riêng

`tests/backend/modules/integration/retrieval/test_local_artifacts.py` nằm ngoài discovery
offline. Chỉ chạy khi đã được phép và nhận đủ artifact riêng:

- Bundle model đã xác minh trong `backend/models/`.
- Cache đánh giá đã xác minh trong `tmp/week5_semantic_eval/`.
- Snapshot gốc được quyết định chủ dự án pin SHA trong `tmp/week5_import_prep/`.

```powershell
$env:WEEK5_REAL_ARTIFACT_TESTS = '1'
python -B -m unittest discover -s tests/backend/modules/integration/retrieval -p test_local_artifacts.py -v
Remove-Item Env:WEEK5_REAL_ARTIFACT_TESTS
```

Khi bật, thiếu hoặc sai checksum phải FAIL. Khi chưa bật, test báo SKIP; không
tính SKIP thành PASS tích hợp. Bộ này chỉ kiểm tra artifact thật, không inference
hoặc kết nối Database. Các runner E2E/model/Supabase vẫn là thao tác riêng cần đủ
đầu vào và quyền; không nằm trong lệnh unit test. Không đưa model, vector, snapshot,
backup DPAPI hoặc `.env` thật vào Git để làm cho unit test chạy được.
