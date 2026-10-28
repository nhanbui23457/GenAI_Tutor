# Tuần 5, Chặng 3 — Retrieval

Luồng đọc đã được nối vào backend FastAPI hiện có: `POST /api/v1/retrieval`, dùng cùng xác thực `CurrentStudent`, cấu hình `Settings`, `APIError` và kết nối psycopg `get_connection`. Chức năng chỉ trả kiến thức và ngữ cảnh; chưa sinh câu trả lời hoặc ghi lịch sử chat.

**Trạng thái hiện tại 2026-10-28:** đã duyệt 10 binding và COMMIT đủ 449 chunk/vector lên Supabase development, bảo toàn 2 source/14 chunk cũ. Retrieval service + ONNX + pgvector native **40/40 câu khớp offline**, probe S02/lọc MVP đạt; chưa kiểm thử HTTP/JWT Supabase trong lượt import. [Bàn giao triển khai và cấu hình Tuần 6](WEEK5_SUPABASE_DEPLOYMENT.md). E2E PGlite **123/123 PASS** được kế thừa, không chạy lại; các phần dưới ghi lịch sử từng giai đoạn.

```json
{"question":"Các thao tác với chuột là gì?","grade_level":3,"series_code":"KNTT","limit":5}
```

`grade_level` và `series_code` có thể bỏ qua. Lớp hợp lệ: 3–5; bộ sách: `CD`, `CTST`, `KNTT`. Không suy lớp/bộ từ câu hỏi. Truy vấn được chuẩn hóa Unicode NFC và khoảng trắng; câu rỗng hoặc bộ lọc không hợp lệ bị từ chối. Tổ hợp ngoài MVP, ví dụ lớp 4 CTST, trả `no_match` mà không gọi embedding/DB.

## Luồng thực thi

1. `retrieval_catalog.py` đọc đúng ba đầu vào bất biến: dataset 653 chunk, packet 458 ID và quyết định mapping chính thức. SHA-256 khóa vào bản đã nghiệm thu. Đây là bước đọc quyền sử dụng, không chạy lại quy trình rà mapping. Nếu đầu vào mất hoặc đổi byte, trả lỗi 503.
2. Chỉ 449 chunk có primary được người phụ trách duyệt được đưa vào phạm vi tìm kiếm. Giữ riêng 11 liên kết supporting; không trả liên kết `e2ab7527-d94e-58cd-8dbb-3920742c9bf9 → g3-types`. 204 chunk chưa được duyệt primary và 78 cảnh báo không thay đổi.
3. `query_embedding.py` định nghĩa giao diện `QueryEmbedder`: `profile` gồm model, dimensions, version và `embed_query(text)`. Vector phải đúng kích thước, hữu hạn, khác vector không. Mặc định chưa có provider và trả `embedding_unavailable`; không tự dùng vector giả hoặc gọi dịch vụ ngoài.
4. `retrieval_repository.py` đọc `public.rag_chunks` và `public.source_documents` qua kết nối hiện có. SQL ghép ID/hash được duyệt, lọc lớp/bộ, `embedding_status=ready`, model/dimension/version chính xác và loại nguồn/chunk bị rejected. CTE `MATERIALIZED` lọc kích thước thực của vector trước phép cosine `OPERATOR(extensions.<=>)`, vì cột `extensions.vector` hiện không cố định dimension. Không tạo bảng, collection, index hoặc migration mới.
5. `retrieval_service.py` kiểm tra lại ID, nội dung/hash và checksum nguồn trước khi trả; kết quả xếp theo cosine similarity, có giới hạn số lượng. Không có hit đạt điều kiện trả `no_match`; lỗi truy xuất/embedding trả 503, không giả thành không tìm thấy kết quả.
6. Kết quả gồm chunk ID, nội dung, KU và vai trò đã duyệt, nguồn, metadata, điểm cosine, parent/context ID và ảnh kèm hash/owner ID. Ngữ cảnh được đọc từ snapshot bất biến, chỉ kèm những chunk có primary được duyệt. Nếu thiếu ngữ cảnh cần thiết, có vòng liên kết, ảnh mất/sai hash, hit bị bỏ. Chứng cứ SGK trong đề xuất KU không được tự mở rộng thành nội dung trả về.

Đường dẫn ảnh là locator trong dataset, không phải URL ảnh công khai. Giữ `requires_visual_context`; bên sử dụng kết quả cần đọc ảnh tương ứng trước khi giải thích nội dung phụ thuộc hình. Chưa thêm endpoint phục vụ ảnh.

## Cấu hình và tích hợp

Các biến mới trong `backend/.env.example`: `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS`, `EMBEDDING_VERSION`, `RETRIEVAL_MIN_SCORE`. Mặc định kích thước 0 nghĩa là chưa cấu hình. Ngưỡng runtime vẫn 0.3; đo ngữ nghĩa thật cho thấy nhận sai cả 10 câu ngoài phạm vi. Ngưỡng thử 0.86 từ chối được 10 câu đó nhưng bỏ sót P17; chưa áp dụng production hoặc tuyên bố ngưỡng tối ưu.

`local_embedding.py` đã bổ sung provider CPU ONNX, được chọn qua `get_query_embedder` tại `get_retrieval_service`. Mặc định `EMBEDDING_PROVIDER=none` nên chưa nạp model hoặc tạo vector. Các fake chỉ nằm trong tests; không thêm vector store song song.

KU trả về dùng `proposal_key` từ quyết định, không giả thành UUID trong `knowledge_units`. `chunk_knowledge_map` hiện yêu cầu UUID KU; chưa có việc nhập/chốt UUID các KU dự thảo trong lượt này. Quyền sử dụng cho Retrieval đọc trực tiếp hồ sơ đã duyệt, không tự suy từ `mapping_status` trong DB hoặc các cờ lịch sử của dataset. `ready_for_import` trong mọi artifact nguồn vẫn giữ false. Các cờ Chặng 2 là snapshot lịch sử; việc triển khai Retrieval được cho phép bằng yêu cầu Chặng 3 hiện tại, không sửa snapshot đó.

