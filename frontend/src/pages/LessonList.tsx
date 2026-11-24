import { useEffect, useMemo, useState } from 'react'
import { Navigate, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { isSupportedGrade } from '../lib/grades'
import { api, errorMessage, type StudyLesson } from '../lib/api'

export default function LessonList() {
  const navigate = useNavigate()
  const { grade: gradeParam } = useParams<{ grade: string }>()

  const grade = Number(gradeParam)
  const [search, setSearch] = useState('')
  const [params, setParams] = useSearchParams()
  const requestedSeries = params.get('series') ?? 'CD'
  const series = grade === 3 && ['CD', 'CTST', 'KNTT'].includes(requestedSeries) ? requestedSeries : 'CD'
  const [lessons, setLessons] = useState<StudyLesson[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setError('')
    setLessons([])
    if (!isSupportedGrade(gradeParam)) return () => controller.abort()
    api.curriculum(grade, series, controller.signal).then(setLessons).catch(cause => {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    }).finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [grade, gradeParam, series, attempt])
  const topics = useMemo(() => lessons.map(lesson => ({
    id: lesson.lesson_code,
    title: lesson.title,
    description: `Bài ${lesson.lesson_code} · SGK trang ${lesson.page_start}–${lesson.page_end}`,
    icon: '📖', theme: 'bg-[#EAF2FF]',
    route: `/lessons/${grade}/${series}/${encodeURIComponent(lesson.lesson_code)}`,
    practice: !!lesson.practice_lesson_id || lesson.workbook_question_count > 0,
  })), [lessons, grade, series])

  const filteredTopics = useMemo(() => {
    if (!topics) return []

    const keyword = search.trim().toLocaleLowerCase('vi')

    return topics.filter((topic) =>
      topic.title.toLocaleLowerCase('vi').includes(keyword),
    )
  }, [topics, search])

  if (!isSupportedGrade(gradeParam)) return <Navigate to="/" replace />

  return (
    <div className="w-full px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      {/* Quay lại chọn lớp */}
      <button
        type="button"
        onClick={() => navigate('/')}
        className="mb-5 inline-flex items-center gap-2 rounded-xl px-3 py-2 font-bold text-[#2465DE] transition hover:bg-[#EAF2FF]"
      >
        <span aria-hidden="true">←</span>
        Chọn lớp khác
      </button>

      {/* Lời chào và tiêu đề */}
      <section className="flex min-h-[130px] items-center justify-between gap-4 rounded-[26px] bg-[#EAF2FF] px-5 py-5 sm:px-7">
        <div>
          <p className="mb-2 text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">
            GenAI Tutor · Tin học tiểu học
          </p>

          <h1 className="text-2xl font-black leading-tight tracking-tight text-[#193456] sm:text-[32px]">
            Bài học Tin học lớp {grade}
          </h1>

          <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-xl">
            Cùng Tí Bot khám phá các bài học nhé!
          </p>
        </div>

        <div className="hidden shrink-0 items-center gap-4 md:flex">
          <div className="rounded-2xl bg-white px-4 py-3 text-[17px] font-extrabold leading-7 text-[#2465DE]">
            Học điều mới,
            <br />
            khám phá mỗi ngày!
          </div>

          <div className="flex h-[88px] w-[88px] items-center justify-center rounded-3xl bg-white text-5xl">
            🤖
          </div>
        </div>
      </section>

      {/* Danh sách chủ đề */}
      <section className="mt-7">
        <div className="mb-5 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="text-[25px] font-black tracking-tight text-[#193456] sm:text-[28px]">
              Các bài học của em
            </h2>

            <p className="mt-1 font-semibold text-[#5A7192]">
              Chọn bài để đọc SGK, xem kiến thức và các hoạt động học tập.
            </p>
          </div>

          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Tìm bài học..."
            aria-label="Tìm bài học"
            className="w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 font-medium text-[#193456] outline-none transition placeholder:text-[#91A3BD] focus:border-[#2465DE] focus:ring-2 focus:ring-[#2465DE]/20 sm:w-[300px]"
          />
        </div>

        <label className="mb-5 block font-bold text-[#193456]">Bộ sách
          <select aria-label="Bộ sách" value={series} onChange={event => setParams({ series: event.target.value })} className="ml-3 rounded-xl border border-[#D8E5F7] bg-white p-3">
            <option value="CD">Cánh Diều</option>{grade === 3 && <><option value="CTST">Chân trời sáng tạo</option><option value="KNTT">Kết nối tri thức</option></>}
          </select>
        </label>
        {loading && <p role="status">Đang tải bài học…</p>}
        {error && <p role="alert" className="mb-4 rounded-xl bg-red-50 p-4 text-red-800">{error} <button onClick={() => setAttempt(value => value + 1)} className="underline">Thử lại</button></p>}
        {!loading && !error && (filteredTopics.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#D8E5F7] bg-white px-5 py-12 text-center">
            <div className="text-4xl">🔎</div>

            <p className="mt-3 font-bold text-[#193456]">
              {search ? 'Không tìm thấy bài học phù hợp.' : 'Bộ sách này chưa có nội dung học đã duyệt cho lớp đang chọn.'}
            </p>

            <button
              type="button"
              onClick={() => setSearch('')}
              className="mt-3 rounded-lg px-3 py-2 font-bold text-[#2465DE] transition hover:bg-[#EAF2FF]"
            >
              Xóa từ khóa tìm kiếm
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {filteredTopics.map((topic) => (
              <button
                key={topic.id}
                type="button"
                onClick={() => navigate(topic.route)}
                className="group flex min-h-[190px] items-center gap-5 rounded-[24px] border border-[#D8E5F7] bg-white p-5 text-left shadow-[0_5px_15px_rgba(30,65,115,0.05)] transition duration-200 hover:-translate-y-1 hover:border-[#2465DE] hover:shadow-md focus:outline-none focus:ring-2 focus:ring-[#2465DE] focus:ring-offset-2 sm:p-6"
              >
                <div
                  className={`flex h-24 w-24 shrink-0 items-center justify-center rounded-3xl text-5xl ${topic.theme}`}
                >
                  {topic.icon}
                </div>

                <div className="min-w-0 flex-1">
                  <h3 className="text-2xl font-black leading-tight text-[#193456]">
                    {topic.title}
                  </h3>

                  <p className="mt-2 text-sm font-semibold leading-6 text-[#5A7192] sm:text-base">
                    {topic.description}
                  </p>

                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-extrabold text-[#5A7192]">
                      {topic.practice ? 'Có luyện tập' : 'Đọc kiến thức'}
                    </span>

                    <span className="inline-flex items-center gap-2 text-sm font-extrabold text-[#2465DE]">
                      Mở bài học
                      <span
                        aria-hidden="true"
                        className="transition-transform group-hover:translate-x-1"
                      >
                        →
                      </span>
                    </span>
                  </div>
                </div>
              </button>
            ))}
          </div>
        ))}
      </section>

      {/* Lời nhắn cuối trang */}
      <footer className="mt-7 flex items-center justify-center gap-2.5 text-center text-sm font-bold text-[#5A7192] sm:text-base">
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className="h-6 w-6 shrink-0 text-[#2465DE]"
          aria-hidden="true"
        >
          <path
            d="M20.8 4.8a5.4 5.4 0 0 0-7.6 0L12 6l-1.2-1.2a5.4 5.4 0 0 0-7.6 7.6l1.2 1.2L12 21l7.6-7.4 1.2-1.2a5.4 5.4 0 0 0 0-7.6Z"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinejoin="round"
          />
        </svg>

        <span>
          Không cần vội. Tí Bot luôn ở đây để giúp em từng bước.
        </span>
      </footer>
    </div>
  )
}
