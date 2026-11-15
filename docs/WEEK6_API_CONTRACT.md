# Hợp đồng API Backend Tuần 6 — week6.v1

Cập nhật ngày 15/11/2026 (Asia/Bangkok). Nguồn chuẩn: `schemas.py`, `responses.py`,
`persistent_api.py` và catalog `approved_practice_a1b1_v1.json` trong
`backend/app/tutor_mock/`. Kết quả chạy và giới hạn: [bàn giao](WEEK6_HANDOFF.md).

## Phạm vi và cấu hình

API dùng Auth Tuần 4, Bearer token và PostgreSQL; trả JSON, không phải SSE.
`WEEK6_API_ENABLED=true` mới gắn router vào ứng dụng; mặc định tắt.
`TUTOR_PROVIDER=fake` là mặc định và là provider của nghiệm thu này.

Practice được duyệt duy nhất cho A1–B1, Tin học lớp 3 Cánh Diều, lesson UUID
`91ebfa59-e661-5c7f-90db-696b8e6a781b`. Bật catalog bằng
`WEEK6_PRACTICE_APPROVED_ENABLED=true` chỉ hợp lệ với `APP_ENV=test` và URL
PostgreSQL có host loopback. Mặc định tắt: tạo Practice trả 503
`practice_content_not_approved`. Cờ này không cho phép triển khai production.

Catalog giữ 8 bài theo thứ tự **P01, P03, P04, P02, P05, N01, N02, N03**,
24 hint (H1–H3 mỗi bài), phân bố nhận biết/thông hiểu/vận dụng **3/3/2**.
Đây là nội dung AI do chủ dự án duyệt, không phải trích nguyên văn SGK/VBT.
Không đưa P06–P15 hoặc lesson mới vào phạm vi.

Lesson/free_chat giữ phạm vi Tin học lớp 3–5. Lesson lấy lớp/bộ sách từ catalog
Backend. `WEEK6_LESSON_RAG_ENABLED` vẫn chỉ dành cho test, dùng sáu binding đã
duyệt và kiểm tra hash/catalog; thiếu binding hợp lệ phải fallback. Nghiệm thu
này không gọi retrieval/Supabase/Gemini thật.

## Endpoint và request

| Method | Đường dẫn | Thành công |
|---|---|---|
| POST | `/api/v1/week6/sessions` | 201 tạo mới; 200 lặp lại cùng yêu cầu; `TutorStateView` |
| GET | `/api/v1/week6/sessions/{session_id}` | 200 trạng thái hiện tại |
| POST | `/api/v1/week6/sessions/{session_id}/events` | 200 kết quả cuối; 202 đang xử lý |

Các endpoint yêu cầu `Authorization: Bearer <access_token>` và trả
`Cache-Control: no-store`. Client không gửi `owner_id`/`student_id`.

Tạo Practice (thay UUID sự kiện tạo bằng UUID mới do client sinh):

```json
{
  "mode": "practice",
  "current_lesson_id": "91ebfa59-e661-5c7f-90db-696b8e6a781b",
  "tutor_config": {
    "contract_version": "week6.v1",
    "client_session_id": "7f340576-36ee-494d-8819-b41c5856e08e"
  }
}
```

`title` là tùy chọn. Lesson dùng cùng hình dạng với `mode=lesson`; không gửi
`tutor_config.context` cho lesson/practice. Free chat dùng `mode=free_chat`,
không gắn lesson; có thể gửi `tutor_config.context={grade_level:3,series_code:"CD"}`
hoặc chọn sau bằng `set_context`. Lớp 3–5, bộ sách CD/CTST/KNTT hoặc null.

Mỗi event luôn có `contract_version`, `client_event_id`,
`expected_state_version` và `action`. Lấy version từ Backend; không tự tăng.
Ví dụ bắt đầu Practice:

