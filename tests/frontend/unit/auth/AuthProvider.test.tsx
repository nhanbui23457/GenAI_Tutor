// @vitest-environment jsdom
import { act, cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import AuthProvider from '../../../../frontend/src/auth/AuthProvider'
import { useAuth } from '../../../../frontend/src/auth/useAuth'
import { ApiError, tokenStore, type Student } from '../../../../frontend/src/lib/api'

const mock = vi.hoisted(() => ({ me: vi.fn() }))
vi.mock('../../../../frontend/src/lib/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../../../frontend/src/lib/api')>()
  return { ...actual, api: { ...actual.api, me: mock.me } }
})
vi.mock('../../../../frontend/src/lib/profileSync', () => ({ pullProfile: vi.fn(async () => true), pushProfile: vi.fn(async () => false) }))

const student: Student = { id: 's1', email: 'em@example.com', name: 'Minh', avatar_url: null, created_at: '2026-01-01T00:00:00Z', role: 'student' }

function Probe() {
  const { student: current, loading, error } = useAuth()
  return <p>{loading ? 'đang kiểm tra' : error ? `lỗi: ${error}` : current ? `đã đăng nhập: ${current.name}` : 'chưa đăng nhập'}</p>
}

function signIn() {
  tokenStore.save({ access_token: 'token-1', token_type: 'bearer', expires_in: 3600, student })
}

beforeEach(() => { sessionStorage.clear(); mock.me.mockReset() })
afterEach(() => { cleanup(); sessionStorage.clear() })

describe('AuthProvider: tải lại trang (F5)', () => {
  it('UT-AU-01: đã có tài khoản lưu trong tab thì hiện trang ngay, không chờ máy chủ', async () => {
    signIn()
    tokenStore.saveStudent(student)
    mock.me.mockReturnValue(new Promise(() => {}))
    render(<AuthProvider><Probe /></AuthProvider>)
    expect(screen.getByText('đã đăng nhập: Minh')).toBeTruthy()
    expect(mock.me).toHaveBeenCalledTimes(1)
  })

  it('UT-AU-02: máy chủ chậm / mất mạng khi kiểm tra lại thì vẫn giữ đăng nhập', async () => {
    signIn()
    tokenStore.saveStudent(student)
    mock.me.mockRejectedValue(new ApiError('Không kết nối được máy chủ', 0, true))
    render(<AuthProvider><Probe /></AuthProvider>)
    await act(async () => {})
    expect(screen.getByText('đã đăng nhập: Minh')).toBeTruthy()
  })

  it('UT-AU-03: chưa có tài khoản lưu (lần đầu mở tab) thì vẫn chờ máy chủ như cũ', async () => {
    signIn()
    let resolve: (value: Student) => void = () => {}
    mock.me.mockReturnValue(new Promise<Student>((done) => { resolve = done }))
    render(<AuthProvider><Probe /></AuthProvider>)
    expect(screen.getByText('đang kiểm tra')).toBeTruthy()
    await act(async () => { resolve({ ...student, name: 'Minh Anh' }) })
    expect(screen.getByText('đã đăng nhập: Minh Anh')).toBeTruthy()
    // Lần tải lại sau dùng được tài khoản vừa lưu.
    expect(tokenStore.student()?.name).toBe('Minh Anh')
  })

  it('UT-AU-04: đăng xuất / hết phiên thì xóa tài khoản đã lưu', () => {
    signIn()
    tokenStore.saveStudent(student)
    tokenStore.clear()
    expect(tokenStore.student()).toBeNull()
    // Không có token thì không dùng tài khoản lưu, kể cả khi còn sót.
    sessionStorage.setItem('genai-student', JSON.stringify(student))
    expect(tokenStore.student()).toBeNull()
  })
})
