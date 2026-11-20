import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { errorMessage, type Student } from '../lib/api'

function loginDestination(from: unknown, student: Student | null) {
  if (typeof from === 'string' && /^\/(ai-tutor|profile|lessons\/computer-parts(?:\/exercises(?:\/[^/?]+(?:\/result)?)?)?)(\?|$)/.test(from)) return from
  if (student?.role === 'admin') {
    return typeof from === 'string' && /^\/(admin(?:\/(questions|lessons))?|students)(\?|$)/.test(from) ? from : '/admin'
  }
  return '/ai-tutor'
}

export default function Login() {
  const navigate = useNavigate()
  const location = useLocation()
  const { login, student, loading, expired } = useAuth()
  const [email, setEmail] = useState(location.state?.email || '')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const from = location.state?.from
  const destination = loginDestination(from, student)

  if (student && !loading) return <Navigate to={destination} replace />

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (submitting) return
    setError('')

    if (!email.trim() || !password) {
      setError('Vui lòng nhập đầy đủ email và mật khẩu.')
      return
    }

    setSubmitting(true)
    try {
      const current = await login(email.trim(), password)
      navigate(loginDestination(from, current), { replace: true })
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="flex min-h-[75vh] items-center justify-center bg-[#F3F7FE] px-4 py-10">
      <section className="grid w-full max-w-5xl overflow-hidden rounded-[28px] border border-[#D8E5F7] bg-white shadow-sm md:grid-cols-2">
        <div className="flex flex-col justify-center bg-[#EAF2FF] p-8 sm:p-10">
          <div className="text-6xl">🤖</div>
          <p className="mt-6 font-extrabold uppercase tracking-wider text-[#2465DE]">GenAI Tutor</p>
          <h1 className="mt-3 text-3xl font-black leading-tight text-[#193456] sm:text-4xl">
            Chào mừng em quay trở lại!
          </h1>
          <p className="mt-4 leading-7 text-[#5A7192]">
            Đăng nhập để tiếp tục hành trình khám phá thế giới Tin học cùng gia sư AI nhé.
          </p>
          <div className="mt-8 rounded-2xl bg-white p-4 font-semibold text-[#193456]">
            ⭐ Học tập · 🎯 Luyện tập · 🏆 Chinh phục thử thách
          </div>
        </div>

        <form onSubmit={handleSubmit} className="p-7 sm:p-10">
          <h2 className="text-2xl font-black text-[#193456]">Đăng nhập</h2>
          <p className="mt-2 text-sm text-[#5A7192]">Nhập thông tin tài khoản của em.</p>
          {location.state?.registered && <p role="status" className="mt-4 text-sm text-[#24734B]">Đăng ký thành công. Em hãy đăng nhập.</p>}
          {expired && <p role="status" className="mt-4 text-sm text-amber-700">Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.</p>}

          {error && (
            <p role="alert" className="mt-5 rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">
              {error}
            </p>
          )}

          <label className="mt-6 block">
            <span className="mb-2 block text-sm font-bold text-[#193456]">Email</span>
            <input
              type="email"
              autoComplete="email"
              maxLength={254}
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@example.com"
              className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 outline-none focus:border-[#2465DE] focus:ring-2 focus:ring-[#2465DE]/20"
            />
          </label>

          <label className="mt-4 block">
            <span className="mb-2 block text-sm font-bold text-[#193456]">Mật khẩu</span>
            <input
              type={showPassword ? 'text' : 'password'}
              autoComplete="current-password"
              maxLength={128}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Nhập mật khẩu"
              className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 outline-none focus:border-[#2465DE] focus:ring-2 focus:ring-[#2465DE]/20"
            />
          </label>

          <label className="mt-3 flex cursor-pointer items-center gap-2 text-sm text-[#5A7192]">
            <input
              type="checkbox"
              checked={showPassword}
              onChange={(e) => setShowPassword(e.target.checked)}
              className="accent-[#2465DE]"
            />
            Hiện mật khẩu
          </label>

          <button
            type="submit"
            disabled={submitting || loading}
            className="mt-6 w-full rounded-xl bg-[#2465DE] px-5 py-3.5 font-extrabold text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {submitting ? 'Đang đăng nhập…' : 'Đăng nhập'}
          </button>

          <p className="mt-6 text-center text-sm text-[#5A7192]">
            Chưa có tài khoản?{' '}
            <Link to="/register" className="font-extrabold text-[#2465DE] hover:underline">
              Đăng ký ngay
            </Link>
          </p>
        </form>
      </section>
    </main>
  )
}
