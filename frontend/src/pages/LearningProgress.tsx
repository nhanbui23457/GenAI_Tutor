import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, errorMessage, type LearningProgressData } from '../lib/api'

const seriesNames = { CD: 'Cánh Diều', CTST: 'Chân trời sáng tạo', KNTT: 'Kết nối tri thức' }

export default function LearningProgress() {
  const [data, setData] = useState<LearningProgressData | null>(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    api.learningProgress(controller.signal).then(setData).catch(cause => {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    })
    return () => controller.abort()
  }, [attempt])

  const recent = data?.lessons.filter(lesson => lesson.answered > 0 || lesson.outdated > 0)
    .sort((a, b) => (b.updated_at ?? '').localeCompare(a.updated_at ?? '')) ?? []
  return <main className="mx-auto max-w-5xl space-y-6 px-5 py-8">
    <header>
      <h1 className="text-3xl font-black">Tiến độ học tập</h1>
      <p className="mt-2 text-[#5A7192]">Bài làm VBT/SGK của tài khoản em, được lưu trên máy chủ.</p>
    </header>
    {error && <div role="alert" className="rounded-xl bg-red-50 p-4 text-red-800">
      <p>{error}</p><button className="mt-2 font-bold underline" onClick={() => { setError(''); setAttempt(value => value + 1) }}>Thử tải lại</button>
    </div>}
    {!data && !error && <p role="status">Đang tải tiến độ…</p>}
    {data && <>
      <section className="grid grid-cols-2 gap-4 md:grid-cols-4" aria-label="Kết quả bài làm">
        {[
          ['Câu đã làm', data.totals.answered], ['Đúng', data.totals.correct],
          ['Cần thử lại', data.totals.incorrect], ['Chờ đối chiếu', data.totals.needs_review],
        ].map(([label, value]) => <article key={label} className="rounded-2xl border border-[#D8E5F7] bg-white p-5">
          <p className="text-sm font-bold text-[#5A7192]">{label}</p><p className="mt-3 text-3xl font-black">{value}</p>
        </article>)}
      </section>
      <p className="text-sm text-[#5A7192]">Câu tự luận/thực hành đã lưu chưa được tính là đúng. <Link to="/ai-tutor?view=history" className="font-bold text-[#2465DE]">Xem lịch sử trò chuyện</Link></p>
      {data.totals.outdated > 0 && <p role="alert" className="rounded-xl bg-amber-50 p-4 text-amber-900">Có {data.totals.outdated} bài làm thuộc phiên bản câu hỏi cũ; vẫn được giữ nhưng chưa tính vào kết quả hiện tại.</p>}
      <section className="rounded-2xl border border-[#D8E5F7] bg-white p-5">
        <h2 className="text-xl font-bold">Các bài em đã làm</h2>
        {recent.length === 0 ? <p className="mt-4 text-[#5A7192]">Em chưa có bài làm được lưu. Chọn một bài học và mở phần VBT/SGK để bắt đầu.</p> :
          <ul className="mt-4 divide-y divide-[#E7EEF8]">{recent.map(lesson => <li key={`${lesson.grade_level}/${lesson.series_code}/${lesson.lesson_code}`} className="py-4">
            <Link className="font-bold text-[#2465DE]" to={`/lessons/${lesson.grade_level}/${lesson.series_code}/${lesson.lesson_code}/workbook`}>{lesson.title}</Link>
            <p className="mt-1 text-sm text-[#5A7192]">Lớp {lesson.grade_level} · {seriesNames[lesson.series_code]} · {lesson.answered}/{lesson.total} câu đã làm</p>
            <p className="mt-1 text-sm">Đúng: {lesson.correct} · Cần thử lại: {lesson.incorrect} · Chờ đối chiếu: {lesson.needs_review}</p>
          </li>)}</ul>}
      </section>
      <section className="rounded-2xl border border-[#D8E5F7] bg-white p-5">
        <h2 className="text-xl font-bold">Phiên luyện tập gần đây</h2>
        {data.practice_sessions.length === 0 ? <p className="mt-4 text-[#5A7192]">Em chưa mở phiên luyện tập A1–B1 riêng.</p> :
          <ul className="mt-4 divide-y divide-[#E7EEF8]">{data.practice_sessions.map(session => <li key={session.session_id} className="py-4">
            <Link className="font-bold text-[#2465DE]" to={`/lessons/computer-parts/exercises/practice?session_id=${session.session_id}&lesson_id=${session.lesson_id}`}>{session.title}</Link>
            <p className="mt-1 text-sm">Đã hoàn thành {session.completed}/{session.total} câu · Đúng: {session.correct} · Đã xem đáp án: {session.revealed}</p>
          </li>)}</ul>}
      </section>
    </>}
    <Link to="/" className="inline-block rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white">Chọn bài học</Link>
  </main>
}
