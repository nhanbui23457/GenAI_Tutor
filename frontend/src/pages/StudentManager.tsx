import { useEffect, useState, type ReactNode } from 'react'
import { SUPPORTED_GRADES } from '../lib/grades'

/*
 * Quản lý học sinh. Backend chưa có API danh sách học sinh nên trang dùng dữ liệu mẫu;
 * các trường bám theo bảng `students` (login_code = email, nickname, is_active, created_at)
 * cộng phần tiến độ (student_lesson_progress) để sau này nối API.
 */

type Learning = 'Đang học' | 'Cần hỗ trợ'
type Student = {
  id: number
  name: string
  email: string
  grade: number
  joinedAt: string
  active: boolean
  completed: number
  total: number
  score: number
  stars: number
  learning: Learning
  lastActive: string
  note: string
}

const sample: Student[] = [
  { id: 1, name: 'Nguyễn Minh An', email: 'an.nguyen@gmail.com', grade: 3, joinedAt: '2026-09-05', active: true, completed: 9, total: 12, score: 86, stars: 24, learning: 'Đang học', lastActive: 'Hôm nay', note: '' },
  { id: 2, name: 'Trần Bảo Ngọc', email: 'ngoc.tran@gmail.com', grade: 3, joinedAt: '2026-09-06', active: true, completed: 11, total: 12, score: 94, stars: 31, learning: 'Đang học', lastActive: 'Hôm qua', note: '' },
  { id: 3, name: 'Lê Gia Huy', email: 'huy.le@gmail.com', grade: 4, joinedAt: '2026-09-10', active: true, completed: 3, total: 12, score: 55, stars: 7, learning: 'Cần hỗ trợ', lastActive: '5 ngày trước', note: 'Hay bỏ dở bài luyện tập.' },
  { id: 4, name: 'Phạm Đức Minh', email: 'minh.pham@gmail.com', grade: 3, joinedAt: '2026-09-12', active: true, completed: 4, total: 12, score: 62, stars: 10, learning: 'Cần hỗ trợ', lastActive: '3 ngày trước', note: '' },
  { id: 5, name: 'Vũ Khánh Linh', email: 'linh.vu@gmail.com', grade: 4, joinedAt: '2026-09-15', active: true, completed: 10, total: 12, score: 88, stars: 28, learning: 'Đang học', lastActive: 'Hôm nay', note: '' },
  { id: 6, name: 'Đỗ Hoàng Nam', email: 'nam.do@gmail.com', grade: 5, joinedAt: '2026-09-20', active: true, completed: 7, total: 12, score: 79, stars: 19, learning: 'Đang học', lastActive: 'Hôm qua', note: '' },
  { id: 7, name: 'Hoàng Thu Trang', email: 'trang.hoang@gmail.com', grade: 5, joinedAt: '2026-10-01', active: false, completed: 2, total: 12, score: 48, stars: 4, learning: 'Cần hỗ trợ', lastActive: '2 tuần trước', note: 'Phụ huynh xin tạm nghỉ.' },
  { id: 8, name: 'Bùi Anh Khoa', email: 'khoa.bui@gmail.com', grade: 4, joinedAt: '2026-10-03', active: true, completed: 8, total: 12, score: 82, stars: 22, learning: 'Đang học', lastActive: 'Hôm nay', note: '' },
]

const avatarColors = ['bg-[#FFF5DC] text-amber-700', 'bg-[#E7F5ED] text-emerald-700', 'bg-[#FDECF0] text-pink-700', 'bg-[#EAF2FF] text-[#2465DE]', 'bg-[#F1EBFF] text-violet-700']
const gradeColor: Record<number, string> = { 3: 'bg-sky-50 text-sky-700', 4: 'bg-violet-50 text-violet-700', 5: 'bg-pink-50 text-pink-700' }
const dateFormat = new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' })
const initials = (name: string) => name.trim().split(/\s+/).slice(-2).map((part) => part[0]).join('').toUpperCase()
const percentOf = (student: Student) => Math.round((student.completed / student.total) * 100)
const scoreColor = (score: number) => (score >= 80 ? 'text-emerald-600' : score >= 65 ? 'text-amber-600' : 'text-red-500')

function Avatar({ student, size = 'h-12 w-12 text-base' }: { student: Student; size?: string }) {
  return (
    <span className={`flex shrink-0 items-center justify-center rounded-2xl font-black ${size} ${avatarColors[student.id % avatarColors.length]} ${student.active ? '' : 'grayscale'}`}>
      {initials(student.name)}
    </span>
  )
}

function Badge({ className, children }: { className: string; children: ReactNode }) {
  return <span className={`whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-extrabold ${className}`}>{children}</span>
}

