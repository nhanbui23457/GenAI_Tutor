import { useEffect, useState, type ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api, ApiError, errorMessage } from '../lib/api'
import { homeFor } from '../lib/routes'
import RequireAuth from './RequireAuth'
import { useAuth } from './useAuth'

function AdminPermission({ children, sampleData }: { children: ReactNode; sampleData: boolean }) {
  const { student } = useAuth()
  const { pathname } = useLocation()
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState<{ key: string; allowed: boolean; error?: string } | null>(null)
  const key = `${student?.id}:${pathname}:${attempt}`
  const eligible = student?.role === 'admin'

  useEffect(() => {
    if (!eligible) return
    const controller = new AbortController()
    api.adminMe(controller.signal).then(() => {
      if (!controller.signal.aborted) setResult({ key, allowed: true })
    }).catch((cause: unknown) => {
      if (!controller.signal.aborted) setResult({ key, allowed: false,
        error: cause instanceof ApiError && cause.status === 403 ? undefined : errorMessage(cause) })
    })
    return () => controller.abort()
  }, [key, eligible])

  if (!eligible || (result?.key === key && !result.allowed && !result.error)) return (
    <div className="p-8 text-center">
      <p role="alert">Bạn không có quyền truy cập khu vực quản trị.</p>
      <Link to={homeFor(student?.role === "admin" ? null : student)} className="mt-4 inline-block font-bold text-[#2465DE]">Về trang học tập</Link>
    </div>
  )
  if (result?.key !== key) return <p role="status" className="p-8 text-center">Đang kiểm tra quyền quản trị…</p>
  if (result.error) return <div className="p-8 text-center"><p role="alert">{result.error}</p><button onClick={() => setAttempt((value) => value + 1)} className="mt-4 font-bold text-[#2465DE]">Thử lại</button></div>
  if (!sampleData) return children
  return <><p role="note" className="mx-4 mt-4 rounded-xl bg-amber-50 p-3 text-sm text-amber-900">Trang này đang dùng dữ liệu mẫu. Thay đổi tại đây chưa được lưu vào cơ sở dữ liệu.</p>{children}</>
}

/** sampleData: trang chưa có API, toàn bộ là dữ liệu mẫu → hiện dòng cảnh báo ở đầu trang. */
export default function RequireAdmin({ children, sampleData = false }: { children: ReactNode; sampleData?: boolean }) {
  return <RequireAuth><AdminPermission sampleData={sampleData}>{children}</AdminPermission></RequireAuth>
}
