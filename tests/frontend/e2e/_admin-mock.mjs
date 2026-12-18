// API quản trị giả lập, có trạng thái: thêm / sửa / ẩn / xóa được lưu lại trong bộ nhớ của từng test.
// Mô phỏng các quy tắc chính của backend/app/api/routes/admin.py (chỉ đọc để đối chiếu, không sửa backend):
//  - xóa chủ đề / bài học = ẩn (is_active=false), khôi phục bằng PATCH is_active=true
//  - câu luyện tập mới = draft; sửa nội dung câu đã duyệt → về draft; duyệt cần kiến thức chính + đủ 3 gợi ý
//  - câu Vở bài tập do admin tạo: source_type='vbt', source_locator='admin_workbook', duyệt sẵn
import { randomUUID } from 'node:crypto'
import { LESSON_SEED } from './_fixtures.mjs'

/** PNG 1x1 để trả về cho ảnh tải lên. */
export const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=', 'base64')

const SERIES_NAMES = { CD: 'Cánh Diều', CTST: 'Chân trời sáng tạo', KNTT: 'Kết nối tri thức' }
const now = () => new Date().toISOString()

export function adminSeed() {
  const topics = [
    { id: 't1', textbook_edition_id: 'ed-cd-3', parent_id: null, code: 'A1', title: 'Máy tính và em', sort_order: 1, is_active: true, grade_level: 3, series_code: 'CD' },
    { id: 't2', textbook_edition_id: 'ed-cd-3', parent_id: null, code: 'F1', title: 'Giải quyết vấn đề', sort_order: 2, is_active: true, grade_level: 3, series_code: 'CD' },
    { id: 't3', textbook_edition_id: 'ed-kn-3', parent_id: null, code: 'K1', title: 'Thông tin và xử lý', sort_order: 1, is_active: true, grade_level: 3, series_code: 'KNTT' },
  ]
  const topicOf = { A1: 't1', F1: 't2', K1: 't3' }
  const lessons = LESSON_SEED.map((lesson, index) => ({
    id: lesson.id, curriculum_topic_id: topicOf[lesson.topic_code], code: lesson.code, title: lesson.title, lesson_number: lesson.lesson_number,
    sort_order: index, content_md: null, cover_image_path: null, is_active: true, topic_code: lesson.topic_code, grade_level: lesson.grade_level, series_code: lesson.series_code,
  }))
  const base = { lesson_id: 'lesson-a1-1', source_locator: null, is_active: true, is_reusable: false, created_at: now(), updated_at: now() }
  const exercises = [
    { ...base, id: 'ex-mc', source_type: 'ai', question_type: 'multiple_choice', response_mode: 'single_choice', cognitive_level: 'recognition',
      prompt_text: 'Bộ phận nào dùng để gõ chữ?', question_payload: { options: [{ id: 'A', text: 'Chuột' }, { id: 'B', text: 'Bàn phím' }] },
      answer_key: { kind: 'single_choice', option_id: 'B' }, explanation: 'Bàn phím dùng để gõ chữ.', primary_knowledge_unit_id: 'ku-1', review_status: 'draft' },
    { ...base, id: 'ex-tf', source_type: 'ai', question_type: 'true_false', response_mode: 'boolean', cognitive_level: 'understanding',
      prompt_text: 'Màn hình dùng để hiển thị hình ảnh.', question_payload: {}, answer_key: { kind: 'boolean', value: true },
      explanation: 'Màn hình hiển thị kết quả.', primary_knowledge_unit_id: 'ku-1', review_status: 'approved', is_reusable: true },
  ]
  const workbook = [
    { id: 'wb-src-1', title: 'Câu 1', prompt: 'Em hãy chọn thiết bị dùng để di chuyển con trỏ.', images: [], source_title: 'VBT Tin học 3 Cánh Diều',
      grade_level: 3, series_code: 'CD', lesson_code: 'A1-B1', revision: 'r1', knowledge_unit_id: null, manual: false, graded: true, has_solution: true },
  ]
  const sources = new Map([['wb-src-1', {
    id: 'wb-src-1', prompt_text: 'Em hãy chọn thiết bị dùng để di chuyển con trỏ.', revision: 'r1', solution_text: 'Chuột dùng để di chuyển con trỏ.',
    rule: { mode: 'single_choice', options: [{ id: 'a', text: 'Chuột' }, { id: 'b', text: 'Loa' }], answer: ['a'] },
  }]])
  const units = [
    { id: 'ku-1', code: 'KU3-01', title: 'Các bộ phận của máy tính', grade_level: 3 },
    { id: 'ku-2', code: 'KU3-02', title: 'Sử dụng chuột', grade_level: 3 },
  ]
  return { topics, lessons, exercises, hints: new Map([['ex-tf', ['g1', 'g2', 'g3']]]), workbook, sources, units, uploads: 0, fail: new Map() }
}

