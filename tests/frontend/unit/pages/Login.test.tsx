// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Login from '../../../../frontend/src/pages/Login'

const auth = vi.hoisted(() => ({
  value: { student: null as null | { id: string; role: string }, loading: false, expired: false, login: vi.fn() },
}))
vi.mock('../../../../frontend/src/auth/useAuth', () => ({ useAuth: () => auth.value }))

function Where() {
  const location = useLocation()
  return <p>Đang ở {location.pathname}</p>
}

function renderLogin(state?: unknown) {
  render(<MemoryRouter initialEntries={[{ pathname: '/login', state }]}>
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="*" element={<Where />} />
    </Routes>
  </MemoryRouter>)
  const form = screen.getByRole('button', { name: 'Đăng nhập' }).closest('form')!
  return { form, email: screen.getByPlaceholderText('name@example.com'), password: screen.getByPlaceholderText('Nhập mật khẩu') }
}

afterEach(() => {
  cleanup()
  auth.value = { student: null, loading: false, expired: false, login: vi.fn() }
})

describe('Login', () => {
  it('UT-LG-01: thiếu email hoặc mật khẩu thì báo lỗi, không gọi đăng nhập', () => {
    const { form, email } = renderLogin()
    fireEvent.change(email, { target: { value: '   ' } })
    fireEvent.submit(form)
    expect(screen.getByRole('alert')).toHaveTextContent('Vui lòng nhập đầy đủ email và mật khẩu.')
    expect(auth.value.login).not.toHaveBeenCalled()
  })

  it('UT-LG-02: sai mật khẩu thì hiện lỗi máy chủ, vẫn ở trang đăng nhập', async () => {
    auth.value.login.mockRejectedValue(new Error('Email hoặc mật khẩu không đúng.'))
    const { form, email, password } = renderLogin()
    fireEvent.change(email, { target: { value: ' em@example.com ' } })
    fireEvent.change(password, { target: { value: 'sai-mat-khau' } })
    fireEvent.submit(form)
    expect(await screen.findByRole('alert')).toHaveTextContent('Email hoặc mật khẩu không đúng.')
    expect(auth.value.login).toHaveBeenCalledWith('em@example.com', 'sai-mat-khau')
  })

  it('UT-LG-03: đăng nhập đúng thì quay lại trang from', async () => {
    auth.value.login.mockResolvedValue({ id: 's1', role: 'student' })
    const { form, email, password } = renderLogin({ from: '/progress' })
    fireEvent.change(email, { target: { value: 'em@example.com' } })
    fireEvent.change(password, { target: { value: 'dung-mat-khau' } })
    fireEvent.submit(form)
    expect(await screen.findByText('Đang ở /progress')).toBeInTheDocument()
  })

  it('UT-LG-04: admin đăng nhập luôn vào /admin', async () => {
    auth.value.login.mockResolvedValue({ id: 'a1', role: 'admin' })
    const { form, email, password } = renderLogin({ from: '/progress' })
    fireEvent.change(email, { target: { value: 'admin@example.com' } })
    fireEvent.change(password, { target: { value: 'dung-mat-khau' } })
    fireEvent.submit(form)
    expect(await screen.findByText('Đang ở /admin')).toBeInTheDocument()
  })

  it('UT-LG-05: vừa đăng ký xong thì điền sẵn email và hiện thông báo', () => {
    const { email } = renderLogin({ email: 'moi@example.com', registered: true })
    expect(email).toHaveValue('moi@example.com')
    expect(screen.getByRole('status')).toHaveTextContent('Đăng ký thành công')
  })

  it('UT-LG-06: phiên hết hạn thì hiện nhắc đăng nhập lại', () => {
    auth.value.expired = true
    renderLogin()
    expect(screen.getByRole('status')).toHaveTextContent('Phiên đăng nhập đã hết hạn')
  })

  it('UT-LG-07: đã đăng nhập mà mở /login thì chuyển đi luôn', () => {
    auth.value.student = { id: 's1', role: 'student' }
    render(<MemoryRouter initialEntries={['/login']}>
      <Routes><Route path="/login" element={<Login />} /><Route path="*" element={<Where />} /></Routes>
    </MemoryRouter>)
    expect(screen.getByText('Đang ở /')).toBeInTheDocument()
  })
})