## Kiểm thử offline

Từ gốc repository, trong môi trường có các dependency backend và kiểm thử Tuần 5 đã cài:

```powershell
python -B -X utf8 -m unittest discover -s backend/tests/week5 -p test_retrieval.py -v
python -B -X utf8 backend/scripts/test_week5_offline.py
```

28 kiểm thử Retrieval dùng vector xác định trước, fake repository/cursor và gọi trực tiếp handler API/OpenAPI. Bao gồm phạm vi đủ 449/204 chunk, 11 supporting, liên kết null, lớp/bộ sách, nội dung/nguồn, ngữ cảnh/ảnh, lỗi vector/DB và truy vấn rỗng. Không kết nối DB, không chạy migration, không gọi embedding thật. Chúng xác nhận luồng, hợp đồng SQL và quyền sử dụng; không chứng minh chất lượng truy xuất ngữ nghĩa, cú pháp chạy trên server PostgreSQL hay toàn bộ vòng HTTP. TestClient trên Windows cần socketpair cho event loop nên không được dùng trong bộ kiểm thử offline này.

## Điều kiện trước lượt PostgreSQL native/Supabase — lịch sử

Các quyền/catalog/binding dưới đây đã được xử lý trong [lượt import chính thức vào development](WEEK5_SUPABASE_DEPLOYMENT.md); giữ phần này để đối chiếu trình tự, không dùng để mở lại các quyết định đã duyệt.

- Quyền kết nối một database thử nghiệm và dữ liệu được nhập hợp lệ trong một công việc riêng. Không giả định 449 ID/vector đã có trong DB; seed cũ không thay thế dataset được duyệt.
- Hoàn tất nguồn–edition: `source_documents.textbook_edition_id` bắt buộc nhưng cả 10 nguồn còn null. Có thể chuẩn bị thử Retrieval core trước khi nhập `chunk_knowledge_map`; UUID KU chỉ bắt buộc cho bước full catalog. Việc chọn chế độ không cấp quyền import.
- Gói ONNX local đã được xác minh (19/19 PASS); 449 vector thật đã sinh theo quyền đánh giá local và tái sử dụng trong E2E. Cần quyền sử dụng lại cho import chính thức, đồng nhất model/dimension/version với DB đích; không cần tải model hoặc sinh vector lại khi artifact còn nguyên vẹn.
- Câu SQL, HTTP/JWT và model đã chạy thật trên PGlite/pgvector RAM; còn kiểm tra schema/quyền/RLS và truy xuất trên DB native/Supabase đã xác minh. Chưa có index ANN; với MVP nhỏ, adapter dùng cosine chính xác trên tập đã lọc. Chất lượng/ngưỡng đã đo nhưng chưa được nghiệm thu cho triển khai thật.

## Provider local và tài nguyên

Đã tiếp nhận `intfloat/multilingual-e5-small`, 384 chiều, tối đa 512 token, dùng tiền tố tiếng Anh `query: ` / `passage: ` cho cả văn bản tiếng Việt. Mean pooling theo attention mask rồi chuẩn hóa L2. Repo chính thức khai báo MIT; đã đối chiếu full revision và các file ONNX qua API công khai Hugging Face, sau quyền tải model của người phụ trách. [Repo chính thức tại revision đã pin](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx).

Máy được kiểm tra có 8 CPU logic, RAM 15.7 GiB (còn khoảng 5.8 GiB tại thời điểm kiểm tra). `backend/.venv` dùng Python 3.13; đã có ONNX Runtime 1.30.0, tokenizers 0.23.2 và NumPy 2.5.3. Chưa có PyTorch, transformers, sentence-transformers hoặc cache model Hugging Face. Không cài thêm dependency. Danh sách dependency tùy chọn nằm trong `backend/requirements-embedding.txt`.

Dự trù ban đầu cho model FP32 khoảng 0.5 GB và 1–2 GB đĩa cho gói/dependency. Đã đo thực tế: peak process thử model 1694.9 MiB; tổng runner + API + PGlite ở lượt E2E cuối 2154.34 MiB. Các số này chưa đại diện tải đồng thời. Mặc định 2 luồng CPU, tối đa 8 văn bản mỗi lô, không yêu cầu GPU. Gói hiện có đã đạt: trọng số ONNX tự chứa, input int64 `input_ids`/`attention_mask`, trục sequence động, output `last_hidden_state`; không cần export hoặc tải lại.

Gói local gồm `model.onnx`, `tokenizer.json`, `config.json`, `embedding_bundle.json`. Manifest khai báo `model_id`, `dimensions=384`, `max_tokens=512`, `source_revision` (commit 40 ký tự hex), `provenance`, và `files` ánh xạ ba tên file tới SHA-256 thật. Không có manifest hay trọng số giả trong runtime. Hash chỉ chứng minh tính nhất quán byte; trường `provenance` không tự chứng minh xuất xứ.

```dotenv
# Chỉ bật sau khi đã cấp quyền và có gói thật đã xác minh.
EMBEDDING_PROVIDER=onnx_e5
EMBEDDING_LOCAL_MODEL_DIR=<duong_dan_goi_local>
EMBEDDING_MODEL=intfloat/multilingual-e5-small
EMBEDDING_DIMENSIONS=384
EMBEDDING_VERSION=<expected_embedding_profile.version_tu_preflight>
EMBEDDING_CPU_THREADS=2
```

Version được suy ra từ hash gói và quy tắc tiền xử lý, không phải tên tùy ý. Query/document dùng cùng profile; cả content hash và hash đầu vào có tiền tố passage phải khớp khi chuẩn bị vector. Adapter từ chối quá 512 token, không tự cắt hoặc chunk lại dữ liệu Tuần 3. Sai file/profile, thiếu dependency hoặc lỗi ONNX đều báo lỗi; không fallback sang vector giả. Các session được tạo lười và tái sử dụng trong process. Đã kiểm chứng session CPU thật bằng bộ thử model riêng, chưa bật provider trong `.env` của ứng dụng.

