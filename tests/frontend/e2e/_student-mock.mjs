// API phía học sinh giả lập, có trạng thái: Gia sư AI / học bài / luyện tập với Tí Bot (week6),
// vở bài tập (chấm theo đáp án, lời giải sau khi nộp), tiến độ (/workbook/progress), lịch sử phiên, điểm yếu.
// Mô phỏng quy tắc chính của backend (chỉ đọc để đối chiếu, không sửa backend):
//  - luyện tập: backend/app/tutor_mock/reducer.py (submit → resolved_correct / incorrect_feedback,
//    sai lần 1–2 thì mở gợi ý mức kế tiếp, retry_answer → awaiting_answer, next, go_to chuyển câu bất kỳ,
//    finish_practice nộp bài sớm, đúng hết các câu → completed; instant_check = mã băm đáp án + gợi ý)
//  - vở bài tập: nộp cả bài một lần, câu tự luận needs_review, lời giải chỉ xem sau khi nộp.
import { createHash, randomUUID } from 'node:crypto'

const now = () => new Date().toISOString()
const needLogin = (fn) => (ctx) => (ctx.me ? fn(ctx) : ctx.send(401, { detail: 'Not authenticated' }))
const error = (send, status, code, message) => send(status, { detail: { code, message } })

/* ------------------------------------------------------------------ */
/* Dữ liệu mẫu                                                          */
/* ------------------------------------------------------------------ */

/** Vở bài tập bài A1-B1 (lớp 3, Cánh Diều): đủ các dạng câu. rule = đáp án đúng; null = tự luận. */
const WORKBOOK_A1_B1 = [
  { id: 'wb-q1', title: 'Câu 1', prompt: 'Thiết bị nào dùng để **di chuyển con trỏ**?', response_mode: 'single_choice',
    options: [{ id: 'A', text: 'Chuột' }, { id: 'B', text: 'Loa' }], rule: ['A'], solution: 'Chuột dùng để di chuyển con trỏ.' },
  { id: 'wb-q2', title: 'Câu 2', prompt: 'Những thiết bị nào dùng để **nhập** thông tin?', response_mode: 'multiple_choice',
    options: [{ id: 'A', text: 'Bàn phím' }, { id: 'B', text: 'Chuột' }, { id: 'C', text: 'Loa' }], rule: ['A', 'B'], solution: 'Bàn phím và chuột là thiết bị vào.' },
  { id: 'wb-q3', title: 'Câu 3', prompt: 'Sắp xếp các bước bật máy tính.', response_mode: 'ordering',
    options: [{ id: 'S2', text: 'Đăng nhập' }, { id: 'S1', text: 'Nhấn nút nguồn' }, { id: 'S3', text: 'Mở phần mềm' }], rule: ['S1', 'S2', 'S3'], solution: 'Nhấn nút nguồn → Đăng nhập → Mở phần mềm.' },
  { id: 'wb-q4', title: 'Câu 4', prompt: 'Nối mỗi thiết bị với việc của nó.', response_mode: 'matching',
    options: [{ id: 'm1', text: 'Nhập chữ', group: 'Bàn phím' }, { id: 'm2', text: 'Hiển thị hình', group: 'Bàn phím' },
      { id: 'm3', text: 'Nhập chữ', group: 'Màn hình' }, { id: 'm4', text: 'Hiển thị hình', group: 'Màn hình' }], rule: ['m1', 'm4'], solution: 'Bàn phím để nhập chữ, màn hình để hiển thị.' },
  { id: 'wb-q5', title: 'Câu 5', prompt: 'Điền tên thiết bị.', response_mode: 'fill',
    options: [{ id: 'f1', text: 'Thiết bị có các phím chữ' }], rule: ['f1:bàn phím'], solution: 'Bàn phím.' },
  { id: 'wb-q6', title: 'Câu 6', prompt: 'Em hãy kể tên một thiết bị ở nhà em.', response_mode: 'written', options: [], rule: null, solution: null },
]

