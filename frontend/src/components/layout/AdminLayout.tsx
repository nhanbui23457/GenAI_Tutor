import { Link, Navigate, NavLink, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../../auth/useAuth'
import { paths } from '../../lib/routes'

/*
 * Khung riêng cho khu quản trị: thanh bên sáng, gọn, nền trung tính, không dùng
 * menu/thanh tiêu đề của học sinh. Quyền admin vẫn do RequireAdmin kiểm tra ở từng route.
 */

const Icon = ({ d }: { d: string }) => (
  <svg viewBox="0 0 24 24" fill="none" className="h-[18px] w-[18px] shrink-0" aria-hidden="true">
    <path d={d} stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
)

const adminIcons = {
  overview: 'M4 13h6V4H4v9Zm0 7h6v-4H4v4Zm10 0h6v-9h-6v9Zm0-16v4h6V4h-6Z',
  grades: 'M3 10 12 5l9 5-9 5-9-5Zm4 2.5V17c3 2.5 7 2.5 10 0v-4.5',
  lessons: 'M4 5.5A2.5 2.5 0 0 1 6.5 3H12v16H6.5A2.5 2.5 0 0 0 4 21.5v-16ZM20 5.5A2.5 2.5 0 0 0 17.5 3H12v16h5.5a2.5 2.5 0 0 1 2.5 2.5v-16Z',
  questions: 'M9 9a3 3 0 1 1 4.2 2.75c-.75.33-1.2 1.07-1.2 1.9V14m0 3.5h.01M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z',
  students: 'M16 19v-1a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v1M9 10a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm13 9v-1a4 4 0 0 0-3-3.87M16 4.13a3 3 0 0 1 0 5.74',
  exit: 'M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3M10 17l5-5-5-5M15 12H3',
  view: 'M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Zm10 3a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z',
}

const navItems = [
  { to: paths.admin, label: 'Tổng quan', icon: adminIcons.overview, end: true },
  // Tạm ẩn trang Lớp học (backend chưa có API lớp).
  // { to: paths.adminGrades, label: 'Lớp học', icon: adminIcons.grades, end: false },
  { to: paths.adminLessons, label: 'Chủ đề', icon: adminIcons.lessons, end: false },
  { to: paths.adminQuestions, label: 'Câu hỏi', icon: adminIcons.questions, end: false },
  { to: paths.adminStudents, label: 'Học sinh', icon: adminIcons.students, end: false },
]

function NavItem({ to, label, icon, end, compact }: (typeof navItems)[number] & { compact?: boolean }) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        `flex items-center gap-3 rounded-lg px-3 py-1.5 text-sm font-semibold transition ${compact ? 'shrink-0' : ''} ${
          isActive ? 'bg-indigo-500 text-white shadow-sm shadow-indigo-200' : 'text-slate-600 hover:bg-indigo-50 hover:text-indigo-700'
        }`
      }
    >
      <Icon d={icon} />
      {label}
    </NavLink>
  )
}

function Brand() {
  return (
    <Link to={paths.admin} className="flex items-center gap-2 px-1">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-500 text-sm font-black text-white">AT</span>
      <span className="leading-tight">
        <span className="block text-sm font-extrabold text-slate-900">AI Tutor</span>
        <span className="block text-xs font-bold text-indigo-500">Quản trị</span>
      </span>
    </Link>
  )
}

export default function AdminLayout() {
  const { student, loading, error, logout, signedOut } = useAuth()
  const location = useLocation()

  // Khách chưa đăng nhập chỉ xem được trang Giới thiệu (giống phần học sinh);
  // vừa tự đăng xuất thì về trang đăng nhập.
  if (!student && !loading && !error) {
    if (signedOut) return <Navigate to={paths.login} replace state={signedOut.state} />
    return <Navigate to={paths.about} replace state={{ from: location.pathname + location.search }} />
  }

  // Chưa xác nhận là admin (đang chuyển hướng hoặc bị từ chối) thì không vẽ menu quản trị.
  if (student?.role !== 'admin') {
    return <main className="min-h-screen bg-slate-50 text-slate-900"><Outlet /></main>
  }

  function signOut() {
    logout()
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 lg:flex">
      {/* Thanh bên – màn hình rộng */}
      <aside className="sticky top-0 hidden h-screen w-52 shrink-0 flex-col border-r border-slate-200 bg-white px-3 py-4 lg:flex">
        <Brand />
        <nav className="mt-6 flex flex-col gap-0.5" aria-label="Quản trị">
          <p className="mb-1 px-3 text-xs font-bold uppercase tracking-wider text-slate-400">Quản lý</p>
          {navItems.map((item) => <NavItem key={item.to} {...item} />)}
        </nav>

        <div className="mt-auto border-t border-slate-200 pt-3">
          <div className="flex items-center gap-2 px-1">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-amber-100 text-sm font-bold text-amber-700">
              {student.name.trim().charAt(0).toUpperCase() || 'A'}
            </span>
            <div className="min-w-0">
              <p className="truncate text-xs font-bold text-slate-900">{student.name}</p>
              <p className="truncate text-[11px] text-slate-500">{student.email}</p>
            </div>
          </div>
          <Link to={paths.home} className="mt-2 flex items-center gap-3 rounded-lg px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-indigo-50 hover:text-indigo-700">
            <Icon d={adminIcons.view} /> Trang học sinh
          </Link>
          <button type="button" onClick={signOut} className="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left text-sm font-medium text-slate-600 hover:bg-rose-50 hover:text-rose-700">
            <Icon d={adminIcons.exit} /> Đăng xuất
          </button>
        </div>
      </aside>

      {/* Thanh trên – màn hình hẹp */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white px-4 pb-2 pt-3 lg:hidden">
        <div className="flex items-center justify-between">
          <Brand />
          <button type="button" onClick={signOut} aria-label="Đăng xuất" className="rounded-md p-2 text-slate-500 hover:bg-rose-50 hover:text-rose-700">
            <Icon d={adminIcons.exit} />
          </button>
        </div>
        <nav className="-mx-1 mt-3 flex gap-1 overflow-x-auto px-1" aria-label="Quản trị">
          {navItems.map((item) => <NavItem key={item.to} {...item} compact />)}
        </nav>
      </header>

      <main className="min-w-0 flex-1">
        <Outlet />
      </main>
    </div>
  )
}
