import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { paths } from '../lib/routes'
import { lessonLabel, useLesson } from '../lib/useLesson'
import { useStudyLesson } from '../lib/useStudyLesson'
import { useTutorSession } from '../lib/useTutorSession'

const LEVELS = [
  { title: 'Nhận biết', text: 'Nhớ và nhận ra kiến thức vừa học.', icon: '👀', tone: 'bg-[#EAF2FF]' },
  { title: 'Thông hiểu', text: 'Hiểu và giải thích được bằng lời.', icon: '💡', tone: 'bg-[#FFF5DC]' },
  { title: 'Vận dụng', text: 'Dùng kiến thức vào thực tế.', icon: '🚀', tone: 'bg-[#E7F5ED]' },
]

export default function ExerciseList() {
  const navigate = useNavigate()
  const { lessonId = '' } = useParams<{ lessonId: string }>()
  const [searchParams] = useSearchParams()
  const { lesson, error: lessonError, notFound } = useLesson(lessonId)
  const [starting, setStarting] = useState(false)
  const startRequested = useRef(false)
  const title = lesson?.title ?? 'Bài học'
  const tutor = useTutorSession('practice', lesson ? lessonId : '', `Luyện tập: ${title}`, searchParams.get('session_id') ?? undefined, starting)
  const { state, act } = tutor
  const practice = state?.mode === 'practice' ? state.learning : null
  // Bắt đầu bị từ chối (vd. bài vừa bị gỡ câu hỏi) → nút không kẹt ở "Đang bắt đầu…", em bấm lại được.
  const startFailed = starting && !!tutor.error && !tutor.busy
  const startLabel = tutor.busy ? 'Đang kết nối…' : starting && !startFailed ? 'Đang bắt đầu…' : practice ? 'Tiếp tục luyện tập' : 'Bắt đầu luyện tập'
  // Bài chưa đủ câu hỏi đã duyệt thì backend trả 503 khi bắt đầu → không cho bắt đầu phiên mới.
  // Trong lúc còn đang kiểm tra bài có câu luyện tập chưa (studyLoading) cũng chưa cho bấm.
  const { study, practiceAvailable, loading: studyLoading } = useStudyLesson(lesson)
  const practiceLocked = practiceAvailable === false && !practice
  // Bài chưa có câu vở bài tập nào trên web → khóa thẻ vở bài tập giống phần luyện tập.
  const workbookLocked = study?.workbook_question_count === 0
  const startDisabled = !lesson || tutor.busy || (starting && !startFailed) || practiceLocked || (studyLoading && !practice)

  useEffect(() => {
    if (!practice || practice.phase !== 'not_started' || !state?.can_send || !state.allowed_actions.includes('practice_start') || startRequested.current) return
    startRequested.current = true
    void act('practice_start')
  }, [act, practice, state])

  useEffect(() => {
    if (!practice || !state || (practice.phase !== 'in_progress' && practice.phase !== 'completed')) return
    navigate(paths.practicePlay(lessonId, state.session_id))
  }, [lessonId, navigate, practice, state])

  function startPractice() {
    startRequested.current = false
    // Lần trước bị từ chối: phiên đã bật (starting) nên thử lại thay vì bật lại.
    if (startFailed) void tutor.retry()
    else setStarting(true)
  }

  return (
    <div className="mx-auto max-w-[1440px] px-5 pb-8 pt-6 sm:px-8 lg:px-12">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
        <Link
          to={paths.lesson(lessonId)}
          className="flex min-h-[56px] items-center gap-3 rounded-2xl border border-[#D8E5F7] bg-white px-5 font-extrabold text-[#2465DE] transition hover:bg-[#EAF2FF]"
        >
          <span className="text-2xl" aria-hidden="true">←</span>
          Quay lại bài học
        </Link>

        <div className="flex items-center gap-2 text-sm font-extrabold sm:gap-3 sm:text-base">
          <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#E7F5ED] text-[#24734B]" aria-hidden="true">✓</span>
          <span className="text-[#24734B]">Xem kiến thức</span>
          <span className="mx-1 text-xl text-[#5A7192]">›</span>
          <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#2864E8] text-white">2</span>
          <span className="text-[#2465DE]">Làm bài</span>
        </div>
      </div>

      <header className="mb-5">
        <h1 className="text-3xl font-black tracking-tight text-[#193456] sm:text-[32px]">
          {lesson ? lessonLabel(lesson) : 'Đang tải bài học…'}
        </h1>
        <p className="mt-1 text-base font-semibold text-[#5A7192] sm:text-[18px]">
          Cùng làm bài luyện tập để xem em đã hiểu bài đến đâu nhé!
        </p>
      </header>

      {(notFound || lessonError || tutor.error || tutor.notice) && (
        <section className="mb-5 space-y-2">
          {notFound && <p role="alert" className="rounded-xl bg-amber-50 p-3 text-sm font-semibold text-amber-800">Không tìm thấy bài học này. <Link to={paths.home} className="underline">Chọn lại bài</Link></p>}
          {lessonError && !notFound && <p role="alert" className="rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">{lessonError}</p>}
          {tutor.error && <div role="alert" className="rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">{tutor.error}<button type="button" onClick={() => void tutor.retry()} className="ml-3 underline">Thử lại</button></div>}
          {tutor.notice && <div role="status" className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800"><p>{tutor.notice}</p><button type="button" onClick={() => void tutor.retry()} className="mt-2 font-bold underline">Tiếp tục</button></div>}
        </section>
      )}

      <section className="rounded-[26px] border border-[#D8E5F7] bg-white p-5 shadow-[0_5px_18px_rgba(30,65,115,0.05)] sm:p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">Bài luyện tập gồm các mức độ</p>
          <p className="text-sm font-bold text-[#5A7192]">
            {practice ? `Đã hoàn thành ${practice.completed_count} câu` : 'Làm lần lượt từng câu'}
          </p>
        </div>

        <ol className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          {LEVELS.map((level) => (
            <li key={level.title} className={`flex items-center gap-4 rounded-2xl p-4 sm:p-5 ${level.tone}`}>
              <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-white text-3xl shadow-[0_2px_6px_rgba(30,65,115,0.08)]" aria-hidden="true">{level.icon}</span>
              <div className="min-w-0">
                <p className="text-lg font-black text-[#193456]">{level.title}</p>
                <p className="mt-0.5 text-sm font-semibold leading-5 text-[#5A7192]">{level.text}</p>
              </div>
            </li>
          ))}
        </ol>

        <p className="mt-5 rounded-2xl bg-[#F7FAFF] p-4 text-sm font-semibold leading-6 text-[#5A7192]">
          💡 Nếu chưa chắc, em có thể bấm <b className="text-[#193456]">Gợi ý</b> để Tí Bot giúp. Trả lời sai cũng không sao, em được thử lại nhé!
        </p>
      </section>

      {practiceLocked && (
        <p role="status" className="mt-5 rounded-2xl bg-amber-50 p-4 font-semibold text-amber-900">
          🛠️ Bài này đang được thầy cô chuẩn bị câu hỏi luyện tập cùng Tí Bot. {workbookLocked ? 'Em quay lại sau nhé!' : <>Trong lúc chờ, em làm <b>vở bài tập</b> bên dưới nhé!</>}
        </p>
      )}

      {/* Vở bài tập: luồng luyện riêng (/workbook), không cần Tí Bot. */}
      {workbookLocked ? (
        <div aria-disabled="true" className="mt-5 flex items-center gap-4 rounded-[26px] border-2 border-dashed border-[#D8E5F7] bg-[#F7FAFF] p-5 opacity-80 sm:p-6">
          <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-white text-3xl grayscale" aria-hidden="true">📒</span>
          <span className="min-w-0 flex-1">
            <span className="block text-lg font-black text-[#5A7192]">Luyện vở bài tập</span>
            <span className="block text-sm font-semibold text-[#5A7192]">Bài này chưa có câu hỏi vở bài tập. Thầy cô đang chuẩn bị, em quay lại sau nhé!</span>
          </span>
          <span aria-hidden="true" className="text-2xl">🔒</span>
        </div>
      ) : (
        <Link
          to={paths.workbook(lessonId)}
          className="mt-5 flex items-center gap-4 rounded-[26px] border-2 border-[#CDEBD8] bg-[#E7F5ED] p-5 transition hover:-translate-y-0.5 hover:shadow-md sm:p-6"
        >
          <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-white text-3xl shadow-[0_2px_6px_rgba(30,65,115,0.08)]" aria-hidden="true">📒</span>
          <span className="min-w-0 flex-1">
            <span className="block text-lg font-black text-[#193456]">Luyện vở bài tập</span>
            <span className="block text-sm font-semibold text-[#5A7192]">Làm các bài trong vở bài tập của bài này, bài làm được lưu lại cho em.</span>
          </span>
          <span aria-hidden="true" className="text-2xl text-emerald-700">→</span>
        </Link>
      )}

      <footer className="mt-5 flex flex-col items-stretch justify-between gap-4 sm:flex-row sm:items-center">
        <p className="flex items-center gap-2.5 font-bold text-[#5A7192]">
          <span className="text-2xl text-[#B96A00]">✧</span>
          Bình tĩnh, đọc kỹ từng câu nhé!
        </p>
        <div className="flex flex-col gap-3 sm:flex-row">
          <Link
            to={paths.lesson(lessonId)}
            className="flex min-h-[58px] items-center justify-center gap-3 rounded-2xl border border-[#D8E5F7] bg-white px-5 font-extrabold text-[#2465DE] transition hover:bg-[#EAF2FF]"
          >
            <span className="text-2xl">↻</span>
            Xem lại kiến thức
          </Link>
          <button
            type="button"
            disabled={startDisabled}
            onClick={startPractice}
            className="flex min-h-[58px] items-center justify-center gap-3 rounded-2xl bg-[#2864E8] px-6 font-extrabold text-white transition hover:bg-[#1D50C4] disabled:opacity-50"
          >
            <span className="text-2xl">→</span>
            {startLabel}
          </button>
        </div>
      </footer>
    </div>
  )
}
