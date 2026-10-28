export type Student = {
  id: string
  email: string
  name: string
  avatar_url: string | null
  created_at: string
}

export type LearningSession = {
  id: string
  current_lesson_id: string | null
  mode: string
  status: string
  started_at: string
  ended_at: string | null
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
type LoginResult = { access_token: string; token_type: 'bearer'; expires_in: number; student: Student }

const API_BASE = (import.meta.env.VITE_API_URL || '/api/v1').replace(/\/$/, '')
const TOKEN_KEY = 'genai-access-token'
const EXPIRY_KEY = 'genai-token-expires-at'
export const AUTH_EXPIRED_EVENT = 'genai-auth-expired'

// Survives reloads within this tab. Never store a password or log a token.
export const tokenStore = {
  get: () => sessionStorage.getItem(TOKEN_KEY),
  expiresAt: () => Number(sessionStorage.getItem(EXPIRY_KEY)) || 0,
  save: (result: LoginResult) => {
    sessionStorage.setItem(TOKEN_KEY, result.access_token)
    sessionStorage.setItem(EXPIRY_KEY, String(Date.now() + result.expires_in * 1000))
  },
  clear: () => {
    sessionStorage.removeItem(TOKEN_KEY)
    sessionStorage.removeItem(EXPIRY_KEY)
  },
}

export function expireLogin() {
  tokenStore.clear()
  window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT))
}

export class ApiError extends Error {
  status: number
  uncertain: boolean
  constructor(message: string, status = 0, uncertain = false) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.uncertain = uncertain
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
    if (!response.ok) throw new ApiError(responseError(body, response.status), response.status, response.status >= 500)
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

export const api = {
  register: (name: string, email: string, password: string) => request<{ student: Student }>('/auth/register', {
    method: 'POST', body: JSON.stringify({ name, email, password }),
  }, false),
  login: (email: string, password: string) => request<LoginResult>('/auth/login', {
    method: 'POST', body: JSON.stringify({ email, password }),
  }, false),
  me: (signal?: AbortSignal) => request<Student>('/auth/me', { signal }),
  sessions: (cursor?: string | null, signal?: AbortSignal) => request<Page<LearningSession>>(`/learning-sessions${pageQuery(20, cursor)}`, { signal }),
  session: (id: string, signal?: AbortSignal) => request<LearningSession>(`/learning-sessions/${encodeURIComponent(id)}`, { signal }),
  createSession: () => request<LearningSession>('/learning-sessions', { method: 'POST', body: JSON.stringify({ mode: 'free_chat' }) }),
  messages: (id: string, cursor?: string | null, signal?: AbortSignal) => request<Page<Message>>(`/learning-sessions/${encodeURIComponent(id)}/messages${pageQuery(50, cursor)}`, { signal }),
  send: (id: string, content: string) => request<{ messages: Message[]; reply_mode: 'demo' | 'none' }>(
    `/learning-sessions/${encodeURIComponent(id)}/messages`, { method: 'POST', body: JSON.stringify({ content }) },
  ),
  closeSession: (id: string) => request<LearningSession>(`/learning-sessions/${encodeURIComponent(id)}`, { method: 'PATCH', body: JSON.stringify({ status: 'completed' }) }),
}
