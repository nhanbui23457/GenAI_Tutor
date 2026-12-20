export type Student = {
  id: string
  email: string
  name: string
  avatar_url: string | null
  created_at: string
  role: 'student' | 'admin'
}

export type LearningSession = {
  id: string
  current_lesson_id: string | null
  mode: string
  status: string
  started_at: string
  ended_at: string | null
  title: string
  updated_at: string
}

export type Message = {
  id: string
  session_id: string
  role: 'user' | 'assistant'
  content: string
  created_at: string
  is_demo: boolean
}

export type Page<T> = { items: T[]; next_cursor: string | null }
/** Đơn vị kiến thức gắn với một bài (GET /lessons/{id}/knowledge-units). */
export type KnowledgeUnit = {
  id: string
  code: string
  title: string
  learning_objective: string
  scope: string
  notes: string | null
}

/** Hồ sơ trên máy chủ (GET/PATCH /profile). Lớp chỉ nhận 3–5. */
export type StudentProfile = { name: string; grade_level: number | null; school: string }

/** Vở bài tập (/workbook): câu hỏi, bài làm đã lưu và lời giải sau khi đủ điều kiện. */
export type WorkbookProgress = {
  version: number
  attempts: number
  status: 'not_started' | 'correct' | 'incorrect' | 'needs_review'
  last_answer: { selected: string[]; text: string } | null
  is_correct: boolean | null
  revealed: boolean
  reveal_eligible: boolean
  solution: { text: string; images: string[] } | null
  /** Câu tự luận: kết quả Tí Bot (AI) chấm sau khi em nộp cả bài. */
  ai_review?: WorkbookAiReview | null
  previous_submissions?: Array<{ revision: string; attempts: number; is_correct: boolean | null; last_answer: { selected: string[]; text: string } | null }>
}
export type WorkbookAiReview = {
  score: number; max_score: number; verdict: 'correct' | 'partially_correct' | 'incorrect'
  feedback: string; has_reference: boolean; graded_by: 'ai'; graded_at: string
}
export type WorkbookQuestion = {
  id: string
  title: string
  prompt: string
  revision: string
  context: Array<{ title: string; content: string }>
  images: string[]
  source_title: string
  source_locator: string
  source_kind: 'VBT' | 'SGK'
  source_note: string | null
  response_mode: 'single_choice' | 'multiple_choice' | 'ordering' | 'matching' | 'fill' | 'written'
  options: Array<{ id: string; text: string; group?: string; image_url?: string }>
  has_solution: boolean
  progress: WorkbookProgress
}
export type WorkbookEvent = {
  event_id: string
  revision: string
  expected_version: number
  action: 'submit' | 'reveal'
  selected?: string[]
  text?: string
}
export type WorkbookLessonAnswer = { question_id: string; revision: string; selected: string[]; text: string }
export type WorkbookLessonSubmit = { event_id: string; answers: WorkbookLessonAnswer[] }

/* ---------- Nội dung bài học (/curriculum) ---------- */
export type SeriesCode = 'CD' | 'CTST' | 'KNTT'
export type StudySection = {
  id: string; title: string; content: string; content_type: 'theory' | 'summary'
  source_title: string; page_start: number | null; page_end: number | null
}
export type StudyLesson = {
  grade_level: number
  series_code: SeriesCode
  lesson_code: string
  topic_code: string
  title: string
  section_count: number
  /** Có giá trị khi bài đủ câu hỏi đã duyệt để luyện tập với Tí Bot; null thì chưa luyện được. */
  practice_lesson_id: string | null
  workbook_question_count: number
  workbook_auto_count: number
  workbook_source_kind: 'VBT' | 'SGK'
  page_start: number | null
  page_end: number | null
  document_url: string | null
  cover_image_url: string | null
}
export type StudyDetail = StudyLesson & { sections: StudySection[]; content_md: string | null }

/* ---------- Tiến độ (/workbook/progress, /me/weak-points) ---------- */
export type ProgressCounts = { total: number; answered: number; correct: number; incorrect: number; needs_review: number; outdated: number }
export type LessonProgressRow = ProgressCounts & {
  grade_level: number; series_code: SeriesCode; lesson_code: string; title: string; updated_at: string | null
}
export type PracticeSessionSummary = {
  session_id: string; lesson_id: string | null; title: string; status: string; updated_at: string
  total: number; completed: number; correct: number; revealed: number
}
export type LearningProgressData = { lessons: LessonProgressRow[]; practice_sessions: PracticeSessionSummary[]; totals: ProgressCounts }
export type WeakPoint = {
  knowledge_unit_id: string; code: string; title: string; grade_level: number; status: string
  mastery_score: number; attempts_count: number; correct_count: number
  review_question: { question_id: string; grade_level: number; series_code: SeriesCode; lesson_code: string } | null
}

