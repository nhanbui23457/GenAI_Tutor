import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { api, ApiError, AUTH_EXPIRED_EVENT, errorMessage, expireLogin, tokenStore, type Student } from '../lib/api'
import { AuthContext } from './useAuth'

export default function AuthProvider({ children }: { children: ReactNode }) {
  const [student, setStudent] = useState<Student | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [expired, setExpired] = useState(false)
  const [attempt, setAttempt] = useState(0)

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
      try {
        if (tokenStore.get()) {
          const current = await api.me(controller.signal)
          if (!controller.signal.aborted) setStudent(current)
        }
      } catch (cause) {
        if (!controller.signal.aborted && !(cause instanceof ApiError && cause.status === 401)) setError(errorMessage(cause))
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }
    void restore()
    return () => controller.abort()
  }, [attempt])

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
      setStudent(current)
      setError('')
      setExpired(false)
      return current
    } catch (cause) {
      tokenStore.clear()
      setStudent(null)
      throw cause
    }
  }, [])

  const logout = useCallback(() => {
    tokenStore.clear()
    setStudent(null)
    setExpired(false)
    setError('')
  }, [])

  function retry() {
    setError('')
    setLoading(true)
    setAttempt((value) => value + 1)
  }

  const refreshStudent = useCallback(async () => { setStudent(await api.me()) }, [])

  return <AuthContext.Provider value={{ student, loading, error, expired, login, logout, retry, refreshStudent }}>{children}</AuthContext.Provider>
}
