import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, errorMessage, type StudyDetail } from '../lib/api'

type Props = {
  grade: number; series: string; code: string; disabled: boolean
  ask: (content: string) => void
}

export default function LessonStudyGuide({ grade, series, code, disabled, ask }: Props) {
  const [lesson, setLesson] = useState<StudyDetail | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    setLesson(null)
    setError('')
    api.studyLesson(String(grade), series, code, controller.signal).then(value => {
      if (!controller.signal.aborted) setLesson(value)
    }).catch(cause => {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    })
    return () => controller.abort()
  }, [grade, series, code])
  const path = `/lessons/${grade}/${encodeURIComponent(series)}/${encodeURIComponent(code)}`
  return <section aria-label="Học theo bài SGK" className="mx-auto mb-4 max-w-5xl rounded-2xl border border-[#D8E5F7] bg-white p-4">
    <h2 className="font-bold text-[#193456]">Học cùng Tí Bot · {lesson?.title ?? `Bài ${code}`}</h2>
    {error && <p role="alert" className="mt-2 text-sm text-red-700">{error}</p>}
    {!lesson && !error && <p role="status" className="mt-2 text-sm">Đang tải hướng dẫn học…</p>}
    {lesson && <>
      <p className="mt-2 text-sm text-[#5A7192]">Đọc SGK, hỏi để hiểu bài rồi làm bài tập. Các nút dưới đây gửi câu hỏi cho đúng bài đang chọn; phần chấm bài do Backend thực hiện.</p>
      {lesson.tutor_provider === 'fake' && <p className="mt-2 text-sm font-semibold text-amber-800">Đang thử chức năng bằng phản hồi giả lập, chưa phải lời giảng AI thật.</p>}
      <ol className="mt-3 flex flex-wrap gap-3 text-sm font-bold text-[#2465DE]">
        <li><Link to={path}>1. Đọc lại SGK</Link></li>
        <li>2. Hỏi và trao đổi bên dưới</li>
        {lesson.workbook_question_count > 0 && <li><Link to={path + '/workbook'}>3. Làm bài {lesson.workbook_source_kind}</Link></li>}
      </ol>
      <div className="mt-3 flex flex-wrap gap-2">{[
        ['Giải thích bài', `Hãy giải thích kiến thức chính của bài “${lesson.title}” bằng lời dễ hiểu cho học sinh lớp ${grade}, dựa vào nguồn SGK được cung cấp.`],
        ['Cho ví dụ', `Hãy cho em một ví dụ gần gũi để hiểu bài “${lesson.title}”, dựa vào nguồn SGK được cung cấp.`],
        ['Gợi mở cho em', `Hãy hỏi em một câu gợi mở về bài “${lesson.title}” và chờ em trả lời. Chưa đưa đáp án ngay.`],
        ['Ôn lại bài', `Hãy giúp em ôn lại các ý chính của bài “${lesson.title}” dựa vào nguồn SGK được cung cấp.`],
      ].map(([label, content]) => <button key={label} type="button" disabled={disabled || !lesson.section_count} onClick={() => ask(content)} className="rounded-xl border border-[#D8E5F7] px-3 py-2 font-bold text-[#2465DE] disabled:opacity-50">{label}</button>)}</div>
    </>}
  </section>
}