/** Câu luyện tập với Tí Bot (backend dùng 8 câu; frontend không cố định số câu, mock dùng 3 cho nhanh). */
const PRACTICE_PLAN = [
  { public: { question_type: 'multiple_choice', response_mode: 'single_choice', prompt_text: 'Bộ phận nào dùng để gõ chữ?', instruction: null,
    question_payload: { options: [{ id: 'A', text: 'Chuột' }, { id: 'B', text: 'Bàn phím' }, { id: 'C', text: 'Loa' }] } },
    key: { kind: 'single_choice', option_id: 'B' }, solution: { answer_text: 'B. Bàn phím', explanation: 'Bàn phím có các phím chữ để gõ.' } },
  { public: { question_type: 'true_false', response_mode: 'boolean', prompt_text: 'Màn hình dùng để hiển thị hình ảnh.', instruction: null, question_payload: {} },
    key: { kind: 'boolean', value: true }, solution: { answer_text: 'Đúng', explanation: 'Màn hình hiển thị chữ và hình.' } },
  { public: { question_type: 'ordering', response_mode: 'ordering', prompt_text: 'Sắp xếp các bước tắt máy tính.', instruction: null,
    question_payload: { items: [{ id: 'S2', text: 'Chọn Shut down' }, { id: 'S1', text: 'Bấm nút Start' }, { id: 'S3', text: 'Chờ máy tắt hẳn' }] } },
    key: { kind: 'ordering', item_ids: ['S1', 'S2', 'S3'] }, solution: { answer_text: 'Start → Shut down → Chờ máy tắt', explanation: 'Tắt máy đúng cách giúp máy bền.' } },
]

export function studentSeed() {
  return {
    workbook: new Map([['3:CD:A1-B1', WORKBOOK_A1_B1]]),
    /** `${userId}:${questionId}` → tiến độ */
    answers: new Map(),
    /** `${userId}` → điểm yếu (test tự gán) */
    weakPoints: new Map(),
    /** Ép một endpoint lỗi: api.student.fail.set('POST /workbook/lessons/3/CD/A1-B1/submit', 500) */
    fail: new Map(),
  }
}

/* ------------------------------------------------------------------ */
/* Vở bài tập                                                           */
/* ------------------------------------------------------------------ */

const blankProgress = () => ({ version: 0, attempts: 0, status: 'not_started', last_answer: null, is_correct: null, revealed: false, reveal_eligible: false, solution: null })

function gradeWorkbook(question, answer) {
  if (!question.rule) return null
  if (question.response_mode === 'fill') {
    // "f1:  Bàn Phím " → "f1:bàn phím" (bỏ khoảng trắng thừa, không phân biệt hoa thường)
    const norm = (v) => { const i = v.indexOf(':'); return `${v.slice(0, i)}:${v.slice(i + 1).trim().toLocaleLowerCase('vi').replace(/\s+/g, ' ')}` }
    return question.rule.every((expected) => answer.selected.some((value) => norm(value) === norm(expected)))
  }
  if (question.response_mode === 'ordering') return JSON.stringify(answer.selected) === JSON.stringify(question.rule)
  return [...answer.selected].sort().join() === [...question.rule].sort().join()
}

function publicQuestion(question, progress) {
  return {
    id: question.id, title: question.title, prompt: question.prompt, revision: 'r1', context: [], images: [], source_title: 'VBT Tin học 3',
    source_locator: 'tr. 5', source_kind: 'VBT', source_note: null, response_mode: question.response_mode, options: question.options,
    has_solution: !!question.solution, progress,
  }
}

const progressOf = (db, userId, question) => db.answers.get(`${userId}:${question.id}`) ?? blankProgress()

function workbookRows(db, userId) {
  return [...db.workbook.entries()].flatMap(([key, questions]) => {
    const list = questions.map((q) => progressOf(db, userId, q))
    const answered = list.filter((p) => p.attempts > 0)
    if (!answered.length) return []
    const [grade, series, code] = key.split(':')
    return [{ grade_level: Number(grade), series_code: series, lesson_code: code, title: code, total: questions.length, answered: answered.length,
      correct: answered.filter((p) => p.is_correct === true).length, incorrect: answered.filter((p) => p.is_correct === false).length,
      needs_review: answered.filter((p) => p.is_correct === null).length, outdated: 0, updated_at: answered.map((p) => p.updated_at).sort().at(-1) }]
  })
}