/* ---------- Quản trị (/admin/*) ---------- */
export type AdminTopic = {
  id: string; textbook_edition_id: string; parent_id: string | null; code: string; title: string
  sort_order: number; is_active: boolean; grade_level: number; series_code: SeriesCode
}
export type AdminLesson = {
  id: string; curriculum_topic_id: string; code: string; title: string; lesson_number: number | null
  sort_order: number; content_md: string | null; cover_image_path: string | null; is_active: boolean
  topic_code: string; grade_level: number; series_code: SeriesCode
}
export type ExerciseQuestionType = 'multiple_choice' | 'true_false' | 'image' | 'matching' | 'drag_drop' | 'fill_answer' | 'ordering' | 'scenario'
export type ExerciseResponseMode = 'single_choice' | 'multi_choice' | 'boolean' | 'short_text' | 'matching' | 'ordering' | 'drag_drop' | 'hotspot'
export type CognitiveLevel = 'recognition' | 'understanding' | 'application'
export type ReviewStatus = 'draft' | 'pending_review' | 'approved' | 'rejected'
export type AdminExercise = {
  id: string; lesson_id: string; source_type: 'sgk' | 'vbt' | 'ai'; source_locator: string | null; question_type: ExerciseQuestionType
  response_mode: ExerciseResponseMode; cognitive_level: CognitiveLevel | null; prompt_text: string
  question_payload: Record<string, unknown>; answer_key: Record<string, unknown>; explanation: string | null
  primary_knowledge_unit_id?: string | null
  review_status: ReviewStatus; is_active: boolean; is_reusable: boolean; created_at: string; updated_at: string
  auto_gradable?: boolean
}
export type AdminExerciseInput = {
  lesson_id: string; question_type: ExerciseQuestionType
  response_mode: 'single_choice' | 'boolean' | 'matching' | 'ordering' | 'short_text'
  cognitive_level: CognitiveLevel; prompt_text: string
  question_payload: Record<string, unknown>; answer_key: Record<string, unknown>
  explanation: string | null; primary_knowledge_unit_id?: string | null
}
export type AdminStudent = {
  id: string; email: string; name: string; is_active: boolean
  grade_level: number | null; school: string | null; lessons_started: number; lessons_completed: number
}
export type AdminKnowledgeUnit = { id: string; code: string; title: string; grade_level: number }
export type AdminWorkbookQuestion = {
  id: string; title: string; prompt: string; images: string[]; source_title: string
  grade_level: number; series_code: SeriesCode; lesson_code: string; revision: string; knowledge_unit_id: string | null
  manual: boolean; graded: boolean; has_solution: boolean
}
export type WorkbookSourceRule = {
  mode: 'single_choice' | 'multiple_choice' | 'ordering' | 'matching' | 'fill'
  options: { id: string; text: string; group?: string }[]
  answer: string[]
  [key: string]: unknown
}
export type WorkbookSourceEdit = {
  id: string; prompt_text: string; rule: WorkbookSourceRule | null
  solution_text: string | null; revision: string
  /** Ảnh lời giải gốc (data URI) để admin đối chiếu; chỉ đọc. */
  solution_images?: string[]
  /** Máy chủ có AI (Gemini) để soạn nháp lời giải hay không. */
  ai_available?: boolean
}

export type LessonCatalogItem = {
  id: string
  code: string
  title: string
  lesson_number: number | null
  grade_level: number
  series_code: 'CD' | 'CTST' | 'KNTT'
  series_name: string
  topic_code: string
  topic_title: string
}

export type TutorMode = 'lesson' | 'practice' | 'free_chat'
export type TutorAction =
  | 'explain_concept' | 'give_example' | 'observe' | 'reflect' | 'deepen'
  | 'recap' | 'rephrase' | 'ready_for_practice' | 'practice_start'
  | 'submit_answer' | 'retry_answer' | 'request_hint' | 'reveal_answer'
  | 'next' | 'go_to' | 'finish_practice' | 'chat' | 'set_context'

export type TutorItem = { id: string; text: string }
export type TutorQuestion = {
  session_exercise_id: string
  question_type: 'multiple_choice' | 'true_false' | 'image' | 'matching' | 'drag_drop' | 'fill_answer' | 'ordering' | 'scenario'
  response_mode: 'single_choice' | 'boolean' | 'matching' | 'ordering' | 'short_text'
  prompt_text: string
  instruction: string | null
  question_payload:
    | { options: TutorItem[] }
    | { image_options: Array<{ id: string; label: string; media_ref: string }> }
    | { left_items: TutorItem[]; right_items: TutorItem[] }
    | { items: TutorItem[] }
    | Record<string, never>
}
export type TutorAnswer =
  | { kind: 'single_choice'; option_id: string }
  | { kind: 'boolean'; value: boolean }
  | { kind: 'matching'; pairs: Array<{ left_id: string; right_id: string }> }
  | { kind: 'ordering'; item_ids: string[] }
  | { kind: 'short_text'; text: string }