Kiểm tra môi trường Windows AMD64/Python 3.13.12: ONNX Runtime 1.30.0, tokenizers 0.23.2 và NumPy 2.5.3 đã có sẵn. Không cài thêm dependency. Gói ONNX hoàn chỉnh đã chạy được bằng `CPUExecutionProvider`; không cần cài torch/transformers hoặc package export `onnx` cho lượt kiểm thử này.

Hợp đồng dùng khi tiếp nhận hoặc thay revision model:

1. Nguồn phân phối, giấy phép, commit gốc 40 ký tự và bản ONNX phải đối chiếu được; tên model hoặc `provenance` tự khai báo không đủ chứng minh nguồn. Bản đang dùng được tải trực tiếp từ thư mục `onnx/` trong repo chính thức, không tự export hoặc dùng mirror.
2. Bốn file theo hợp đồng ở trên; trọng số ONNX tự chứa trong `model.onnx`, không tham chiếu shard ngoài. Ưu tiên FP32 CPU. Graph phải dùng operator/opset/IR được ONNX Runtime đang cài hỗ trợ, không custom op/DLL hoặc cấu hình tải mã từ xa.
3. Cả batch và sequence phải động để chạy query một câu và lô document 1–8; input int64 `input_ids`, `attention_mask`, tùy chọn `token_type_ids`; output float `last_hidden_state` dạng `[batch, sequence, 384]`, chưa pooling. Các bản chỉ trả `sentence_embedding`, dimension khác hoặc tokenizer khác revision không dùng trực tiếp với adapter này.
4. `tokenizer.json` phải chứa tokenizer hoàn chỉnh, special tokens/postprocessor/pad token đúng model. Giới hạn 512 bao gồm tiền tố và special tokens. Với revision hiện tại, 449/449 chunk đã được đếm bằng tokenizer thật và không chunk nào vượt giới hạn. Khi đổi tokenizer/revision phải đo lại; không tự cắt dữ liệu.
5. Dành dung lượng/RAM theo kết quả đo trên và xác nhận phạm vi khi thay model. Với revision hiện tại, CPU/inference, 449 vector đánh giá và E2E RAM đã được cấp quyền và hoàn tất. Quyền import chính thức vẫn riêng; kiểm thử model không thay thế đánh giá chất lượng/ngưỡng.

## Preflight không nhập dữ liệu

```powershell
python -B -X utf8 backend/scripts/preflight_retrieval_import.py --mode retrieval_core
python -B -X utf8 backend/scripts/preflight_retrieval_import.py --mode full_catalog
# Khi đã có các đầu vào được xác nhận, có thể kiểm tra file local:
python -B -X utf8 backend/scripts/preflight_retrieval_import.py --mode retrieval_core --bindings <bindings.json> --catalog-snapshot <catalog.json> --model-dir <model_dir> --vectors <vectors.json>
```

Công cụ chỉ đọc file và in JSON. Exit 2 là còn thiếu điều kiện/đầu vào sai; exit 0 chỉ là kiểm tra local đạt, luôn giữ `ready_for_import=false` ở cả hai chế độ. Không kết nối DB, tạo vector hoặc thực thi SQL. Nó tái sử dụng parser schema/seed hiện có và danh sách 449 primary/11 supporting đã duyệt. Snapshot catalog không được coi là bằng chứng DB thật. Bỏ `--mode` vẫn chạy `full_catalog` như trước.

| Chế độ | Điều kiện được kiểm tra | Điều kiện hoãn lại |
|---|---|---|
| `retrieval_core` | Phạm vi 449/204 và 449 primary + 11 supporting theo quyết định; binding nguồn–edition có thẩm quyền; FK nguồn/lesson/parent, nội dung/hash, sequence/xung đột; ngữ cảnh đệ quy và ảnh bằng chính `ApprovedCorpus.bundle`; profile gói model và đúng 449 vector | 58 binding KU–UUID/concept FK và 460 dòng `chunk_knowledge_map`; ghi rõ `deferred_to_full_catalog`, không coi là đã đạt |
| `full_catalog` (mặc định) | Toàn bộ core; thêm KU–UUID/concept FK; dòng mapping dự kiến đúng từng cặp chunk/KU và role, composite PK, tối đa một primary, xung đột mapping trong snapshot đích | Kiểm tra DB thật và quyền import vẫn cần riêng |

Ở core, `bindings.knowledge_units` có thể để `[]`; nếu được cung cấp, chúng không được công nhận và số lượng được báo trong `ignored_ku_binding_count`. Catalog KU thiếu hoặc chưa nhập không chặn core. Primary/supporting trả cho người dùng vẫn lấy từ quyết định được khóa checksum, không suy từ việc bỏ qua kiểm tra UUID.

Đối chiếu dependency: [migration 001](../backend/db/migrations/001_initial_schema.sql) yêu cầu `rag_chunks → source_documents → textbook_editions → book_series`; FK parent/lesson có thể null. FK của `chunk_knowledge_map` trỏ đến chunk/KU, không có ràng buộc ngược bắt chunk phải có mapping, chỉ có chỉ mục giới hạn tối đa một primary. Migration 002 sửa curriculum F1, không thêm phụ thuộc map cho chunk. [SEARCH_SQL](../backend/app/db/retrieval_repository.py) chỉ đọc `rag_chunks` và `source_documents`; [ApprovedCorpus](../backend/app/services/retrieval_catalog.py) lấy KU, vai trò và ngữ cảnh từ hồ sơ bất biến. Core đã chạy qua PGlite RAM mà không nhập `chunk_knowledge_map`; API vẫn trả `proposal_key`, chưa trả UUID KU của DB. PostgreSQL native/Supabase chưa được kiểm chứng.

