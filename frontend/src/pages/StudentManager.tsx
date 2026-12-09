import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import PasswordInput from '../components/ui/PasswordInput'
import { api, errorMessage, type AdminStudent } from '../lib/api'
import { SUPPORTED_GRADES } from '../lib/grades'

/*
 * Quản lý học sinh — dữ liệu thật từ GET /admin/students
 * (tài khoản, lớp / trường trong hồ sơ, số bài đã học / học xong).
 * Khóa / mở và ghi chú: PATCH /admin/students/:id. Đặt lại mật khẩu: POST …/reset-password.
 */

const avatarColors = ['bg-[#FFF5DC] text-amber-700', 'bg-[#E7F5ED] text-emerald-700', 'bg-[#FDECF0] text-pink-700', 'bg-[#EAF2FF] text-[#2465DE]', 'bg-[#F1EBFF] text-violet-700']
const gradeColor: Record<number, string> = { 3: 'bg-sky-50 text-sky-700', 4: 'bg-violet-50 text-violet-700', 5: 'bg-pink-50 text-pink-700' }
const initials = (name: string) => name.trim().split(/\s+/).slice(-2).map((part) => part[0]).join('').toUpperCase() || '?'
const colorOf = (id: string) => avatarColors[[...id].reduce((sum, ch) => sum + ch.charCodeAt(0), 0) % avatarColors.length]

function Avatar({ student, size = 'h-12 w-12 text-base' }: { student: AdminStudent; size?: string }) {
  return (
    <span className={`flex shrink-0 items-center justify-center rounded-2xl font-black ${size} ${colorOf(student.id)} ${student.is_active ? '' : 'grayscale'}`}>
      {initials(student.name)}
    </span>
  )
}

function Badge({ className, children }: { className: string; children: ReactNode }) {
  return <span className={`whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-extrabold ${className}`}>{children}</span>
}

/* ---------- Chi tiết học sinh ---------- */

