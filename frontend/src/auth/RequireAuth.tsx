import { Navigate, useLocation } from 'react-router-dom'
import type { ReactNode } from 'react'
import { useAuth } from './useAuth'

export default function RequireAuth({ children }: { children: ReactNode }) {
  const { student, loading, error, retry, logout } = useAuth()
  const location = useLocation()
  if (loading) return <p role="status" className="p-8 text-center">Đang kiểm tra đăng nhập…</p>
  if (error) return (
    <div className="p-8 text-center">
      <p role="alert">{error}</p>
      <button className="m-3 font-bold text-[#2465DE]" onClick={retry}>Thử lại</button>
      <button className="m-3 font-bold text-[#2465DE]" onClick={() => logout()}>Đăng nhập lại</button>
    </div>
  )
  if (!student) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />
  return children
}