Core còn thiếu 10 binding nguồn–edition, catalog đích được xác minh và quyền import. 449 vector đã có; kiểm tra mới với vector thật chỉ còn hai mã lỗi cho cùng 10 nguồn chưa giải quyết edition (xem [import readiness](WEEK5_IMPORT_READINESS.md)). Full catalog thêm 58 binding KU–UUID, trong đó 3 UUID seed chỉ là ứng viên. Phải truyền đúng bundle/model-dir và profile cho preflight. Cả 449 bundle ngữ cảnh/ảnh kiểm tra được. Nạp dữ liệu sau này giữ các field nguồn/chunk, 78 cảnh báo và metadata; chỉ bổ sung binding/vector trong bản sao DB khi được cấp quyền, không sửa snapshot dataset.

`bindings.json` có hai danh sách `sources`, `knowledge_units`. Binding nguồn cần `source_document_id`, `textbook_edition_id`, `source_sha256`, `evidence_ref`; binding KU cần `proposal_key`, `knowledge_unit_id`, `objective_sha256`. Cả hai có `approved_by_owner` và `decision_ref`. Những cờ/chuỗi này **chỉ là lời khai**, không tự cấp quyền.

Preflight chỉ công nhận `decision_ref` dạng `record_id#decision_id` khi trỏ đúng một quyết định thuộc hồ sơ `OWNER_CATALOG_BINDING_DECISIONS` đã được người phụ trách xác nhận và khóa bằng SHA-256 trong `TRUSTED_BINDING_RECORD_SHA256`. Phải khớp phạm vi `source_edition` hoặc `ku_uuid`, trạng thái `approved` và toàn bộ ID/hash/evidence tương ứng. Không nhận đường dẫn/hồ sơ tự đăng ký từ `--bindings`. Hồ sơ duyệt mapping Chặng 2 không có thẩm quyền ngầm duyệt edition/UUID.

**Danh sách hồ sơ binding tin cậy hiện rỗng.** Chưa tạo quyết định hay quyền phê duyệt mới. Cách bổ sung sau này: người phụ trách xác nhận từng binding và chứng cứ thực tế; lưu quyết định riêng; đối chiếu nội dung với xác nhận đó; chỉ khi ấy mới đăng ký đúng path/hash. Hash không phải chữ ký số và không thay thế bước xác nhận nguồn quyết định. Phần này không yêu cầu rà lại mapping 449 chunk.

Catalog snapshot cung cấp các bảng hiện có, đặc biệt series/editions/concepts/KU/lessons và ID/source/sequence/hash của chunk đã có để phát hiện xung đột. `vectors.json` gồm `profile: {model, dimensions, version}` và `records` có `chunk_id`, `content_hash`, `input_sha256`, `embedding`; phải phủ đúng 449 ID, không trùng hay thêm 204 ID ngoài phạm vi. Vector phải đúng dimension, hữu hạn, khác không, chuẩn L2 và cùng profile. Kiểm tra cấu trúc này không chứng minh vector thực sự do model sinh hoặc truy xuất đúng nghĩa.

## Danh sách cần xác nhận: định danh đã có chứng cứ trước

[Bảng chứng cứ đúng 10 nguồn–edition](WEEK5_SOURCE_EDITION_EVIDENCE.md) ghi source UUID, SHA-256, số chunk, trang PDF và phần cần xác nhận; 10/10 file nguồn khớp checksum. SGK CD3 có chứng cứ pilot/seed; đối chiếu trực tiếp mới của S02 đủ đề xuất cùng edition CD3 làm tham chiếu học tập, nhưng nhãn CD/CTST vẫn mâu thuẫn và S02 giữ `needs_review`. Hai binding phải được quyết định riêng. `textbook_edition_id` cả 10 nguồn trong dataset vẫn null; chưa xác minh UUID trên DB thật.

Phần sau chỉ chặn `full_catalog`, không chặn `retrieval_core`. Ba KU ưu tiên tái sử dụng UUID đã có trong seed/hồ sơ; vẫn cần xác nhận binding và sự hiện diện trên DB mục tiêu khi được phép kết nối:

| KU | UUID đã có chứng cứ local |
|---|---|
| G3_A_04 | `001c89c9-a4a6-5771-b3a6-7fc4991a4bf1` |
| G3_A_01 | `502819af-0780-5623-8965-1645d9e10145` |
| G3_F_01 | `7d9f03d4-1830-5ea4-bfc5-5b77272a05cc` |

Còn 55 KU được dùng nhưng chưa có UUID catalog được chốt (không tự tạo):

- Lớp 3 — 24: `g3-benefits`, `g3-classify`, `g3-condition`, `g3-desktop`, `g3-device-processing`, `g3-electric`, `g3-files`, `g3-folder-ops`, `g3-health`, `g3-human-processing`, `g3-info-forms`, `g3-internet`, `g3-io`, `g3-keyboard`, `g3-mouse`, `g3-personal`, `g3-power`, `g3-protect`, `g3-slides`, `g3-task`, `g3-types`, `g3-typing`, `g3-typing-app`, `g3-web-safe`.
- Lớp 4 — 14: `g4-care`, `g4-file-ops`, `g4-fluency`, `g4-hardware`, `g4-number-keys`, `g4-permission`, `g4-search`, `g4-slide-format`, `g4-slide-save`, `g4-slides`, `g4-software`, `g4-transition`, `g4-web-info`, `g4-web-safe`.
- Lớp 5 — 17: `g5-copy`, `g5-copyright`, `g5-costume`, `g5-file-search`, `g5-font`, `g5-image`, `g5-info-task`, `g5-move`, `g5-pen`, `g5-privacy`, `g5-product`, `g5-repeat`, `g5-sequence`, `g5-share`, `g5-software`, `g5-until`, `g5-website`.

Danh sách trên chỉ phục vụ FK/catalog của các mapping đã duyệt. Không đưa `g5-organize` hoặc liên kết `e2ab7527-d94e-58cd-8dbb-3920742c9bf9 → g3-types` vào phạm vi được duyệt. Các concept FK của KU mới cũng phải có catalog được xác nhận trước khi nhập `chunk_knowledge_map`; không tạo concept giả.