function StudentDetail({ student, onClose, onSaved }: { student: AdminStudent; onClose: () => void; onSaved: (change: Partial<AdminStudent>) => void }) {
  const [note, setNote] = useState(student.admin_note ?? '')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState('')
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => { if (event.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  async function run(kind: string, action: () => Promise<void>, ok: string) {
    setBusy(kind)
    setMessage(null)
    try {
      await action()
      setMessage({ ok: true, text: ok })
    } catch (cause) {
      setMessage({ ok: false, text: errorMessage(cause) })
    } finally {
      setBusy('')
    }
  }

  const saveNote = () => run('note', async () => {
    const saved = await api.admin.updateStudent(student.id, { admin_note: note.trim() || null })
    onSaved({ admin_note: saved.admin_note })
  }, 'Đã lưu ghi chú.')

  const toggleActive = () => {
    if (student.is_active && !window.confirm(`Khóa tài khoản của ${student.name}? Học sinh sẽ không đăng nhập được.`)) return
    void run('active', async () => {
      const saved = await api.admin.updateStudent(student.id, { is_active: !student.is_active })
      onSaved({ is_active: saved.is_active })
    }, student.is_active ? 'Đã khóa tài khoản.' : 'Đã mở khóa tài khoản.')
  }

  function resetPassword(event: FormEvent) {
    event.preventDefault()
    if (password.length < 8) return setMessage({ ok: false, text: 'Mật khẩu mới cần ít nhất 8 ký tự.' })
    void run('password', async () => {
      await api.admin.resetPassword(student.id, password)
      setPassword('')
    }, 'Đã đặt mật khẩu mới. Học sinh cần đăng nhập lại bằng mật khẩu này.')
  }

  const facts = [
    { label: 'Bài đã học', value: student.lessons_started, className: 'text-[#2465DE]' },
    { label: 'Bài học xong', value: student.lessons_completed, className: 'text-emerald-600' },
  ]

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-[#102744]/50 p-4 sm:items-center sm:p-6" onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-label={student.name} onClick={(event) => event.stopPropagation()} className="my-auto w-full max-w-2xl rounded-3xl bg-white p-5 shadow-2xl sm:p-7">
        <div className="flex items-start gap-4">
          <Avatar student={student} size="h-16 w-16 text-xl" />
          <div className="min-w-0 flex-1">
            <h2 className="text-2xl font-black text-[#193456]">{student.name}</h2>
            <p className="truncate text-[#5A7192]">{student.email}</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {student.grade_level ? <Badge className={gradeColor[student.grade_level] ?? 'bg-slate-100 text-slate-600'}>Lớp {student.grade_level}</Badge> : <Badge className="bg-slate-100 text-slate-500">Chưa chọn lớp</Badge>}
              {student.school && <Badge className="bg-[#F1F5FC] text-[#526987]">🏫 {student.school}</Badge>}
              {!student.is_active && <Badge className="bg-slate-200 text-slate-600">Đã khóa</Badge>}
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng" className="shrink-0 rounded-xl bg-[#F1F5FC] px-3 py-2 font-bold text-[#5A7192] transition hover:bg-[#E4ECF8]">Đóng ✕</button>
        </div>

        <div className="mt-6 grid grid-cols-2 gap-3">
          {facts.map((fact) => (
            <div key={fact.label} className="rounded-2xl bg-[#F7F9FE] p-4 text-center">
              <p className={`text-2xl font-black ${fact.className}`}>{fact.value}</p>
              <p className="mt-1 text-sm font-bold text-[#5A7192]">{fact.label}</p>
            </div>
          ))}
        </div>

        <label className="mt-5 grid gap-2 text-sm font-bold text-[#526987]">
          📝 Ghi chú của giáo viên
          <textarea rows={3} maxLength={2000} value={note} onChange={(event) => setNote(event.target.value)} placeholder="Ví dụ: cần ôn lại phần chuột máy tính..." className="w-full resize-y rounded-xl border border-[#D8E5F7] px-4 py-3 text-base font-medium text-[#193456] outline-none transition focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100" />
        </label>
        <button type="button" onClick={() => void saveNote()} disabled={!!busy || note.trim() === (student.admin_note ?? '')} className="mt-2 rounded-xl border border-[#D8E5F7] px-4 py-2 text-sm font-bold text-[#2465DE] hover:bg-[#F4F8FF] disabled:opacity-40">
          {busy === 'note' ? 'Đang lưu…' : 'Lưu ghi chú'}
        </button>

        <form onSubmit={resetPassword} className="mt-5 grid gap-2 rounded-2xl bg-[#F7FAFF] p-4">
          <p className="text-sm font-bold text-[#526987]">🔑 Đặt lại mật khẩu (khi học sinh quên)</p>
          <div className="flex flex-col gap-2 sm:flex-row">
            <div className="flex-1"><PasswordInput value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Mật khẩu mới, ít nhất 8 ký tự" autoComplete="new-password" minLength={8} maxLength={128} /></div>
            <button type="submit" disabled={!!busy || !password} className="rounded-xl bg-[#2465DE] px-4 py-2.5 font-bold text-white hover:bg-blue-700 disabled:opacity-40">{busy === 'password' ? 'Đang đặt…' : 'Đặt mật khẩu'}</button>
          </div>
        </form>

        {message && <p role={message.ok ? 'status' : 'alert'} className={`mt-4 rounded-xl px-4 py-3 text-sm font-bold ${message.ok ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-600'}`}>{message.text}</p>}

        <div className="mt-6 flex justify-end">
          <button type="button" onClick={toggleActive} disabled={!!busy}
            className={`rounded-xl px-5 py-3 font-extrabold transition disabled:opacity-50 ${student.is_active ? 'border border-red-200 text-red-600 hover:bg-red-50' : 'bg-[#2465DE] text-white hover:bg-blue-700'}`}>
            {student.is_active ? '🔒 Khóa tài khoản' : '🔓 Mở khóa tài khoản'}
          </button>
        </div>
      </div>
    </div>
  )
}

/* ---------- Trang chính ---------- */

type Sort = 'name' | 'progress' | 'completed'

export default function StudentManager() {
  const [students, setStudents] = useState<AdminStudent[] | null>(null)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const [search, setSearch] = useState('')
  const [grade, setGrade] = useState<number | 'all' | 'none'>('all')
  const [status, setStatus] = useState<'all' | 'active' | 'locked'>('all')
  const [sort, setSort] = useState<Sort>('name')
  const [openId, setOpenId] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    api.admin.students(controller.signal)
      .then((rows) => { if (!controller.signal.aborted) { setStudents(rows); setError('') } })
      .catch((cause) => { if (!controller.signal.aborted) setError(errorMessage(cause)) })
    return () => controller.abort()
  }, [reload])

  const update = useCallback((id: string, change: Partial<AdminStudent>) =>
    setStudents((list) => list?.map((student) => (student.id === id ? { ...student, ...change } : student)) ?? null), [])

  const list = students ?? []
  const keyword = search.trim().toLocaleLowerCase('vi')
  const lastName = (name: string) => name.trim().split(/\s+/).pop() ?? ''
  const visible = list
    .filter((s) =>
      (grade === 'all' || (grade === 'none' ? !s.grade_level : s.grade_level === grade))
      && (status === 'all' || (status === 'active' ? s.is_active : !s.is_active))
      && (!keyword || `${s.name} ${s.email} ${s.school ?? ''}`.toLocaleLowerCase('vi').includes(keyword)))
    .sort((a, b) => {
      if (sort === 'progress') return b.lessons_started - a.lessons_started
      if (sort === 'completed') return b.lessons_completed - a.lessons_completed
      return lastName(a.name).localeCompare(lastName(b.name), 'vi') || a.name.localeCompare(b.name, 'vi')
    })
  const notStarted = list.filter((s) => s.is_active && s.lessons_started === 0)
  const open = list.find((s) => s.id === openId) ?? null
  const filtered = search || grade !== 'all' || status !== 'all'

  const stats = [
    { label: 'Tổng học sinh', value: list.length, icon: '👩‍🎓', bg: 'bg-[#EAF2FF]' },
    { label: 'Đang hoạt động', value: list.filter((s) => s.is_active).length, icon: '🌟', bg: 'bg-[#E7F5ED]' },
    { label: 'Chưa bắt đầu học', value: notStarted.length, icon: '🤝', bg: 'bg-[#FFF5DC]' },
    { label: 'Bài đã học xong', value: list.reduce((sum, s) => sum + s.lessons_completed, 0), icon: '🏆', bg: 'bg-[#FDECF0]' },
  ]

  return (
    <div className="min-h-screen w-full bg-[#F3F7FE] px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      <header className="mb-7">
        <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">Quản lý học sinh</h1>
        <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-lg">Theo dõi tiến độ, hỗ trợ kịp thời và quản lý tài khoản của từng em.</p>
      </header>

      {error && (
        <div role="alert" className="mb-6 rounded-3xl bg-red-50 p-6 text-center font-semibold text-red-600">
          {error} <button type="button" onClick={() => setReload((v) => v + 1)} className="ml-2 font-extrabold underline">Thử lại</button>
        </div>
      )}

      <div className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
        {stats.map((stat) => (
          <div key={stat.label} className="flex items-center gap-4 rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm">
            <div className={`flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl text-2xl ${stat.bg}`}>{stat.icon}</div>
            <div className="min-w-0">
              <p className="text-sm font-bold text-[#5A7192]">{stat.label}</p>
              <p className="mt-1 text-3xl font-black text-[#193456]">{students ? stat.value : '…'}</p>
            </div>
          </div>
        ))}
      </div>

      {notStarted.length > 0 && (
        <section className="mb-6 rounded-3xl border-2 border-amber-200 bg-[#FFF8E6] p-5 sm:p-6">
          <h2 className="text-lg font-black text-amber-800">🤝 Chưa bắt đầu học ({notStarted.length})</h2>
          <p className="mt-1 text-sm font-semibold text-amber-700">Các em đã có tài khoản nhưng chưa làm bài nào.</p>
          <div className="mt-4 flex gap-3 overflow-x-auto pb-1">
            {notStarted.map((student) => (
              <button key={student.id} type="button" onClick={() => setOpenId(student.id)} className="flex shrink-0 items-center gap-3 rounded-2xl bg-white px-4 py-3 text-left shadow-sm transition hover:-translate-y-0.5 hover:shadow-md">
                <Avatar student={student} size="h-10 w-10 text-sm" />
                <span>
                  <span className="block font-black text-[#193456]">{student.name}</span>
                  <span className="block text-xs font-bold text-[#5A7192]">{student.grade_level ? `Lớp ${student.grade_level}` : 'Chưa chọn lớp'}</span>
                </span>
              </button>
            ))}
          </div>
        </section>
      )}

      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-5 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <h2 className="text-xl font-black text-[#193456] sm:text-2xl">Danh sách học sinh</h2>
            <p className="mt-1 text-sm font-semibold text-[#5A7192]">Hiển thị {visible.length} / {list.length} học sinh</p>
          </div>
          <div className="flex flex-col gap-3 sm:flex-row">
            <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Tìm tên, email, trường..." aria-label="Tìm học sinh" className="w-full rounded-2xl border border-[#D8E5F7] bg-[#F9FBFF] px-4 py-3 text-[#193456] outline-none transition placeholder:text-[#91A2BA] focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100 sm:w-72" />
            <select value={sort} onChange={(event) => setSort(event.target.value as Sort)} aria-label="Sắp xếp" className="rounded-2xl border border-[#D8E5F7] bg-white px-4 py-3 font-bold text-[#526987] outline-none focus:border-[#2465DE]">
              <option value="name">Sắp theo tên</option>
              <option value="progress">Học nhiều bài nhất</option>
              <option value="completed">Học xong nhiều nhất</option>
            </select>
          </div>
        </div>

        <div className="mb-6 flex flex-wrap items-center gap-2">
          {(['all', ...SUPPORTED_GRADES, 'none'] as const).map((value) => (
            <button key={value} type="button" onClick={() => setGrade(value)} aria-pressed={grade === value} className={`rounded-full px-4 py-2 text-sm font-bold transition ${grade === value ? 'bg-[#2465DE] text-white' : 'bg-[#F1F5FC] text-[#526987] hover:bg-[#E4ECF8]'}`}>
              {value === 'all' ? 'Tất cả lớp' : value === 'none' ? 'Chưa chọn lớp' : `Lớp ${value}`}
            </button>
          ))}
          <span className="mx-1 hidden h-6 w-px bg-[#D8E5F7] sm:block" />
          {(['all', 'active', 'locked'] as const).map((value) => (
            <button key={value} type="button" onClick={() => setStatus(value)} aria-pressed={status === value} className={`rounded-full px-4 py-2 text-sm font-bold transition ${status === value ? 'bg-[#193456] text-white' : 'bg-[#F1F5FC] text-[#526987] hover:bg-[#E4ECF8]'}`}>
              {value === 'all' ? 'Tất cả' : value === 'active' ? 'Đang hoạt động' : 'Đã khóa'}
            </button>
          ))}
          {filtered && <button type="button" onClick={() => { setSearch(''); setGrade('all'); setStatus('all') }} className="ml-auto text-sm font-bold text-[#2465DE] hover:underline">Xóa bộ lọc</button>}
        </div>

        {!students && !error ? (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">{[0, 1, 2].map((i) => <div key={i} className="h-56 animate-pulse rounded-3xl bg-[#F1F5FC]" />)}</div>
        ) : visible.length === 0 ? (
          <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">{list.length ? 'Không tìm thấy học sinh phù hợp.' : 'Chưa có học sinh nào đăng ký.'}</div>
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {visible.map((student) => {
              const percent = student.lessons_started ? Math.round((student.lessons_completed / student.lessons_started) * 100) : 0
              return (
                <article key={student.id} className={`flex flex-col rounded-3xl border p-5 transition hover:-translate-y-0.5 hover:shadow-md ${student.is_active ? 'border-[#E0EAF8]' : 'border-dashed border-slate-300 bg-[#FAFBFE]'}`}>
                  <div className="flex items-start gap-3">
                    <Avatar student={student} />
                    <div className="min-w-0 flex-1">
                      <h3 className="truncate text-lg font-black text-[#193456]">{student.name}</h3>
                      <p className="truncate text-sm text-[#5A7192]">{student.email}</p>
                    </div>
                    {!student.is_active && <span title="Tài khoản đã khóa" className="text-lg">🔒</span>}
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {student.grade_level ? <Badge className={gradeColor[student.grade_level] ?? 'bg-slate-100 text-slate-600'}>Lớp {student.grade_level}</Badge> : <Badge className="bg-slate-100 text-slate-500">Chưa chọn lớp</Badge>}
                    {student.school && <Badge className="bg-[#F1F5FC] text-[#526987]">🏫 {student.school}</Badge>}
                  </div>
                  <div className="mt-4">
                    <div className="flex justify-between text-sm font-bold">
                      <span className="text-[#526987]">Học xong {student.lessons_completed}/{student.lessons_started} bài đã học</span>
                      <span className="text-[#2465DE]">{percent}%</span>
                    </div>
                    <div className="mt-1.5 h-2.5 overflow-hidden rounded-full bg-[#EAF2FF]">
                      <div className="h-full rounded-full bg-[#2465DE]" style={{ width: `${percent}%` }} />
                    </div>
                  </div>
                  {student.admin_note && <p className="mt-3 line-clamp-2 rounded-xl bg-[#FFF8E6] px-3 py-2 text-sm text-[#7A5A00]">📝 {student.admin_note}</p>}
                  <button type="button" onClick={() => setOpenId(student.id)} className="mt-4 rounded-xl border border-[#D8E5F7] px-4 py-3 font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">Xem chi tiết</button>
                </article>
              )
            })}
          </div>
        )}
      </section>

      {open && <StudentDetail key={open.id} student={open} onClose={() => setOpenId(null)} onSaved={(change) => update(open.id, change)} />}
    </div>
  )
}
