import { useEffect, useState } from 'react'
import { Link, useLocation, useParams, useSearchParams } from 'react-router-dom'
import { api, errorMessage, type PracticeTutorState, type TutorSessionState } from '../lib/api'
import { paths } from '../lib/routes'
import { lessonLabel, useLesson } from '../lib/useLesson'

type Summary = PracticeTutorState['summary']

// Chế độ xem thử (chỉ khi chạy `npm run dev`): mở trang với ?demo=1 để xem giao diện
// khi Backend có kết quả. Bản build thật không bao giờ dùng dữ liệu này.
const DEMO = { summary: { correct_first_attempt_count: 5, correct_eventually_count: 7, revealed_count: 0, total_attempts: 11 }, completed: 8 }

function verdict(rate: number) {
  if (rate >= 80) return { title: 'Tuyệt vời!', text: 'Em nắm bài rất chắc, cứ thế phát huy nhé!' }
  if (rate >= 50) return { title: 'Làm tốt lắm!', text: 'Em đã hiểu bài, ôn thêm một chút là giỏi ngay!' }
  return { title: 'Cố gắng lên nhé!', text: 'Em xem lại kiến thức rồi luyện thêm, lần sau sẽ tốt hơn!' }
}

function Stat({ icon, value, unit, label, tone }: { icon: string; value: number; unit: string; label: string; tone: string }) {
  return (
    <article className={`flex flex-col items-center rounded-3xl p-5 text-center ${tone}`}>
      <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-white text-3xl shadow-[0_2px_6px_rgba(30,65,115,0.08)]" aria-hidden="true">{icon}</span>
      <p className="mt-3 text-[32px] font-black leading-none text-[#193456]">{value} <span className="text-lg font-extrabold text-[#5A7192]">{unit}</span></p>
      <p className="mt-2 text-base font-extrabold text-[#193456]">{label}</p>
    </article>
  )
}