/* ------------------------------------------------------------------ */
/* Phiên Tí Bot (week6)                                                 */
/* ------------------------------------------------------------------ */

const HINTS = ['Nhìn kỹ các lựa chọn.', 'Nghĩ xem em dùng nó thế nào.', 'Đáp án liên quan tới việc gõ phím.']

// Cùng quy tắc với backend/app/tutor_mock/domain.py answer_digest().
function answerDigest(sessionExerciseId, key) {
  const canonical = key.kind === 'single_choice' ? ['single_choice', key.option_id]
    : key.kind === 'boolean' ? ['boolean', key.value]
    : ['ordering', key.item_ids]
  return createHash('sha256').update(`${sessionExerciseId}|${JSON.stringify(canonical)}`, 'utf8').digest('hex')
}

const questionStatus = (x) => x.phase === 'resolved_correct' ? 'correct' : x.phase === 'resolved_revealed' ? 'revealed'
  : x.attempts.length || x.hint ? 'in_progress' : 'not_started'

function practiceView(session) {
  const index = session.currentIndex
  const q = index === null ? { phase: null, attempts: [], hint: 0, show: false } : session.questions[index]
  const summary = {
    correct_eventually_count: session.questions.filter((x) => x.phase === 'resolved_correct').length,
    correct_first_attempt_count: session.questions.filter((x) => x.attempts[0]?.is_correct).length,
    revealed_count: session.questions.filter((x) => x.phase === 'resolved_revealed').length,
    total_attempts: session.questions.reduce((sum, x) => sum + x.attempts.length, 0),
  }
  const count = summary.correct_eventually_count + summary.revealed_count
  const plan = index === null ? null : session.plan[index]
  return {
    phase: count === session.plan.length || (index !== null && session.status === 'completed') ? 'completed' : index === null ? 'not_started' : 'in_progress',
    current_sequence_no: index === null ? null : index + 1, current_session_exercise_id: plan?.id ?? null, question_phase: q.phase,
    current_question: plan ? { session_exercise_id: plan.id, ...plan.public } : null, attempt_no: q.attempts.length, last_attempt: q.attempts.at(-1) ?? null,
    hint_level: q.hint, can_explain_solution: q.show, show_answer: q.show, reveal_eligible: false, permissions_reason: q.show ? 'answered_correctly' : 'none',
    last_hint_message_id: q.hintMessage ?? null, solution_display: plan && q.show ? { ...plan.solution, answer_view: null } : null,
    completed_count: count, practice_completion: count === session.plan.length, summary,
    questions: index === null ? [] : session.plan.map((item, i) => ({ session_exercise_id: item.id, sequence_no: i + 1, status: questionStatus(session.questions[i]) })),
    instant_check: plan && session.status === 'active' && !session.noInstantCheck ? { answer_digests: [answerDigest(plan.id, plan.key)], hints: HINTS.map((text, i) => `Gợi ý mức ${i + 1}: ${text}`) } : null,
  }
}

function allowedActions(session) {
  if (session.status !== 'active') return []
  if (session.mode === 'free_chat') return ['chat', 'set_context']
  if (session.mode === 'lesson') return ['explain_concept', 'give_example', 'ready_for_practice']
  if (session.currentIndex === null) return ['practice_start']
  const q = session.questions[session.currentIndex]
  if (q.phase.startsWith('resolved_')) return [...(session.currentIndex < session.plan.length - 1 ? ['next'] : []), 'go_to', 'finish_practice']
  return [q.phase === 'awaiting_answer' ? 'submit_answer' : 'retry_answer', ...(q.hint < 3 ? ['request_hint'] : []), 'go_to', 'finish_practice']
}

export function tutorState(session) {
  const common = {
    contract_version: 'week6.v1', session_id: session.id, state_version: session.version, session_status: session.status,
    context: { grade_level: session.grade, series_code: session.series ?? null, lesson_id: session.lessonId },
    context_ready: !!session.grade || session.mode !== 'free_chat', can_send: session.status === 'active', pending_event: null,
    allowed_actions: allowedActions(session),
  }
  if (session.mode === 'free_chat') return { ...common, mode: 'free_chat', learning: { context_revision: session.grade ? 1 : 0, last_context_message_id: null } }
  if (session.mode === 'lesson') return { ...common, mode: 'lesson', learning: { step: session.step ?? 'intro', hint_level: 0, last_hint_message_id: null, navigation_intent: null } }
  return { ...common, mode: 'practice', learning: practiceView(session) }
}

