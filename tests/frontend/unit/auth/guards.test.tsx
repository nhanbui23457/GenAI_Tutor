// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import RequireAdmin from '../../../../frontend/src/auth/RequireAdmin'
import RequireAuth from '../../../../frontend/src/auth/RequireAuth'

type AuthValue = { student: null | { id: string; role: 'student' | 'admin' }; loading: boolean; error: string; retry: () => void; logout: () => void }
const auth = vi.hoisted(() => ({ value: null as unknown as AuthValue }))
const mock = vi.hoisted(() => ({ adminMe: vi.fn() }))

vi.mock('../../../../frontend/src/auth/useAuth', () => ({ useAuth: () => auth.value }))
vi.mock('../../../../frontend/src/lib/api', () => {
  class ApiError extends Error {
    status: number
    constructor(message: string, status = 0) { super(message); this.status = status }
  }
  return { ApiError, api: { adminMe: mock.adminMe }, errorMessage: (error: unknown) => (error instanceof Error ? error.message : 'Lỗi') }
})

const ApiErrorClass = async () => (await import('../../../../frontend/src/lib/api')).ApiError as unknown as new (message: string, status: number) => Error

function LoginProbe() {
  const state = useLocation().state as { from?: string } | null
  return <p>Trang đăng nhập, from={state?.from}</p>
}

function renderAt(path: string, element: React.ReactNode) {
  render(<MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path="/login" element={<LoginProbe />} />
      <Route path="*" element={element} />
    </Routes>
  </MemoryRouter>)
}

const base = (): AuthValue => ({ student: null, loading: false, error: '', retry: vi.fn(), logout: vi.fn() })
afterEach(() => { cleanup(); mock.adminMe.mockReset() })

describe('RequireAuth', () => {
  it('UT-GD-01: đang kiểm tra đăng nhập thì hiện trạng thái chờ', () => {
    auth.value = { ...base(), loading: true }
    renderAt('/progress', <RequireAuth><p>Nội dung riêng</p></RequireAuth>)
    expect(screen.getByRole('status')).toHaveTextContent('Đang kiểm tra đăng nhập')
    expect(screen.queryByText('Nội dung riêng')).toBeNull()
  })

  it('UT-GD-02: chưa đăng nhập thì chuyển về /login và giữ lại đường dẫn', () => {
    auth.value = base()
    renderAt('/progress?tab=week', <RequireAuth><p>Nội dung riêng</p></RequireAuth>)
    expect(screen.getByText('Trang đăng nhập, from=/progress?tab=week')).toBeInTheDocument()
  })

  it('UT-GD-03: lỗi khôi phục phiên thì hiện nút Thử lại / Đăng nhập lại', () => {
    auth.value = { ...base(), error: 'Không kết nối được máy chủ' }
    renderAt('/progress', <RequireAuth><p>Nội dung riêng</p></RequireAuth>)
    expect(screen.getByRole('alert')).toHaveTextContent('Không kết nối được máy chủ')
    fireEvent.click(screen.getByRole('button', { name: 'Thử lại' }))
    fireEvent.click(screen.getByRole('button', { name: 'Đăng nhập lại' }))
    expect(auth.value.retry).toHaveBeenCalledTimes(1)
    expect(auth.value.logout).toHaveBeenCalledTimes(1)
  })

  it('UT-GD-04: đã đăng nhập thì hiện nội dung', () => {
    auth.value = { ...base(), student: { id: 's1', role: 'student' } }
    renderAt('/progress', <RequireAuth><p>Nội dung riêng</p></RequireAuth>)
    expect(screen.getByText('Nội dung riêng')).toBeInTheDocument()
  })
})

describe('RequireAdmin', () => {
  it('UT-GD-05: học sinh bị chặn và không gọi /auth/admin', () => {
    auth.value = { ...base(), student: { id: 's1', role: 'student' } }
    renderAt('/admin', <RequireAdmin><p>Khu quản trị</p></RequireAdmin>)
    expect(screen.getByRole('alert')).toHaveTextContent('Bạn không có quyền truy cập khu vực quản trị.')
    expect(screen.queryByText('Khu quản trị')).toBeNull()
    expect(mock.adminMe).not.toHaveBeenCalled()
  })

  it('UT-GD-06: admin được máy chủ xác nhận thì vào được', async () => {
    auth.value = { ...base(), student: { id: 'a1', role: 'admin' } }
    mock.adminMe.mockResolvedValue({ id: 'a1' })
    renderAt('/admin', <RequireAdmin><p>Khu quản trị</p></RequireAdmin>)
    expect(screen.getByRole('status')).toHaveTextContent('Đang kiểm tra quyền quản trị')
    expect(await screen.findByText('Khu quản trị')).toBeInTheDocument()
  })

  it('UT-GD-07: role admin nhưng máy chủ trả 403 (đã bị hạ quyền) thì bị chặn', async () => {
    const ApiError = await ApiErrorClass()
    auth.value = { ...base(), student: { id: 'a1', role: 'admin' } }
    mock.adminMe.mockRejectedValue(new ApiError('Forbidden', 403))
    renderAt('/admin', <RequireAdmin><p>Khu quản trị</p></RequireAdmin>)
    expect(await screen.findByText('Bạn không có quyền truy cập khu vực quản trị.')).toBeInTheDocument()
  })

  it('UT-GD-08: lỗi mạng khi kiểm tra quyền thì cho thử lại', async () => {
    const ApiError = await ApiErrorClass()
    auth.value = { ...base(), student: { id: 'a1', role: 'admin' } }
    mock.adminMe.mockRejectedValueOnce(new ApiError('Không kết nối được máy chủ', 0)).mockResolvedValueOnce({ id: 'a1' })
    renderAt('/admin', <RequireAdmin><p>Khu quản trị</p></RequireAdmin>)
    fireEvent.click(await screen.findByRole('button', { name: 'Thử lại' }))
    expect(await screen.findByText('Khu quản trị')).toBeInTheDocument()
    expect(mock.adminMe).toHaveBeenCalledTimes(2)
  })

  it('UT-GD-09: trang dữ liệu mẫu hiện dòng cảnh báo', async () => {
    auth.value = { ...base(), student: { id: 'a1', role: 'admin' } }
    mock.adminMe.mockResolvedValue({ id: 'a1' })
    renderAt('/admin', <RequireAdmin sampleData><p>Khu quản trị</p></RequireAdmin>)
    expect(await screen.findByRole('note')).toHaveTextContent('dữ liệu mẫu')
  })
})