export default function ExerciseResult() {
  const { lessonId = '' } = useParams<{ lessonId: string }>()
  const { lesson } = useLesson(lessonId)
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const sessionId = searchParams.get('session')
  const demo = import.meta.env.DEV && searchParams.get('demo') === '1'
  const [state, setState] = useState<TutorSessionState | null>(null)
  const [busy, setBusy] = useState(!!sessionId)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!sessionId) return
    const controller = new AbortController()
    api.getTutorState(sessionId, controller.signal).then(setState).catch((cause) => {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    }).finally(() => {
      if (!controller.signal.aborted) setBusy(false)
    })
    return () => controller.abort()
  }, [sessionId])

  const practice = state?.mode === 'practice' ? state.learning : null
  const navState = location.state as { backendSummary?: Summary; completedCount?: number; totalCount?: number } | null
  const summary: Summary | undefined = demo ? DEMO.summary : practice?.summary ?? navState?.backendSummary
  const completedCount = demo ? DEMO.completed : practice?.completed_count ?? navState?.completedCount ?? 0
  const firstTry = summary?.correct_first_attempt_count ?? 0
  const afterRetry = Math.max(0, (summary?.correct_eventually_count ?? 0) - firstTry)
  // Em được nộp bài khi chưa làm hết: câu chưa xong tính là chưa đạt nên tỉ lệ chia cho cả bài.
  const totalCount = Math.max(completedCount, demo ? 8 : practice?.questions?.length || navState?.totalCount || completedCount)
  const skipped = totalCount - completedCount
  const rate = totalCount ? Math.round((firstTry / totalCount) * 100) : 0
  const message = verdict(rate)
  const topicLink = lesson ? paths.topic(lesson.grade_level, lesson.topic_code, lesson.series_code) : paths.home

  return (
    <div className="mx-auto max-w-[1100px] px-5 pb-10 pt-8 sm:px-8">
      {demo && (
        <p role="note" className="mb-4 rounded-xl bg-amber-50 p-3 text-center text-sm font-semibold text-amber-800">
          Đang xem thử với dữ liệu minh họa (chỉ có khi chạy dev). Kết quả thật lấy từ Backend.
        </p>
      )}

      <section className="rounded-[28px] border border-[#D8E5F7] bg-white p-6 text-center shadow-[0_5px_18px_rgba(30,65,115,0.05)] sm:p-10">
        <div className="mx-auto flex h-28 w-28 items-center justify-center rounded-full bg-[#FFF5DC] text-7xl" aria-hidden="true">🏆</div>
        <p className="mt-5 text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">Kết quả luyện tập</p>
        <h1 className="mt-2 text-3xl font-black tracking-tight text-[#193456] sm:text-4xl">{lesson ? lessonLabel(lesson) : 'Bài học'}</h1>

        {busy && <p role="status" className="mt-6 text-lg font-semibold text-[#5A7192]">Đang tải kết quả…</p>}
        {error && <p role="alert" className="mx-auto mt-6 max-w-xl rounded-xl bg-red-50 p-4 font-semibold text-red-700">{error}</p>}

        {summary && <>
          <p className="mt-6 text-3xl font-black text-[#24734B] sm:text-[40px]">{message.title}</p>
          <p className="mt-2 text-lg font-semibold text-[#5A7192]">{message.text}</p>

          <div className="mx-auto mt-7 max-w-xl">
            <div className="flex items-baseline justify-between text-base font-extrabold text-[#193456]">
              <span>Đúng ngay lần đầu</span>
              <span className="text-2xl font-black text-[#2465DE]">{rate}%</span>
            </div>
            <div className="mt-2 h-4 overflow-hidden rounded-full bg-[#EAF2FF]" role="progressbar" aria-valuenow={rate} aria-valuemin={0} aria-valuemax={100} aria-label="Tỉ lệ đúng ngay lần đầu">
              <div className="h-full rounded-full bg-[#2465DE] transition-all" style={{ width: `${rate}%` }} />
            </div>
          </div>

          <div className={`mt-8 grid grid-cols-2 gap-4 ${skipped ? 'lg:grid-cols-5' : 'lg:grid-cols-4'}`}>
            <Stat icon="📝" value={completedCount} unit={skipped ? `/${totalCount} câu` : 'câu'} label="Đã hoàn thành" tone="bg-[#EAF2FF]" />
            <Stat icon="🎯" value={firstTry} unit="câu" label="Đúng ngay lần đầu" tone="bg-[#E7F5ED]" />
            <Stat icon="💪" value={afterRetry} unit="câu" label="Đúng sau khi thử lại" tone="bg-[#FFF5DC]" />
            {skipped > 0 && <Stat icon="⏭️" value={skipped} unit="câu" label="Chưa làm xong" tone="bg-[#F1F5FC]" />}
            <Stat icon="🔁" value={summary.total_attempts} unit="lượt" label="Số lần trả lời" tone="bg-[#F0ECFC]" />
          </div>
        </>}

        {!busy && !summary && !error && (
          <div className="mx-auto mt-7 flex max-w-xl flex-col items-center rounded-[22px] border border-dashed border-[#D8E5F7] bg-[#F7FAFF] px-6 py-8">
            <p className="text-4xl" aria-hidden="true">📭</p>
            <p className="mt-3 text-xl font-black text-[#193456]">Chưa có kết quả luyện tập</p>
            <p className="mt-1 font-semibold text-[#5A7192]">Em hãy làm xong bài luyện tập để xem kết quả nhé!</p>
          </div>
        )}

        <div className="mt-9 flex flex-col justify-center gap-3 sm:flex-row">
          <Link to={topicLink} className="inline-flex min-h-[58px] items-center justify-center gap-2 rounded-2xl bg-[#2465DE] px-7 text-lg font-extrabold text-white transition hover:bg-[#1954C5]">
            Học bài tiếp theo <span aria-hidden="true">→</span>
          </Link>
          <Link to={paths.lesson(lessonId)} className="inline-flex min-h-[58px] items-center justify-center gap-2 rounded-2xl border border-[#D8E5F7] bg-white px-6 text-lg font-extrabold text-[#2465DE] transition hover:bg-[#EAF2FF]">
            <span aria-hidden="true">↻</span> Xem lại bài học
          </Link>
          <Link to={paths.progress} className="inline-flex min-h-[58px] items-center justify-center gap-2 rounded-2xl border border-[#D8E5F7] bg-white px-6 text-lg font-extrabold text-[#2465DE] transition hover:bg-[#EAF2FF]">
            <span aria-hidden="true">📈</span> Xem tiến độ
          </Link>
        </div>
      </section>
    </div>
  )
}
