import { useMemo, useState } from 'react'

type Student = {
  id: number
  name: string
  grade: number
  completed: number
  total: number
  score: number
  stars: number
  status: 'Đang học' | 'Cần hỗ trợ'
}

const initialStudents: Student[] = [
  { id: 1, name: 'Nguyễn Minh Anh', grade: 1, completed: 8, total: 12, score: 92, stars: 24, status: 'Đang học' },
  { id: 2, name: 'Trần Gia Bảo', grade: 1, completed: 5, total: 12, score: 68, stars: 12, status: 'Cần hỗ trợ' },
  { id: 3, name: 'Lê Ngọc Hà', grade: 2, completed: 9, total: 12, score: 95, stars: 31, status: 'Đang học' },
  { id: 4, name: 'Phạm Đức Minh', grade: 3, completed: 4, total: 12, score: 62, stars: 10, status: 'Cần hỗ trợ' },
  { id: 5, name: 'Vũ Khánh Linh', grade: 4, completed: 10, total: 12, score: 88, stars: 28, status: 'Đang học' },
  { id: 6, name: 'Đỗ Hoàng Nam', grade: 5, completed: 7, total: 12, score: 79, stars: 19, status: 'Đang học' },
]

export default function StudentManager() {
  const [students, setStudents] = useState(initialStudents)
  const [search, setSearch] = useState('')
  const [gradeFilter, setGradeFilter] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')

  const filteredStudents = useMemo(() => {
    const keyword = search.trim().toLocaleLowerCase('vi')

    return students.filter((student) => {
      const matchesName = student.name.toLocaleLowerCase('vi').includes(keyword)
      const matchesGrade = gradeFilter === 'all' || student.grade === Number(gradeFilter)
      const matchesStatus = statusFilter === 'all' || student.status === statusFilter
      return matchesName && matchesGrade && matchesStatus
    })
  }, [students, search, gradeFilter, statusFilter])

  function toggleStatus(id: number) {
    setStudents((previous) =>
      previous.map((student) =>
        student.id === id
          ? {
              ...student,
              status: student.status === 'Đang học' ? 'Cần hỗ trợ' : 'Đang học',
            }
          : student,
      ),
    )
  }

  const needsHelp = students.filter((student) => student.status === 'Cần hỗ trợ').length
  const averageScore = Math.round(
    students.reduce((sum, student) => sum + student.score, 0) / students.length,
  )

  return (
    <main className="w-full space-y-7 px-4 py-7 sm:px-7 lg:px-10 xl:px-12">
      <header>
        <p className="font-bold text-[#2465DE]">KHÔNG GIAN GIÁO VIÊN</p>
        <h1 className="mt-2 text-3xl font-black text-[#193456] sm:text-4xl">
          Quản lý học sinh
        </h1>
        <p className="mt-2 text-[#5A7192]">
          Theo dõi kết quả học tập và xác định học sinh cần hỗ trợ.
        </p>
      </header>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[
          { title: 'Tổng học sinh', value: students.length, icon: '👩‍🎓' },
          { title: 'Điểm trung bình', value: `${averageScore}/100`, icon: '📊' },
          { title: 'Cần hỗ trợ', value: needsHelp, icon: '🤝' },
        ].map((item) => (
          <article key={item.title} className="rounded-3xl border border-[#D8E5F7] bg-white p-5">
            <div className="flex items-center justify-between">
              <p className="font-bold text-[#5A7192]">{item.title}</p>
              <span className="text-2xl">{item.icon}</span>
            </div>
            <p className="mt-4 text-3xl font-black text-[#193456]">{item.value}</p>
          </article>
        ))}
      </section>

      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 sm:p-7">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-black text-[#193456]">Danh sách học sinh</h2>
            <p className="mt-1 text-sm text-[#5A7192]">
              Hiển thị {filteredStudents.length} / {students.length} học sinh
            </p>
          </div>

          <button
            onClick={() => {
              setSearch('')
              setGradeFilter('all')
              setStatusFilter('all')
            }}
            className="rounded-xl border border-[#D8E5F7] px-4 py-2.5 text-sm font-bold text-[#2465DE] hover:bg-[#EAF2FF]"
          >
            Xóa bộ lọc
          </button>
        </div>

        <div className="mt-5 grid grid-cols-1 gap-3 md:grid-cols-3">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Tìm theo tên học sinh..."
            aria-label="Tìm học sinh theo tên"
            className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 outline-none focus:border-[#2465DE]"
          />

          <select
            value={gradeFilter}
            onChange={(e) => setGradeFilter(e.target.value)}
            aria-label="Lọc theo lớp"
            className="w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 outline-none focus:border-[#2465DE]"
          >
            <option value="all">Tất cả các lớp</option>
            {[1, 2, 3, 4, 5].map((grade) => (
              <option key={grade} value={grade}>Lớp {grade}</option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            aria-label="Lọc theo tình trạng học tập"
            className="w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 outline-none focus:border-[#2465DE]"
          >
            <option value="all">Tất cả tình trạng</option>
            <option value="Đang học">Đang học</option>
            <option value="Cần hỗ trợ">Cần hỗ trợ</option>
          </select>
        </div>

        <div className="mt-6 overflow-x-auto">
          <table className="w-full min-w-[760px] border-collapse text-left">
            <thead>
              <tr className="border-b border-[#D8E5F7] bg-[#F8FAFF] text-sm text-[#5A7192]">
                <th className="rounded-l-xl px-4 py-3 font-extrabold">Học sinh</th>
                <th className="px-4 py-3 font-extrabold">Lớp</th>
                <th className="px-4 py-3 font-extrabold">Tiến độ</th>
                <th className="px-4 py-3 font-extrabold">Điểm</th>
                <th className="px-4 py-3 font-extrabold">Sao</th>
                <th className="px-4 py-3 font-extrabold">Tình trạng</th>
                <th className="rounded-r-xl px-4 py-3 font-extrabold">Thao tác</th>
              </tr>
            </thead>

            <tbody>
              {filteredStudents.map((student) => {
                const percent = Math.round((student.completed / student.total) * 100)

                return (
                  <tr key={student.id} className="border-b border-[#E7EEF8] last:border-0">
                    <td className="px-4 py-4 font-bold text-[#193456]">{student.name}</td>
                    <td className="px-4 py-4 text-[#5A7192]">Lớp {student.grade}</td>
                    <td className="px-4 py-4">
                      <p className="text-sm font-bold text-[#193456]">
                        {student.completed}/{student.total} bài
                      </p>
                      <div className="mt-2 h-2 w-28 overflow-hidden rounded-full bg-[#EAF2FF]">
                        <div className="h-full rounded-full bg-[#2465DE]" style={{ width: `${percent}%` }} />
                      </div>
                    </td>
                    <td className="px-4 py-4 font-extrabold text-[#193456]">{student.score}</td>
                    <td className="px-4 py-4 font-bold text-[#9A6B00]">⭐ {student.stars}</td>
                    <td className="px-4 py-4">
                      <span
                        className={`whitespace-nowrap rounded-full px-3 py-1.5 text-xs font-extrabold ${
                          student.status === 'Đang học'
                            ? 'bg-[#E7F5ED] text-[#24734B]'
                            : 'bg-[#FFF1DF] text-[#9A5B00]'
                        }`}
                      >
                        {student.status}
                      </span>
                    </td>
                    <td className="px-4 py-4">
                      <button
                        onClick={() => toggleStatus(student.id)}
                        className="whitespace-nowrap rounded-lg border border-[#D8E5F7] px-3 py-2 text-xs font-bold text-[#2465DE] hover:bg-[#EAF2FF]"
                      >
                        Đổi tình trạng
                      </button>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>

          {filteredStudents.length === 0 && (
            <p className="py-10 text-center font-semibold text-[#5A7192]">
              Không tìm thấy học sinh phù hợp.
            </p>
          )}
        </div>
      </section>
    </main>
  )
}