function message(session, role, content, eventId, extra = {}) {
  return { id: randomUUID(), session_id: session.id, role, content, created_at: new Date(Date.now() + session.messages.length).toISOString(), is_demo: false, event_id: eventId,
    tutor: role === 'assistant' ? { response: { text_display: content, tts_text: content, pedagogical_action: extra.action ?? 'explain' }, metadata: extra.metadata ?? {} } : null }
}

function gradePractice(plan, answer) {
  const key = plan.key
  if (key.kind === 'single_choice') return answer.option_id === key.option_id
  if (key.kind === 'boolean') return answer.value === key.value
  if (key.kind === 'ordering') return JSON.stringify(answer.item_ids) === JSON.stringify(key.item_ids)
  return false
}

/** Áp dụng một sự kiện; trả về tin nhắn mới hoặc chuỗi lỗi. */
function reduce(session, body) {
  const eventId = body.client_event_id
  const say = (text, extra) => [message(session, 'assistant', text, eventId, extra)]
  if (!allowedActions(session).includes(body.action)) return 'action_invalid_phase'
  if (session.mode === 'free_chat') {
    if (body.action === 'set_context') { session.grade = body.context.grade_level; session.series = body.context.series_code ?? null; return [] }
    return [message(session, 'user', body.content, eventId), ...say(`Tí Bot trả lời: ${body.content}`)]
  }
  if (session.mode === 'lesson') {
    if (body.action === 'ready_for_practice') session.step = 'ready_for_practice'
    return [message(session, 'user', `Thao tác: ${body.action}`, eventId), ...say(`Tí Bot thực hiện: ${body.action}`)]
  }
  if (body.action === 'practice_start') {
    session.currentIndex = 0
    session.questions = session.plan.map(() => ({ phase: 'awaiting_answer', attempts: [], hint: 0, show: false }))
    return say('Mình bắt đầu luyện tập nhé!')
  }
  if (body.action === 'finish_practice') { session.status = 'completed'; return say('Em đã nộp bài.') }
  if (body.action === 'go_to') {
    const target = session.plan.findIndex((item) => item.id === body.session_exercise_id)
    if (target < 0 || target === session.currentIndex) return 'assignment_not_current'
    session.currentIndex = target
    return say(`Sang câu ${target + 1} nhé!`)
  }
  const plan = session.plan[session.currentIndex]
  if (body.session_exercise_id !== plan.id) return 'assignment_not_current'
  const q = session.questions[session.currentIndex]
  const hint = (level) => {
    q.hint = level
    const added = say(`Gợi ý mức ${level}: ${HINTS[level - 1]}`,
      { action: 'provide_hint', metadata: { session_exercise_id: plan.id, hint_level: level } })
    q.hintMessage = added[0].id
    return added
  }
  if (body.action === 'submit_answer') {
    const correct = gradePractice(plan, body.student_answer)
    q.attempts.push({ id: randomUUID(), attempt_no: q.attempts.length + 1, is_correct: correct, student_answer: body.student_answer })
    q.phase = correct ? 'resolved_correct' : 'incorrect_feedback'
    if (correct) {
      q.show = true
      if (session.questions.every((x) => x.phase.startsWith('resolved_'))) session.status = 'completed'
      return say('Chính xác!', { action: 'congratulate' })
    }
    // Như backend: sai lần 1–2 thì mở gợi ý mức max(mức hiện tại, số lần làm) nếu cao hơn mức đang mở.
    const target = Math.max(q.hint, q.attempts.length)
    return [...say('Chưa đúng, em thử lại nhé.'), ...(q.attempts.length <= 2 && target > q.hint ? hint(target) : [])]
  }
  if (body.action === 'retry_answer') { q.phase = 'awaiting_answer'; return [] }
  if (body.action === 'request_hint') return hint(q.hint + 1)
  if (body.action === 'next') { session.currentIndex += 1; return say('Sang câu tiếp theo nhé!') }
  return 'action_invalid_phase'
}