/** Đoạn SGK mà câu trả lời đã dùng; book_* là tên sách và số trang in trên sách. */
export type TutorSourceRef = {
  chunk_id: string
  book_title?: string | null
  book_page_start?: number | null
  book_page_end?: number | null
}
export type TutorMessage = {
  id: string
  session_id: string
  role: 'user' | 'assistant'
  content: string
  created_at: string
  is_demo: boolean
  event_id: string
  tutor: { response: { text_display: string; tts_text: string }; metadata?: Record<string, unknown>; source_refs?: TutorSourceRef[] } | null
}
export type TutorPendingEvent = { client_event_id: string; status: string; replayed: boolean; accepted_state_version: number }
export type LessonTutorState = { step: string; hint_level: number; last_hint_message_id: string | null; navigation_intent: { kind: 'start_practice'; lesson_id: string } | null }
// Trạng thái từng câu (hàng số câu 1–8) và dữ liệu để trang tự chấm ngay: chỉ có mã băm
// một chiều của đáp án đúng (không phải đáp án thô) cùng 3 mức gợi ý đã duyệt của câu đang làm.
export type PracticeQuestionStatus = { session_exercise_id: string; sequence_no: number; status: 'not_started' | 'in_progress' | 'correct' | 'revealed' }
export type PracticeInstantCheck = { answer_digests: string[]; hints: string[] }
export type PracticeTutorState = { phase: 'not_started' | 'in_progress' | 'completed'; current_sequence_no: number | null; current_session_exercise_id: string | null; question_phase: string | null; current_question: TutorQuestion | null; attempt_no: number; last_attempt: { id: string; attempt_no: number; is_correct: boolean; student_answer: TutorAnswer } | null; hint_level: number; can_explain_solution: boolean; show_answer: boolean; reveal_eligible: boolean; permissions_reason: string; last_hint_message_id: string | null; solution_display: { answer_text: string; explanation: string; answer_view: TutorAnswer | null } | null; completed_count: number; practice_completion: boolean; summary: { correct_eventually_count: number; correct_first_attempt_count: number; revealed_count: number; total_attempts: number }; questions?: PracticeQuestionStatus[]; instant_check?: PracticeInstantCheck | null }
type TutorSessionCommon = {
  contract_version: 'week6.v1'
  session_id: string
  state_version: number
  session_status: 'active' | 'completed' | 'abandoned'
  context: { grade_level: number | null; series_code: string | null; lesson_id: string | null }
  context_ready: boolean
  can_send: boolean
  pending_event: TutorPendingEvent | null
  allowed_actions: TutorAction[]
}
export type TutorSessionState =
  | (TutorSessionCommon & { mode: 'lesson'; learning: LessonTutorState })
  | (TutorSessionCommon & { mode: 'practice'; learning: PracticeTutorState })
  | (TutorSessionCommon & { mode: 'free_chat'; learning: { context_revision: number; last_context_message_id: string | null } })
export type TutorEventBody = {
  contract_version: 'week6.v1'
  client_event_id: string
  expected_state_version: number
  action: TutorAction
  content?: string
  session_exercise_id?: string
  student_answer?: TutorAnswer
  source_message_id?: string
  context?: { grade_level: number; series_code?: string | null }
}
export type TutorEventResponse =
  | { event: TutorSessionState['pending_event']; messages: TutorMessage[]; reply_mode: string; state_after: TutorSessionState }
  | { event: TutorSessionState['pending_event']; messages: TutorMessage[]; reply_mode: 'none'; state_version: number; can_send: false }

export type TutorSessionCreateBody = {
  mode: TutorMode
  current_lesson_id?: string
  title?: string
  tutor_config: { contract_version: 'week6.v1'; client_session_id: string; context?: { grade_level: number; series_code?: 'CD' | 'CTST' | 'KNTT' | null } }
}
type LoginResult = { access_token: string; token_type: 'bearer'; expires_in: number; student: Student }

const API_BASE = (import.meta.env.VITE_API_URL || '/api/v1').replace(/\/$/, '')
/** Mã lỗi 401 nghĩa là "nhập sai", không phải phiên đăng nhập hết hạn. */
const NOT_SESSION_401 = new Set(['current_password_invalid', 'invalid_credentials'])

