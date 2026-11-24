import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import MarkdownMessage from '../components/ai/MarkdownMessage'
import { api, errorMessage, type StudyDetail } from '../lib/api'

export default function CurriculumLesson() {
  const { grade = '', series = '', lessonCode = '' } = useParams()
  const navigate = useNavigate()
  const [lesson, setLesson] = useState<StudyDetail | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const documentUrl = lesson?.document_url ? api.studyDocumentUrl(lesson.grade_level, lesson.series_code, lesson.lesson_code) : null
  useEffect(() => {
    const controller = new AbortController()
    setLesson(null)
    setError('')
    api.studyLesson(grade, series, lessonCode, controller.signal).then(setLesson).catch(cause => {
      if (!controller.signal.aborted) setError(errorMessage(cause))
    })
    return () => controller.abort()
  }, [grade, series, lessonCode])

  async function askTutor() {
    if (!lesson || busy) return
    setBusy(true)
    setError('')
    try {
      const state = await api.createTutorSession({ mode: 'free_chat', title: lesson.title,
        tutor_config: { contract_version: 'week6.v1', client_session_id: crypto.randomUUID(),
          context: { grade_level: lesson.grade_level, series_code: lesson.series_code, lesson_code: lesson.lesson_code } } })
      navigate(`/ai-tutor?session_id=${state.session_id}&chat_key=${state.session_id}`)
    } catch (cause) { setError(errorMessage(cause)) }
    finally { setBusy(false) }
  }

  return <main className="mx-auto max-w-5xl px-5 py-8">
    <Link to={`/lessons/${grade}?series=${series}`} className="font-bold text-[#2465DE]">← Các bài học lớp {grade}</Link>
    {error && <p role="alert" className="mt-5 rounded-xl bg-red-50 p-4 text-red-800">{error}</p>}
    {!lesson && !error && <p role="status" className="mt-5">Đang tải bài học…</p>}
    {lesson && <>
      <p className="mt-6 font-bold text-[#2465DE]">Lớp {lesson.grade_level} · {{ CD: 'Cánh Diều', KNTT: 'Kết nối tri thức', CTST: 'Chân trời sáng tạo' }[lesson.series_code]} · Bài {lesson.lesson_code}</p>
      <h1 className="mt-2 text-3xl font-black">{lesson.title}</h1>
      {lesson.workbook_question_count > 0 && <Link to={`/lessons/${grade}/${series}/${lessonCode}/workbook`} className="mt-4 inline-block rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white">Làm bài trong {lesson.workbook_source_kind} ({lesson.workbook_question_count} câu)</Link>}
      {lesson.workbook_source_kind === 'SGK' && <p className="mt-2 text-sm text-[#5A7192]">Bài này dùng hoạt động trong SGK vì tài liệu hiện có chưa có phần VBT tương ứng.</p>}
      {lesson.workbook_question_count > 0 && <p className="mt-2 text-sm text-[#5A7192]">{lesson.workbook_auto_count} câu chấm tự động; các câu còn lại lưu bài làm để đối chiếu. Đây là những câu đã chuyển lên web, chưa phải toàn bộ VBT.</p>}
      <p className="mt-3 text-[#5A7192]">SGK trang {lesson.page_start}–{lesson.page_end}. Đọc nội dung và thực hiện các hoạt động trong bài.</p>
      {documentUrl ? <section className="mt-6 rounded-2xl border border-[#D8E5F7] bg-white p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xl font-bold">Nội dung SGK</h2>
          <a href={documentUrl} target="_blank" rel="noreferrer" className="font-bold text-[#2465DE]">Mở bản đọc toàn màn hình ↗</a>
        </div>
        <div className="space-y-5">{Array.from({ length: (lesson.page_end ?? 0) - (lesson.page_start ?? 0) + 1 }, (_, index) => (lesson.page_start ?? 1) + index).map(number => <figure key={number}>
          <img src={api.studyPageUrl(lesson.grade_level, lesson.series_code, lesson.lesson_code, number)} alt={`SGK ${lesson.title}, trang ${number}`} loading="lazy" className="mx-auto h-auto w-full max-w-[900px] rounded-lg" onError={() => setError('Chưa tải được trang SGK. Em có thể mở bản đọc toàn màn hình hoặc tải lại trang.')} />
          <figcaption className="mt-2 text-center text-sm text-[#5A7192]">Trang {number}</figcaption>
        </figure>)}</div>
      </section> : <p role="alert" className="mt-5 rounded-xl bg-amber-50 p-4 text-amber-900">Tệp SGK của bài này chưa được nạp. Các phần văn bản bên dưới chưa thay thế toàn bộ bài học.</p>}
      <div className="mt-6 space-y-5">{lesson.sections.map(section => <section key={section.id} className="rounded-2xl border border-[#D8E5F7] bg-white p-6">
        <h2 className="mb-4 text-xl font-bold">{section.title}</h2>
        <MarkdownMessage content={section.content} />
        <p className="mt-4 text-xs text-[#5A7192]">Nguồn: {section.source_title}{section.page_start !== null && ` · Trang nguồn ${section.page_start}${section.page_end !== section.page_start ? `–${section.page_end}` : ''}`}</p>
      </section>)}</div>
      {lesson.tutor_provider === 'fake' && <p className="mt-5 rounded-xl bg-amber-50 p-3 text-sm text-amber-900">Tí Bot đang dùng phản hồi giả lập để thử chức năng, chưa trả lời bằng AI thật.</p>}
      {lesson.section_count === 0 && <p className="mt-3 text-sm text-amber-900">Bài này chưa có văn bản kiến thức đã duyệt cho Tí Bot; em vẫn có thể đọc SGK và làm bài tập.</p>}
      <div className="mt-6 flex flex-wrap gap-4">
        <button onClick={() => void askTutor()} disabled={busy} className="rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white disabled:opacity-50">{busy ? 'Đang mở…' : 'Hỏi Tí Bot'}</button>
        {lesson.practice_lesson_id && <Link className="rounded-xl border border-[#2465DE] px-5 py-3 font-bold text-[#2465DE]" to={`/lessons/computer-parts/exercises?lesson_id=${lesson.practice_lesson_id}`}>Luyện tập bài này</Link>}
      </div>
      {!lesson.practice_lesson_id && !lesson.workbook_question_count && <p className="mt-4 text-sm text-[#5A7192]">Bài này chưa có câu hỏi tương tác trên web. Em có thể thực hiện các hoạt động trong SGK.</p>}
    </>}
  </main>
}