## Runner kiểm thử tự động và bằng chứng tích hợp local

`backend/scripts/test_retrieval_core.py` tự chạy các bước đủ điều kiện, ghi kết quả vào `tmp/week5_runtime/`, và báo riêng các bước bị chặn. Codex vận hành runner; người phụ trách không phải tự chạy lệnh, test API hoặc nhập DB. Lệnh tham chiếu cho tự động hóa:

```powershell
& backend/.venv/Scripts/python.exe -B -X utf8 backend/scripts/test_retrieval_core.py
```

Runner dùng Node/PGlite/pgvector đã có trong `backend/tests/node_modules`, tái sử dụng cách dựng fixture Tuần 4. Không cài dependency. Mỗi DB được tạo mới trong RAM, chỉ lấy định nghĩa các bảng cần kiểm thử từ migration hiện có; không chạy migration/seed lên DB ngoài. Dữ liệu và UUID tổng hợp chỉ tồn tại trong fixture, không phải catalog hoặc binding được duyệt. DB được hủy khi đóng child process. Không tạo `knowledge_units`/`chunk_knowledge_map` trong fixture Core.

Runner không nhận DSN ngoài: bỏ dotenv và các biến PG/DATABASE/embedding/secret kế thừa, chỉ nối port loopback do chính child process tạo. Query repository chạy transaction READ ONLY và kiểm tra lại setting. API register/login chỉ ghi tài khoản thử trong DB RAM này. Không ghi hoặc log token, password, connection string; HTTP client bỏ proxy môi trường. API dùng application/auth/service/repository thật, không override dependency bằng mock; khi chưa có model, chỉ kiểm tra 401/422/503 và `no_match` ngoài MVP, không dựng câu trả lời truy xuất thành công giả.

| Tầng kiểm tra | Kết quả đã chạy | Giới hạn |
|---|---|---|
| Chốt chặn runner | 8/8 unittest offline PASS | Có giả lập trong kiểm tra điều kiện chặn; không phải bằng chứng DB/model |
| PostgreSQL WASM 17.5 + pgvector 0.8.0 qua SDK stdio | 9/9 kiểm tra SQL PASS | Vector cố định để kiểm tra toán cosine/bộ lọc; không phải embedding thật |
| Repository psycopg qua TCP tới DB RAM | 9/9 kiểm tra SQL PASS | Server protocol bridge là PGlite; chưa kiểm chứng native PostgreSQL/Supabase |
| FastAPI/JWT qua HTTP loopback | 7/7 PASS ở lượt ban đầu: đúng instance, register/login, 401, 422, scope/no-store, model thiếu 503, DB dừng 503 | Lượt ban đầu chưa nạp model; nhánh semantic đã kiểm chứng trong E2E 123/123 phía dưới |
| 449 chunk + model thật + ngữ nghĩa qua đường preflight chính thức | BLOCKED bởi binding | Đường fixture RAM riêng được chủ dự án cấp quyền sau đó đã **123/123 PASS**, tái sử dụng đủ 449 vector; xem phần E2E cuối tài liệu |

Sandbox hiện chặn kết nối loopback. Đã chạy runner với quyền loopback ngoài sandbox, vẫn giới hạn DB/API do runner tạo riêng trong RAM. Không phát hiện PostgreSQL/Docker trong PATH/thư mục cài đặt thông dụng; WSL báo chưa cài. Kiểm tra dịch vụ Windows bị từ chối quyền, vì vậy không khẳng định đã kiểm kê mọi phần mềm trên máy. Chưa cài môi trường native mới. DB từ xa vẫn chưa có chứng cứ xác định môi trường thử nghiệm và chưa được kết nối.

Các cờ `--bindings`, `--catalog-snapshot`, `--model-dir` chuẩn bị đường chạy MVP thật. `--allow-model-inference` chỉ được Codex dùng sau quyền rõ ràng của người phụ trách; cờ không thay thế quyết định binding trong trust registry. Runner chạy preflight `retrieval_core` trước, chỉ tạo vector khi mọi điều kiện ngoài `vector_missing` đã đạt; sau đó kiểm tra lại đúng 449 vector/profile/content trước khi nạp vào fixture RAM riêng và gọi HTTP. Không thay dataset, không tự cắt văn bản quá 512 token, không đặt `ready_for_import=true`.

Benchmark ban đầu gồm 6 câu tiếng Việt về chuột, bàn phím, phần cứng, tìm kiếm, riêng tư và lặp Scratch. Sáu câu này đã được giữ trong bộ 40 câu đo bằng model thật và HTTP ở các giai đoạn sau; kết quả B02 có nhãn mơ hồ được báo riêng. Bộ kỹ thuật này chưa đại diện mọi câu hỏi học sinh. Lỗi model/input được báo, không fallback vector giả.

Exit 0: các bước được triển khai đã hoàn tất; exit 1: lỗi kiểm thử; exit 2: còn bước BLOCKED. Phải đọc thêm `native_postgres_tested`, `supabase_tested` và các kết quả semantic; không suy exit code hay PASS SQL thành PASS toàn bộ Retrieval ngữ nghĩa. Log kết quả thực tế: `tmp/week5_runtime/local_integration_result.json`.

## Kiểm thử embedding thật — 2026-10-27

Ở giai đoạn thử model ngày 2026-10-27, quyền chỉ gồm tải model chính thức và inference trên câu thử. Hai công cụ: `prepare_local_e5_bundle.py` chỉ tải ba file đã chỉ định, pin full SHA và hash upstream; `test_local_e5_real.py` chạy adapter thật và chỉ tokenize dataset. Quyền tạo 449 vector đánh giá và nạp fixture RAM được cấp ở các giai đoạn sau, đã hoàn tất như các mục tiếp theo.

