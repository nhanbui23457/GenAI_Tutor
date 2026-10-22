import { useState, type FormEvent } from 'react'
import { SUPPORTED_GRADES } from '../lib/grades'

type Lesson = {
  id: number
  title: string
  description: string
  level: string
  duration: string
  status: 'Đang hiển thị' | 'Bản nháp'
  icon: string
}

const starterLessons: Lesson[] = [
  {
    id: 1,
    title: 'Các bộ phận của máy tính',
    description: 'Nhận biết màn hình, bàn phím, chuột và thân máy.',
    level: 'Lớp 3',
    duration: '15 phút',
    status: 'Đang hiển thị',
    icon: '🖥️',
  },
  {
    id: 2,
    title: 'Sử dụng chuột máy tính',
    description: 'Luyện thao tác nháy chuột, nháy đúp và kéo thả.',
    level: 'Lớp 3',
    duration: '12 phút',
    status: 'Đang hiển thị',
    icon: '🖱️',
  },
  {
    id: 3,
    title: 'An toàn khi sử dụng máy tính',
    description: 'Tư thế ngồi, bảo vệ thiết bị và sử dụng máy tính an toàn.',
    level: 'Lớp 3',
    duration: '10 phút',
    status: 'Bản nháp',
    icon: '🛡️',
  },
]

const emptyLesson = (): Omit<Lesson, 'id'> => ({
  title: '',
  description: '',
  level: 'Lớp 3',
  duration: '15 phút',
  status: 'Bản nháp',
  icon: '📘',
})