/** Đường dẫn /api/v1/... backend trả về (ảnh, PDF) → địa chỉ gọi được từ frontend. */
export const apiUrl = (path: string) => (path.startsWith('/api/v1') ? `${API_BASE}${path.slice('/api/v1'.length)}` : path)
const q = encodeURIComponent
const json = (method: string, body?: unknown): RequestInit => ({ method, ...(body === undefined ? {} : { body: JSON.stringify(body) }) })
const TOKEN_KEY = 'genai-access-token'
const EXPIRY_KEY = 'genai-token-expires-at'
const STUDENT_KEY = 'genai-student'
export const AUTH_EXPIRED_EVENT = 'genai-auth-expired'
const AUTH_CHANGED_EVENT = 'genai-auth-changed'

function readCachedStudent(): Student | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(STUDENT_KEY) ?? 'null') as Student | null
    return value && typeof value.id === 'string' && (value.role === 'student' || value.role === 'admin') ? value : null
  } catch {
    return null
  }
}

// Survives reloads within this tab. Never store a password or log a token.
export const tokenStore = {
  get: () => sessionStorage.getItem(TOKEN_KEY),
  expiresAt: () => Number(sessionStorage.getItem(EXPIRY_KEY)) || 0,
  /** Tài khoản của lần đăng nhập này, để tải lại trang (F5) hiện ngay, không chờ máy chủ. */
  student: () => (sessionStorage.getItem(TOKEN_KEY) ? readCachedStudent() : null),
  saveStudent: (student: Student) => {
    try {
      sessionStorage.setItem(STUDENT_KEY, JSON.stringify(student))
    } catch {
      // Không lưu được thì lần tải lại sau chỉ phải chờ máy chủ như cũ.
    }
  },
  save: (result: LoginResult) => {
    sessionStorage.setItem(TOKEN_KEY, result.access_token)
    sessionStorage.setItem(EXPIRY_KEY, String(Date.now() + result.expires_in * 1000))
    sessionStorage.removeItem(STUDENT_KEY)
    window.dispatchEvent(new Event(AUTH_CHANGED_EVENT))
  },
  clear: () => {
    sessionStorage.removeItem(TOKEN_KEY)
    sessionStorage.removeItem(EXPIRY_KEY)
    sessionStorage.removeItem(STUDENT_KEY)
    window.dispatchEvent(new Event(AUTH_CHANGED_EVENT))
  },
}

export function expireLogin() {
  tokenStore.clear()
  window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT))
}

export class ApiError extends Error {
  status: number
  uncertain: boolean
  code?: string
  constructor(message: string, status = 0, uncertain = false, code?: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.uncertain = uncertain
    this.code = code
  }
}

export function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Có lỗi xảy ra. Vui lòng thử lại.'
}

function responseError(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return 'Thông tin chưa hợp lệ. Vui lòng kiểm tra các trường đã nhập.'
  if (detail && typeof detail === 'object' && 'message' in detail && typeof detail.message === 'string') return detail.message
  return status >= 500 ? 'Dịch vụ tạm thời không khả dụng. Vui lòng thử lại sau.' : `Không thể hoàn tất yêu cầu (${status}).`
}

async function request<T>(path: string, options: RequestInit = {}, authenticated = true, timeoutMs = 20000): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body) headers.set('Content-Type', 'application/json')
  const token = authenticated ? tokenStore.get() : null
  if (authenticated) {
    if (!token || (tokenStore.expiresAt() && tokenStore.expiresAt() <= Date.now())) {
      expireLogin()
      throw new ApiError('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.', 401)
    }
    headers.set('Authorization', `Bearer ${token}`)
  }
  const controller = new AbortController()
  const abort = () => controller.abort()
  if (options.signal?.aborted) controller.abort()
  options.signal?.addEventListener('abort', abort, { once: true })
  const timeout = window.setTimeout(abort, timeoutMs)
  try {
    const response = await fetch(`${API_BASE}${path}`, { ...options, headers, signal: controller.signal, cache: 'no-store' })
    const body: unknown = response.status === 204 ? null : await response.json().catch(() => null)
    if (response.status === 401 && authenticated) {
      const code = (body as { detail?: { code?: string } } | null)?.detail?.code
      // 401 do nhập sai (vd. mật khẩu hiện tại) không phải phiên hết hạn: báo lỗi, không đăng xuất.
      if (code && NOT_SESSION_401.has(code)) throw new ApiError(responseError(body, 401), 401, false, code)
      // Ignore a late response belonging to a previous login.
      if (tokenStore.get() === token) expireLogin()
      throw new ApiError('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.', 401)
    }
    // Discard private responses from an account that has since logged out/switched.
    if (authenticated && tokenStore.get() !== token) throw new ApiError('Phiên đăng nhập đã thay đổi.', 401)
    if (!response.ok) {
      const code = (body as { detail?: { code?: string } } | null)?.detail?.code
      throw new ApiError(responseError(body, response.status), response.status, response.status >= 500, code)
    }
    if (response.status === 204) return undefined as T
    if (body === null) throw new ApiError('Phản hồi máy chủ không hợp lệ. Vui lòng tải lại dữ liệu.', response.status, true)
    return body as T
  } catch (error) {
    if (error instanceof ApiError || options.signal?.aborted) throw error
    throw new ApiError('Không kết nối được máy chủ hoặc yêu cầu quá thời gian. Vui lòng kiểm tra kết nối.', 0, true)
  } finally {
    window.clearTimeout(timeout)
    options.signal?.removeEventListener('abort', abort)
  }
}

