import { useState, type FormEvent } from 'react'
import { GRADE_OPTIONS } from '../lib/grades'
import { groupTopics, useGradeLessons } from '../lib/useGradeLessons'

/*
 * Quản lý lớp, cùng phong cách với trang Quản lý bài học.
 * Backend chưa có API lớp nên danh sách lớp chỉ sửa trên giao diện;
 * số chủ đề/bài học lấy thật từ danh mục bài học.
 */

type Status = 'Đang mở' | 'Tạm ẩn'
type Grade = { level: number; description: string; icon: string; status: Status }

const MIN_LEVEL = 1
const MAX_LEVEL = 12
// API /lessons chỉ nhận grade_level 1–5; lớp cao hơn chưa có nội dung nên không gọi.
const BACKEND_MAX_LEVEL = 5
const ICONS = ['💻', '🚀', '🏆', '📘', '🧩', '🎨', '🔬', '🌟']
const number = new Intl.NumberFormat('vi-VN')

// Nền ô biểu tượng xoay vòng theo số lớp, để lớp mới thêm cũng có màu riêng.
const iconBg = ['bg-[#FFF5DC]', 'bg-[#E7F5ED]', 'bg-[#FDECF0]', 'bg-[#EAF2FF]', 'bg-[#F1EBFF]', 'bg-[#FFEFE3]']
const iconBgOf = (level: number) => iconBg[level % iconBg.length]

const starter: Grade[] = GRADE_OPTIONS.map((option) => ({
  level: option.id, description: option.description, icon: option.icon, status: 'Đang mở',
}))
const emptyForm = { level: '', description: '', icon: ICONS[3], status: 'Đang mở' as Status }

const input = 'w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 text-base font-medium text-[#193456] outline-none transition focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100'

/** Thẻ một lớp: tự tải số chủ đề/bài học của lớp đó từ Backend. */
function GradeCard({ grade, onEdit, onToggle, onDelete }: {
  grade: Grade
  onEdit: () => void
  onToggle: () => void
  onDelete: (lessonCount: number) => void
}) {
  const supported = grade.level <= BACKEND_MAX_LEVEL
  const { lessons, loading, error, retry } = useGradeLessons(grade.level, supported)
  const open = grade.status === 'Đang mở'

  const chip = (label: string, value: number) => {
    if (!supported) return <span className="rounded-lg bg-[#F1F5FC] px-3 py-2" title="Backend chưa có nội dung lớp này">— {label}</span>
    if (loading) return <span className="h-9 w-24 animate-pulse rounded-lg bg-[#F1F5FC]" />
    if (error) return <button type="button" onClick={retry} className="rounded-lg bg-red-50 px-3 py-2 text-red-600">Thử lại</button>
    return <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{number.format(value)} {label}</span>
  }

  return (
    <article className={`flex min-h-[250px] flex-col rounded-3xl border border-[#E0EAF8] p-5 transition hover:-translate-y-0.5 hover:shadow-md sm:p-6 ${open ? '' : 'bg-[#FAFBFE]'}`}>
      <div className="mb-4 flex items-start justify-between gap-3">
        <div className={`flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl text-3xl ${iconBgOf(grade.level)} ${open ? '' : 'grayscale'}`}>
          {grade.icon}
        </div>
        <button
          type="button" onClick={onToggle} title="Bấm để đổi trạng thái"
          className={`rounded-full px-3 py-1.5 text-xs font-extrabold transition ${open ? 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100' : 'bg-amber-50 text-amber-700 hover:bg-amber-100'}`}
        >
          {grade.status}
        </button>
      </div>

      <h3 className="text-lg font-black leading-7 text-[#193456] sm:text-xl">Lớp {grade.level}</h3>
      <p className="mt-2 flex-1 text-sm leading-6 text-[#5A7192] sm:text-base">
        {grade.description || 'Chưa có mô tả cho lớp này.'}
      </p>

      <div className="mt-4 flex flex-wrap gap-2 text-sm font-bold text-[#526987]">
        {chip('chủ đề', groupTopics(lessons).length)}
        {chip('bài học', lessons.length)}
      </div>

      <div className="mt-5 flex gap-2 border-t border-[#E8EFF9] pt-4">
        <button type="button" onClick={onEdit} className="flex-1 rounded-xl border border-[#D8E5F7] px-3 py-3 text-sm font-bold text-[#2465DE] transition hover:bg-[#F4F8FF] sm:px-4 sm:text-base">
          Sửa lớp
        </button>
        <button
          type="button" onClick={() => onDelete(lessons.length)} disabled={supported && loading}
          className="rounded-xl border border-red-200 px-3 py-3 text-sm font-bold text-red-600 transition hover:bg-red-50 disabled:opacity-40 sm:px-4 sm:text-base"
        >
          Xóa
        </button>
      </div>
    </article>
  )
}

