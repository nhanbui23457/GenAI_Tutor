import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import LessonTutorChat, { type QuickReply } from '../components/ai/LessonTutorChat'
import { paths } from '../lib/routes'
import { lessonLabel, useLesson } from '../lib/useLesson'
import { hasStoredTutorSession, useTutorSession } from '../lib/useTutorSession'

function ComputerIllustration() {
  return (
    <svg
      viewBox="0 0 360 190"
      className="h-full w-full max-w-[360px]"
      role="img"
      aria-label="Máy tính để bàn gồm màn hình, thân máy, bàn phím và chuột"
      fill="none"
    >
      <ellipse cx="180" cy="169" rx="158" ry="7" fill="#D3E2F7" />

      {/* Màn hình */}
      <rect x="52" y="12" width="198" height="119" rx="12" fill="#2465DE" />
      <rect x="62" y="22" width="178" height="99" rx="7" fill="#8CCBFF" />
      <circle cx="211" cy="46" r="12" fill="#FFC957" />
      <path d="M75 105 112 58 150 105H75Z" fill="#F7FBFF" />
      <path d="m128 105 31-31 44 31h-75Z" fill="#EAF4FF" />
      <path d="M150 132v19m-24 0h48" stroke="#2465DE" strokeWidth="10" strokeLinecap="round" />

      {/* Thân máy */}
      <rect x="266" y="35" width="61" height="121" rx="12" fill="#173D68" />
      <rect x="278" y="49" width="37" height="6" rx="3" fill="#8CCBFF" />
      <circle cx="296" cy="128" r="6" fill="#FFC957" />

      {/* Bàn phím */}
      <rect x="50" y="158" width="180" height="23" rx="9" fill="white" stroke="#2465DE" strokeWidth="2.5" />
      {Array.from({ length: 11 }, (_, i) => (
        <rect key={i} x={60 + i * 14} y="165" width="9" height="5" rx="2" fill={i === 9 ? '#FFC957' : '#8CCBFF'} />
      ))}

      {/* Chuột */}
      <rect x="248" y="151" width="36" height="31" rx="14" fill="#FFC957" stroke="#B56A00" strokeWidth="2" />
      <path d="M266 154v10" stroke="#B56A00" strokeWidth="2.5" strokeLinecap="round" />
    </svg>
  )
}

