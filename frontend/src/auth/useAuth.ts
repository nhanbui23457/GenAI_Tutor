import { createContext, useContext } from 'react'
import type { Student } from '../lib/api'

type AuthState = {
  student: Student | null
  loading: boolean
  error: string
  expired: boolean
  login: (email: string, password: string) => Promise<Student>
  logout: () => void
  retry: () => void
  refreshStudent: () => Promise<void>
}

export const AuthContext = createContext<AuthState | null>(null)

export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('AuthProvider is required')
  return auth
}