```json
{
  "contract_version": "week6.v1",
  "client_event_id": "ebbd8f15-79b3-4809-8e54-3ee14c65b6f5",
  "expected_state_version": 0,
  "action": "practice_start"
}
```

| Mode | Action | Trường bổ sung |
|---|---|---|
| practice | practice_start | Không có |
| practice | submit_answer | session_exercise_id, student_answer |
| practice | retry_answer, request_hint, reveal_answer, next | session_exercise_id |
| practice | rephrase | session_exercise_id, source_message_id |
| lesson | explain_concept, give_example, observe, reflect, deepen, recap, ready_for_practice | Không có |
| lesson | rephrase | source_message_id |
| free_chat | chat | content: chuỗi không rỗng, tối đa 4000 ký tự |
| free_chat | set_context | context: {grade_level, series_code?} |

Chỉ gửi trường đúng với action, không thêm null placeholder. Trường thừa bị
từ chối. `session_exercise_id` lấy từ câu hiện tại, không phải `exercise_id`
trong catalog. `source_message_id` phải là `last_hint_message_id` hiện tại.
Chỉ bật thao tác có trong `allowed_actions`; Backend kiểm tra lại toàn bộ.

## Định dạng đáp án

| question_type | student_answer |
|---|---|
| multiple_choice, scenario, image | `{kind:"single_choice",option_id:"..."}` |
| true_false | `{kind:"boolean",value:true}` hoặc false |
| matching | `{kind:"matching",pairs:[{left_id:"...",right_id:"..."}]}` |
| ordering, drag_drop | `{kind:"ordering",item_ids:["..."]}` |
| fill_answer | `{kind:"short_text",text:"..."}` |

Contract giữ tám dạng đã có. Bộ A1–B1 hiện dùng năm dạng: multiple_choice,
matching, true_false, scenario và fill_answer; tám bài không đồng nghĩa tám dạng.
Matching/ordering phải chứa đúng tập ID hiển thị, không thiếu/trùng/thêm.
Backend chấm chính thức, không dùng Gemini chấm hoặc chấm một phần.
N02 chuẩn hóa NFC, khoảng trắng, chữ thường và so với danh sách cụm từ đã
duyệt; frontend không tự suy diễn từ đồng nghĩa hoặc bỏ dấu tiếng Việt.
Không đưa đáp án chuẩn/danh sách chấp nhận xuống client trước khi có quyền.

## D01, D02 và trạng thái Practice

Policy cố định `approved_a1b1_D01_D02_v1`:

- **D01:** trả lời đúng mở `show_answer=true`, `can_explain_solution=true`,
  `permissions_reason=answered_correctly`; câu chuyển `resolved_correct`.
- **D02:** chỉ cho reveal khi đang `incorrect_feedback`, có ít nhất 3 lần
  nộp, đã nhận H3 và có một lần trả lời sai sau khi nhận H3. Đủ điều kiện chỉ
  đặt `reveal_eligible=true`; phải gửi `reveal_answer` mới mở lời giải và chuyển
  `resolved_revealed`, `permissions_reason=approved_reveal_policy`.
- Hai lần sai đầu có thể giao H1/H2; `request_hint` tăng một mức đến H3.
  Nhận H3 sau lần sai thứ ba chưa đủ D02: phải thử lại và nộp sai sau H3.
  `retry_answer` không xóa/tăng số lần nộp; `rephrase` không tăng mức hint.
- Sau câu đã giải chỉ có `next` (nếu còn câu). Câu mới đặt lại attempt/hint/quyền
  của câu hiện tại. Hoàn tất câu thứ tám đặt `session_status=completed`,
  `practice_completion=true`, `completed_count=8`, không còn action.

`learning` trả câu hỏi công khai, `current_sequence_no`, assignment hiện tại,
`question_phase`, `attempt_no`, `last_attempt`, hint và các quyền trên.
`solution_display` chỉ khác null khi cả `show_answer` và
`can_explain_solution` đều true. Thống kê gồm `correct_eventually_count`,
`correct_first_attempt_count`, `revealed_count`, `total_attempts`.

