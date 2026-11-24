export type Student = {
  id: string
  email: string
  name: string
  avatar_url: string | null
  created_at: string
  role: 'student' | 'admin'
}

export type ProgressCounts = {
  total: number
  answered: number
  correct: number
  incorrect: number
  needs_review: number
  outdated: number
}
export type StudentProfile = { name: string; grade_level: number | null; school: string }
export type LearningProgressData = {
  totals: ProgressCounts
  practice_sessions: {
    session_id: string; lesson_id: string; title: string; status: string; updated_at: string
    total: number; completed: number; correct: number; revealed: number
  }[]
  lessons: (ProgressCounts & {
    grade_level: number
    series_code: 'CD' | 'CTST' | 'KNTT'
    lesson_code: string
    title: string
    updated_at: string | null
  })[]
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
  tutor?: Pick<NonNullable<TutorMessage['tutor']>, 'generator' | 'source_refs'> | null
}

export type Page<T> = { items: T[]; next_cursor: string | null }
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
export type StudyLesson = {
  grade_level: number
  series_code: 'CD' | 'CTST' | 'KNTT'
  lesson_code: string
  topic_code: string
  title: string
  section_count: number
  practice_lesson_id: string | null
  workbook_question_count: number
  workbook_auto_count: number
  workbook_source_kind: 'VBT' | 'SGK'
  page_start: number | null
  page_end: number | null
  document_url: string | null
  tutor_provider: 'fake' | 'gemini' | 'freellmapi'
}
export type StudyDetail = StudyLesson & { sections: Array<{
  id: string; title: string; content: string; content_type: 'theory' | 'summary'
  source_title: string; page_start: number | null; page_end: number | null
}> }
export type WorkbookProgress = {
  version: number; attempts: number; status: 'not_started' | 'correct' | 'incorrect' | 'needs_review'
  last_answer: { selected: string[]; text: string } | null; is_correct: boolean | null
  revealed: boolean; reveal_eligible: boolean; solution: { text: string; images: string[] } | null
  previous_submissions?: Array<{ revision: string; attempts: number; is_correct: boolean | null
    last_answer: { selected: string[]; text: string } | null }>
}
export type WorkbookQuestion = {
  id: string; title: string; prompt: string; revision: string
  context: Array<{ title: string; content: string }>; images: string[]
  source_title: string; source_locator: string
  source_kind: 'VBT' | 'SGK'; source_note: string | null
  response_mode: 'single_choice' | 'multiple_choice' | 'ordering' | 'matching' | 'fill' | 'written'
  options: Array<{ id: string; text: string; group?: string }>; has_solution: boolean; progress: WorkbookProgress
}
export type WorkbookEvent = {
  event_id: string; revision: string; expected_version: number; action: 'submit' | 'reveal'
  selected?: string[]; text?: string
}
export type TutorAction =
  | 'explain_concept' | 'give_example' | 'observe' | 'reflect' | 'deepen'
  | 'recap' | 'rephrase' | 'ready_for_practice' | 'practice_start'
  | 'submit_answer' | 'retry_answer' | 'request_hint' | 'reveal_answer'
  | 'next' | 'chat' | 'set_context'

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
export type TutorMessage = {
  id: string
  session_id: string
  role: 'user' | 'assistant'
  content: string
  created_at: string
  is_demo: boolean
  event_id: string
  tutor: { response: { text_display: string; tts_text: string }; metadata?: Record<string, unknown>
    generator?: 'mock' | 'backend' | 'gemini' | 'freellmapi'
    source_refs?: Array<{ chunk_id: string; title: string | null; series_code: string; page_start: number | null; page_end: number | null }>
  } | null
}
export type TutorPendingEvent = { client_event_id: string; status: string; replayed: boolean; accepted_state_version: number }
export type LessonTutorState = { step: string; hint_level: number; last_hint_message_id: string | null; navigation_intent: { kind: 'start_practice'; lesson_id: string } | null }
export type PracticeTutorState = { phase: 'not_started' | 'in_progress' | 'completed'; current_sequence_no: number | null; current_session_exercise_id: string | null; question_phase: string | null; current_question: TutorQuestion | null; attempt_no: number; last_attempt: { id: string; attempt_no: number; is_correct: boolean; student_answer: TutorAnswer } | null; hint_level: number; can_explain_solution: boolean; show_answer: boolean; reveal_eligible: boolean; permissions_reason: string; last_hint_message_id: string | null; solution_display: { answer_text: string; explanation: string; answer_view: TutorAnswer | null } | null; completed_count: number; practice_completion: boolean; summary: { correct_eventually_count: number; correct_first_attempt_count: number; revealed_count: number; total_attempts: number } }
type TutorSessionCommon = {
  contract_version: 'week6.v1'
  session_id: string
  state_version: number
  session_status: 'active' | 'completed' | 'abandoned'
  context: { grade_level: number | null; series_code: string | null; lesson_id: string | null; lesson_code?: string | null }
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
  context?: { grade_level: number; series_code?: string | null; lesson_code?: string | null }
}
export type TutorEventResponse =
  | { event: TutorSessionState['pending_event']; messages: TutorMessage[]; reply_mode: string; state_after: TutorSessionState }
  | { event: TutorSessionState['pending_event']; messages: TutorMessage[]; reply_mode: 'none'; state_version: number; can_send: false }

export type TutorSessionCreateBody = {
  mode: TutorMode
  current_lesson_id?: string
  title?: string
  tutor_config: { contract_version: 'week6.v1'; client_session_id: string; context?: { grade_level: number; series_code?: 'CD' | 'CTST' | 'KNTT' | null; lesson_code?: string | null } }
}
type LoginResult = { access_token: string; token_type: 'bearer'; expires_in: number; student: Student }

