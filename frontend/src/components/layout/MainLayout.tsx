import { useState } from 'react'
import { Link, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../auth/useAuth'
import { useSavedGrade } from '../../lib/useSavedGrade'
import { chooseGrade as saveGradeSynced } from '../../lib/profileSync'
import GradePickerModal from '../GradePickerModal'
import { paths } from '../../lib/routes'

function MainLayout() {
  const [profileOpen, setProfileOpen] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()
  const { student, loading, error, logout, signedOut, accountName } = useAuth()
  // Tự cập nhật khi đổi lớp ở trang khác (vd. Hồ sơ), để link "Bài học của em" luôn đúng lớp.
  const savedGrade = useSavedGrade(student?.id)
  const lessonsHome = savedGrade ? paths.grade(savedGrade) : paths.home
  const inLessons = /^\/(lessons|learn)\//.test(location.pathname)
  // Học sinh chưa có lớp thì hỏi ngay; trang /lessons/:grade tự lưu lớp theo URL nên không hỏi.
  const askGrade = !!student && student.role !== 'admin' && !savedGrade && !/^\/lessons\/[345]\/?$/.test(location.pathname)

  function chooseGrade(grade: string) {
    saveGradeSynced(student?.id, accountName, grade)
    if (location.pathname === paths.home) navigate(paths.grade(grade))
  }

  // Khách chưa đăng nhập chỉ xem được trang Giới thiệu; giữ lại link gốc để đăng nhập xong quay về đúng chỗ.
  const isAbout = location.pathname === paths.about
  const guestFrom = isAbout ? (location.state as { from?: string } | null)?.from : location.pathname + location.search
  if (!student && !error && !isAbout) {
    if (loading) return <p role="status" className="p-8 text-center text-[#5A7192]">Đang kiểm tra đăng nhập…</p>
    // Em vừa tự đăng xuất (hoặc đổi mật khẩu) thì về trang đăng nhập, không phải trang Giới thiệu.
    if (signedOut) return <Navigate to={paths.login} replace state={signedOut.state} />
    return <Navigate to={paths.about} replace state={{ from: guestFrom }} />
  }

  return (
    <div className="min-h-screen bg-[#F3F7FE] text-[#193456]">
      <header className="relative z-20 border-b border-slate-100 bg-white">
        <div className="mx-auto flex min-h-[94px] max-w-[1440px] items-center justify-between gap-4 px-5 py-4 sm:px-8 lg:px-12">
          <Link to={student ? paths.home : paths.about} className="flex shrink-0 items-center gap-3">
            <div className="flex h-[52px] w-[52px] items-center justify-center rounded-[19px] bg-[#2864E8] text-white shadow-sm">
              <svg viewBox="0 0 32 32" fill="none" className="h-8 w-8">
                <path d="M3 12 16 5l13 7-13 7L3 12Z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
                <path d="M8 15v7c4.5 4 11.5 4 16 0v-7M29 12v9" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
              </svg>
            </div>
            <div>
              <div className="text-[25px] font-black leading-tight tracking-tight">AI Tutor</div>
            </div>
          </Link>

          {!student ? (
            <nav className="flex items-center gap-2 sm:gap-3">
              <Link to={paths.login} state={guestFrom ? { from: guestFrom } : undefined} className="rounded-2xl px-4 py-3 font-extrabold text-[#2465DE] transition hover:bg-[#EAF1FF] sm:px-5">Đăng nhập</Link>
              <Link to={paths.register} state={guestFrom ? { from: guestFrom } : undefined} className="rounded-2xl bg-[#2465DE] px-4 py-3 font-extrabold text-white shadow-sm transition hover:bg-blue-700 sm:px-5">Đăng ký</Link>
            </nav>
          ) : (
          <nav className="flex items-center gap-3 sm:gap-5 lg:gap-7">
            <Link
              to={lessonsHome}
              className={`hidden items-center gap-2 rounded-2xl px-5 py-4 font-extrabold text-[#2465DE] transition sm:flex ${
                inLessons ? 'bg-[#EAF1FF]' : 'hover:bg-slate-50'
              }`}
            >
              <svg viewBox="0 0 24 24" fill="none" className="h-6 w-6">
                <path d="M3 5.5A2.5 2.5 0 0 1 5.5 3H11v16H5.5A2.5 2.5 0 0 0 3 21V5.5ZM21 5.5A2.5 2.5 0 0 0 18.5 3H13v16h5.5A2.5 2.5 0 0 1 21 21V5.5Z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
              </svg>
              Bài học của em
            </Link>

            <Link
              to={paths.progress}
              className={`hidden items-center gap-2 rounded-2xl px-5 py-4 font-extrabold text-[#2465DE] transition md:flex ${
                location.pathname === paths.progress ? 'bg-[#EAF1FF]' : 'hover:bg-slate-50'
              }`}
            >
              <svg viewBox="0 0 24 24" fill="none" className="h-6 w-6">
                <path d="M4 20V10M10 20V4M16 20v-7M22 20H2" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
              </svg>
              Tiến độ
            </Link>

            <Link
              to={paths.review}
              className={`hidden items-center gap-2 rounded-2xl px-5 py-4 font-extrabold text-[#2465DE] transition lg:flex ${
                location.pathname === paths.review ? 'bg-[#EAF1FF]' : 'hover:bg-slate-50'
              }`}
            >
              <svg viewBox="0 0 24 24" fill="none" className="h-6 w-6" aria-hidden="true">
                <path d="M4 12a8 8 0 0 1 13.66-5.66L20 8.5M20 4v4.5h-4.5M20 12a8 8 0 0 1-13.66 5.66L4 15.5M4 20v-4.5h4.5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              Ôn luyện
            </Link>

            <Link
              to={paths.aiTutor}
              className={`hidden items-center gap-2 rounded-2xl px-5 py-4 font-extrabold text-[#2465DE] transition md:flex ${
                location.pathname === paths.aiTutor ? 'bg-[#EAF1FF]' : 'hover:bg-slate-50'
              }`}
            >
              <svg viewBox="0 0 24 24" fill="none" className="h-6 w-6" aria-hidden="true">
                <rect x="4" y="7" width="16" height="12" rx="4" stroke="currentColor" strokeWidth="1.7" />
                <path d="M12 7V4m-3.5 8h.01m6.99 0h.01M9.5 15.5h5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
              </svg>
              Gia sư của em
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
                  {/* Ba mục điều hướng chỉ hiện ở màn hình hẹp, nơi các nút trên thanh tiêu đề bị ẩn. */}
                  <Link to={lessonsHome} onClick={() => setProfileOpen(false)} className="block rounded-xl px-3 py-2 sm:hidden text-sm font-semibold text-[#2465DE] hover:bg-[#F3F7FE]">Bài học của em</Link>
                  <Link to="/ai-tutor" onClick={() => setProfileOpen(false)} className="block rounded-xl px-3 py-2 md:hidden text-sm font-semibold text-[#2465DE] hover:bg-[#F3F7FE]">Gia sư của em</Link>
                  {student ? <>
                    <Link to="/progress" onClick={() => setProfileOpen(false)} className="block rounded-xl px-3 py-2 md:hidden text-sm font-semibold text-[#2465DE] hover:bg-[#F3F7FE]">Tiến độ học tập</Link>
                    <Link to={paths.review} onClick={() => setProfileOpen(false)} className="block rounded-xl px-3 py-2 lg:hidden text-sm font-semibold text-[#2465DE] hover:bg-[#F3F7FE]">Ôn luyện</Link>
                    {student.role === 'admin' && <Link to="/admin" onClick={() => setProfileOpen(false)} className="block rounded-xl px-3 py-2 text-sm font-semibold text-[#2465DE] hover:bg-[#F3F7FE]">Quản trị</Link>}
                    <Link to="/profile" onClick={() => setProfileOpen(false)} className="block rounded-xl px-3 py-2 text-sm font-semibold text-[#5A7192] hover:bg-[#F3F7FE]">Hồ sơ cá nhân</Link>
                    <button type="button" onClick={() => { setProfileOpen(false); logout() }} className="block w-full rounded-xl px-3 py-2 text-left text-sm font-semibold text-[#5A7192] hover:bg-[#F3F7FE]">Đăng xuất</button>
                  </> : <Link to="/login" state={{ from: location.pathname + location.search }} onClick={() => setProfileOpen(false)} className="block rounded-xl px-3 py-2 text-sm font-semibold text-[#2465DE] hover:bg-[#F3F7FE]">Đăng nhập</Link>}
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
          )}
        </div>
      </header>

      <main>
        <Outlet />
      </main>

      {askGrade && <GradePickerModal name={student?.name} onSelect={chooseGrade} />}
    </div>
  )
}

export default MainLayout
