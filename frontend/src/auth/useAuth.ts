import { createContext, useContext } from 'react'
import type { Student } from '../lib/api'

type AuthState = {
  student: Student | null
  loading: boolean
  error: string
  expired: boolean
  login: (email: string, password: string) => Promise<Student>
  /** Đăng xuất chủ động: layout tự chuyển sang /login (kèm state nếu có), không về /about. */
  logout: (loginState?: Record<string, unknown>) => void
  /** Khác null ngay sau khi em tự đăng xuất: state gửi kèm sang trang /login. */
  signedOut: { state?: Record<string, unknown> } | null
  retry: () => void
  /** Đổi tên: lưu lên máy chủ, lỗi thì lưu trên thiết bị; chuỗi rỗng = dùng lại tên trong tài khoản. */
  setDisplayName: (name: string) => Promise<'server' | 'local'>
  /** Tên gốc trong tài khoản trên máy chủ. */
  accountName: string
}

export const AuthContext = createContext<AuthState | null>(null)

export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('AuthProvider is required')
  return auth
}