const API_BASE = (import.meta.env.VITE_API_URL || '/api/v1').replace(/\/$/, '')
const TOKEN_KEY = 'genai-access-token'
const EXPIRY_KEY = 'genai-token-expires-at'
export const AUTH_EXPIRED_EVENT = 'genai-auth-expired'
const AUTH_CHANGED_EVENT = 'genai-auth-changed'

// Survives reloads within this tab. Never store a password or log a token.
export const tokenStore = {
  get: () => sessionStorage.getItem(TOKEN_KEY),
  expiresAt: () => Number(sessionStorage.getItem(EXPIRY_KEY)) || 0,
  save: (result: LoginResult) => {
    sessionStorage.setItem(TOKEN_KEY, result.access_token)
    sessionStorage.setItem(EXPIRY_KEY, String(Date.now() + result.expires_in * 1000))
    window.dispatchEvent(new Event(AUTH_CHANGED_EVENT))
  },
  clear: () => {
    sessionStorage.removeItem(TOKEN_KEY)
    sessionStorage.removeItem(EXPIRY_KEY)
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

async function request<T>(path: string, options: RequestInit = {}, authenticated = true): Promise<T> {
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
  const timeout = window.setTimeout(abort, 20000)
  try {
    const response = await fetch(`${API_BASE}${path}`, { ...options, headers, signal: controller.signal, cache: 'no-store' })
    if (response.status === 401 && authenticated) {
      // Ignore a late response belonging to a previous login.
      if (tokenStore.get() === token) expireLogin()
      throw new ApiError('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.', 401)
    }
    const body: unknown = await response.json().catch(() => null)
    // Discard private responses from an account that has since logged out/switched.
    if (authenticated && tokenStore.get() !== token) throw new ApiError('Phiên đăng nhập đã thay đổi.', 401)
    if (!response.ok) {
      const code = (body as { detail?: { code?: string } } | null)?.detail?.code
      throw new ApiError(responseError(body, response.status), response.status, response.status >= 500, code)
    }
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
  profile: (signal?: AbortSignal) => request<StudentProfile>('/profile', { signal }),
  saveProfile: (body: StudentProfile) => request<StudentProfile>('/profile', { method: 'PATCH', body: JSON.stringify(body) }),
  learningProgress: (signal?: AbortSignal) => request<LearningProgressData>('/workbook/progress', { signal }),
  workbook: (grade: string, series: string, code: string, signal?: AbortSignal) => request<WorkbookQuestion[]>(`/workbook/lessons/${encodeURIComponent(grade)}/${encodeURIComponent(series)}/${encodeURIComponent(code)}`, { signal }),
  workbookEvent: (id: string, body: WorkbookEvent) => request<{ progress: WorkbookProgress; replayed: boolean }>(`/workbook/questions/${encodeURIComponent(id)}/events`, { method: 'POST', body: JSON.stringify(body) }),
  workbookImage: (path: string) => `${API_BASE}${path.replace(/^\/api\/v1/, '')}`,
  studyDocumentUrl: (grade: number, series: string, code: string) => `${API_BASE}/curriculum/${grade}/${encodeURIComponent(series)}/${encodeURIComponent(code)}/document`,
  studyPageUrl: (grade: number, series: string, code: string, page: number) => `${API_BASE}/curriculum/${grade}/${encodeURIComponent(series)}/${encodeURIComponent(code)}/pages/${page}`,
  curriculum: (grade: number, series: string, signal?: AbortSignal) => request<StudyLesson[]>(`/curriculum?grade_level=${grade}&series_code=${encodeURIComponent(series)}`, { signal }, false),
  studyLesson: (grade: string, series: string, code: string, signal?: AbortSignal) => request<StudyDetail>(`/curriculum/${encodeURIComponent(grade)}/${encodeURIComponent(series)}/${encodeURIComponent(code)}`, { signal }, false),
  register: (name: string, email: string, password: string) => request<{ student: Student }>('/auth/register', {
    method: 'POST', body: JSON.stringify({ name, email, password }),
  }, false),
  login: (email: string, password: string) => request<LoginResult>('/auth/login', {
    method: 'POST', body: JSON.stringify({ email, password }),
  }, false),
  me: (signal?: AbortSignal) => request<Student>('/auth/me', { signal }),
  adminMe: (signal?: AbortSignal) => request<Student>('/auth/admin', { signal }),
  sessions: (cursor?: string | null, signal?: AbortSignal) => request<Page<LearningSession>>(`/learning-sessions${pageQuery(20, cursor)}`, { signal }),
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
  lessons: (gradeLevel: number, seriesCode?: string, signal?: AbortSignal) => {
    const query = new URLSearchParams({ grade_level: String(gradeLevel) })
    if (seriesCode) query.set('series_code', seriesCode)
    return request<LessonCatalogItem[]>(`/lessons?${query}`, { signal })
  },
  createTutorSession: (body: TutorSessionCreateBody) => request<TutorSessionState>('/week6/sessions', { method: 'POST', body: JSON.stringify(body) }),
  getTutorState: (id: string, signal?: AbortSignal) => request<TutorSessionState>(`/week6/sessions/${encodeURIComponent(id)}`, { signal }),
  sendTutorEvent: (id: string, body: TutorEventBody) => request<TutorEventResponse>(`/week6/sessions/${encodeURIComponent(id)}/events`, { method: 'POST', body: JSON.stringify(body) }),
}