function LessonManager() {
  const [lessons, setLessons] = useState<Lesson[]>(starterLessons)
  const [search, setSearch] = useState('')
  const [editingId, setEditingId] = useState<number | null>(null)
  const [form, setForm] = useState<Omit<Lesson, 'id'> | Lesson>(emptyLesson())
  const [showForm, setShowForm] = useState(false)

  const visibleLessons = lessons.filter((lesson) =>
    `${lesson.title} ${lesson.description}`
      .toLowerCase()
      .includes(search.toLowerCase()),
  )

  const createLesson = () => {
    setEditingId(null)
    setForm(emptyLesson())
    setShowForm(true)
  }

  const editLesson = (lesson: Lesson) => {
    setEditingId(lesson.id)
    setForm({ ...lesson })
    setShowForm(true)
  }

  const saveLesson = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()

    if (!SUPPORTED_GRADES.some((grade) => form.level === `Lớp ${grade}`)) {
      window.alert('Vui lòng chọn lớp 3, lớp 4 hoặc lớp 5.')
      return
    }

    if (!form.title.trim()) {
      window.alert('Vui lòng nhập tên bài học.')
      return
    }

    if (editingId !== null) {
      setLessons((items) =>
        items.map((item) =>
          item.id === editingId ? { ...form, id: editingId } : item,
        ),
      )
    } else {
      setLessons((items) => [
        {
          ...form,
          id: Math.max(0, ...items.map((item) => item.id)) + 1,
        },
        ...items,
      ])
    }

    setShowForm(false)
  }

  const deleteLesson = (id: number) => {
    if (window.confirm('Bạn có chắc muốn xóa bài học này?')) {
      setLessons((items) => items.filter((item) => item.id !== id))
    }
  }

  const stats = [
    {
      label: 'Tổng bài học',
      value: lessons.length,
      icon: '📚',
    },
    {
      label: 'Đang hiển thị',
      value: lessons.filter((lesson) => lesson.status === 'Đang hiển thị')
        .length,
      icon: '✅',
    },
    {
      label: 'Bản nháp',
      value: lessons.filter((lesson) => lesson.status === 'Bản nháp').length,
      icon: '📝',
    },
  ]

  return (
    <div className="min-h-screen w-full bg-[#F3F7FE] px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      {/* Tiêu đề trang */}
      <header className="mb-7 flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="mb-2 text-sm font-extrabold uppercase tracking-[0.16em] text-[#2465DE]">
            KHU VỰC GIÁO VIÊN
          </p>

          <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">
            Quản lý bài học
          </h1>

          <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-lg">
            Tổ chức nội dung học tập và theo dõi trạng thái bài học.
          </p>
        </div>

        <button
          type="button"
          onClick={createLesson}
          className="shrink-0 rounded-2xl bg-[#2465DE] px-6 py-3.5 font-extrabold text-white shadow-sm transition hover:bg-blue-700"
        >
          + Tạo bài học mới
        </button>
      </header>

      {/* Thống kê */}
      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
        {stats.map((stat) => (
          <div
            key={stat.label}
            className="flex items-center gap-4 rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-6"
          >
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-2xl">
              {stat.icon}
            </div>

            <div className="min-w-0">
              <p className="text-sm font-bold text-[#5A7192]">
                {stat.label}
              </p>

              <p className="mt-1 text-3xl font-black text-[#193456]">
                {stat.value}
              </p>
            </div>
          </div>
        ))}
      </div>

      {/* Danh sách bài học */}
      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-xl font-black text-[#193456] sm:text-2xl">
              Danh sách bài học
            </h2>

            <p className="mt-1 text-sm font-semibold text-[#5A7192]">
              Có {visibleLessons.length} bài học trong danh sách này.
            </p>
          </div>

          <input
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Tìm bài học..."
            aria-label="Tìm bài học"
            className="w-full rounded-2xl border border-[#D8E5F7] bg-[#F9FBFF] px-4 py-3.5 text-[#193456] outline-none transition placeholder:text-[#91A2BA] focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100 sm:max-w-sm"
          />
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {visibleLessons.map((lesson) => (
            <article
              key={lesson.id}
              className="flex min-h-[250px] flex-col rounded-3xl border border-[#E0EAF8] p-5 transition hover:-translate-y-0.5 hover:shadow-md sm:p-6"
            >
              <div className="mb-4 flex items-start justify-between gap-3">
                <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-3xl">
                  {lesson.icon}
                </div>

                <span
                  className={`rounded-full px-3 py-1.5 text-xs font-extrabold ${
                    lesson.status === 'Đang hiển thị'
                      ? 'bg-emerald-50 text-emerald-700'
                      : 'bg-amber-50 text-amber-700'
                  }`}
                >
                  {lesson.status}
                </span>
              </div>

              <h3 className="text-lg font-black leading-7 text-[#193456] sm:text-xl">
                {lesson.title}
              </h3>

              <p className="mt-2 flex-1 text-sm leading-6 text-[#5A7192] sm:text-base">
                {lesson.description || 'Chưa có mô tả cho bài học này.'}
              </p>

              <div className="mt-4 flex flex-wrap gap-2 text-sm font-bold text-[#526987]">
                <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">
                  {lesson.level}
                </span>

                <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">
                  ⏱ {lesson.duration}
                </span>
              </div>

              <div className="mt-5 flex gap-2 border-t border-[#E8EFF9] pt-4">
                <button
                  type="button"
                  onClick={() => editLesson(lesson)}
                  className="flex-1 rounded-xl border border-[#D8E5F7] px-3 py-3 text-sm font-bold text-[#2465DE] transition hover:bg-[#F4F8FF] sm:px-4 sm:text-base"
                >
                  Sửa bài học
                </button>

                <button
                  type="button"
                  onClick={() => deleteLesson(lesson.id)}
                  className="rounded-xl border border-red-200 px-3 py-3 text-sm font-bold text-red-600 transition hover:bg-red-50 sm:px-4 sm:text-base"
                >
                  Xóa
                </button>
              </div>
            </article>
          ))}

          {visibleLessons.length === 0 && (
            <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192] sm:col-span-2 xl:col-span-3">
              Không tìm thấy bài học.
            </div>
          )}
        </div>
      </section>

      {/* Form tạo và sửa bài học */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-[#102744]/50 p-4 sm:items-center sm:p-6">
          <form
            onSubmit={saveLesson}
            className="my-auto w-full max-w-2xl rounded-3xl bg-white p-5 shadow-2xl sm:p-7"
          >
            <div className="mb-6 flex items-start justify-between gap-4">
              <div>
                <p className="text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">
                  {editingId !== null ? 'CẬP NHẬT' : 'TẠO MỚI'}
                </p>

                <h2 className="mt-1 text-2xl font-black text-[#193456] sm:text-3xl">
                  {editingId !== null ? 'Sửa bài học' : 'Tạo bài học'}
                </h2>
              </div>

              <button
                type="button"
                onClick={() => setShowForm(false)}
                aria-label="Đóng biểu mẫu"
                className="shrink-0 rounded-xl bg-[#F1F5FC] px-3 py-2 font-bold text-[#5A7192] transition hover:bg-[#E4ECF8]"
              >
                Đóng ✕
              </button>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 sm:gap-5">
              <label className="grid gap-2 text-sm font-bold text-[#526987] sm:col-span-2">
                Tên bài học
                <input
                  required
                  autoFocus
                  value={form.title}
                  onChange={(event) =>
                    setForm({ ...form, title: event.target.value })
                  }
                  placeholder="Nhập tên bài học..."
                  className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 text-base font-medium text-[#193456] outline-none transition focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100"
                />
              </label>

              <label className="grid gap-2 text-sm font-bold text-[#526987] sm:col-span-2">
                Mô tả
                <textarea
                  rows={3}
                  value={form.description}
                  onChange={(event) =>
                    setForm({ ...form, description: event.target.value })
                  }
                  placeholder="Mô tả nội dung bài học..."
                  className="w-full resize-y rounded-xl border border-[#D8E5F7] px-4 py-3 text-base font-medium text-[#193456] outline-none transition focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100"
                />
              </label>

              <label className="grid gap-2 text-sm font-bold text-[#526987]">
                Khối lớp
                <select
                  value={form.level}
                  onChange={(event) =>
                    setForm({ ...form, level: event.target.value })
                  }
                  className="w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 text-base text-[#193456] outline-none focus:border-[#2465DE]"
                >
                  {SUPPORTED_GRADES.map((grade) => <option key={grade}>Lớp {grade}</option>)}
                </select>
              </label>

              <label className="grid gap-2 text-sm font-bold text-[#526987]">
                Thời lượng
                <input
                  value={form.duration}
                  onChange={(event) =>
                    setForm({ ...form, duration: event.target.value })
                  }
                  placeholder="15 phút"
                  className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 text-base font-medium text-[#193456] outline-none focus:border-[#2465DE]"
                />
              </label>

              <label className="grid gap-2 text-sm font-bold text-[#526987]">
                Biểu tượng
                <select
                  value={form.icon}
                  onChange={(event) =>
                    setForm({ ...form, icon: event.target.value })
                  }
                  className="w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 text-base text-[#193456] outline-none focus:border-[#2465DE]"
                >
                  <option>📘</option>
                  <option>🖥️</option>
                  <option>🖱️</option>
                  <option>⌨️</option>
                  <option>🛡️</option>
                  <option>🎨</option>
                </select>
              </label>

              <label className="grid gap-2 text-sm font-bold text-[#526987]">
                Trạng thái
                <select
                  value={form.status}
                  onChange={(event) =>
                    setForm({
                      ...form,
                      status: event.target.value as Lesson['status'],
                    })
                  }
                  className="w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 text-base text-[#193456] outline-none focus:border-[#2465DE]"
                >
                  <option>Đang hiển thị</option>
                  <option>Bản nháp</option>
                </select>
              </label>
            </div>

            <div className="mt-7 flex flex-col-reverse justify-end gap-3 sm:flex-row">
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#526987] transition hover:bg-[#F7F9FE]"
              >
                Hủy
              </button>

              <button
                type="submit"
                className="rounded-xl bg-[#2465DE] px-6 py-3 font-extrabold text-white transition hover:bg-blue-700"
              >
                Lưu bài học
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}

export default LessonManager