- Revision: `614241f622f53c4eeff9890bdc4f31cfecc418b3`, MIT theo metadata repo chính thức. Model/tokenizer khớp SHA-256 LFS; config khớp Git blob SHA-1, đồng thời có SHA-256 local. Đây là đối chiếu byte với repo qua HTTPS, không phải tuyên bố chữ ký số hoặc tái lập quá trình export.
- Đã tải đúng `onnx/model.onnx` (470268510 byte), `onnx/tokenizer.json` (17082730 byte), `onnx/config.json` (653 byte), tổng khoảng 465 MiB. Không tải model khác, SentencePiece, PyTorch hoặc dependency mới.
- Lưu tại `backend/models/multilingual-e5-small/614241f622f53c4eeff9890bdc4f31cfecc418b3/`, được `.gitignore` loại trừ; `embedding_bundle.json` được tạo từ checksum và metadata đã xác minh.
- Profile version: `e5-local-v1-6b2fce1c401f782b71ed35d3c4808b2858a0c13e2fb649affcb06577af346314`.
- Graph thật: input int64 `input_ids`, `attention_mask`, `token_type_ids`, batch/sequence động; output float `last_hidden_state [batch, sequence, 384]`. CPU 2 luồng; không cần sửa adapter.

**19/19 PASS, 0 FAIL**: query/passage đúng tiền tố qua graph thật; vector 384 chiều, hữu hạn, norm L2 gần 1; batch 1 và 8 cho kết quả khớp trong sai số; input đúng 512 token chạy được; input 1205 token và batch chứa văn bản quá dài bị từ chối 422 trước khi gọi ONNX. Các forward pass chỉ dùng câu thử tự soạn; dataset có **0 vector được sinh**.

| Cặp câu thử | Cosine cùng chủ đề | Cosine khác chủ đề |
|---|---:|---:|
| Chuột máy tính | 0.9218 | 0.8065 |
| Bảo vệ mật khẩu | 0.8874 | 0.8256 |
| Lặp trong Scratch | 0.9318 | 0.7871 |

Ba cặp đều xếp đúng thứ tự. Điểm khác chủ đề vẫn cao; ngưỡng Retrieval 0.3 chưa được xác nhận có thể loại kết quả không liên quan. Không tự đổi ngưỡng từ ba cặp này; cần hiệu chỉnh bằng benchmark Retrieval có model/vector thật.

Tài nguyên đo trong một lượt thử trên máy hiện tại: nạp model + query đầu 4.364 giây; passage batch 8 khoảng 196.6 ms; batch 1 trung bình 21.6 ms; ba query đã nạp model tổng 55.7 ms; query 512 token 593.1 ms. Peak working set của process 1694.9 MiB (~1.66 GiB), peak private usage lấy mẫu 1759.2 MiB; RAM hệ thống khả dụng thấp nhất khoảng 2151.2 MiB. Đây là phép đo thực nghiệm một lượt với câu ngắn/batch 8 và query 512, chưa benchmark batch 8 × 512 hoặc tải đồng thời nhiều người dùng.

Tokenizer thật đã đo đủ **449 chunk** với `passage: ` và special tokens, không padding/truncation: min 15, median 69, P95 144, max 231 token; **0 chunk vượt 512**. Chi tiết từng ID/hash/token count: `tmp/week5_real_embedding/approved_chunk_token_lengths.json`. Bằng chứng graph, thời gian, RAM, similarity và 19 checks: `tmp/week5_real_embedding/real_embedding_result.json`.

Sau giai đoạn model, 449 vector và E2E RAM đã hoàn tất theo quyền tiếp theo. Hiện còn catalog/binding và quyền DB native/Supabase, không còn thiếu một lượt sinh vector local. Dataset, mapping, 78 cảnh báo và `.env` runtime nguyên vẹn; `ready_for_import=false`.

## Đánh giá ngữ nghĩa trong bộ nhớ — quyền tiếp theo ngày 2026-10-27

Chủ dự án sau đó cho phép tạo đúng 449 embedding để đánh giá local, **không nhập bất kỳ DB nào**. Đã chạy `backend/scripts/evaluate_retrieval_semantics.py` với model/revision/profile đã xác minh ở trên, không tải lại hoặc sửa adapter. Bộ câu hỏi nằm trong `backend/tests/week5/retrieval_semantic_cases.json`, được đóng băng trước inference. Đây là bộ đánh giá kỹ thuật do Codex soạn dựa trên nội dung đã duyệt, chưa được giáo viên thẩm định độc lập; các nhãn đánh giá không phải quyết định mapping mới.

449/449 vector float32, 384 chiều, hữu hạn, chuẩn L2 và đúng hash nội dung/đầu vào/profile. Chạy CPU tối đa 2 luồng tính toán, batch tối đa 4, sắp theo độ dài để giảm padding. Sinh vector mất 20.755 giây; 40 query và xếp hạng mất 0.704 giây; vòng xử lý đo được 22.219 giây. Peak working set 1959.99 MiB (~1.91 GiB); RAM hệ thống khả dụng thấp nhất 1501.82 MiB. Không có chunk vượt 512 token. Thời gian là một lượt đo, không phải SLA.

| Tập câu hỏi | Số câu | Hit@1 | Hit@3 | Hit@5 | MRR toàn thứ hạng |
|---|---:|---:|---:|---:|---:|
| 6 benchmark giữ nguyên | 6 | 83.33% | 83.33% | 83.33% | 0.8571 |
| Câu diễn đạt mới | 24 | 87.50% | 100% | 100% | 0.9236 |
| Tổng câu có KU kỳ vọng | 30 | 86.67% | 96.67% | 96.67% | 0.9103 |

Hit chỉ tính **primary**, không tính supporting. 169/169 đối chiếu bộ lọc với `ApprovedCorpus.allowed` đạt, gồm trường hợp không có lớp/bộ sách và tổ hợp ngoài MVP rỗng. Không lọc thì 8/30 câu có top 1 khác lớp hoặc bộ sách yêu cầu; khi lọc không có sai phạm phạm vi. 8/8 unittest riêng cho evaluator đạt; các bài này là kiểm thử offline, không thay cho kết quả model thật.

