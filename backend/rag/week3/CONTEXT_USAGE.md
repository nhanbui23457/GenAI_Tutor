# Sử dụng câu MVP có ngữ cảnh

Kiểm tra ngày 18/10/2026: **10 câu phụ thuộc**, trong đó **6 câu dùng lại hình ở câu ngữ cảnh** (4 ảnh nguồn khác nhau), 4 câu dùng lại tình huống hoặc yêu cầu thực hành. Metadata hiện đủ; không chép thêm ảnh hay lời giải vào question chunk và không đổi dataset.

## Những câu cần lấy kèm ngữ cảnh

| Câu cần sử dụng (`unit_key`) | Câu ngữ cảnh | Nội dung cần lấy từ question ngữ cảnh |
|---|---|---|
| `vbt-kntt3-B2-2` | `vbt-kntt3-B2-1` | Tình huống An chạm nồi nóng rồi rụt tay; không có ảnh |
| `vbt-kntt3-B2-4` | `vbt-kntt3-B2-3` | Tình huống Khoa đi biển và ảnh bảng nối của câu 3; câu 4 còn có ảnh bảng riêng |
| `vbt-kntt3-B2-9` | `vbt-kntt3-B2-8` | Tình huống nồi cơm chuyển chế độ; không có ảnh |
| `vbt-ctst3-B8-2`, `vbt-ctst3-B8-3`, `vbt-ctst3-B8-4` | `vbt-ctst3-B8-1` | Hình 2 cửa sổ thư mục; câu 3 còn có Hình 3 để điền riêng |
| `vbt-cd4-E1-B2-13` | `vbt-cd4-E1-B1-7` | Yêu cầu tạo ba trang của tệp Mi thuat; ảnh thực hành do học sinh tự chọn |
| `vbt-cd4-E1-B3-16` | `vbt-cd4-E1-B1-7`, `vbt-cd4-E1-B2-13` | Yêu cầu ba trang đầu và trang 4; phải lấy ngữ cảnh theo chuỗi, tránh lặp câu 7 |
| `vbt-cd5-C2-B1-14` | `vbt-cd5-C2-B1-13` | Hình 1 cây thư mục và yêu cầu sắp xếp; học sinh dùng kết quả mình làm ở câu 13, không tự đưa solution vào đề |
| `vbt-cd5-F-B3-12` | `vbt-cd5-F-B3-11` | Ảnh Fish với các trang phục; giữ thêm ảnh bốn lựa chọn lệnh thuộc câu 12 |

`has_image=false` chỉ có nghĩa là chunk hiện tại không có ảnh riêng; không có nghĩa toàn bộ câu hỏi cùng ngữ cảnh không cần ảnh. Bốn ảnh ngữ cảnh được định vị trong metadata của KNTT3 B2-3 (đoạn Word 187), CTST3 B8-1 (360), CD5 C2-B1-13 (320) và CD5 F-B3-11 (865). Đường dẫn và SHA-256 thực tế lấy từ `metadata.images`, không tự suy ra từ tên câu.

## Lấy đủ đề và ảnh bằng metadata hiện có

1. Chỉ sử dụng bản xuất khi `mvp_validation_report.json` có `status="passed"`, `complete=true` và `mvp_sha256` khớp SHA-256 của file dataset. Nếu lần xuất gần nhất thất bại, báo cáo là `failed`; file dataset trước đó có thể vẫn còn nhưng không được coi là bản xuất mới hợp lệ. Trạng thái `running` cũng không được chấp nhận.
2. Tạo chỉ mục theo `id` cho các chunk `content_type="question"`. Bắt đầu từ ID câu được chọn, theo `metadata.context_question_ids` đệ quy; lấy các câu ngữ cảnh trước, câu chính sau, mỗi ID một lần. `context_unit_keys` là nhãn đối chiếu, không thay thế liên kết ID.
3. Với **từng question trong kết quả**, giữ nguyên `content`, `title`, metadata nguồn và tất cả `metadata.images`. Đọc ảnh theo đường dẫn tương đối so với thư mục chứa dataset (`output/`), kiểm tra SHA-256 với metadata và danh mục `assets`. Không chỉ lấy ảnh của câu chính.
4. Chỉ mục ở bước 2 không chứa solution. Khi cần hiển thị lời giải sau khi học sinh trả lời, tra riêng solution bằng `parent_question_id`; không gộp nó hoặc ảnh của nó vào gói đề/ngữ cảnh.

Ví dụ minh họa bằng Python, chạy sau cổng validation trên (không thêm API hay thay schema):

```python
questions = {c["id"]: c for c in dataset["rag_chunks"]
             if c["content_type"] == "question"}

def question_context(question_id):
    result, seen, visiting = [], set(), set()

    def visit(cid):
        if cid in visiting:
            raise ValueError("Cyclic question context")
        if cid in seen:
            return
        question = questions[cid]  # ID thiếu hoặc trỏ tới solution sẽ bị từ chối.
        visiting.add(cid)
        for parent_id in question["metadata"]["context_question_ids"]:
            visit(parent_id)
        visiting.remove(cid)
        seen.add(cid)
        result.append(question)

    visit(question_id)
    return result

bundle = question_context(selected_question_id)
for question in bundle:
    # Hiển thị cả nội dung lẫn các ảnh của từng câu trong bundle.
    text = question["content"]
    image_refs = question["metadata"]["images"]
```

Ví dụ Fish: `ef9cd111-6f1f-5460-8a72-5a54646c1340` lấy kèm question `0c432973-398d-5835-ae38-1833bbf658a7`. Kết quả gồm hai question, hai ảnh: trang phục Fish và bốn lựa chọn lệnh. Không lấy solution của câu 11 hoặc 12.

## Kiểm thử đã bổ sung

`test_mvp_dataset.py` kiểm tra đủ 10 quan hệ, toàn bộ chuỗi ngữ cảnh và ảnh sau xuất; từ chối mất cả keys/IDs, mất ảnh của câu ngữ cảnh, ID trỏ tới solution, thay ảnh đề bằng ảnh lời giải, thiếu file ảnh hoặc sai checksum. Kiểm thử bỏ một câu độc lập xác nhận 249 câu bị từ chối cả khi gọi `build()` lẫn CLI, đồng thời thay báo cáo thành công cũ bằng báo cáo thất bại. Dataset hợp lệ vẫn giữ nguyên 653 chunk.