export default function GradeManager() {
  const [grades, setGrades] = useState<Grade[]>(starter)
  const [search, setSearch] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [editingLevel, setEditingLevel] = useState<number | null>(null)
  const [form, setForm] = useState(emptyForm)
  const [error, setError] = useState('')

  const keyword = search.trim().toLocaleLowerCase('vi')
  const visibleGrades = grades.filter((grade) =>
    `lớp ${grade.level} ${grade.description}`.toLocaleLowerCase('vi').includes(keyword))
  // Ô chọn lớp: các lớp chưa có, cộng lớp đang sửa.
  const choices = Array.from({ length: MAX_LEVEL - MIN_LEVEL + 1 }, (_, i) => MIN_LEVEL + i)
    .filter((value) => value === editingLevel || !grades.some((grade) => grade.level === value))

  function createGrade() {
    setEditingLevel(null)
    setForm(emptyForm)
    setError('')
    setShowForm(true)
  }

  function editGrade(grade: Grade) {
    setEditingLevel(grade.level)
    setForm({ level: String(grade.level), description: grade.description, icon: grade.icon, status: grade.status })
    setError('')
    setShowForm(true)
  }

  function saveGrade(event: FormEvent) {
    event.preventDefault()
    const level = Number(form.level)
    if (!Number.isInteger(level) || level < MIN_LEVEL || level > MAX_LEVEL) return setError(`Hãy chọn lớp từ ${MIN_LEVEL} đến ${MAX_LEVEL}.`)
    if (level !== editingLevel && grades.some((grade) => grade.level === level)) return setError(`Lớp ${level} đã có trong danh sách.`)
    const next: Grade = { level, description: form.description.trim(), icon: form.icon, status: form.status }
    setGrades((list) => [...list.filter((grade) => grade.level !== editingLevel), next].sort((a, b) => a.level - b.level))
    setShowForm(false)
  }

  function toggleGrade(level: number) {
    setGrades((list) => list.map((grade) => grade.level === level
      ? { ...grade, status: grade.status === 'Đang mở' ? 'Tạm ẩn' : 'Đang mở' }
      : grade))
  }

  function deleteGrade(level: number, lessonCount: number) {
    const warning = lessonCount > 0 ? `\nLớp này đang có ${lessonCount} bài học.` : ''
    if (window.confirm(`Bạn có chắc muốn xóa Lớp ${level}?${warning}`)) {
      setGrades((list) => list.filter((grade) => grade.level !== level))
    }
  }

  const stats = [
    { label: 'Tổng số lớp', value: grades.length, icon: '🏫' },
    { label: 'Đang mở', value: grades.filter((grade) => grade.status === 'Đang mở').length, icon: '✅' },
    { label: 'Tạm ẩn', value: grades.filter((grade) => grade.status === 'Tạm ẩn').length, icon: '🙈' },
  ]

  return (
    <div className="min-h-screen w-full bg-[#F3F7FE] px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      {/* Tiêu đề trang */}
      <header className="mb-7 flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">Quản lý lớp</h1>
          <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-lg">Thêm lớp mới, sửa thông tin và bật/tắt lớp cho học sinh.</p>
        </div>
        <button
          type="button" onClick={createGrade} disabled={grades.length >= MAX_LEVEL - MIN_LEVEL + 1}
          className="shrink-0 rounded-2xl bg-[#2465DE] px-6 py-3.5 font-extrabold text-white shadow-sm transition hover:bg-blue-700 disabled:opacity-50"
        >
          + Thêm lớp mới
        </button>
      </header>

      {/* Thống kê */}
      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
        {stats.map((stat) => (
          <div key={stat.label} className="flex items-center gap-4 rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-6">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-2xl">{stat.icon}</div>
            <div className="min-w-0">
              <p className="text-sm font-bold text-[#5A7192]">{stat.label}</p>
              <p className="mt-1 text-3xl font-black text-[#193456]">{stat.value}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Danh sách lớp */}
      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-xl font-black text-[#193456] sm:text-2xl">Danh sách lớp</h2>
            <p className="mt-1 text-sm font-semibold text-[#5A7192]">Có {visibleGrades.length} lớp trong danh sách này.</p>
          </div>
          <input
            type="search" value={search} onChange={(event) => setSearch(event.target.value)}
            placeholder="Tìm lớp..." aria-label="Tìm lớp"
            className="w-full rounded-2xl border border-[#D8E5F7] bg-[#F9FBFF] px-4 py-3.5 text-[#193456] outline-none transition placeholder:text-[#91A2BA] focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100 sm:max-w-sm"
          />
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {visibleGrades.map((grade) => (
            <GradeCard
              key={grade.level}
              grade={grade}
              onEdit={() => editGrade(grade)}
              onToggle={() => toggleGrade(grade.level)}
              onDelete={(count) => deleteGrade(grade.level, count)}
            />
          ))}
          {visibleGrades.length === 0 && (
            <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192] sm:col-span-2 xl:col-span-3">
              {grades.length ? 'Không tìm thấy lớp.' : 'Chưa có lớp nào. Bấm "+ Thêm lớp mới" để bắt đầu.'}
            </div>
          )}
        </div>

        <p className="mt-5 text-sm font-semibold text-[#91A2BA]">
          💡 Lớp mới thêm chưa có bài học cho tới khi nội dung được nhập vào hệ thống. Từ lớp {BACKEND_MAX_LEVEL + 1} trở lên hiện "—" vì Backend chưa hỗ trợ.
        </p>
      </section>

      {/* Form thêm và sửa lớp */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-[#102744]/50 p-4 sm:items-center sm:p-6">
          <form onSubmit={saveGrade} className="my-auto w-full max-w-xl rounded-3xl bg-white p-5 shadow-2xl sm:p-7">
            <div className="mb-6 flex items-start justify-between gap-4">
              <div>
                <p className="text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">{editingLevel !== null ? 'CẬP NHẬT' : 'TẠO MỚI'}</p>
                <h2 className="mt-1 text-2xl font-black text-[#193456] sm:text-3xl">{editingLevel !== null ? `Sửa Lớp ${editingLevel}` : 'Thêm lớp'}</h2>
              </div>
              <button type="button" onClick={() => setShowForm(false)} aria-label="Đóng biểu mẫu" className="shrink-0 rounded-xl bg-[#F1F5FC] px-3 py-2 font-bold text-[#5A7192] transition hover:bg-[#E4ECF8]">
                Đóng ✕
              </button>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 sm:gap-5">
              <label className="grid gap-2 text-sm font-bold text-[#526987]">
                Khối lớp
                <select required autoFocus value={form.level} onChange={(event) => { setForm({ ...form, level: event.target.value }); setError('') }} className={input}>
                  <option value="">Chọn lớp…</option>
                  {choices.map((value) => <option key={value} value={value}>Lớp {value}</option>)}
                </select>
              </label>

              <label className="grid gap-2 text-sm font-bold text-[#526987]">
                Trạng thái
                <select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value as Status })} className={input}>
                  <option>Đang mở</option>
                  <option>Tạm ẩn</option>
                </select>
              </label>

              <label className="grid gap-2 text-sm font-bold text-[#526987] sm:col-span-2">
                Mô tả
                <input value={form.description} maxLength={80} onChange={(event) => setForm({ ...form, description: event.target.value })} placeholder="Ví dụ: Làm quen lập trình" className={input} />
              </label>

              <fieldset className="grid gap-2 sm:col-span-2">
                <legend className="mb-2 text-sm font-bold text-[#526987]">Biểu tượng</legend>
                <div className="flex flex-wrap gap-2">
                  {ICONS.map((icon) => (
                    <button
                      key={icon} type="button" onClick={() => setForm({ ...form, icon })} aria-pressed={form.icon === icon} aria-label={`Biểu tượng ${icon}`}
                      className={`flex h-12 w-12 items-center justify-center rounded-xl text-2xl transition ${form.icon === icon ? 'bg-[#EAF2FF] ring-2 ring-[#2465DE]' : 'bg-[#F7F9FE] hover:bg-[#EAF2FF]'}`}
                    >
                      {icon}
                    </button>
                  ))}
                </div>
              </fieldset>
            </div>

            {error && <p role="alert" className="mt-4 rounded-xl bg-red-50 px-4 py-3 text-sm font-bold text-red-600">{error}</p>}

            <div className="mt-7 flex flex-col-reverse justify-end gap-3 sm:flex-row">
              <button type="button" onClick={() => setShowForm(false)} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#526987] transition hover:bg-[#F7F9FE]">Hủy</button>
              <button type="submit" className="rounded-xl bg-[#2465DE] px-6 py-3 font-extrabold text-white transition hover:bg-blue-700">Lưu lớp</button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
