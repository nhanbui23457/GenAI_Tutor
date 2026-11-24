
import { useState } from 'react'
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../auth/useAuth'

function MainLayout() {
  const [profileOpen, setProfileOpen] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()
  const { student, logout } = useAuth()
  const lessonGrade = location.pathname.match(/^\/lessons\/([345])(?:\/|$)/)?.[1]

  return (
    <div className="min-h-screen bg-[#F3F7FE] text-[#193456]">
      <header className="relative z-20 border-b border-slate-100 bg-white">
        <div className="mx-auto flex min-h-[94px] max-w-[1440px] items-center justify-between gap-4 px-5 py-4 sm:px-8 lg:px-12">
          <Link to="/" className="flex shrink-0 items-center gap-3">
            <div className="flex h-[52px] w-[52px] items-center justify-center rounded-[19px] bg-[#2864E8] text-white shadow-sm">
              <svg viewBox="0 0 32 32" fill="none" className="h-8 w-8">
                <path d="M3 12 16 5l13 7-13 7L3 12Z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
                <path d="M8 15v7c4.5 4 11.5 4 16 0v-7M29 12v9" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
              </svg>
            </div>
            <div>
              <div className="text-[25px] font-black leading-tight tracking-tight">AI Tutor</div>
              <div className="mt-0.5 text-[17px] font-semibold text-[#5A7192]">{lessonGrade ? `Tin học lớp ${lessonGrade}` : 'Tin học tiểu học'}</div>
            </div>
          </Link>

          <nav className="flex items-center gap-3 sm:gap-5 lg:gap-7">
            <Link
              to="/"
              className={`hidden items-center gap-2 rounded-2xl px-5 py-4 font-extrabold text-[#2465DE] transition sm:flex ${
                location.pathname === '/' ? 'bg-[#EAF1FF]' : 'hover:bg-slate-50'
              }`}
            >
              <svg viewBox="0 0 24 24" fill="none" className="h-6 w-6">
                <path d="M3 5.5A2.5 2.5 0 0 1 5.5 3H11v16H5.5A2.5 2.5 0 0 0 3 21V5.5ZM21 5.5A2.5 2.5 0 0 0 18.5 3H13v16h5.5A2.5 2.5 0 0 1 21 21V5.5Z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
              </svg>
              Bài học của em
            </Link>

            <Link to="/progress" className="flex items-center gap-2 whitespace-nowrap text-[17px] font-extrabold sm:gap-2.5">
              <svg viewBox="0 0 24 24" fill="none" className="h-7 w-7 text-[#B96A00]">
                <path d="m12 2.8 2.8 5.7 6.3.9-4.55 4.43 1.08 6.27L12 17.15l-5.63 2.95 1.08-6.27L2.9 9.4l6.3-.9L12 2.8Z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
              </svg>
              <span>Tiến độ</span>
            </Link>

            <div className="relative">
              <button
                type="button"
                onClick={() => setProfileOpen(!profileOpen)}
                aria-expanded={profileOpen}
                aria-label={student ? `Tài khoản ${student.name}` : 'Tài khoản'}
                className="flex items-center gap-2 rounded-full p-1 transition hover:bg-slate-50 sm:gap-3"
              >
                <div className="flex h-[48px] w-[48px] items-center justify-center overflow-hidden rounded-full bg-[#FFF3D5] text-[30px]">
                  👦🏻
                </div>
                <span className="hidden max-w-40 truncate font-extrabold sm:inline">{student?.name || 'Tài khoản'}</span>
                <svg viewBox="0 0 20 20" fill="none" className="hidden h-4 w-4 text-[#5A7192] sm:block">
                  <path d="m5 7 5 5 5-5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>

              {profileOpen && (
                <div className="absolute right-0 top-full mt-3 w-48 rounded-2xl border border-slate-100 bg-white p-3 shadow-lg">
                  <p className="break-words px-3 py-2 font-extrabold">{student ? `Xin chào, ${student.name}!` : 'Chào em!'}</p>
                  <Link to="/ai-tutor" onClick={() => setProfileOpen(false)} className="block rounded-xl px-3 py-2 text-sm font-semibold text-[#2465DE] hover:bg-[#F3F7FE]">Gia sư AI</Link>
                  {student ? <>
                    {student.role === 'admin' && <Link to="/admin" onClick={() => setProfileOpen(false)} className="block rounded-xl px-3 py-2 text-sm font-semibold text-[#2465DE] hover:bg-[#F3F7FE]">Quản trị</Link>}
                    <Link to="/profile" onClick={() => setProfileOpen(false)} className="block rounded-xl px-3 py-2 text-sm font-semibold text-[#5A7192] hover:bg-[#F3F7FE]">Hồ sơ cá nhân</Link>
                    <button type="button" onClick={() => { logout(); setProfileOpen(false); navigate('/login', { replace: true }) }} className="block w-full rounded-xl px-3 py-2 text-left text-sm font-semibold text-[#5A7192] hover:bg-[#F3F7FE]">Đăng xuất</button>
                  </> : <Link to="/login" onClick={() => setProfileOpen(false)} className="block rounded-xl px-3 py-2 text-sm font-semibold text-[#2465DE] hover:bg-[#F3F7FE]">Đăng nhập</Link>}
                  <Link
                    to="/about"
                    onClick={() => setProfileOpen(false)}
                    className="block rounded-xl px-3 py-2 text-sm font-semibold text-[#5A7192] hover:bg-[#F3F7FE]"
                  >
                    Giới thiệu ứng dụng
                  </Link>
                </div>
              )}
            </div>
          </nav>
        </div>
      </header>

      <main>
        <Outlet />
      </main>
    </div>
  )
}

export default MainLayout
