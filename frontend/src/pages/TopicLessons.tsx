import { Link, Navigate, useParams, useSearchParams } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { useStudiedLessons } from '../lib/useStudiedLessons'
import { isSupportedGrade } from '../lib/grades'
import { paths } from '../lib/routes'
import { groupTopics, TOPIC_THEMES, useGradeLessons } from '../lib/useGradeLessons'
import { lessonLabel } from '../lib/useLesson'

const NO_LESSONS: never[] = []

export default function TopicLessons() {
  const { grade: gradeParam, topicCode = '' } = useParams<{ grade: string; topicCode: string }>()
  const [searchParams] = useSearchParams()
  const valid = isSupportedGrade(gradeParam)
  const grade = Number(gradeParam)
  const seriesParam = searchParams.get('series')
  const { lessons, loading, error, retry } = useGradeLessons(grade, valid)
  const { student } = useAuth()
  const topics = groupTopics(lessons.filter((lesson) => !seriesParam || lesson.series_code === seriesParam))
  const index = topics.findIndex((item) => item.code === topicCode)
  const topic = index >= 0 ? topics[index] : null
  // "Đã học" = đã làm hết câu luyện tập hoặc vở bài tập của bài (GET /workbook/progress).
  const studied = useStudiedLessons(student?.id, topic?.lessons ?? NO_LESSONS)

  if (!valid) return <Navigate to={paths.home} replace />

  const look = TOPIC_THEMES[Math.max(index, 0) % TOPIC_THEMES.length]
  const backTo = paths.grade(grade, seriesParam)

  return (
    <div className="w-full px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      {loading && <div className="h-[130px] animate-pulse rounded-[26px] bg-white" aria-busy="true" aria-label="Đang tải bài học" />}

      {error && (
        <div role="alert" className="rounded-2xl bg-red-50 p-5 text-sm font-semibold text-red-800">
          {error}
          <button type="button" onClick={retry} className="ml-3 underline">Thử lại</button>
        </div>
      )}

      {!loading && !error && !topic && (
        <div className="rounded-2xl border border-dashed border-[#D8E5F7] bg-white px-5 py-12 text-center">
          <div className="text-4xl" aria-hidden="true">🔎</div>
          <p className="mt-3 font-bold text-[#193456]">Không tìm thấy chủ đề này.</p>
          <Link to={backTo} className="mt-3 inline-block rounded-lg px-3 py-2 font-bold text-[#2465DE] transition hover:bg-[#EAF2FF]">
            Xem các chủ đề lớp {grade}
          </Link>
        </div>
      )}

      {topic && <>
        <section className="flex min-h-[130px] items-center gap-5 rounded-[26px] bg-[#EAF2FF] px-5 py-5 sm:px-7">
          <div className={`flex h-20 w-20 shrink-0 items-center justify-center rounded-3xl text-5xl ${look.theme}`} aria-hidden="true">{look.icon}</div>
          <div>
            <p className="mb-1 text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">
              Lớp {grade} · {topic.lessons[0]?.series_name}
            </p>
            <h1 className="text-2xl font-black leading-tight tracking-tight text-[#193456] sm:text-[32px]">{topic.title}</h1>
            <p className="mt-1 font-semibold text-[#5A7192]">
              {`Đã học ${topic.lessons.filter((lesson) => studied?.has(lesson.id)).length}/${topic.lessons.length} bài`}
              {' · '}Chọn một bài để bắt đầu nhé!
            </p>
          </div>
        </section>

        <ol className="mt-7 grid grid-cols-1 gap-4 lg:grid-cols-2">
          {topic.lessons.map((lesson, order) => {
            // Mặc định "Chưa học"; chỉ "Đã học" khi xác nhận được bài luyện tập đã xong.
            const done = studied?.has(lesson.id) ?? false
            return (
              <li key={lesson.id}>
                <Link
                  to={paths.lesson(lesson.id)}
                  className="group flex items-center gap-4 rounded-[22px] border border-[#D8E5F7] bg-white p-5 shadow-[0_5px_15px_rgba(30,65,115,0.05)] transition hover:-translate-y-0.5 hover:border-[#2465DE] hover:shadow-md focus:outline-none focus:ring-2 focus:ring-[#2465DE] focus:ring-offset-2"
                >
                  <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl text-lg font-black ${done ? 'bg-[#E7F5ED] text-[#24734B]' : 'bg-[#EAF2FF] text-[#2465DE]'}`}>
                    {lesson.lesson_number ?? order + 1}
                  </span>
                  <span className="min-w-0 flex-1 text-lg font-black leading-snug text-[#193456] group-hover:text-[#2465DE]">{lessonLabel(lesson)}</span>
                  <span className={`shrink-0 rounded-full px-3 py-1.5 text-xs font-extrabold ${done ? 'bg-[#E7F5ED] text-[#24734B]' : 'bg-[#F1F5FC] text-[#5A7192]'}`}>
                    {done ? '✓ Đã học' : 'Chưa học'}
                  </span>
                </Link>
              </li>
            )
          })}
        </ol>
      </>}
    </div>
  )
}