Trước D01/D02, phản hồi/hint/rephrase được Backend tạo xác định, không gọi
provider. Sau khi được phép, provider chỉ nhận lời giải hiển thị đã duyệt.
Không công khai `answer_key`, `grading_rubric`, `accepted_texts`,
`alternative_orders`, snapshot policy/catalog/execution hoặc lease nội bộ.
Catalog/hint bị sửa hoặc thu hồi phải chặn GET, action mới và replay bằng 409.

## Kết quả, lưu và replay

`TutorStateView` gồm `contract_version`, `session_id`, `mode`, `state_version`,
`session_status`, `context`, `context_ready`, `can_send`, `pending_event`,
`allowed_actions`, `learning`.

200 event trả `messages`, `reply_mode`, `state_after`, `event`. Event gồm
`client_event_id`, `status`, `replayed`, `accepted_state_version`. Dùng nội dung
assistant trong `messages` và áp dụng `state_after` kể cả khi fallback: chấm
điểm/trạng thái có thể đã được lưu. Message có id/session_id/role/content/
created_at/is_demo/event_id/tutor; `tutor` chứa response, metadata, source_refs.

202 trả `messages` của user đã nhận, `reply_mode=none`, event,
`state_version`, `can_send=false`; chưa có `state_after` hay assistant cuối.

Lưu UUID và nguyên body trước khi gửi. Nếu mất phản hồi hoặc nhận 202, gửi
lại **cùng UUID, cùng payload và expected_state_version ban đầu**. Replay
trả snapshot kết quả cũ, không chấm/gọi provider/lưu attempt lần nữa. Đổi nội
dung với cùng UUID trả 409 `idempotency_conflict`. Tạo session cũng dùng cơ
chế chống trùng theo chủ sở hữu + client_session_id + payload.

GET sau F5 đọc trạng thái từ PostgreSQL; không tự recovery. POST replay kích
hoạt recovery. Worker có lease còn hạn giữ 202; việc chưa dispatch có thể được
claim một lần. Việc đã dispatch bị gián đoạn nhận fallback
`recovery_after_interruption`, không gọi provider lại. Snapshot cũ từ replay
không phải trạng thái hiện tại; GET để đồng bộ sau khi xử lý replay cũ.

## Lỗi và tích hợp

| HTTP | Code/tình huống | Xử lý |
|---|---|---|
| 401 | Thiếu/sai/hết hạn token, tài khoản vô hiệu hóa | Luồng Auth hiện có |
| 404 | Session người khác/không tồn tại; lesson_not_found | Không tiết lộ tài nguyên người khác |
| 422 | Sai schema/answer, lesson_scope_not_supported, thiếu assignment/source | Sửa request |
| 409 | stale_state, session_busy, idempotency_conflict, assignment_not_current, hint_source_not_current, action_invalid_phase, session_closed, data_revision_conflict | Đọc trạng thái; giữ payload event đang chờ |
| 503 | practice_content_not_approved, database_unavailable | Hiển thị chưa khả dụng |

Lỗi domain có `detail={code,message}`; lỗi validation là danh sách
`detail=[{loc,msg,type}]`, không echo input nhạy cảm. Provider/RAG lỗi thường
trả 200 fallback cùng `reason_code`, ví dụ `provider_timeout`,
`provider_invalid_output`, `insufficient_context`, `retrieval_unavailable`.
Lesson thiếu bằng chứng không tăng bước/hint. `ready_for_practice` chỉ trả
`navigation_intent={kind:"start_practice",lesson_id:...}`, không tự tạo Practice.

Frontend tiếp tục dùng Auth/history Tuần 4, lưu body event chờ xử lý, render
theo state/allowed_actions và mapping đã có. Không đổi frontend trong đợt chốt này.