const toListItem = (item) => ({ id: item.id, current_lesson_id: item.lessonId, mode: item.mode, status: item.status, started_at: item.created, ended_at: item.status === 'completed' ? item.updated : null, title: item.title, updated_at: item.updated })

function page(items, url) {
  const limit = Number(url.searchParams.get('limit')) || 20
  const start = Number(url.searchParams.get('cursor')) || 0
  return { items: items.slice(start, start + limit), next_cursor: start + limit < items.length ? String(start + limit) : null }
}

const byNewest = (a, b) => b.updated.localeCompare(a.updated)

/* ------------------------------------------------------------------ */
/* Routes                                                               */
/* ------------------------------------------------------------------ */

const studentOnly = (fn) => needLogin((ctx) => {
  const forced = ctx.state.student.fail.get(`${ctx.method} ${ctx.path}`)
  if (forced) return forced === 'offline' ? ctx.route.abort('connectionrefused') : error(ctx.send, forced, 'forced', forced >= 500 ? 'Máy chủ gặp sự cố (giả lập).' : 'Yêu cầu bị từ chối (giả lập).')
  return fn({ ...ctx, db: ctx.state.student })
})

export const studentRoutes = [
  /* ----- Vở bài tập ----- */
  ['GET', /^\/workbook\/progress$/, studentOnly(({ state, db, me, send }) => {
    const lessons = workbookRows(db, me.id)
    const practice = [...state.sessions.values()].filter((s) => s.owner === me.id && s.mode === 'practice' && s.currentIndex !== null).sort(byNewest).map((s) => {
      const view = practiceView(s)
      return { session_id: s.id, lesson_id: s.lessonId, title: s.title, status: s.status, updated_at: s.updated, total: s.plan.length,
        completed: view.completed_count, correct: view.summary.correct_eventually_count, revealed: view.summary.revealed_count }
    })
    const totals = lessons.reduce((sum, row) => {
      for (const key of Object.keys(sum)) sum[key] += row[key]
      return sum
    }, { total: 0, answered: 0, correct: 0, incorrect: 0, needs_review: 0, outdated: 0 })
    return send(200, { lessons, practice_sessions: practice, totals })
  })],
  ['GET', /^\/workbook\/lessons\/\d\/[^/]+\/[^/]+$/, studentOnly(({ db, me, path, send }) => {
    const [, , , grade, series, code] = path.split('/')
    const questions = db.workbook.get(`${grade}:${series}:${decodeURIComponent(code)}`) ?? []
    return send(200, questions.map((q) => publicQuestion(q, progressOf(db, me.id, q))))
  })],
  ['POST', /^\/workbook\/lessons\/\d\/[^/]+\/[^/]+\/submit$/, studentOnly(({ db, me, path, body, send }) => {
    const [, , , grade, series, code] = path.split('/')
    const questions = db.workbook.get(`${grade}:${series}:${decodeURIComponent(code)}`) ?? []
    if (body.answers.length !== questions.length) return error(send, 422, 'workbook_incomplete', 'Em cần trả lời đủ các câu.')
    const progress = {}
    for (const answer of body.answers) {
      const question = questions.find((q) => q.id === answer.question_id)
      const old = progressOf(db, me.id, question)
      if (old.attempts > 0) { progress[question.id] = old; continue }
      const is_correct = gradeWorkbook(question, answer)
      const saved = { ...old, version: old.version + 1, attempts: 1, status: is_correct === null ? 'needs_review' : is_correct ? 'correct' : 'incorrect',
        last_answer: { selected: answer.selected, text: answer.text }, is_correct, reveal_eligible: !!question.solution, updated_at: now() }
      db.answers.set(`${me.id}:${question.id}`, saved)
      progress[question.id] = saved
    }
    return send(200, { progress, replayed: false })
  })],
  ['POST', /^\/workbook\/questions\/[^/]+\/events$/, studentOnly(({ db, me, path, body, send }) => {
    const id = decodeURIComponent(path.split('/')[3])
    const question = [...db.workbook.values()].flat().find((q) => q.id === id)
    if (!question) return error(send, 404, 'not_found', 'Không tìm thấy câu hỏi.')
    const old = progressOf(db, me.id, question)
    if (body.action !== 'reveal' || !old.reveal_eligible) return error(send, 409, 'reveal_not_allowed', 'Em cần nộp bài trước khi xem lời giải.')
    const saved = { ...old, version: old.version + 1, revealed: true, solution: { text: question.solution, images: [] } }
    db.answers.set(`${me.id}:${question.id}`, saved)
    return send(200, { progress: saved, replayed: false })
  })],
  // Tí Bot chấm câu tự luận sau khi nộp: giả lập AI cho 9/10 (câu có chữ "sai" thì 3/10), chấm một lần.
  ['POST', /^\/workbook\/questions\/[^/]+\/ai-grade$/, studentOnly(({ db, me, path, send }) => {
    const id = decodeURIComponent(path.split('/')[3])
    const question = [...db.workbook.values()].flat().find((q) => q.id === id)
    if (!question) return error(send, 404, 'not_found', 'Không tìm thấy câu hỏi.')
    const old = progressOf(db, me.id, question)
    if (!old.attempts || old.is_correct !== null && !old.ai_review) return error(send, 409, 'workbook_not_submitted', 'Em hãy nộp cả bài rồi Tí Bot mới chấm câu này.')
    if (old.ai_review) return send(200, { progress: old, replayed: true })
    const score = /sai/i.test(old.last_answer?.text ?? '') ? 3 : 9
    const ai_review = { score, max_score: 10, verdict: score >= 8 ? 'correct' : 'incorrect', feedback: score >= 8 ? 'Em trả lời đúng ý chính.' : 'Em xem lại đề nhé.',
      has_reference: !!question.solution, graded_by: 'ai', graded_at: now() }
    const saved = { ...old, version: old.version + 1, ai_review, is_correct: score >= 8, status: score >= 8 ? 'correct' : 'incorrect' }
    db.answers.set(`${me.id}:${question.id}`, saved)
    return send(200, { progress: saved, replayed: false })
  })],
  ['GET', /^\/me\/weak-points$/, studentOnly(({ db, me, send }) => send(200, db.weakPoints.get(me.id) ?? []))],

  /* ----- Lịch sử phiên ----- */
  ['GET', /^\/learning-sessions$/, studentOnly(({ state, me, url, send }) => send(200,
    // Như backend: mặc định trả mọi phiên; skip_empty_chats=true bỏ cuộc trò chuyện chưa hỏi câu nào.
    page([...state.sessions.values()].filter((s) => s.owner === me.id
      && (url.searchParams.get('skip_empty_chats') !== 'true' || s.mode !== 'free_chat' || s.messages.length)).sort(byNewest).map(toListItem), url)))],
  ['PATCH', /^\/learning-sessions\/([^/]+)\/title$/, studentOnly(({ state, path, body, send }) => {
    const session = state.sessions.get(path.split('/')[2])
    // Như backend: đổi tên tính là hoạt động mới (updated_at tăng).
    if (session) { session.title = body.title; session.updated = now() }
    return send(200, { id: path.split('/')[2], title: body.title })
  })],

  /* ----- Tí Bot ----- */
  ['POST', /^\/week6\/sessions$/, studentOnly(({ state, me, body, send }) => {
    if (body.mode === 'practice' && !state.practiceReady) {
      return error(send, 503, 'practice_content_not_approved', 'Practice content is not approved.')
    }
    const session = { id: randomUUID(), owner: me.id, mode: body.mode, title: body.title, lessonId: body.current_lesson_id ?? null, grade: body.tutor_config?.context?.grade_level ?? null,
      version: 1, status: 'active', messages: [], created: now(), updated: now(), currentIndex: null, questions: [],
      plan: body.mode === 'practice' ? PRACTICE_PLAN.map((item) => ({ ...item, id: randomUUID() })) : [] }
    state.sessions.set(session.id, session)
    return send(201, tutorState(session))
  })],
  ['GET', /^\/week6\/sessions$/, studentOnly(({ state, me, url, send }) => send(200,
    page([...state.sessions.values()].filter((s) => s.owner === me.id && s.mode === 'free_chat' && s.messages.length > 0).sort(byNewest).map(toListItem), url)))],
  ['GET', /^\/week6\/sessions\/([^/]+)$/, studentOnly(({ state, me, path, send }) => {
    const session = state.sessions.get(path.split('/')[3])
    return session && session.owner === me.id ? send(200, tutorState(session)) : error(send, 404, 'session_not_found', 'Không tìm thấy phiên.')
  })],
  ['GET', /^\/week6\/sessions\/([^/]+)\/messages$/, studentOnly(({ state, me, path, send }) => {
    const session = state.sessions.get(path.split('/')[3])
    return session && session.owner === me.id ? send(200, session.messages) : error(send, 404, 'session_not_found', 'Không tìm thấy phiên.')
  })],
  ['POST', /^\/week6\/sessions\/([^/]+)\/events$/, studentOnly(({ state, path, body, send }) => {
    const session = state.sessions.get(path.split('/')[3])
    if (!session) return error(send, 404, 'session_not_found', 'Không tìm thấy phiên.')
    if (body.expected_state_version !== session.version) return error(send, 409, 'state_version_conflict', 'Phiên đã thay đổi.')
    const added = reduce(session, body)
    if (typeof added === 'string') return error(send, 409, added, 'Thao tác không hợp lệ lúc này.')
    session.version += 1
    session.updated = now()
    session.messages.push(...added)
    return send(200, { event: null, messages: added, reply_mode: 'sync', state_after: tutorState(session) })
  })],
]

