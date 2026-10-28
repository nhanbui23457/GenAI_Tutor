# Tuần 5 — Retrieval Core đã nhập Supabase development

Ngày 2026-10-28, project **GenAI_Tutor**, ref **ttdjkownobhnelojuvel**: đã COMMIT theo quyết định của chủ dự án, sau preflight và diễn tập ROLLBACK đạt. Đây là môi trường đồ án chưa phục vụ người dùng thật, PostgreSQL **17.11**, pgvector **0.8.2**.

## Kết quả bàn giao

| Mục | Kết quả |
|---|---|
| Catalog thêm | **2 book_series, 4 textbook_editions**; giữ nguyên CD/CD3 có sẵn |
| Binding | **10/10** nguồn–edition được ghi nhận theo phê duyệt riêng; không xác thực VBT xuất bản chính thức |
| Import | **10 source + 449 chunk + 449 vector thật**, 384 chiều, tái sử dụng artifact cũ |
| DB sau import | **3 bộ sách, 5 edition, 12 source, 463 chunk, 449 vector** |
| Dữ liệu cũ | **2 source và 14 chunk giữ nguyên toàn bộ trường**, đối chiếu trước ghi, trước commit và sau commit |
| Preflight | **PASS** trước DML, trên catalog thực đã thêm trong transaction, sau nạp hàng và sau COMMIT |
| Diễn tập | ROLLBACK khôi phục chính xác snapshot trước ghi |
| Kiểm thử thay đổi | **33/33 preflight offline, 15/15 importer offline PASS** |
| Retrieval native | **40/40** câu khớp thứ hạng offline; thêm probe S02 và tổ hợp lớp/bộ ngoài MVP đạt; **41 truy vấn pgvector thật** |
| Bất biến | **48/48 checksum Chặng 2 PASS**; không sửa dataset, mapping, vector gốc hoặc 78 cảnh báo |

Nguồn S02 vẫn `verification_status=needs_review`, giữ cảnh báo CD/CTST và đủ 16 chunk. Cả 10 nguồn không được nâng trạng thái xác thực. Không nhập `knowledge_units`/`chunk_knowledge_map`; Retrieval Core trả KU/primary/supporting từ hồ sơ mapping bất biến như thiết kế đã nghiệm thu. Không thêm 204 chunk ngoài phạm vi. Không chạy lại 123 E2E PGlite, không gọi API embedding, không commit/push Git.

## Catalog chính thức và quyết định nguồn

| Edition | UUID trên Supabase | Nguồn liên kết |
|---|---|---|
| CD3 | `3e929b83-486d-5d12-b7fa-52059993ba86` | S01, S02 |
| CTST3 | `c0d0f534-9ef6-4c78-815d-b1300f3ab8d6` | S03, S04 |
| KNTT3 | `0f5d35d4-369f-46da-bd01-0d719a777f51` | S05, S06 |
| CD4 | `875798e8-aacd-40ad-a8fd-8d446b5dd041` | S07, S08 |
| CD5 | `eda3edb1-cabb-4c7e-b382-b821efa15855` | S09, S10 |

Bộ CTST: `47c4fa32-90bc-4cac-b15b-7759c0156161`; KNTT: `c21c529d-1579-4f36-a436-f05919dac0bf`. Bộ CD có sẵn: `fc3ac377-ae73-545d-b3c6-5bd1e893aa6d`. UUID mới được cấp một lần theo quyền tạo catalog, dùng giống nhau trong diễn tập, commit và binding; không dùng UUID fixture. Năm edition vẫn null, không thêm thông tin NXB thiếu căn cứ.

[Quyết định chủ dự án](../backend/rag/week5/stage3_catalog_owner_decisions.json) chứa nguyên văn các phần phê duyệt liên quan, từng source UUID/SHA-256, vị trí chứng cứ và quyền tạo UUID/import/commit có điều kiện. Record được khóa bằng SHA-256 trong registry có sẵn của preflight; không thay đổi logic kiểm tra thẩm quyền. [Manifest thực thi](../backend/rag/week5/stage3_import_execution_manifest.json) ghi kết quả, phạm vi và checksum 22 artifact của lượt import. `ready_for_import=false` được giữ trong các hồ sơ; quyền thực thi đến từ quyết định rõ ràng của chủ dự án, không từ cờ này.

`WEEK5_SOURCE_EDITION_EVIDENCE.md` giữ nguyên byte làm chứng cứ được chủ dự án duyệt. Các nhãn “chưa duyệt/chưa xác minh DB” ở mốc lập bảng đó là lịch sử; trạng thái binding hiện tại lấy từ quyết định Chặng 3 và manifest thực thi, không sửa lại chứng cứ để tạo phê duyệt hồi tố.

