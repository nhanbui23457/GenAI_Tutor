import { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useTutorSession } from '../lib/useTutorSession'

export default function ExerciseList() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const lessonId = searchParams.get('lesson_id') ?? ''
  const [starting, setStarting] = useState(false)
  const startRequested = useRef(false)
  const tutor = useTutorSession('practice', lessonId, 'Luyện tập: Các bộ phận máy tính', searchParams.get('session_id') ?? undefined, starting)
  const { state, act } = tutor
  const practice = state?.mode === 'practice' ? state.learning : null

  useEffect(() => {
    if (!practice || practice.phase !== 'not_started' || !state?.can_send || !state.allowed_actions.includes('practice_start') || startRequested.current) return
    startRequested.current = true
    void act('practice_start')
  }, [act, practice, state])

  useEffect(() => {
    if (!practice || !state || (practice.phase !== 'in_progress' && practice.phase !== 'completed')) return
    navigate(`/lessons/computer-parts/exercises/practice?lesson_id=${encodeURIComponent(lessonId)}&session_id=${encodeURIComponent(state.session_id)}`)
  }, [lessonId, navigate, practice, state])

  function startPractice() {
    startRequested.current = false
    setStarting(true)
  }

  return (
    <div className="min-h-screen bg-[#F5F8FF] px-4 py-8">
      <div className="mx-auto max-w-3xl">
        <button onClick={() => navigate(`/lessons/computer-parts${lessonId ? `?lesson_id=${encodeURIComponent(lessonId)}` : ''}`)} className="mb-6 text-sm font-semibold text-[#5A7192] hover:text-[#2465DE]">
          ← Quay lại bài học
        </button>
        <section className="rounded-2xl border border-[#D8E5F7] bg-white p-6 shadow-sm sm:p-8">
          <span className="inline-flex rounded-full bg-[#EAF2FF] px-4 py-2 text-sm font-semibold text-[#2465DE]">Luyện tập</span>
          <h1 className="mt-4 text-3xl font-bold text-[#193456]">Bài tập: Các bộ phận máy tính</h1>
          <p className="mt-3 leading-7 text-[#5A7192]">Kế hoạch luyện tập do Backend điều khiển, gồm 8 câu theo thứ tự:</p>
          <ol className="mt-4 grid gap-3 sm:grid-cols-3">
            <li className="rounded-xl bg-[#F5F8FF] p-4"><span className="block text-xl font-black text-[#2465DE]">3 câu</span><span className="text-sm text-[#5A7192]">Nhận biết</span></li>
            <li className="rounded-xl bg-[#F5F8FF] p-4"><span className="block text-xl font-black text-[#2465DE]">3 câu</span><span className="text-sm text-[#5A7192]">Thông hiểu</span></li>
            <li className="rounded-xl bg-[#F5F8FF] p-4"><span className="block text-xl font-black text-[#2465DE]">2 câu</span><span className="text-sm text-[#5A7192]">Vận dụng</span></li>
          </ol>
          {!lessonId && <p role="alert" className="mt-5 rounded-xl bg-amber-50 p-4 text-sm text-amber-800">Chưa có lesson UUID từ danh mục Backend. Hãy quay lại bài học và chọn bài tương ứng.</p>}
          {tutor.error && <div role="alert" className="mt-5 rounded-xl bg-red-50 p-4 text-sm font-semibold text-red-800">{tutor.error}<button onClick={() => void tutor.retry()} className="ml-3 underline">Thử lại</button></div>}
          {tutor.notice && <div role="status" className="mt-5 rounded-xl bg-amber-50 p-4 text-sm text-amber-800"><p>{tutor.notice}</p><button onClick={() => void tutor.retry()} className="mt-2 font-bold underline">Tiếp tục</button></div>}
          <button
            type="button"
            disabled={!lessonId || tutor.busy || starting}
            onClick={startPractice}
            className="mt-6 rounded-xl bg-[#2465DE] px-6 py-3 font-semibold text-white transition hover:bg-[#1954C5] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {tutor.busy ? 'Đang kết nối Backend…' : starting ? 'Đang bắt đầu…' : practice ? 'Tiếp tục luyện tập' : 'Bắt đầu luyện tập'}
          </button>
          {practice && <p className="mt-3 text-sm text-[#5A7192]">Đã hoàn thành {practice.completed_count} câu.</p>}
        </section>
      </div>
    </div>
  )
}