/* ------------------------------------------------------------------ */
/* Tạo sẵn dữ liệu cho test                                             */
/* ------------------------------------------------------------------ */

/** Đánh dấu học sinh đã nộp vở bài tập A1-B1; wrong = danh sách id câu làm sai. */
export function seedWorkbook(state, userId, { wrong = [], at = now() } = {}) {
  for (const question of WORKBOOK_A1_B1) {
    const is_correct = question.rule ? !wrong.includes(question.id) : null
    state.student.answers.set(`${userId}:${question.id}`, { ...blankProgress(), version: 1, attempts: 1, last_answer: { selected: [], text: '' },
      status: is_correct === null ? 'needs_review' : is_correct ? 'correct' : 'incorrect', is_correct, reveal_eligible: !!question.solution, updated_at: at })
  }
}

/** Phiên luyện tập của bài: done = số câu đã làm xong (đúng ngay), revealed = số câu xem đáp án. */
export function seedPractice(state, userId, { lessonId = 'lesson-a1-1', title = 'Luyện tập: Các thành phần của máy tính', done = PRACTICE_PLAN.length, revealed = 0, at = now() } = {}) {
  const plan = PRACTICE_PLAN.map((item) => ({ ...item, id: randomUUID() }))
  const questions = plan.map((item, index) => index < done
    ? { phase: index < revealed ? 'resolved_revealed' : 'resolved_correct', attempts: [{ id: randomUUID(), attempt_no: 1, is_correct: index >= revealed, student_answer: item.key }], hint: 1, show: true }
    : { phase: 'awaiting_answer', attempts: [], hint: 0, show: false })
  const finished = done === plan.length
  const session = { id: randomUUID(), owner: userId, mode: 'practice', title, lessonId, grade: null, version: 10, status: finished ? 'completed' : 'active', messages: [],
    created: at, updated: at, plan, questions, currentIndex: finished ? plan.length - 1 : Math.min(done, plan.length - 1) }
  state.sessions.set(session.id, session)
  return session
}

/** Cuộc trò chuyện Gia sư AI đã có tin nhắn. */
export function seedChat(state, userId, { title, at = now() }) {
  const session = { id: randomUUID(), owner: userId, mode: 'free_chat', title, lessonId: null, grade: 3, version: 3, status: 'active', messages: [], created: at, updated: at, plan: [], questions: [], currentIndex: null }
  session.messages.push(message(session, 'user', title, 'e1'), message(session, 'assistant', `Tí Bot trả lời: ${title}`, 'e1'))
  state.sessions.set(session.id, session)
  return session
}
