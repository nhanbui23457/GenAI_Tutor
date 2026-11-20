import { useEffect, useState } from 'react'
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { api, errorMessage, type TutorSessionState } from '../lib/api'

export default function ExerciseResult() {
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const sessionId = searchParams.get('session')
  const lessonId = searchParams.get('lesson_id')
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
  const summary = practice?.summary ?? (location.state as { backendSummary?: { correct_eventually_count: number; correct_first_attempt_count: number; revealed_count: number; total_attempts: number } } | null)?.backendSummary
  const completedCount = practice?.completed_count ?? (location.state as { completedCount?: number } | null)?.completedCount ?? 0

  return (
    <div className="min-h-screen bg-[#F5F8FF] px-4 py-8">
      <div className="mx-auto max-w-3xl">
        <section className="rounded-2xl border border-[#D8E5F7] bg-white p-6 text-center shadow-sm sm:p-8">
          <div className="text-5xl" aria-hidden="true">🏆</div>
          <p className="mt-4 text-sm font-semibold text-[#2465DE]">KẾT QUẢ LUYỆN TẬP</p>
          <h1 className="mt-2 text-2xl font-bold text-[#193456]">Bài tập: Các bộ phận máy tính</h1>
          {busy && <p role="status" className="mt-5 text-[#5A7192]">Đang tải kết quả từ Backend…</p>}
          {error && <p role="alert" className="mt-5 rounded-xl bg-red-50 p-4 text-sm text-red-700">{error}</p>}
          {summary && <>
            <p className="mt-5 text-lg font-bold text-[#193456]">Đã hoàn thành {completedCount} câu</p>
            <p className="mt-2 text-sm text-[#5A7192]">Kết quả và số lần thử do Backend ghi nhận.</p>
            <div className="mt-6 grid grid-cols-2 gap-3 text-left sm:grid-cols-4">
              <div className="rounded-xl bg-[#F5F8FF] p-4"><p className="text-xs text-[#5A7192]">Đúng lần đầu</p><p className="mt-1 text-xl font-bold text-[#2465DE]">{summary.correct_first_attempt_count}</p></div>
              <div className="rounded-xl bg-[#F5F8FF] p-4"><p className="text-xs text-[#5A7192]">Đúng sau cùng</p><p className="mt-1 text-xl font-bold text-[#2465DE]">{summary.correct_eventually_count}</p></div>
              <div className="rounded-xl bg-[#F5F8FF] p-4"><p className="text-xs text-[#5A7192]">Đã xem đáp án</p><p className="mt-1 text-xl font-bold text-[#2465DE]">{summary.revealed_count}</p></div>
              <div className="rounded-xl bg-[#F5F8FF] p-4"><p className="text-xs text-[#5A7192]">Lượt trả lời</p><p className="mt-1 text-xl font-bold text-[#2465DE]">{summary.total_attempts}</p></div>
            </div>
          </>}
          {!busy && !summary && !error && <p className="mt-5 text-sm text-[#5A7192]">Chưa có kết quả Backend để hiển thị. Hãy hoàn thành một phiên luyện tập.</p>}
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <button onClick={() => navigate(`/lessons/computer-parts/exercises${lessonId ? `?lesson_id=${encodeURIComponent(lessonId)}` : ''}`)} className="rounded-xl bg-[#2465DE] px-6 py-3 text-sm font-semibold text-white hover:bg-[#1954C5]">Danh sách bài tập</button>
            <button onClick={() => navigate('/lessons/computer-parts')} className="rounded-xl border border-[#D8E5F7] px-6 py-3 text-sm font-semibold text-[#2465DE] hover:bg-[#F5F8FF]">Quay lại bài học</button>
          </div>
        </section>
      </div>
    </div>
  )
}
