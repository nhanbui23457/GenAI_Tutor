import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, ApiError, AUTH_EXPIRED_EVENT, errorMessage, expireLogin, tokenStore, type Student } from '../lib/api'
import { readDisplayName, saveDisplayName } from '../lib/displayName'
import { pullProfile, pushProfile } from '../lib/profileSync'
import { AuthContext } from './useAuth'

export default function AuthProvider({ children }: { children: ReactNode }) {
  // Tải lại trang (F5) trong cùng tab: hiện ngay tài khoản đã lưu, kiểm tra lại với máy chủ ở nền.
  // Máy chủ demo ngủ có thể mất ~20 giây mới trả lời; không bắt em nhìn màn "Đang kiểm tra đăng nhập".
  const [student, setStudent] = useState<Student | null>(() => tokenStore.student())
  const [loading, setLoading] = useState(() => !tokenStore.student())
  const [error, setError] = useState('')
  const [expired, setExpired] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [signedOut, setSignedOut] = useState<{ state?: Record<string, unknown> } | null>(null)

  useEffect(() => {
    const onExpired = () => {
      setStudent(null)
      setError('')
      setExpired(true)
      setLoading(false)
    }
    window.addEventListener(AUTH_EXPIRED_EVENT, onExpired)
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, onExpired)
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    async function restore() {
      const cached = tokenStore.student()
      try {
        if (tokenStore.get()) {
          const current = await api.me(controller.signal)
          // Lấy lớp đã lưu trên máy chủ trước khi vẽ trang, để không hỏi chọn lớp lại khi đổi máy.
          await pullProfile(current.id)
          if (!controller.signal.aborted) setStudent(current)
        }
      } catch (cause) {
        // 401 đã được expireLogin xử lý. Đang hiện tài khoản đã lưu thì lỗi mạng không chặn trang:
        // từng trang tự báo lỗi khi gọi API.
        if (!controller.signal.aborted && !cached && !(cause instanceof ApiError && cause.status === 401)) setError(errorMessage(cause))
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }
    void restore()
    return () => controller.abort()
  }, [attempt])

  useEffect(() => {
    if (student) tokenStore.saveStudent(student)
  }, [student])

  useEffect(() => {
    if (!student || !tokenStore.expiresAt()) return
    const timer = window.setTimeout(expireLogin, Math.max(0, tokenStore.expiresAt() - Date.now()))
    return () => window.clearTimeout(timer)
  }, [student])

  const login = useCallback(async (email: string, password: string) => {
    const result = await api.login(email, password)
    tokenStore.save(result)
    try {
      const current = await api.me()
      await pullProfile(current.id)
      setStudent(current)
      setError('')
      setExpired(false)
      setSignedOut(null)
      return current
    } catch (cause) {
      tokenStore.clear()
      setStudent(null)
      throw cause
    }
  }, [])

  // Layout đọc signedOut để chuyển sang /login. Nếu để trang tự navigate('/login') thì
  // React Router 7 chạy việc chuyển trang như transition (ưu tiên thấp), layout vẽ lại với
  // student = null trước và đưa em về /about.
  const logout = useCallback((loginState?: Record<string, unknown>) => {
    tokenStore.clear()
    setSignedOut({ state: loginState })
    setStudent(null)
    setExpired(false)
    setError('')
  }, [])

  function retry() {
    setError('')
    setLoading(true)
    setAttempt((value) => value + 1)
  }

  // Tên em tự đặt (lưu trên thiết bị) thay cho tên trong tài khoản ở mọi nơi hiển thị.
  const [nameVersion, setNameVersion] = useState(0)
  const shown = useMemo(() => {
    if (!student) return null
    const custom = nameVersion >= 0 ? readDisplayName(student.id) : ''
    return custom ? { ...student, name: custom } : student
  }, [student, nameVersion])
  // Đổi tên: lưu lên máy chủ (đổi tên tài khoản); không được thì lưu tên tự đặt trên trình duyệt.
  // Chuỗi rỗng = bỏ tên tự đặt, dùng lại tên trong tài khoản.
  const setDisplayName = useCallback(async (name: string) => {
    if (!student) return 'local' as const
    const value = name.trim()
    if (value && await pushProfile(student.id, value)) {
      saveDisplayName(student.id, null)
      setStudent((current) => (current ? { ...current, name: value } : current))
      setNameVersion((version) => version + 1)
      return 'server' as const
    }
    saveDisplayName(student.id, value)
    setNameVersion((version) => version + 1)
    return 'local' as const
  }, [student])

  return <AuthContext.Provider value={{ student: shown, loading, error, expired, login, logout, signedOut, retry, setDisplayName, accountName: student?.name ?? '' }}>{children}</AuthContext.Provider>
}
