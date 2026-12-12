// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Register from '../../../../frontend/src/pages/Register'

const mock = vi.hoisted(() => ({ register: vi.fn() }))
vi.mock('../../../../frontend/src/lib/api', () => ({
  api: { register: mock.register },
  errorMessage: (error: unknown) => (error instanceof Error ? error.message : 'Có lỗi xảy ra.'),
}))

function LoginProbe() {
  const state = useLocation().state as { email?: string; registered?: boolean } | null
  return <p>Trang đăng nhập: {state?.email} {state?.registered ? 'registered' : ''}</p>
}

function renderRegister() {
  render(<MemoryRouter initialEntries={['/register']}>
    <Routes>
      <Route path="/register" element={<Register />} />
      <Route path="/login" element={<LoginProbe />} />
    </Routes>
  </MemoryRouter>)
  const fill = (values: { name?: string; email?: string; password?: string; confirm?: string }) => {
    fireEvent.change(screen.getByPlaceholderText('Nhập họ và tên'), { target: { value: values.name ?? '' } })
    fireEvent.change(screen.getByPlaceholderText('name@example.com'), { target: { value: values.email ?? '' } })
    fireEvent.change(screen.getByPlaceholderText('Ít nhất 8 ký tự'), { target: { value: values.password ?? '' } })
    fireEvent.change(screen.getByPlaceholderText('Nhập lại mật khẩu'), { target: { value: values.confirm ?? '' } })
    fireEvent.submit(screen.getByRole('button', { name: 'Đăng ký' }).closest('form')!)
  }
  return { fill }
}

afterEach(() => { cleanup(); mock.register.mockReset() })

describe('Register', () => {
  it('UT-RG-01: mật khẩu dưới 8 ký tự bị chặn', () => {
    renderRegister().fill({ name: 'Em', email: 'em@example.com', password: '1234567', confirm: '1234567' })
    expect(screen.getByRole('alert')).toHaveTextContent('Mật khẩu cần có ít nhất 8 ký tự.')
    expect(mock.register).not.toHaveBeenCalled()
  })

  it('UT-RG-02: mật khẩu xác nhận không khớp bị chặn', () => {
    renderRegister().fill({ name: 'Em', email: 'em@example.com', password: '12345678', confirm: '12345679' })
    expect(screen.getByRole('alert')).toHaveTextContent('Mật khẩu xác nhận chưa khớp.')
    expect(mock.register).not.toHaveBeenCalled()
  })

  it('UT-RG-03: họ tên chỉ có khoảng trắng bị chặn', () => {
    renderRegister().fill({ name: '   ', email: 'em@example.com', password: '12345678', confirm: '12345678' })
    expect(screen.getByRole('alert')).toHaveTextContent('Vui lòng nhập họ và tên.')
    expect(mock.register).not.toHaveBeenCalled()
  })

  it('UT-RG-04: email trùng thì hiện lỗi máy chủ', async () => {
    mock.register.mockRejectedValue(new Error('Email đã được sử dụng.'))
    renderRegister().fill({ name: 'Em', email: 'em@example.com', password: '12345678', confirm: '12345678' })
    expect(await screen.findByRole('alert')).toHaveTextContent('Email đã được sử dụng.')
  })

  it('UT-RG-05: đăng ký thành công thì cắt khoảng trắng và chuyển về đăng nhập kèm email', async () => {
    mock.register.mockResolvedValue({ student: { email: 'em@example.com' } })
    renderRegister().fill({ name: '  Nguyễn Văn A ', email: ' em@example.com ', password: '12345678', confirm: '12345678' })
    expect(await screen.findByText(/Trang đăng nhập: em@example.com registered/)).toBeInTheDocument()
    expect(mock.register).toHaveBeenCalledWith('Nguyễn Văn A', 'em@example.com', '12345678')
  })
})
