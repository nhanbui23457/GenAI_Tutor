import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'

export default function Register() {
  const navigate = useNavigate()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [grade, setGrade] = useState('1')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState('')

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setError('')

    if (password.length < 8) {
      setError('Mật khẩu cần có ít nhất 8 ký tự.')
      return
    }

    if (password !== confirmPassword) {
      setError('Mật khẩu xác nhận chưa khớp.')
      return
    }

    // Giao diện demo: chưa tạo tài khoản trên backend
    navigate('/login')
  }

  return (
    <main className="flex min-h-[75vh] items-center justify-center bg-[#F3F7FE] px-4 py-10">
      <section className="grid w-full max-w-5xl overflow-hidden rounded-[28px] border border-[#D8E5F7] bg-white shadow-sm md:grid-cols-2">
        <div className="flex flex-col justify-center bg-[#EAF2FF] p-8 sm:p-10">
          <div className="text-6xl">🚀</div>
          <p className="mt-6 font-extrabold uppercase tracking-wider text-[#2465DE]">Bắt đầu hành trình</p>
          <h1 className="mt-3 text-3xl font-black leading-tight text-[#193456] sm:text-4xl">
            Tài khoản mới, khám phá mới!
          </h1>
          <p className="mt-4 leading-7 text-[#5A7192]">
            Tạo tài khoản để theo dõi bài học, tích lũy sao và luyện tập cùng gia sư AI.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="p-7 sm:p-10">
          <h2 className="text-2xl font-black text-[#193456]">Tạo tài khoản</h2>
          <p className="mt-2 text-sm text-[#5A7192]">Điền thông tin bên dưới để đăng ký.</p>

          {error && (
            <p role="alert" className="mt-4 rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">
              {error}
            </p>
          )}

          <label className="mt-5 block">
            <span className="mb-2 block text-sm font-bold text-[#193456]">Họ và tên</span>
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Nhập họ và tên"
              className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 outline-none focus:border-[#2465DE]"
            />
          </label>

          <label className="mt-4 block">
            <span className="mb-2 block text-sm font-bold text-[#193456]">Email</span>
            <input
              required
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@example.com"
              className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 outline-none focus:border-[#2465DE]"
            />
          </label>

          <label className="mt-4 block">
            <span className="mb-2 block text-sm font-bold text-[#193456]">Lớp</span>
            <select
              value={grade}
              onChange={(e) => setGrade(e.target.value)}
              className="w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 outline-none focus:border-[#2465DE]"
            >
              {[1, 2, 3, 4, 5].map((n) => (
                <option key={n} value={n}>Lớp {n}</option>
              ))}
            </select>
          </label>

          <label className="mt-4 block">
            <span className="mb-2 block text-sm font-bold text-[#193456]">Mật khẩu</span>
            <input
              required
              type="password"
              autoComplete="new-password"
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Ít nhất 8 ký tự"
              className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 outline-none focus:border-[#2465DE]"
            />
          </label>

          <label className="mt-4 block">
            <span className="mb-2 block text-sm font-bold text-[#193456]">Xác nhận mật khẩu</span>
            <input
              required
              type="password"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Nhập lại mật khẩu"
              className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 outline-none focus:border-[#2465DE]"
            />
          </label>

          <button
            type="submit"
            className="mt-6 w-full rounded-xl bg-[#2465DE] px-5 py-3.5 font-extrabold text-white hover:bg-blue-700"
          >
            Đăng ký
          </button>

          <p className="mt-5 text-center text-sm text-[#5A7192]">
            Đã có tài khoản?{' '}
            <Link to="/login" className="font-extrabold text-[#2465DE] hover:underline">
              Đăng nhập
            </Link>
          </p>
        </form>
      </section>
    </main>
  )
}