Các trường hợp cần chú ý, không sửa nhãn/mapping sau khi xem điểm:

| Câu | Top 1 | Vị trí primary kỳ vọng | Nhận xét |
|---|---|---:|---|
| B02 — đặt ngón tay | `g3-typing`, SGK, 0.9040 | `g3-keyboard`: 7 | Nhãn benchmark cũ lệch mục tiêu. Model tìm đúng đoạn hướng dẫn đặt tay ở vị trí 1; vẫn giữ kết quả theo nhãn cũ. |
| P01 — giữ/thả nút để chuyển biểu tượng | `g3-desktop`, câu hỏi VBT, 0.8996 | `g3-mouse`: 2 | Câu hỏi gần chủ đề đứng trước lời giải hướng dẫn đầy đủ; đoạn SGK chọn trước ở vị trí 9. |
| P18 — chuyển hẳn đoạn văn | `g5-copy`, lời giải VBT, 0.8919 | `g5-move`: 3 | Nhầm chọn/sao chép với di chuyển; SGK hướng dẫn Cut/Paste ở vị trí 5. |
| P19 — đậm và màu chữ | `g5-image`, lời giải viền ảnh, 0.8741 | `g5-font`: 3 | Nhầm định dạng ảnh với chữ; SGK Font ở vị trí 4. |
| P17 — khỏi gõ lại cụm từ | `g5-copy`, câu hỏi VBT, 0.8545 | 1 | Đúng KU nhưng đoạn SGK giải thích Copy/Paste ở vị trí 41; chưa đủ để tuyên bố trả lời tốt. |

19/30 top 1 là SGK, 11/30 là VBT; 6/30 top 1 là câu hỏi. Giữ nguyên nhãn loại tài liệu, không coi câu hỏi VBT là lời giải/SGK. Đoạn SGK làm chứng cứ chọn trước xuất hiện trong top 5 ở 27/30 câu; đây là phép đo theo anchor cố định, không phải danh sách đầy đủ mọi đoạn có thể trả lời. Ví dụ P01 có lời giải đúng ở top 2 dù anchor SGK ở vị trí 9. B01 đạt đúng KU nhưng top 1 chỉ nói di chuyển chuột, chưa giải thích chọn biểu tượng.

10 câu không có kiến thức trả lời trong corpus có cosine cao nhất 0.7823–0.8565: **ngưỡng 0.3 nhận sai cả 10/10**. Đề xuất thử **0.86 cho cổng chấp nhận truy vấn**, chưa áp dụng production. Ngưỡng này được chọn trên 15 câu dương + 5 câu âm calibration; phần holdout riêng (14 dương + 5 âm, bỏ B02 có nhãn mơ hồ) nhận đúng top 1 ở 13/14 câu dương, nhận sai chủ đề 1/14, từ chối cả 5 câu âm. Trên toàn bộ 40 câu, 0.86 từ chối 10/10 câu âm nhưng bỏ sót P17 và vẫn nhận các top 1 sai KU. Không dùng kết quả nhỏ này để khẳng định ngưỡng đã tối ưu.

Không nên áp dụng máy móc 0.86 cho mọi đoạn bổ trợ: ví dụ P23 có top 1 VBT 0.8680 nhưng đoạn SGK chứa điều kiện về bản quyền đạt 0.8539. Cải tiến nên thử riêng ở lớp truy xuất: lấy top 5–20 rồi xếp lại theo ý định và khả năng trả lời; phân biệt chọn/sao chép/di chuyển, chữ/ảnh; giữ nguyên ngữ cảnh và hình liên quan; đánh giá cổng từ chối với nhiều câu ngoài phạm vi hơn. Chưa triển khai các cải tiến hoặc đổi ngưỡng runtime.

Artifact nằm trong `tmp/week5_semantic_eval/` được Git bỏ qua: `vectors.npy`, `vector_artifact.json`, `query_vectors.npy`, `evaluation_cases_frozen.json`, `semantic_results.json`, `semantic_report.md`, `evaluation_artifact_manifest.json`. Báo cáo có top 5, toàn bộ thứ hạng, UUID, KU, loại nguồn, ngữ cảnh, chứng cứ trả lời và bảng ngưỡng. `vector_artifact.json` ghi rõ chỉ để đánh giá, `ready_for_import=false`. 16 chunk nguồn S02 được thử theo quyền riêng; nguồn vẫn **needs_review**, không phê duyệt binding. 204 chunk chưa duyệt primary không có vector trong artifact.

Kết luận tại giai đoạn cosine: sinh embedding và tìm trong bộ nhớ chạy thật, riêng phép đo này chưa chứng minh E2E. Giai đoạn PGlite RAM tiếp theo đã chứng minh E2E như bên dưới. Catalog/binding và quyền import chính thức vẫn còn thiếu; không tự dùng quyền thử nghiệm để nhập DB nhóm.

## Tích hợp end-to-end PGlite RAM — 2026-10-28

Theo quyền kiểm thử local mới của chủ dự án, đã chạy `backend/scripts/test_retrieval_e2e_local.py`. Runner tái sử dụng 449 vector và 40 câu hỏi đã đóng băng; kiểm tra checksum artifact, ID, content hash, input hash, profile/revision và 384 chiều trước khi nạp. Không tải model hoặc sinh lại embedding tài liệu. Query embedding chạy bằng ONNX CPU thật, tối đa 2 luồng.

Database mới trong RAM chứa **3 book_series, 5 textbook_editions fixture, 10 source_documents, 449 rag_chunks và 449 vector**. UUID edition chỉ tồn tại trong bản sao test, không ghi thành catalog/binding chính thức. Toàn bộ nội dung, hash, metadata và vector đọc lại từ DB khớp bản đã kiểm tra. Không nạp 204 chunk ngoài phạm vi, không tạo `chunk_knowledge_map`, không đổi `needs_review` của 10 nguồn hoặc 78 cảnh báo. API vẫn trả provenance từ hồ sơ bất biến, không xuất UUID edition test như định danh chính thức. S02 có probe riêng và giữ `needs_review`.