/** Danh mục bài cho học sinh (GET /lessons): chỉ bài và chủ đề đang hiện. */
export function catalog(state) {
  const { topics, lessons } = state.admin
  return lessons.flatMap((lesson) => {
    const topic = topics.find((t) => t.id === lesson.curriculum_topic_id)
    if (!lesson.is_active || !topic?.is_active) return []
    return [{ id: lesson.id, code: lesson.code, title: lesson.title, lesson_number: lesson.lesson_number, grade_level: topic.grade_level,
      series_code: topic.series_code, series_name: SERIES_NAMES[topic.series_code], topic_code: topic.code, topic_title: topic.title }]
  })
}

const error = (send, status, code, message) => send(status, { detail: { code, message } })
const adminOnly = (fn) => (ctx) => {
  if (!ctx.me) return ctx.send(401, { detail: 'Not authenticated' })
  if (ctx.me.role !== 'admin') return ctx.send(403, { detail: 'Forbidden' })
  // Test có thể ép một endpoint lỗi: api.admin.fail.set('POST /admin/topics', 500)
  const forced = ctx.state.admin.fail.get(`${ctx.method} ${ctx.path}`)
  if (forced) return error(ctx.send, forced, 'forced', forced >= 500 ? 'Máy chủ gặp sự cố (giả lập).' : 'Yêu cầu bị từ chối (giả lập).')
  return fn({ ...ctx, db: ctx.state.admin })
}
const idAt = (path, index) => decodeURIComponent(path.split('/')[index])
const patch = (row, body, allowed) => { for (const key of allowed) if (key in body) row[key] = body[key]; row.updated_at = now(); return row }

function exerciseFrom(db, body, extra) {
  const row = {
    id: randomUUID(), lesson_id: body.lesson_id, source_type: 'ai', source_locator: null, question_type: body.question_type, response_mode: body.response_mode,
    cognitive_level: body.cognitive_level, prompt_text: body.prompt_text, question_payload: body.question_payload, answer_key: body.answer_key,
    explanation: body.explanation, primary_knowledge_unit_id: body.primary_knowledge_unit_id ?? null, review_status: 'draft',
    is_active: true, is_reusable: false, created_at: now(), updated_at: now(), ...extra,
  }
  db.exercises.push(row)
  return row
}

function manualWorkbookEntry(db, row) {
  const lesson = db.lessons.find((l) => l.id === row.lesson_id)
  return { id: row.id, title: 'Câu do admin biên soạn', prompt: row.prompt_text, images: [], source_title: 'Admin biên soạn', grade_level: lesson.grade_level,
    series_code: lesson.series_code, lesson_code: lesson.code, revision: row.updated_at, knowledge_unit_id: null, manual: true, graded: true, has_solution: !!row.explanation }
}

function move(siblings, item, direction) {
  const list = [...siblings].sort((a, b) => a.sort_order - b.sort_order || a.code.localeCompare(b.code))
  const index = list.indexOf(item)
  const steps = direction === 'up' ? list.slice(0, index).reverse() : list.slice(index + 1)
  const target = steps.find((other) => other.is_active || !item.is_active)
  if (target) { list.splice(index, 1); list.splice(list.indexOf(target) + (direction === 'up' ? 0 : 1), 0, item) }
  list.forEach((other, i) => { other.sort_order = i + 1 })
  return item
}