const pageQuery = (limit: number, cursor?: string | null) => {
  const query = new URLSearchParams({ limit: String(limit) })
  if (cursor) query.set('cursor', cursor)
  return `?${query}`
}

type StreamEvent =
  | { type: 'delta'; content: string }
  | { type: 'done'; message?: Message }
  | { type: 'error'; message?: string }

async function streamRequest(
  id: string,
  content: string,
  onDelta: (text: string) => void,
  signal?: AbortSignal,
): Promise<Message | null> {
  const token = tokenStore.get()
  if (!token || (tokenStore.expiresAt() && tokenStore.expiresAt() <= Date.now())) {
    expireLogin()
    throw new ApiError('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.', 401)
  }
  if (signal?.aborted) throw new ApiError('Yêu cầu Stream đã bị hủy.', 0, false)

  const controller = new AbortController()
  let reader: ReadableStreamDefaultReader<Uint8Array> | undefined
  const abort = () => {
    controller.abort()
    if (reader) void reader.cancel().catch(() => {})
  }
  const authChanged = () => { if (tokenStore.get() !== token) abort() }
  signal?.addEventListener('abort', abort, { once: true })
  window.addEventListener(AUTH_CHANGED_EVENT, authChanged)
  let requestStarted = false
  let completed = false
  let timeout = window.setTimeout(abort, 20000)
  const resetTimeout = () => {
    window.clearTimeout(timeout)
    timeout = window.setTimeout(abort, 20000)
  }
  const assertCurrent = () => {
    if (tokenStore.get() !== token) throw new ApiError('Phiên đăng nhập đã thay đổi.', 401)
    if (tokenStore.expiresAt() && tokenStore.expiresAt() <= Date.now()) {
      expireLogin()
      throw new ApiError('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.', 401)
    }
    if (controller.signal.aborted) throw new ApiError('Yêu cầu Stream đã bị hủy hoặc quá thời gian.', 0, requestStarted)
  }
  try {
    assertCurrent()
    requestStarted = true
    const response = await fetch(
      `${API_BASE}/learning-sessions/${encodeURIComponent(id)}/messages/stream`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ content }), signal: controller.signal, cache: 'no-store',
      },
    )
    assertCurrent()
    if (response.status === 401) {
      expireLogin()
      throw new ApiError('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.', 401)
    }
    if (!response.ok) {
      const body = await response.json().catch(() => null)
      assertCurrent()
      throw new ApiError(responseError(body, response.status), response.status, response.status >= 500, body?.detail?.code)
    }
    if (!response.headers.get('content-type')?.includes('text/event-stream')) {
      throw new ApiError('Máy chủ chưa trả về dữ liệu Stream SSE hợp lệ.', response.status, true)
    }
    if (!response.body) throw new ApiError('Máy chủ không cung cấp luồng dữ liệu.', response.status, true)
    reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let finalMessage: Message | null = null
    const processEvent = (block: string) => {
      assertCurrent()
      const data = block.split(/\r?\n/).filter((line) => line.startsWith('data:'))
        .map((line) => line.slice(5).replace(/^ /, '')).join('\n')
      if (!data) return
      if (data === '[DONE]') { completed = true; return }
      let event: StreamEvent
      try { event = JSON.parse(data) as StreamEvent }
      catch { throw new ApiError('Dữ liệu Stream không đúng định dạng JSON.', 0, true) }
      if (event.type === 'delta') {
        if (typeof event.content !== 'string') throw new ApiError('Nội dung Stream không hợp lệ.', 0, true)
        onDelta(event.content)
      } else if (event.type === 'done') {
        finalMessage = event.message ?? null
        completed = true
      } else if (event.type === 'error') {
        throw new ApiError(event.message || 'AI không thể tạo câu trả lời.', 0, true)
      }
    }
    while (!completed) {
      const { value, done } = await reader.read()
      assertCurrent()
      resetTimeout()
      if (done) { buffer += decoder.decode(); break }
      buffer += decoder.decode(value, { stream: true })
      const blocks = buffer.split(/\r?\n\r?\n/)
      buffer = blocks.pop() ?? ''
      for (const block of blocks) { processEvent(block); if (completed) break }
    }
    if (buffer.trim() && !completed) processEvent(buffer)
    assertCurrent()
    if (!completed) throw new ApiError('Luồng kết thúc trước khi máy chủ xác nhận hoàn tất.', 0, true)
    return finalMessage
  } catch (cause) {
    // Even a response arriving after abort/logout must not escape this request.
    if (tokenStore.get() !== token) throw new ApiError('Phiên đăng nhập đã thay đổi.', 401)
    if (cause instanceof ApiError) throw cause
    throw new ApiError(controller.signal.aborted ? 'Yêu cầu Stream đã bị hủy hoặc quá thời gian.' : 'Mất kết nối trong khi nhận câu trả lời Stream.', 0, requestStarted)
  } finally {
    window.clearTimeout(timeout)
    signal?.removeEventListener('abort', abort)
    window.removeEventListener(AUTH_CHANGED_EVENT, authChanged)
    controller.abort()
    if (reader) {
      void reader.cancel().catch(() => {})
      reader.releaseLock()
    }
  }
}