Đường nạp fixture tách biệt với preflight/import chính thức: chỉ ghi vào đối tượng PGlite vừa được chính child process tạo trong RAM, không nhận DSN bên ngoài. DB tạo nonce riêng; FastAPI xác minh nonce trong transaction read-only trước khi khởi chạy. Các kết nối bị giới hạn ở DB loopback đã xác minh và socket nội bộ của tiến trình. Dotenv/PG defaults không được kế thừa; không gọi Supabase. Thử nghiệm dùng PostgreSQL WASM 17.5 và pgvector 0.8.0, không phải PostgreSQL native.

**Kết quả cuối: 123/123 kiểm tra tích hợp PASS, 0 FAIL; 16/16 unittest offline liên quan PASS.** Tái sử dụng application/auth/JWT/embedding adapter/repository/response schema thật; không override dependency hoặc thay kết quả bằng fake. Có log chỉ ghi tên thao tác và thời gian để xác nhận mỗi cấu hình đã thực hiện đủ 40 query embedding thật và 40 truy vấn pgvector thật. Kiểm tra mọi item với bundle chuẩn gồm nội dung, primary/supporting, source, metadata, ngữ cảnh, ảnh; kiểm tra các nhóm lớp/bộ sách, query rỗng/quá dài, JWT thiếu/sai và `no_match`. Fault injection chỉ trong RAM chứng minh nguồn/chunk rejected, hash/checksum/content/profile sai bị loại; mọi thay đổi fixture được phục hồi. Model thiếu và DB đã dừng trả 503 an toàn, không lộ thông tin kết nối.

| Ngưỡng fixture | Hit@1 | Hit@3 | Hit@5 | MRR@20 | Anchor SGK Hit@5 | Câu ngoài phạm vi bị từ chối |
|---|---:|---:|---:|---:|---:|---:|
| 0.3 | 86.67% | 96.67% | 96.67% | 0.9103 | 90.00% | 0/10 |
| 0.86 | 83.33% | 93.33% | 93.33% | 0.8770 | 86.67% | 10/10 |

40/40 thứ hạng HTTP ở **mỗi ngưỡng** khớp cosine offline sau cùng bộ lọc/ngưỡng/limit; sai số cosine tối đa khoảng `1.03e-6`. API lấy tối đa 20 item để chấm. Ở 0.3, mọi primary kỳ vọng nằm trong 7 hạng đầu nên MRR@20 cũng bằng MRR đầy đủ offline. Anchor P17 ở hạng 41 không quan sát được qua API; không so sánh MRR anchor bị cắt với MRR toàn bộ corpus. Bộ câu hỏi vẫn là đánh giá kỹ thuật do Codex soạn, chưa phải chuẩn giáo viên độc lập.

P01 có primary kỳ vọng ở hạng 2; P18/P19 ở hạng 3, như offline. B02 có nhãn benchmark cũ `g3-keyboard` ở hạng 7, nhưng đoạn hướng dẫn đặt tay `g3-typing` ở hạng 1; không đổi nhãn để nâng điểm. P17 đúng KU ở hạng 1 tại 0.3 nhưng không tìm thấy anchor trong 20 kết quả; tại 0.86 trở thành `no_match`. P23 vẫn tìm đúng KU nhưng mất đoạn SGK có điều kiện sử dụng bản quyền khi lọc từng chunk ở 0.86. Vì vậy 0.86 chưa được áp dụng production; cần đánh giá riêng cổng chấp nhận truy vấn và cách giữ chứng cứ bổ trợ/xếp lại kết quả.

Tài nguyên lượt cuối: tổng runner 39.304 giây; request đầu gồm nạp model 3.745/3.959 giây ở hai cấu hình; median request đã nạp model 137.9/135.6 ms, P95 khoảng 176.9/188.7 ms. Tổng working set runner + PGlite + API cao nhất lấy mẫu mỗi 100 ms là **2154.34 MiB (~2.10 GiB)**; peak API đo trực tiếp khoảng 1712.41 MiB; RAM hệ thống còn ít nhất 1609.38 MiB. Đây là lượt thử tuần tự, chưa phải kiểm thử tải nhiều người dùng.

Đã sửa các vấn đề của fixture: chốt mạng ban đầu chặn socket pair của event loop Windows; đo RAM ban đầu chỉ thấy launcher virtualenv; luồng đọc stdin để dừng API phát sinh timeout trong hai lượt xác minh. Phiên bản cuối cho phép socket do chính tiến trình bind, đo PID worker thật và dừng qua route điều khiển fixture local rồi chờ process kết thúc; lượt cuối không còn timeout. Không phát hiện lỗi cần sửa trong code Retrieval/adapter production. Các lượt chẩn đoán trước được giữ riêng, không dùng làm kết quả cuối.

Bằng chứng cuối: `tmp/week5_e2e/run7/result.json`, `report.md`, `artifact_manifest.json`. Runner đã dừng DB RAM và các process API; không tạo Database trên đĩa. Preflight/trust registry và cấu hình ngưỡng production nguyên vẹn; 48/48 checksum Chặng 2 đạt, dataset/mapping/vector đầu vào không thay đổi, `ready_for_import=false`.

**PASS end-to-end trên PGlite RAM**, bao gồm HTTP + JWT + ONNX + pgvector. **Chưa kiểm chứng PostgreSQL native/Supabase; chưa phê duyệt import chính thức.** Để nghiệm thu môi trường triển khai thật vẫn cần môi trường đích được xác minh an toàn, quyền thao tác cụ thể, catalog/binding nguồn–edition có phê duyệt (S02 chưa giải quyết) và đánh giá chất lượng/ngưỡng phù hợp. Quyền fixture không thay thế các điều kiện này.