function PartIcon({ type }: { type: 'monitor' | 'tower' | 'keyboard' | 'mouse' }) {
  if (type === 'monitor') {
    return (
      <svg viewBox="0 0 32 32" className="h-8 w-8" fill="none">
        <rect x="3.5" y="5" width="25" height="18" rx="2.5" stroke="currentColor" strokeWidth="2" />
        <path d="M16 23v5m-6 0h12" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
      </svg>
    )
  }

  if (type === 'tower') {
    return (
      <svg viewBox="0 0 32 32" className="h-8 w-8" fill="none">
        <rect x="7" y="3.5" width="18" height="25" rx="3" stroke="currentColor" strokeWidth="2" />
        <path d="M12 9h8m-8 5h8" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
        <circle cx="16" cy="23" r="1.5" fill="currentColor" />
      </svg>
    )
  }

  if (type === 'keyboard') {
    return (
      <svg viewBox="0 0 32 32" className="h-8 w-8" fill="none">
        <rect x="2.5" y="7" width="27" height="18" rx="3" stroke="currentColor" strokeWidth="2" />
        {Array.from({ length: 3 }, (_, r) =>
          Array.from({ length: 5 }, (_, c) => (
            <rect key={`${r}-${c}`} x={6 + c * 4.5} y={11 + r * 4} width="2.5" height="2" rx=".5" fill="currentColor" />
          )),
        )}
      </svg>
    )
  }

  return (
    <svg viewBox="0 0 32 32" className="h-8 w-8" fill="none">
      <rect x="7" y="3" width="18" height="26" rx="9" stroke="currentColor" strokeWidth="2" />
      <path d="M16 6v6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

/** Bài "Các thành phần của máy tính" (lớp 3, Cánh Diều). */
const COMPUTER_PARTS_LESSONS = new Set(['3:CD:A1-B1'])

const parts = [
  {
    name: 'Màn hình',
    description: 'Hiển thị chữ và hình ảnh.',
    type: 'monitor' as const,
    color: 'bg-[#EAF2FF] text-[#2465DE]',
  },
  {
    name: 'Thân máy',
    description: 'Chứa các bộ phận xử lí thông tin.',
    type: 'tower' as const,
    color: 'bg-[#F0ECFC] text-[#8057D8]',
  },
  {
    name: 'Bàn phím',
    description: 'Giúp em nhập chữ, số và kí hiệu.',
    type: 'keyboard' as const,
    color: 'bg-[#FFF5DC] text-[#B56A00]',
  },
  {
    name: 'Chuột',
    description: 'Giúp em di chuyển con trỏ và chọn.',
    type: 'mouse' as const,
    color: 'bg-[#E7F5ED] text-[#218257]',
  },
]

function LessonKnowledge() {
  const navigate = useNavigate()
  const { lessonId } = useParams<{ lessonId: string }>()
  const [searchParams, setSearchParams] = useSearchParams()
  const { lesson: selectedLesson, loading: lessonLoading, error: lessonError, notFound, retry: retryLesson } = useLesson(lessonId)
  // Giao diện minh họa 4 bộ phận máy tính chỉ dành cho đúng bài này (theo lớp / bộ sách / mã bài),
  // không đoán theo tên bài để bài khác có chữ "máy tính" không bị hiện nhầm.
  const isComputerParts = !!selectedLesson && COMPUTER_PARTS_LESSONS.has(`${selectedLesson.grade_level}:${selectedLesson.series_code}:${selectedLesson.code}`)
  const tutor = useTutorSession('lesson', selectedLesson?.id ?? '', selectedLesson?.title ?? 'Bài học', searchParams.get('session_id') ?? undefined)
  const learning = tutor.state?.mode === 'lesson' ? tutor.state.learning : null
  const hintLevel = learning?.hint_level ?? 0
  const greeting = lessonLoading
    ? 'Tí Bot đang chuẩn bị bài học…'
    : `Chào em! Hôm nay mình cùng học “${selectedLesson?.title ?? 'bài mới'}” nhé. Em chọn một câu bên dưới để bắt đầu trò chuyện với Tí Bot!`
  const can = (action: Parameters<typeof tutor.act>[0]) => {
    const current = tutor.state
    return !!selectedLesson && !!current && current.context.lesson_id === selectedLesson.id && current.can_send && current.allowed_actions.includes(action) && !tutor.busy
  }

  // Gợi ý theo từng bậc: quan sát → nghĩ thử → gợi mở (Backend chỉ mở bậc kế tiếp).
  const hintStep = (['observe', 'reflect', 'deepen'] as const)[Math.min(hintLevel, 2)]
  const quickReplies: QuickReply[] = [
    { key: 'hint', icon: '👀', label: ['Gợi ý cho em quan sát', 'Cho em nghĩ thử', 'Gợi mở thêm nhé'][Math.min(hintLevel, 2)], disabled: hintLevel >= 3 || !can(hintStep), onSelect: () => tutor.act(hintStep) },
    { key: 'explain', icon: '💡', label: isComputerParts ? 'Thiết bị ra là gì?' : 'Giải thích cho em', disabled: !can('explain_concept'), onSelect: () => tutor.act('explain_concept') },
    { key: 'example', icon: '✨', label: 'Cho em ví dụ nhé', disabled: !can('give_example'), onSelect: () => tutor.act('give_example') },
    ...(learning?.last_hint_message_id
      ? [{ key: 'rephrase', icon: '🔁', label: 'Nói cách khác giúp em', disabled: !can('rephrase'), onSelect: () => tutor.act('rephrase', { source_message_id: learning.last_hint_message_id! }) }]
      : []),
    { key: 'recap', icon: '📝', label: 'Tóm tắt bài học', disabled: !can('recap'), onSelect: () => tutor.act('recap') },
  ]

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
          <p className="mt-1 text-base font-semibold text-[#5A7192] sm:text-[18px]">
            {isComputerParts ? 'Cùng nhận biết 4 bộ phận quen thuộc trước khi làm bài nhé!' : 'Cùng Tí Bot tìm hiểu bài học trước khi làm bài nhé!'}
          </p>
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

          {lessonLoading && <div className="h-[220px] animate-pulse rounded-[22px] bg-[#F1F5FC]" aria-busy="true" aria-label="Đang tải nội dung bài học" />}

          {!lessonLoading && !isComputerParts && (
            <div className="flex min-h-[260px] flex-col items-center justify-center rounded-[22px] border border-dashed border-[#D8E5F7] bg-[#F7FAFF] px-6 py-10 text-center">
              <p className="text-5xl" aria-hidden="true">📘</p>
              <p className="mt-4 text-xl font-black text-[#193456]">Nội dung bài học chưa được cập nhật</p>
              <p className="mt-2 max-w-md font-semibold text-[#5A7192]">Em có thể bấm “Tìm hiểu thêm với gia sư” để cùng Tí Bot tìm hiểu bài này nhé.</p>
            </div>
          )}

          {!lessonLoading && isComputerParts && <>
          <div className="flex flex-col items-center gap-3 rounded-[22px] bg-[#EAF2FF] p-4 sm:flex-row sm:justify-around sm:px-6">
            <div className="flex h-[150px] w-full items-center justify-center sm:h-[165px] sm:w-[52%]">
              <ComputerIllustration />
            </div>
            <div className="max-w-[340px] py-2">
              <h3 className="text-[22px] font-black text-[#2465DE] sm:text-2xl">
                Máy tính để bàn
              </h3>
              <p className="mt-3 text-lg font-semibold leading-7">
                Giúp em học tập, vẽ tranh và khám phá.
              </p>
            </div>
          </div>

          <div className={`mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 ${chatOpen ? '' : 'xl:grid-cols-4'}`}>
            {parts.map((part) => (
              <div
                key={part.name}
                className={`flex min-h-[92px] items-center gap-3 rounded-2xl p-3 sm:p-4 ${part.color}`}
              >
                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-white">
                  <PartIcon type={part.type} />
                </div>
                <div>
                  <h3 className="text-lg font-black text-[#193456] sm:text-xl">
                    {part.name}
                  </h3>
                  <p className="mt-0.5 text-sm font-semibold leading-5 text-[#5A7192] sm:text-base">
                    {part.description}
                  </p>
                </div>
              </div>
            ))}
          </div>
          </>}
        </section>

        {chatOpen && <LessonTutorChat
          messages={chatMessages}
          busy={tutor.busy || qa.busy}
          greeting={greeting}
          quickReplies={quickReplies}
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
