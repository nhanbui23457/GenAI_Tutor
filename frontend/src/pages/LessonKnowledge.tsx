import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import LessonTutorChat from '../components/ai/LessonTutorChat'
import { paths } from '../lib/routes'
import { lessonLabel, useLesson } from '../lib/useLesson'
import { useStudyLesson } from '../lib/useStudyLesson'
import { apiUrl } from '../lib/api'
import LessonSections from '../components/LessonSections'
import { hasStoredTutorSession, useTutorSession } from '../lib/useTutorSession'

function LessonKnowledge() {
  const navigate = useNavigate()
  const { lessonId } = useParams<{ lessonId: string }>()
  const [searchParams, setSearchParams] = useSearchParams()
  const { lesson: selectedLesson, loading: lessonLoading, error: lessonError, notFound, retry: retryLesson } = useLesson(lessonId)
  // Nội dung bài học và ảnh bìa được tải từ dữ liệu bài học trong API curriculum.
  const { study, loading: studyLoading } = useStudyLesson(selectedLesson)
  const hasStudy = !!study && (!!study.content_md?.trim() || !!study.cover_image_url)
  const tutor = useTutorSession('lesson', selectedLesson?.id ?? '', selectedLesson?.title ?? 'Bài học', searchParams.get('session_id') ?? undefined)
  const learning = tutor.state?.mode === 'lesson' ? tutor.state.learning : null
  const greeting = lessonLoading
    ? 'Tí Bot đang chuẩn bị bài học…'
    : `Chào em! Hôm nay mình cùng học “${selectedLesson?.title ?? 'bài mới'}” nhé. Em có thể nhập câu hỏi vào khung chat.`
  const can = (action: Parameters<typeof tutor.act>[0]) => {
    const current = tutor.state
    return !!selectedLesson && !!current && current.context.lesson_id === selectedLesson.id && current.can_send && current.allowed_actions.includes(action) && !tutor.busy
  }

  // Câu em tự gõ/nói: chế độ học bài không nhận chữ tự do, nên gửi qua phiên hỏi đáp
  // (free_chat) riêng của bài này, đặt ngữ cảnh theo lớp. Phiên chỉ được tạo khi em gửi câu đầu.
  const qaKey = `lesson-qa:${lessonId ?? ''}`
  const [qaRequested, setQaRequested] = useState(false)
  // Khung gia sư ẩn mặc định; kiến thức chiếm toàn bộ bề ngang.
  const [chatOpen, setChatOpen] = useState(false)
  const [, setQaTick] = useState(0)
  const qaEnabled = !!selectedLesson && (qaRequested || hasStoredTutorSession('free_chat', qaKey))
  const qa = useTutorSession('free_chat', qaKey, `Hỏi đáp: ${selectedLesson?.title ?? 'Bài học'}`, undefined, qaEnabled)
  const pendingQuestion = useRef<{ text: string; resolve: (ok: boolean) => void } | null>(null)

  useEffect(() => {
    const pending = pendingQuestion.current
    const state = qa.state
    if (!pending) return
    if (qa.error) { pendingQuestion.current = null; pending.resolve(false); return }
    if (!state || state.mode !== 'free_chat' || !state.can_send || qa.busy || !selectedLesson) return
    pendingQuestion.current = null
    void (async () => {
      if (!state.context_ready && state.allowed_actions.includes('set_context')) {
        await qa.act('set_context', { context: { grade_level: selectedLesson.grade_level, series_code: selectedLesson.series_code } })
      }
      pending.resolve((await qa.act('chat', { content: pending.text })) === true)
    })()
  }, [qa, selectedLesson])

  function askTutor(text: string) {
    return new Promise<boolean>((resolve) => {
      pendingQuestion.current = { text, resolve }
      setQaRequested(true)
      // Kích effect chạy lại khi phiên đã sẵn sàng từ trước.
      setQaTick((value) => value + 1)
    })
  }

  const chatMessages = useMemo(
    () => [...tutor.messages, ...qa.messages].sort((a, b) => a.created_at.localeCompare(b.created_at)),
    [tutor.messages, qa.messages],
  )

  function readAloud(text: string) {
    if (!('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = 'vi-VN'
    window.speechSynthesis.speak(utterance)
  }

  useEffect(() => {
    if (!tutor.state?.session_id || !selectedLesson) return
    if (searchParams.get('session_id') === tutor.state.session_id) return
    const next = new URLSearchParams(searchParams)
    next.set('session_id', tutor.state.session_id)
    setSearchParams(next, { replace: true })
  }, [searchParams, selectedLesson, setSearchParams, tutor.state?.session_id])

  useEffect(() => {
    const intent = learning?.navigation_intent
    if (intent?.kind === 'start_practice') {
      navigate(paths.practice(intent.lesson_id))
    }
  }, [learning?.navigation_intent, navigate])

  // Xem lý thuyết xong thì sang trang luyện tập. Nếu Tí Bot đang hoạt động thì báo
  // "sẵn sàng" trước (Backend tự chuyển trang qua navigation_intent); nếu không, vẫn chuyển.
  async function goToPractice() {
    if (!selectedLesson) return
    const lessonPath = window.location.pathname
    if (can('ready_for_practice')) await tutor.act('ready_for_practice')
    if (window.location.pathname === lessonPath) navigate(paths.practice(selectedLesson.id))
  }

  const backTo = selectedLesson ? paths.topic(selectedLesson.grade_level, selectedLesson.topic_code, selectedLesson.series_code) : paths.home

  if (notFound) {
    return (
      <div className="mx-auto max-w-xl px-5 py-16 text-center">
        <p className="text-5xl" aria-hidden="true">🔎</p>
        <h1 className="mt-4 text-2xl font-black text-[#193456]">Không tìm thấy bài học</h1>
        <p className="mt-2 text-[#5A7192]">Đường dẫn có thể đã cũ. Em hãy chọn lại bài trong danh sách nhé.</p>
        <Link to={paths.home} className="mt-6 inline-block rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white hover:bg-[#1954C5]">Chọn lớp và bài học</Link>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-[1440px] px-5 pb-8 pt-6 sm:px-8 lg:px-12">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
        <button
          type="button"
          onClick={() => navigate(backTo)}
          className="flex min-h-[56px] items-center gap-3 rounded-2xl border border-[#D8E5F7] bg-white px-5 font-extrabold text-[#2465DE] transition hover:bg-[#EAF2FF]"
        >
          <span className="text-2xl" aria-hidden="true">←</span>
          Quay lại chủ đề
        </button>

        <div className="flex items-center gap-2 text-sm font-extrabold sm:gap-3 sm:text-base">
          <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#2864E8] text-white">1</span>
          <span className="text-[#2465DE]">Xem kiến thức</span>
          <span className="mx-1 text-xl text-[#5A7192]">›</span>
          <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#E4ECF7] text-[#5A7192]">2</span>
          <span className="text-[#5A7192]">Làm bài</span>
        </div>
      </div>

      <header className="mb-5 flex flex-wrap items-center justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-3xl font-black tracking-tight sm:text-[32px]">
            {selectedLesson ? lessonLabel(selectedLesson) : 'Đang tải bài học…'}
          </h1>
        </div>
        <button
          type="button"
          onClick={() => setChatOpen((open) => !open)}
          aria-expanded={chatOpen}
          className={`inline-flex min-h-[52px] shrink-0 items-center gap-2 rounded-2xl px-5 font-extrabold transition focus:outline-none focus:ring-2 focus:ring-[#2465DE] focus:ring-offset-2 ${
            chatOpen
              ? 'border border-[#D8E5F7] bg-white text-[#2465DE] hover:bg-[#EAF2FF]'
              : 'bg-[#2465DE] text-white hover:bg-[#1954C5]'
          }`}
        >
          <span aria-hidden="true">💬</span>
          {chatOpen ? 'Ẩn khung gia sư' : 'Tìm hiểu thêm với gia sư'}
        </button>
      </header>

      {(lessonError || tutor.error || qa.error || tutor.notice) && (
        <section className="mb-5 space-y-2">
          {(lessonError || tutor.error || qa.error) && (
            <div role="alert" className="rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">
              {lessonError || tutor.error || qa.error}
              <button type="button" onClick={() => lessonError ? retryLesson() : tutor.error ? void tutor.retry() : void qa.retry()} className="ml-3 underline">Thử lại</button>
            </div>
          )}
          {tutor.notice && <div role="status" className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800"><p>{tutor.notice}</p><button type="button" onClick={() => void tutor.retry()} className="mt-2 font-bold underline">Tiếp tục</button></div>}
        </section>
      )}

      <div className={`grid grid-cols-1 items-start gap-6 ${chatOpen ? 'lg:grid-cols-[minmax(0,1.6fr)_minmax(360px,1fr)]' : ''}`}>
        {/* Kiến thức của bài học */}
        <section className="min-w-0 rounded-[26px] border border-[#D8E5F7] bg-white p-5 shadow-[0_5px_18px_rgba(30,65,115,0.05)] sm:p-6">
          <p className="mb-4 text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">Kiến thức bài học</p>

          {(lessonLoading || studyLoading) && <div className="h-[220px] animate-pulse rounded-[22px] bg-[#F1F5FC]" aria-busy="true" aria-label="Đang tải nội dung bài học" />}

          {!lessonLoading && !studyLoading && !hasStudy && (
            <div className="flex min-h-[260px] flex-col items-center justify-center rounded-[22px] border border-dashed border-[#D8E5F7] bg-[#F7FAFF] px-6 py-10 text-center">
              <p className="text-5xl" aria-hidden="true">📘</p>
              <p className="mt-4 text-xl font-black text-[#193456]">Nội dung bài học chưa được cập nhật</p>
              <p className="mt-2 max-w-md font-semibold text-[#5A7192]">Nội dung sẽ xuất hiện tại đây khi được cập nhật.</p>
            </div>
          )}

          {study && hasStudy && (
            <div className="space-y-5">
              {study.cover_image_url && (
                <img src={apiUrl(study.cover_image_url)} alt={`Ảnh bìa: ${study.title}`} className="max-h-[320px] w-full rounded-[22px] object-cover" />
              )}
              {study.content_md?.trim() && <LessonSections content={study.content_md} />}

            </div>
          )}
        </section>

        {chatOpen && <LessonTutorChat
          messages={chatMessages}
          busy={tutor.busy || qa.busy}
          greeting={greeting}
          quickReplies={[]}
          onReadAloud={readAloud}
          onSend={askTutor}
          canSend={!!selectedLesson}
        />}
      </div>

      <footer className="mt-5 flex flex-col items-stretch justify-between gap-4 sm:flex-row sm:items-center">
        <p className="flex items-center gap-2.5 font-bold text-[#5A7192]">
          <span className="text-2xl text-[#B96A00]">✧</span>
          Em cứ học theo nhịp của mình nhé!
        </p>

        <div className="flex flex-col gap-3 sm:flex-row">
          <button
            type="button"
            onClick={() => {
              window.scrollTo({ top: 0, behavior: 'smooth' })
            }}
            className="flex min-h-[58px] items-center justify-center gap-3 rounded-2xl border border-[#D8E5F7] bg-white px-5 font-extrabold text-[#2465DE] transition hover:bg-[#EAF2FF]"
          >
            <span className="text-2xl">↻</span>
            Em muốn xem lại
          </button>

          <button
            type="button"
            onClick={() => void goToPractice()}
            disabled={!selectedLesson || tutor.busy}
            className="flex min-h-[58px] items-center justify-center gap-3 rounded-2xl bg-[#2864E8] px-6 font-extrabold text-white transition hover:bg-[#1D50C4] disabled:opacity-50"
          >
            <span className="text-2xl">→</span>
            {tutor.busy ? 'Đang chờ Tí Bot…' : 'Em sẵn sàng làm bài'}
          </button>
        </div>
      </footer>
    </div>
  )
}
export default LessonKnowledge