## Phạm vi kiểm thử native và cấu hình bàn giao

Đã dùng **RetrievalService → LocalE5Embedder CPU → PgVectorRepository → Supabase thật**, transaction READ ONLY, rollback sau kiểm thử. So sánh 40 câu đã đóng băng với cosine offline: sai số tối đa **2.89e-7**, Hit@1 **86.67%**, Hit@3/5 **96.67%**, MRR@20 **0.9103**. Kiểm tra mọi item theo bundle bất biến gồm nội dung, nguồn/hash, KU/role, ngữ cảnh và ảnh. S02 trả đúng nguồn needs_review; tổ hợp lớp 4 CTST ngoài MVP trả no_match trước khi truy vấn DB.

Ngưỡng 0.3 vẫn nhận cả 10 câu ngoài chủ đề, như lượt local; chưa đổi sang 0.86. Đây là hạn chế chất lượng đã biết, không phải lỗi import. Cần xử lý cổng từ chối/xếp lại chứng cứ khi tích hợp MVP; không sửa mapping hoặc dữ liệu để nâng điểm.

Thời gian lượt native: **10.42 giây**, query đầu gồm nạp model **4.245 giây**, median sau nạp **101.7 ms**, P95 **174.8 ms**; peak process **1730.4 MiB**, CPU tối đa 2 luồng. Không phải kiểm thử tải đồng thời.

**Chưa kiểm thử HTTP/JWT trên Supabase hoặc chạy API thường trực** trong lượt này; không tạo tài khoản thử hay đọc bảng học sinh. HTTP/JWT PGlite 123/123 đã được nghiệm thu trước đó. Provider được cấu hình trong process kiểm thử; `.env` và ngưỡng runtime giữ nguyên. Khi nối API Tuần 6, Codex áp dụng cấu hình không bí mật sau trong process backend và dùng kết nối hiện có; không cần tải model hoặc sinh lại vector:

```dotenv
EMBEDDING_PROVIDER=onnx_e5
EMBEDDING_LOCAL_MODEL_DIR=backend/models/multilingual-e5-small/614241f622f53c4eeff9890bdc4f31cfecc418b3
EMBEDDING_MODEL=intfloat/multilingual-e5-small
EMBEDDING_DIMENSIONS=384
EMBEDDING_VERSION=e5-local-v1-6b2fce1c401f782b71ed35d3c4808b2858a0c13e2fb649affcb06577af346314
EMBEDDING_CPU_THREADS=2
RETRIEVAL_MIN_SCORE=0.3
```

Backend cần giữ snapshot dataset/mapping và ảnh gốc cạnh ứng dụng. Response nguồn hiện vẫn theo snapshot bất biến (edition trong snapshot có thể null); UUID binding chính thức ở DB và hồ sơ Chặng 3, không sửa dataset để đồng bộ trường này. Không tự bật RLS, thay schema hoặc mở rộng full catalog trong lượt import.

## Công cụ và bằng chứng khôi phục

- [Importer](../backend/scripts/import_retrieval_development.py): prepare mặc định offline; dry-run luôn rollback; commit cần record đã pin, payload đúng hash và diễn tập đã PASS. Chỉ INSERT, khóa bốn bảng để kiểm tra catalog/xung đột; không UPSERT, UPDATE, DELETE hoặc DDL.
- [Kiểm thử native](../backend/scripts/verify_retrieval_supabase.py): chỉ đọc, dùng model/query thật; không chạy importer hoặc ghi tài khoản.
- `tmp/week5_supabase_import/`: payload, binding, các kết quả preflight, manifest ID thêm, hash từng hàng, postcommit verification và native_retrieval.json. Thư mục được Git bỏ qua; bảo quản cùng bàn giao vận hành.
- Backup trước ghi `commit_before.dpapi` mã hóa bằng Windows user DPAPI, đã giải mã và đối chiếu byte trước DML. `dry-run_before.dpapi` chứng minh diễn tập cùng snapshot. [Phương án khôi phục](../tmp/week5_supabase_import/RECOVERY.md) chỉ tác động các hàng mới sau kiểm tra hash/FK và quyền hoàn tác riêng; dữ liệu cũ không bị ghi đè.

Nhiệm vụ import và kiểm thử Retrieval native đã hoàn tất. Dữ liệu sẵn sàng cho bước tích hợp MVP Tuần 6; không cần mở lại rà mapping hoặc xin duyệt lại 10 binding.