export const api = {
  register: (name: string, email: string, password: string) => request<{ student: Student }>('/auth/register', {
    method: 'POST', body: JSON.stringify({ name, email, password }),
  }, false),
  login: (email: string, password: string) => request<LoginResult>('/auth/login', {
    method: 'POST', body: JSON.stringify({ email, password }),
  }, false),
  me: (signal?: AbortSignal) => request<Student>('/auth/me', { signal }),
  adminMe: (signal?: AbortSignal) => request<Student>('/auth/admin', { signal }),
  /** skipEmptyChats: bỏ cuộc trò chuyện Gia sư chưa hỏi câu nào (trang Tiến độ không tính là phiên học). */
  sessions: (cursor?: string | null, signal?: AbortSignal, skipEmptyChats = false) =>
    request<Page<LearningSession>>(`/learning-sessions${pageQuery(20, cursor)}${skipEmptyChats ? '&skip_empty_chats=true' : ''}`, { signal }),
  session: (id: string, signal?: AbortSignal) => request<LearningSession>(`/learning-sessions/${encodeURIComponent(id)}`, { signal }),
  createSession: (title?: string) => request<LearningSession>('/learning-sessions', { method: 'POST', body: JSON.stringify({ mode: 'free_chat', title }) }),
  renameSession: (id: string, title: string) => request<LearningSession>(`/learning-sessions/${encodeURIComponent(id)}/title`, { method: 'PATCH', body: JSON.stringify({ title }) }),
  resumeSession: (id: string) => request<LearningSession>(`/learning-sessions/${encodeURIComponent(id)}/resume`, { method: 'POST' }),
  messages: (id: string, cursor?: string | null, signal?: AbortSignal) => request<Page<Message>>(`/learning-sessions/${encodeURIComponent(id)}/messages${pageQuery(50, cursor)}`, { signal }),
  send: (id: string, content: string) => request<{ messages: Message[]; reply_mode: 'demo' | 'none' }>(
    `/learning-sessions/${encodeURIComponent(id)}/messages`, { method: 'POST', body: JSON.stringify({ content }) },
  ),
  streamMessage: streamRequest,
  closeSession: (id: string) => request<LearningSession>(`/learning-sessions/${encodeURIComponent(id)}`, { method: 'PATCH', body: JSON.stringify({ status: 'completed' }) }),
  // The lesson catalog is public, so guests can browse topics before logging in.
  lessons: (gradeLevel: number, seriesCode?: string, signal?: AbortSignal) => {
    const query = new URLSearchParams({ grade_level: String(gradeLevel) })
    if (seriesCode) query.set('series_code', seriesCode)
    return request<LessonCatalogItem[]>(`/lessons?${query}`, { signal }, false)
  },
  lesson: (id: string, signal?: AbortSignal) => request<LessonCatalogItem>(`/lessons/${encodeURIComponent(id)}`, { signal }, false),
  knowledgeUnits: (id: string, signal?: AbortSignal) => request<KnowledgeUnit[]>(`/lessons/${encodeURIComponent(id)}/knowledge-units`, { signal }, false),
  // Nội dung bài, ảnh, trang sách (công khai)
  curriculum: (grade: number, series: string, signal?: AbortSignal) => request<StudyLesson[]>(`/curriculum?grade_level=${grade}&series_code=${q(series)}`, { signal }, false),
  studyLesson: (grade: number, series: string, code: string, signal?: AbortSignal) => request<StudyDetail>(`/curriculum/${grade}/${q(series)}/${q(code)}`, { signal }, false),
  // Tiến độ của em
  learningProgress: (signal?: AbortSignal) => request<LearningProgressData>('/workbook/progress', { signal }),
  weakPoints: (signal?: AbortSignal) => request<WeakPoint[]>('/me/weak-points', { signal }),
  changePassword: (currentPassword: string, newPassword: string) => request<void>('/auth/change-password', json('POST', { current_password: currentPassword, new_password: newPassword })),
  // Quản trị
  admin: {
    topics: (signal?: AbortSignal) => request<AdminTopic[]>('/admin/topics', { signal }),
    createTopic: (body: { textbook_edition_id: string; code: string; title: string; sort_order?: number; parent_id?: string | null }) => request<AdminTopic>('/admin/topics', json('POST', body)),
    updateTopic: (id: string, body: Partial<Pick<AdminTopic, 'title' | 'sort_order' | 'is_active'>>) => request<AdminTopic>(`/admin/topics/${q(id)}`, json('PATCH', body)),
    deleteTopic: (id: string) => request<void>(`/admin/topics/${q(id)}`, json('DELETE')),
    /** Đổi chỗ với chủ đề (đang hiện) liền trên / liền dưới trong cùng bộ sách. */
    moveTopic: (id: string, direction: 'up' | 'down') => request<AdminTopic>(`/admin/topics/${q(id)}/move`, json('POST', { direction })),
    lessons: (grade?: number, signal?: AbortSignal) => request<AdminLesson[]>(`/admin/lessons${grade ? `?grade_level=${grade}` : ''}`, { signal }),
    createLesson: (body: { curriculum_topic_id: string; code: string; title: string; sort_order?: number; content_md?: string | null; cover_image_path?: string | null }) => request<AdminLesson>('/admin/lessons', json('POST', body)),
    updateLesson: (id: string, body: Partial<Pick<AdminLesson, 'title' | 'sort_order' | 'content_md' | 'cover_image_path' | 'is_active'>>) => request<AdminLesson>(`/admin/lessons/${q(id)}`, json('PATCH', body)),
    deleteLesson: (id: string) => request<void>(`/admin/lessons/${q(id)}`, json('DELETE')),
    /** Đổi chỗ với bài (đang hiện) liền trên / liền dưới trong cùng chủ đề. */
    moveLesson: (id: string, direction: 'up' | 'down') => request<AdminLesson>(`/admin/lessons/${q(id)}/move`, json('POST', { direction })),
    /** Ảnh base64 (không kèm "data:...;base64,"); trả về path để lưu và url để xem. */
    uploadImage: (dataBase64: string) => request<{ path: string; url: string }>('/admin/uploads', json('POST', { data_base64: dataBase64 })),
    exercises: (lessonId: string, signal?: AbortSignal) => request<AdminExercise[]>(`/admin/lessons/${q(lessonId)}/exercises`, { signal }),
    createExercise: (body: AdminExerciseInput) => request<AdminExercise>('/admin/exercises', json('POST', body)),
    updateExercise: (id: string, body: Partial<Omit<AdminExerciseInput, 'lesson_id' | 'question_type' | 'response_mode'>> & { review_status?: ReviewStatus; is_active?: boolean }) =>
      request<AdminExercise>(`/admin/exercises/${q(id)}`, json('PATCH', body)),
    hints: (id: string) => request<{ exercise_id: string; hints: string[] }>(`/admin/exercises/${q(id)}/hints`),
    replaceHints: (id: string, hints: [string, string, string]) => request<{ exercise_id: string; hints: string[] }>(`/admin/exercises/${q(id)}/hints`, json('PUT', { hints })),
    deleteExercise: (id: string) => request<void>(`/admin/exercises/${q(id)}`, json('DELETE')),
    knowledgeUnits: (grade?: number, signal?: AbortSignal) => request<AdminKnowledgeUnit[]>(`/admin/knowledge-units${grade ? `?grade_level=${grade}` : ''}`, { signal }),
    students: (signal?: AbortSignal) => request<AdminStudent[]>('/admin/students', { signal }),
    updateStudent: (id: string, body: { is_active?: boolean }) => request<Pick<AdminStudent, 'id' | 'is_active'>>(`/admin/students/${q(id)}`, json('PATCH', body)),
    resetPassword: (id: string, newPassword: string) => request<void>(`/admin/students/${q(id)}/reset-password`, json('POST', { new_password: newPassword })),
    workbookQuestions: (signal?: AbortSignal) => request<AdminWorkbookQuestion[]>('/admin/workbook/questions', { signal }),
    createWorkbookQuestion: (body: AdminExerciseInput) => request<AdminExercise>('/admin/workbook/questions', json('POST', body)),
    updateWorkbookQuestion: (id: string, body: Pick<AdminExerciseInput, 'prompt_text' | 'question_payload' | 'answer_key' | 'explanation' | 'cognitive_level'>) =>
      request<AdminExercise>(`/admin/workbook/questions/${q(id)}`, json('PATCH', body)),
    deleteWorkbookQuestion: (id: string) => request<void>(`/admin/workbook/questions/${q(id)}`, json('DELETE')),
    workbookSourceQuestion: (id: string) => request<WorkbookSourceEdit>(`/admin/workbook/source-questions/${q(id)}`),
    updateWorkbookSourceQuestion: (id: string, body: Pick<WorkbookSourceEdit, 'prompt_text' | 'rule' | 'solution_text'>) =>
      request<{ id: string; prompt: string }>(`/admin/workbook/source-questions/${q(id)}`, json('PATCH', body)),
    /** Tí Bot soạn nháp lời giải; chưa lưu cho đến khi admin bấm Lưu. */
    draftWorkbookSolution: (id: string) => request<{ solution_text: string }>(`/admin/workbook/source-questions/${q(id)}/ai-solution`, json('POST'), true, 75000),
    deleteWorkbookSourceQuestion: (id: string) => request<void>(`/admin/workbook/source-questions/${q(id)}`, json('DELETE')),
    mapWorkbookKnowledge: (questionId: string, knowledgeUnitId: string) => request<unknown>(`/admin/workbook/questions/${q(questionId)}/knowledge`, json('PUT', { knowledge_unit_id: knowledgeUnitId, confirmed: true })),
    unmapWorkbookKnowledge: (questionId: string) => request<void>(`/admin/workbook/questions/${q(questionId)}/knowledge`, json('DELETE')),
  },
  profile: (signal?: AbortSignal) => request<StudentProfile>('/profile', { signal }),
  saveProfile: (body: StudentProfile) => request<StudentProfile>('/profile', { method: 'PATCH', body: JSON.stringify(body) }),
  workbook: (grade: number | string, series: string, code: string, signal?: AbortSignal) =>
    request<WorkbookQuestion[]>(`/workbook/lessons/${encodeURIComponent(grade)}/${encodeURIComponent(series)}/${encodeURIComponent(code)}`, { signal }),
  workbookSubmit: (grade: number | string, series: string, code: string, body: WorkbookLessonSubmit) =>
    request<{ progress: Record<string, WorkbookProgress>; replayed: boolean }>(
      `/workbook/lessons/${encodeURIComponent(grade)}/${encodeURIComponent(series)}/${encodeURIComponent(code)}/submit`,
      { method: 'POST', body: JSON.stringify(body) }),
  workbookEvent: (questionId: string, body: WorkbookEvent) =>
    request<{ progress: WorkbookProgress; replayed: boolean }>(`/workbook/questions/${encodeURIComponent(questionId)}/events`, { method: 'POST', body: JSON.stringify(body) }),
  /** Tí Bot chấm câu tự luận đã nộp (AI có thể mất vài chục giây). */
  workbookAiGrade: (questionId: string) =>
    request<{ progress: WorkbookProgress; replayed: boolean }>(`/workbook/questions/${encodeURIComponent(questionId)}/ai-grade`, { method: 'POST' }, true, 60000),
  /** Backend trả đường dẫn dạng /api/v1/workbook/...; đổi sang địa chỉ API của frontend. */
  workbookImage: (path: string) => `${API_BASE}${path.replace(/^\/api\/v1/, '')}`,
  createTutorSession: (body: TutorSessionCreateBody) => request<TutorSessionState>('/week6/sessions', { method: 'POST', body: JSON.stringify(body) }),
  tutorSessions: (cursor?: string | null, signal?: AbortSignal) => request<Page<LearningSession>>(`/week6/sessions${pageQuery(20, cursor)}`, { signal }),
  getTutorState: (id: string, signal?: AbortSignal) => request<TutorSessionState>(`/week6/sessions/${encodeURIComponent(id)}`, { signal }),
  getTutorMessages: (id: string, signal?: AbortSignal) => request<TutorMessage[]>(`/week6/sessions/${encodeURIComponent(id)}/messages`, { signal }),
  sendTutorEvent: (id: string, body: TutorEventBody) => request<TutorEventResponse>(`/week6/sessions/${encodeURIComponent(id)}/events`, { method: 'POST', body: JSON.stringify(body) }, true, 85000),
}