export const adminRoutes = [
  /* ----- Chủ đề ----- */
  ['GET', /^\/admin\/topics$/, adminOnly(({ db, send }) => send(200, db.topics))],
  ['POST', /^\/admin\/topics$/, adminOnly(({ db, body, send }) => {
    const sibling = db.topics.find((t) => t.textbook_edition_id === body.textbook_edition_id)
    if (!sibling) return error(send, 404, 'not_found', 'Không tìm thấy bộ sách.')
    if (db.topics.some((t) => t.textbook_edition_id === body.textbook_edition_id && t.code === body.code)) return error(send, 409, 'topic_exists', 'Mã chủ đề đã tồn tại trong bộ sách.')
    const topic = { id: randomUUID(), textbook_edition_id: body.textbook_edition_id, parent_id: body.parent_id ?? null, code: body.code, title: body.title,
      sort_order: body.sort_order ?? 0, is_active: true, grade_level: sibling.grade_level, series_code: sibling.series_code }
    db.topics.push(topic)
    return send(201, topic)
  })],
  ['PATCH', /^\/admin\/topics\/[^/]+$/, adminOnly(({ db, path, body, send }) => {
    const topic = db.topics.find((t) => t.id === idAt(path, 3))
    return topic ? send(200, patch(topic, body, ['title', 'sort_order', 'is_active'])) : error(send, 404, 'not_found', 'Không tìm thấy chủ đề.')
  })],
  // Giống máy chủ: đổi chỗ với mục đang hiện liền kề trong cùng bộ sách / chủ đề, đánh số lại 1…n.
  ['POST', /^\/admin\/topics\/[^/]+\/move$/, adminOnly(({ db, path, body, send }) => {
    const topic = db.topics.find((t) => t.id === idAt(path, 3))
    return topic ? send(200, move(db.topics.filter((t) => t.textbook_edition_id === topic.textbook_edition_id), topic, body.direction)) : error(send, 404, 'not_found', 'Không tìm thấy chủ đề.')
  })],
  ['POST', /^\/admin\/lessons\/[^/]+\/move$/, adminOnly(({ db, path, body, send }) => {
    const lesson = db.lessons.find((l) => l.id === idAt(path, 3))
    return lesson ? send(200, move(db.lessons.filter((l) => l.curriculum_topic_id === lesson.curriculum_topic_id), lesson, body.direction)) : error(send, 404, 'not_found', 'Không tìm thấy bài học.')
  })],
  ['DELETE', /^\/admin\/topics\/[^/]+$/, adminOnly(({ db, path, send }) => {
    const topic = db.topics.find((t) => t.id === idAt(path, 3))
    if (!topic) return error(send, 404, 'not_found', 'Không tìm thấy chủ đề.')
    topic.is_active = false
    return send(204)
  })],

  /* ----- Bài học ----- */
  ['GET', /^\/admin\/lessons$/, adminOnly(({ db, url, send }) => {
    const grade = Number(url.searchParams.get('grade_level')) || null
    return send(200, db.lessons.filter((l) => !grade || l.grade_level === grade))
  })],
  ['POST', /^\/admin\/lessons$/, adminOnly(({ db, body, send }) => {
    const topic = db.topics.find((t) => t.id === body.curriculum_topic_id && t.is_active)
    if (!topic) return error(send, 404, 'not_found', 'Không tìm thấy chủ đề.')
    if (db.lessons.some((l) => l.curriculum_topic_id === topic.id && l.code === body.code)) return error(send, 409, 'lesson_exists', 'Mã bài học đã tồn tại trong chủ đề.')
    const lesson = { id: randomUUID(), curriculum_topic_id: topic.id, code: body.code, title: body.title, lesson_number: null, sort_order: body.sort_order ?? 0,
      content_md: body.content_md ?? null, cover_image_path: body.cover_image_path ?? null, is_active: true, topic_code: topic.code, grade_level: topic.grade_level, series_code: topic.series_code }
    db.lessons.push(lesson)
    return send(201, lesson)
  })],
  ['PATCH', /^\/admin\/lessons\/[^/]+$/, adminOnly(({ db, path, body, send }) => {
    const lesson = db.lessons.find((l) => l.id === idAt(path, 3))
    return lesson ? send(200, patch(lesson, body, ['title', 'sort_order', 'content_md', 'cover_image_path', 'is_active'])) : error(send, 404, 'not_found', 'Không tìm thấy bài học.')
  })],
  ['DELETE', /^\/admin\/lessons\/[^/]+$/, adminOnly(({ db, path, send }) => {
    const lesson = db.lessons.find((l) => l.id === idAt(path, 3))
    if (!lesson) return error(send, 404, 'not_found', 'Không tìm thấy bài học.')
    lesson.is_active = false
    return send(204)
  })],
  ['POST', /^\/admin\/uploads$/, adminOnly(({ db, body, send }) => {
    if (!body?.data_base64) return error(send, 422, 'image_invalid', 'Ảnh không hợp lệ.')
    db.uploads += 1
    const name = `upload-${db.uploads}.png`
    return send(201, { path: `lesson-images/${name}`, url: `/api/v1/curriculum/images/${name}` })
  })],

  /* ----- Câu hỏi luyện tập ----- */
  ['GET', /^\/admin\/lessons\/[^/]+\/exercises$/, adminOnly(({ db, path, send }) => send(200, db.exercises.filter((e) => e.lesson_id === idAt(path, 3))))],
  ['POST', /^\/admin\/exercises$/, adminOnly(({ db, body, send }) => send(201, exerciseFrom(db, body)))],
  ['PATCH', /^\/admin\/exercises\/[^/]+$/, adminOnly(({ db, path, body, send }) => {
    const row = db.exercises.find((e) => e.id === idAt(path, 3))
    if (!row) return error(send, 404, 'not_found', 'Không tìm thấy câu hỏi.')
    const content = ['prompt_text', 'question_payload', 'answer_key', 'explanation', 'cognitive_level']
    const touched = content.some((key) => key in body) || ('primary_knowledge_unit_id' in body && body.primary_knowledge_unit_id !== row.primary_knowledge_unit_id)
    if (body.review_status === 'approved') {
      const knowledge = 'primary_knowledge_unit_id' in body ? body.primary_knowledge_unit_id : row.primary_knowledge_unit_id
      if (!(('explanation' in body ? body.explanation : row.explanation) ?? '').trim()) return error(send, 422, 'exercise_explanation_missing', 'Câu hỏi cần có giải thích trước khi duyệt.')
      if (!knowledge) return error(send, 422, 'exercise_knowledge_missing', 'Câu hỏi cần liên kết một kiến thức chính.')
      if ((db.hints.get(row.id) ?? []).length !== 3) return error(send, 422, 'exercise_hints_missing', 'Câu hỏi cần đủ ba gợi ý.')
    }
    patch(row, body, [...content, 'primary_knowledge_unit_id', 'review_status', 'is_active'])
    if (row.review_status === 'approved' && touched && body.review_status !== 'approved') { row.review_status = 'draft'; row.is_reusable = false }
    if (body.review_status === 'approved') row.is_reusable = true
    return send(200, row)
  })],
  ['GET', /^\/admin\/exercises\/[^/]+\/hints$/, adminOnly(({ db, path, send }) => send(200, { exercise_id: idAt(path, 3), hints: db.hints.get(idAt(path, 3)) ?? [] }))],
  ['PUT', /^\/admin\/exercises\/[^/]+\/hints$/, adminOnly(({ db, path, body, send }) => {
    if (!Array.isArray(body.hints) || body.hints.length !== 3 || body.hints.some((h) => !h.trim())) return error(send, 422, 'exercise_hints_invalid', 'Gợi ý không hợp lệ.')
    db.hints.set(idAt(path, 3), body.hints)
    return send(200, { exercise_id: idAt(path, 3), hints: body.hints })
  })],
  ['DELETE', /^\/admin\/exercises\/[^/]+$/, adminOnly(({ db, path, send }) => {
    const row = db.exercises.find((e) => e.id === idAt(path, 3))
    if (!row) return error(send, 404, 'not_found', 'Không tìm thấy câu hỏi.')
    Object.assign(row, { is_active: false, review_status: 'rejected' })
    return send(204)
  })],
  ['GET', /^\/admin\/knowledge-units$/, adminOnly(({ db, url, send }) => {
    const grade = Number(url.searchParams.get('grade_level')) || null
    return send(200, db.units.filter((u) => !grade || u.grade_level === grade))
  })],

  /* ----- Câu Vở bài tập ----- */
  ['GET', /^\/admin\/workbook\/questions$/, adminOnly(({ db, send }) => send(200, db.workbook))],
  ['POST', /^\/admin\/workbook\/questions$/, adminOnly(({ db, body, send }) => {
    const row = exerciseFrom(db, body, { source_type: 'vbt', source_locator: 'admin_workbook', review_status: 'approved', question_payload: { ...body.question_payload, catalog: 'workbook.v1' } })
    db.workbook.push(manualWorkbookEntry(db, row))
    return send(201, row)
  })],
  ['PATCH', /^\/admin\/workbook\/questions\/[^/]+$/, adminOnly(({ db, path, body, send }) => {
    const row = db.exercises.find((e) => e.id === idAt(path, 4) && e.source_locator === 'admin_workbook' && e.is_active)
    if (!row) return error(send, 404, 'not_found', 'Không tìm thấy câu hỏi.')
    patch(row, { ...body, question_payload: { ...body.question_payload, catalog: 'workbook.v1' } }, ['prompt_text', 'question_payload', 'answer_key', 'explanation', 'cognitive_level'])
    const index = db.workbook.findIndex((q) => q.id === row.id)
    db.workbook[index] = manualWorkbookEntry(db, row)
    return send(200, row)
  })],
  ['DELETE', /^\/admin\/workbook\/questions\/[^/]+$/, adminOnly(({ db, path, send }) => {
    const row = db.exercises.find((e) => e.id === idAt(path, 4) && e.source_locator === 'admin_workbook')
    if (!row) return error(send, 404, 'not_found', 'Không tìm thấy câu hỏi.')
    Object.assign(row, { is_active: false, review_status: 'rejected' })
    db.workbook = db.workbook.filter((q) => q.id !== row.id)
    return send(204)
  })],
  ['GET', /^\/admin\/workbook\/source-questions\/[^/]+$/, adminOnly(({ db, path, send }) => {
    const source = db.sources.get(idAt(path, 4))
    return source ? send(200, source) : error(send, 404, 'not_found', 'Không tìm thấy câu hỏi.')
  })],
  ['PATCH', /^\/admin\/workbook\/source-questions\/[^/]+$/, adminOnly(({ db, path, body, send }) => {
    const source = db.sources.get(idAt(path, 4))
    if (!source) return error(send, 404, 'not_found', 'Không tìm thấy câu hỏi.')
    Object.assign(source, { prompt_text: body.prompt_text, rule: body.rule, solution_text: body.solution_text })
    const entry = db.workbook.find((q) => q.id === source.id)
    Object.assign(entry, { prompt: body.prompt_text, has_solution: !!body.solution_text })
    return send(200, { id: source.id, prompt: body.prompt_text })
  })],
  ['DELETE', /^\/admin\/workbook\/source-questions\/[^/]+$/, adminOnly(({ db, path, send }) => {
    const id = idAt(path, 4)
    if (!db.sources.has(id)) return error(send, 404, 'not_found', 'Không tìm thấy câu hỏi.')
    db.sources.delete(id)
    db.workbook = db.workbook.filter((q) => q.id !== id)
    return send(204)
  })],
  ['PUT', /^\/admin\/workbook\/questions\/[^/]+\/knowledge$/, adminOnly(({ db, path, body, send }) => {
    const entry = db.workbook.find((q) => q.id === idAt(path, 4))
    if (!entry) return error(send, 404, 'not_found', 'Không tìm thấy câu hỏi.')
    entry.knowledge_unit_id = body.knowledge_unit_id
    return send(200, { question_id: entry.id, knowledge_unit_id: body.knowledge_unit_id })
  })],
  ['DELETE', /^\/admin\/workbook\/questions\/[^/]+\/knowledge$/, adminOnly(({ db, path, send }) => {
    const entry = db.workbook.find((q) => q.id === idAt(path, 4))
    if (entry) entry.knowledge_unit_id = null
    return send(204)
  })],

  /* ----- Học sinh ----- */
  ['GET', /^\/admin\/students$/, adminOnly(({ state, send }) => send(200,
    [...state.users.values()].filter((user) => user.student.role === 'student').map((user) => ({
      id: user.student.id, email: user.student.email, name: user.student.name, is_active: user.active,
      grade_level: state.profiles.get(user.student.id)?.grade_level ?? null, school: state.profiles.get(user.student.id)?.school || null,
      lessons_started: user.started ?? 1, lessons_completed: user.completed ?? 0,
    }))))],
  ['PATCH', /^\/admin\/students\/[^/]+$/, adminOnly(({ state, path, body, send }) => {
    const user = [...state.users.values()].find((item) => item.student.id === idAt(path, 3) && item.student.role === 'student')
    if (!user) return error(send, 404, 'not_found', 'Không tìm thấy học sinh.')
    // Như backend (StudentPatch): chỉ nhận is_active, trường khác bị từ chối.
    if (Object.keys(body).some((key) => key !== 'is_active')) return error(send, 422, 'admin_update_invalid', 'Nội dung cập nhật không hợp lệ.')
    if ('is_active' in body) {
      user.active = body.is_active
      if (!user.active) for (const [token, student] of state.tokens) if (student.id === user.student.id) state.tokens.delete(token)
    }
    return send(200, { id: user.student.id, is_active: user.active })
  })],
  ['POST', /^\/admin\/students\/[^/]+\/reset-password$/, adminOnly(({ state, path, body, send }) => {
    const user = [...state.users.values()].find((item) => item.student.id === idAt(path, 3) && item.student.role === 'student')
    if (!user) return error(send, 404, 'not_found', 'Không tìm thấy học sinh.')
    if ((body.new_password ?? '').length < 8) return send(422, { detail: [{ msg: 'too short' }] })
    user.password = body.new_password
    for (const [token, student] of state.tokens) if (student.id === user.student.id) state.tokens.delete(token)
    return send(204)
  })],
]