function Progress({ student }: { student: Student }) {
  const percent = percentOf(student)
  return (
    <div>
      <div className="flex justify-between text-sm font-bold">
        <span className="text-[#526987]">{student.completed}/{student.total} bài</span>
        <span className="text-[#2465DE]">{percent}%</span>
      </div>
      <div className="mt-1.5 h-2.5 overflow-hidden rounded-full bg-[#EAF2FF]">
        <div className={`h-full rounded-full ${student.learning === 'Cần hỗ trợ' ? 'bg-amber-400' : 'bg-[#2465DE]'}`} style={{ width: `${percent}%` }} />
      </div>
    </div>
  )
}

/* ---------- Chi tiết học sinh ---------- */

function StudentDetail({ student, onClose, onChange }: { student: Student; onClose: () => void; onChange: (change: Partial<Student>) => void }) {
  const [note, setNote] = useState(student.note)

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => { if (event.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const facts = [
    { label: 'Điểm trung bình', value: `${student.score}/100`, className: scoreColor(student.score) },
    { label: 'Sao đạt được', value: `⭐ ${student.stars}`, className: 'text-amber-600' },
    { label: 'Hoàn thành', value: `${percentOf(student)}%`, className: 'text-[#2465DE]' },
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
              <Badge className={gradeColor[student.grade] ?? 'bg-slate-100 text-slate-600'}>Lớp {student.grade}</Badge>
              <Badge className={student.learning === 'Đang học' ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'}>{student.learning}</Badge>
              {!student.active && <Badge className="bg-slate-200 text-slate-600">🔒 Đã khóa</Badge>}
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng" className="shrink-0 rounded-xl bg-[#F1F5FC] px-3 py-2 font-bold text-[#5A7192] transition hover:bg-[#E4ECF8]">Đóng ✕</button>
        </div>

        <div className="mt-6 grid grid-cols-3 gap-3">
          {facts.map((fact) => (
            <div key={fact.label} className="rounded-2xl bg-[#F7F9FE] p-4 text-center">
              <p className={`text-2xl font-black ${fact.className}`}>{fact.value}</p>
              <p className="mt-1 text-sm font-bold text-[#5A7192]">{fact.label}</p>
            </div>
          ))}
        </div>

        <div className="mt-5 rounded-2xl border border-[#E0EAF8] p-4"><Progress student={student} /></div>

        <dl className="mt-5 grid grid-cols-2 gap-3 text-sm">
          <div className="rounded-2xl bg-[#F7F9FE] p-3"><dt className="font-bold text-[#5A7192]">Ngày tham gia</dt><dd className="mt-0.5 font-black text-[#193456]">{dateFormat.format(new Date(student.joinedAt))}</dd></div>
          <div className="rounded-2xl bg-[#F7F9FE] p-3"><dt className="font-bold text-[#5A7192]">Hoạt động gần nhất</dt><dd className="mt-0.5 font-black text-[#193456]">{student.lastActive}</dd></div>
        </dl>

        <label className="mt-5 grid gap-2 text-sm font-bold text-[#526987]">
          📝 Ghi chú của giáo viên
          <textarea rows={3} value={note} onChange={(event) => setNote(event.target.value)} onBlur={() => note !== student.note && onChange({ note: note.trim() })} placeholder="Ví dụ: cần ôn lại phần chuột máy tính..." className="w-full resize-y rounded-xl border border-[#D8E5F7] px-4 py-3 text-base font-medium text-[#193456] outline-none transition focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100" />
        </label>

        <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:justify-end">
          <button type="button" onClick={() => onChange({ learning: student.learning === 'Đang học' ? 'Cần hỗ trợ' : 'Đang học' })} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">
            {student.learning === 'Đang học' ? '🤝 Đánh dấu cần hỗ trợ' : '✅ Đánh dấu đang học tốt'}
          </button>
          <button
            type="button"
            onClick={() => (student.active ? window.confirm(`Khóa tài khoản của ${student.name}? Học sinh sẽ không đăng nhập được.`) && onChange({ active: false }) : onChange({ active: true }))}
            className={`rounded-xl px-5 py-3 font-extrabold transition ${student.active ? 'border border-red-200 text-red-600 hover:bg-red-50' : 'bg-[#2465DE] text-white hover:bg-blue-700'}`}
          >
            {student.active ? '🔒 Khóa tài khoản' : '🔓 Mở khóa tài khoản'}
          </button>
        </div>
      </div>
    </div>
  )
}

/* ---------- Trang chính ---------- */

type Sort = 'name' | 'score-desc' | 'score-asc' | 'progress'

export default function StudentManager() {
  const [students, setStudents] = useState(sample)
  const [search, setSearch] = useState('')
  const [grade, setGrade] = useState<number | 'all'>('all')
  const [learning, setLearning] = useState<Learning | 'all'>('all')
  const [sort, setSort] = useState<Sort>('name')
  const [openId, setOpenId] = useState<number | null>(null)

  const keyword = search.trim().toLocaleLowerCase('vi')
  const visible = students
    .filter((student) =>
      (grade === 'all' || student.grade === grade)
      && (learning === 'all' || student.learning === learning)
      && (!keyword || `${student.name} ${student.email}`.toLocaleLowerCase('vi').includes(keyword)))
    .sort((a, b) => {
      if (sort === 'score-desc') return b.score - a.score
      if (sort === 'score-asc') return a.score - b.score
      if (sort === 'progress') return percentOf(b) - percentOf(a)
      // Sắp theo tên (từ cuối, kiểu Việt Nam), rồi họ.
      const last = (name: string) => name.trim().split(/\s+/).pop() ?? ''
      return last(a.name).localeCompare(last(b.name), 'vi') || a.name.localeCompare(b.name, 'vi')
    })
  const needHelp = students.filter((student) => student.active && student.learning === 'Cần hỗ trợ')
  const average = students.length ? Math.round(students.reduce((sum, student) => sum + student.score, 0) / students.length) : 0
  const open = students.find((student) => student.id === openId) ?? null
  const filtered = search || grade !== 'all' || learning !== 'all'

  const update = (id: number, change: Partial<Student>) =>
    setStudents((list) => list.map((student) => (student.id === id ? { ...student, ...change } : student)))

  const stats = [
    { label: 'Tổng học sinh', value: students.length, icon: '👩‍🎓', bg: 'bg-[#EAF2FF]' },
    { label: 'Đang học tốt', value: students.filter((student) => student.learning === 'Đang học').length, icon: '🌟', bg: 'bg-[#E7F5ED]' },
    { label: 'Cần hỗ trợ', value: needHelp.length, icon: '🤝', bg: 'bg-[#FFF5DC]' },
    { label: 'Điểm trung bình', value: `${average}`, icon: '📊', bg: 'bg-[#FDECF0]' },
  ]

  return (
    <div className="min-h-screen w-full bg-[#F3F7FE] px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      <header className="mb-7">
        <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">Quản lý học sinh</h1>
        <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-lg">Theo dõi tiến độ, kết quả và hỗ trợ kịp thời cho từng em.</p>
      </header>

      {/* Thống kê */}
      <div className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
        {stats.map((stat) => (
          <div key={stat.label} className="flex items-center gap-4 rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm">
            <div className={`flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl text-2xl ${stat.bg}`}>{stat.icon}</div>
            <div className="min-w-0">
              <p className="text-sm font-bold text-[#5A7192]">{stat.label}</p>
              <p className="mt-1 text-3xl font-black text-[#193456]">{stat.value}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Cần chú ý */}
      {needHelp.length > 0 && (
        <section className="mb-6 rounded-3xl border-2 border-amber-200 bg-[#FFF8E6] p-5 sm:p-6">
          <h2 className="text-lg font-black text-amber-800">🤝 Cần quan tâm ({needHelp.length})</h2>
          <p className="mt-1 text-sm font-semibold text-amber-700">Các em có điểm thấp hoặc ít vào học gần đây.</p>
          <div className="mt-4 flex gap-3 overflow-x-auto pb-1">
            {needHelp.map((student) => (
              <button key={student.id} type="button" onClick={() => setOpenId(student.id)} className="flex shrink-0 items-center gap-3 rounded-2xl bg-white px-4 py-3 text-left shadow-sm transition hover:-translate-y-0.5 hover:shadow-md">
                <Avatar student={student} size="h-10 w-10 text-sm" />
                <span>
                  <span className="block font-black text-[#193456]">{student.name}</span>
                  <span className="block text-xs font-bold text-[#5A7192]">Lớp {student.grade} · {student.score} điểm · {student.lastActive}</span>
                </span>
              </button>
            ))}
          </div>
        </section>
      )}

      {/* Danh sách */}
      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-5 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <h2 className="text-xl font-black text-[#193456] sm:text-2xl">Danh sách học sinh</h2>
            <p className="mt-1 text-sm font-semibold text-[#5A7192]">Hiển thị {visible.length} / {students.length} học sinh</p>
          </div>
          <div className="flex flex-col gap-3 sm:flex-row">
            <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Tìm tên hoặc email..." aria-label="Tìm học sinh" className="w-full rounded-2xl border border-[#D8E5F7] bg-[#F9FBFF] px-4 py-3 text-[#193456] outline-none transition placeholder:text-[#91A2BA] focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100 sm:w-72" />
            <select value={sort} onChange={(event) => setSort(event.target.value as Sort)} aria-label="Sắp xếp" className="rounded-2xl border border-[#D8E5F7] bg-white px-4 py-3 font-bold text-[#526987] outline-none focus:border-[#2465DE]">
              <option value="name">Sắp theo tên</option>
              <option value="score-desc">Điểm cao → thấp</option>
              <option value="score-asc">Điểm thấp → cao</option>
              <option value="progress">Tiến độ nhiều nhất</option>
            </select>
          </div>
        </div>

        <div className="mb-6 flex flex-wrap items-center gap-2">
          {(['all', ...SUPPORTED_GRADES] as const).map((value) => (
            <button key={value} type="button" onClick={() => setGrade(value)} aria-pressed={grade === value} className={`rounded-full px-4 py-2 text-sm font-bold transition ${grade === value ? 'bg-[#2465DE] text-white' : 'bg-[#F1F5FC] text-[#526987] hover:bg-[#E4ECF8]'}`}>
              {value === 'all' ? 'Tất cả lớp' : `Lớp ${value}`}
            </button>
          ))}
          <span className="mx-1 hidden h-6 w-px bg-[#D8E5F7] sm:block" />
          {(['all', 'Đang học', 'Cần hỗ trợ'] as const).map((value) => (
            <button key={value} type="button" onClick={() => setLearning(value)} aria-pressed={learning === value} className={`rounded-full px-4 py-2 text-sm font-bold transition ${learning === value ? 'bg-[#193456] text-white' : 'bg-[#F1F5FC] text-[#526987] hover:bg-[#E4ECF8]'}`}>
              {value === 'all' ? 'Mọi tình trạng' : value === 'Đang học' ? '🌟 Đang học tốt' : '🤝 Cần hỗ trợ'}
            </button>
          ))}
          {filtered && (
            <button type="button" onClick={() => { setSearch(''); setGrade('all'); setLearning('all') }} className="ml-auto text-sm font-bold text-[#2465DE] hover:underline">Xóa bộ lọc</button>
          )}
        </div>

        {visible.length === 0 ? (
          <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">Không tìm thấy học sinh phù hợp.</div>
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {visible.map((student) => (
              <article key={student.id} className={`flex flex-col rounded-3xl border p-5 transition hover:-translate-y-0.5 hover:shadow-md ${student.active ? 'border-[#E0EAF8]' : 'border-dashed border-slate-300 bg-[#FAFBFE]'}`}>
                <div className="flex items-start gap-3">
                  <Avatar student={student} />
                  <div className="min-w-0 flex-1">
                    <h3 className="truncate text-lg font-black text-[#193456]">{student.name}</h3>
                    <p className="truncate text-sm text-[#5A7192]">{student.email}</p>
                  </div>
                  {!student.active && <span title="Tài khoản đã khóa" className="text-lg">🔒</span>}
                </div>

                <div className="mt-3 flex flex-wrap gap-2">
                  <Badge className={gradeColor[student.grade] ?? 'bg-slate-100 text-slate-600'}>Lớp {student.grade}</Badge>
                  <Badge className={student.learning === 'Đang học' ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'}>{student.learning === 'Đang học' ? '🌟 Đang học tốt' : '🤝 Cần hỗ trợ'}</Badge>
                </div>

                <div className="mt-4"><Progress student={student} /></div>

                <div className="mt-4 grid grid-cols-3 gap-2 text-center">
                  <div className="rounded-xl bg-[#F7F9FE] py-2"><p className={`text-lg font-black ${scoreColor(student.score)}`}>{student.score}</p><p className="text-xs font-bold text-[#91A2BA]">Điểm</p></div>
                  <div className="rounded-xl bg-[#F7F9FE] py-2"><p className="text-lg font-black text-amber-600">⭐ {student.stars}</p><p className="text-xs font-bold text-[#91A2BA]">Sao</p></div>
                  <div className="rounded-xl bg-[#F7F9FE] py-2"><p className="truncate px-1 text-sm font-black leading-7 text-[#193456]">{student.lastActive}</p><p className="text-xs font-bold text-[#91A2BA]">Gần nhất</p></div>
                </div>

                {student.note && <p className="mt-3 line-clamp-2 rounded-xl bg-[#FFF8E6] px-3 py-2 text-sm text-[#7A5A00]">📝 {student.note}</p>}

                <button type="button" onClick={() => setOpenId(student.id)} className="mt-4 rounded-xl border border-[#D8E5F7] px-4 py-3 font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">
                  Xem chi tiết
                </button>
              </article>
            ))}
          </div>
        )}
      </section>

      {open && <StudentDetail key={open.id} student={open} onClose={() => setOpenId(null)} onChange={(change) => update(open.id, change)} />}
    </div>
  )
}
