
import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { api, errorMessage, type LessonCatalogItem } from '../lib/api'
import { useTutorSession } from '../lib/useTutorSession'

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

function RobotIcon() {
  return (
    <div className="relative flex h-16 w-16 shrink-0 items-center justify-center">
      <span className="absolute left-0 top-5 h-7 w-2 rounded-full bg-[#83C9FF]" />
      <span className="absolute right-0 top-5 h-7 w-2 rounded-full bg-[#83C9FF]" />
      <div className="flex h-12 w-14 items-center justify-center rounded-2xl border-[4px] border-[#2465DE] bg-white">
        <div className="flex h-8 w-10 items-center justify-center gap-2 rounded-xl bg-[#2465DE]">
          <span className="h-2 w-2 rounded-full bg-white" />
          <span className="h-2 w-2 rounded-full bg-white" />
        </div>
      </div>
      <span className="absolute top-0 h-2.5 w-2.5 rounded-full bg-[#FFC957]" />
      <span className="absolute bottom-0 h-2 w-5 rounded-full bg-[#83C9FF]" />
    </div>
  )
}

function LessonKnowledge() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const [catalog, setCatalog] = useState<LessonCatalogItem[]>([])
  const [selectedLessonId, setSelectedLessonId] = useState(searchParams.get('lesson_id') ?? '')
  const [catalogBusy, setCatalogBusy] = useState(true)
  const [catalogError, setCatalogError] = useState('')
  const [catalogAttempt, setCatalogAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    api.lessons(3, undefined, controller.signal).then((items) => {
      if (controller.signal.aborted) return
      const matches = items.filter((lesson) => /bộ phận|máy tính/i.test(`${lesson.title} ${lesson.topic_title}`))
      setCatalog(matches)
      const requested = searchParams.get('lesson_id')
      if (requested && matches.some((lesson) => lesson.id === requested)) setSelectedLessonId(requested)
      else if (matches.length === 1) setSelectedLessonId(matches[0].id)
    }).catch((cause) => {
      if (!controller.signal.aborted) setCatalogError(errorMessage(cause))
    }).finally(() => {
      if (!controller.signal.aborted) setCatalogBusy(false)
    })
    return () => controller.abort()
  }, [catalogAttempt, searchParams])
  const selectedLesson = useMemo(() => catalog.find((lesson) => lesson.id === selectedLessonId), [catalog, selectedLessonId])
  const tutor = useTutorSession('lesson', selectedLesson?.id ?? '', selectedLesson?.title ?? 'Các bộ phận của máy tính', searchParams.get('session_id') ?? undefined)
  const learning = tutor.state?.mode === 'lesson' ? tutor.state.learning : null
  const hintLevel = learning?.hint_level ?? 0
  const botReply = [...tutor.messages].reverse().find((message) => message.role === 'assistant')
  const botMessage = botReply?.content
    ?? 'Hãy chọn bài học trong danh mục Backend để bắt đầu cùng Tí Bot nhé!'
  const can = (action: Parameters<typeof tutor.act>[0]) => {
    const current = tutor.state
    return !!selectedLesson && !!current && current.context.lesson_id === selectedLesson.id && current.can_send && current.allowed_actions.includes(action) && !tutor.busy
  }

  useEffect(() => {
    if (!tutor.state?.session_id || !selectedLesson) return
    if (searchParams.get('session_id') === tutor.state.session_id && searchParams.get('lesson_id') === selectedLesson.id) return
    const next = new URLSearchParams(searchParams)
    next.set('lesson_id', selectedLesson.id)
    next.set('session_id', tutor.state.session_id)
    setSearchParams(next, { replace: true })
  }, [searchParams, selectedLesson, setSearchParams, tutor.state?.session_id])

  useEffect(() => {
    const intent = learning?.navigation_intent
    if (intent?.kind === 'start_practice') {
      navigate(`/lessons/computer-parts/exercises?lesson_id=${encodeURIComponent(intent.lesson_id)}`)
    }
  }, [learning?.navigation_intent, navigate])

  return (
    <div className="mx-auto max-w-[1440px] px-5 pb-8 pt-6 sm:px-8 lg:px-12">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
        <button
          type="button"
          onClick={() => navigate('/')}
          className="flex min-h-[56px] items-center gap-3 rounded-2xl border border-[#D8E5F7] bg-white px-5 font-extrabold text-[#2465DE] transition hover:bg-[#EAF2FF]"
        >
          <span className="text-2xl" aria-hidden="true">←</span>
          Bài học của em
        </button>

        <div className="flex items-center gap-2 text-sm font-extrabold sm:gap-3 sm:text-base">
          <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#2864E8] text-white">1</span>
          <span className="text-[#2465DE]">Xem kiến thức</span>
          <span className="mx-1 text-xl text-[#5A7192]">›</span>
          <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#E4ECF7] text-[#5A7192]">2</span>
          <span className="text-[#5A7192]">Làm bài</span>
        </div>
      </div>

      <header className="mb-5">
        <h1 className="text-3xl font-black tracking-tight sm:text-[32px]">
          Các bộ phận của máy tính
        </h1>
        <p className="mt-1 text-base font-semibold text-[#5A7192] sm:text-[18px]">
          Cùng nhận biết 4 bộ phận quen thuộc trước khi làm bài nhé!
        </p>
      </header>

      <section className="mb-5 rounded-2xl border border-[#D8E5F7] bg-white p-4">
        <label htmlFor="backend-lesson" className="block text-sm font-bold text-[#193456]">Bài học trong danh mục Backend (lớp 3)</label>
        <select id="backend-lesson" value={selectedLessonId} onChange={(event) => {
          const lessonId = event.target.value
          setSelectedLessonId(lessonId)
          const next = new URLSearchParams(searchParams)
          if (lessonId) next.set('lesson_id', lessonId)
          else next.delete('lesson_id')
          next.delete('session_id')
          setSearchParams(next, { replace: true })
        }} disabled={catalogBusy || tutor.busy}
          className="mt-2 w-full rounded-xl border border-[#D8E5F7] bg-white px-3 py-3 text-sm font-semibold text-[#193456] disabled:opacity-60">
          <option value="">{catalogBusy ? 'Đang tải danh mục…' : 'Chọn bài học Tin học tương ứng'}</option>
          {catalog.map((lesson) => <option key={lesson.id} value={lesson.id}>{lesson.title} · {lesson.series_name}</option>)}
        </select>
        <p className="mt-2 text-xs text-[#5A7192]">Backend sẽ kiểm tra UUID, môn Tin học và phạm vi lớp trước khi tạo phiên.</p>
        {(catalogError || tutor.error) && <p role="alert" className="mt-3 rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">{catalogError || tutor.error}</p>}
        {tutor.notice && <div role="status" className="mt-3 rounded-xl bg-amber-50 p-3 text-sm text-amber-800"><p>{tutor.notice}</p><button type="button" onClick={() => void tutor.retry()} className="mt-2 font-bold underline">Tiếp tục</button></div>}
        {(catalogError || tutor.error) && <button type="button" onClick={() => catalogError ? setCatalogAttempt((attempt) => attempt + 1) : void tutor.retry()} className="mt-2 font-bold text-[#2465DE]">Thử lại</button>}
      </section>

      <div className="grid grid-cols-1 items-stretch gap-6 lg:grid-cols-[minmax(0,1.85fr)_minmax(350px,1fr)]">
        <section className="rounded-[26px] border border-[#D8E5F7] bg-white p-5 shadow-[0_5px_18px_rgba(30,65,115,0.05)] sm:p-6">
          <div className="mb-4 flex items-center justify-between gap-3">
            <h2 className="text-xl font-black sm:text-2xl">Em cùng khám phá</h2>
            <button
              type="button"
              onClick={() => { if ('speechSynthesis' in window) window.speechSynthesis.speak(new SpeechSynthesisUtterance(botMessage)) }}
              className="flex min-h-[52px] items-center gap-2 rounded-2xl border border-[#D8E5F7] px-4 font-extrabold text-[#2465DE] transition hover:bg-[#EAF2FF]"
            >
              <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none">
                <path d="M11 5 6 9H3v6h3l5 4V5Zm4 4a4 4 0 0 1 0 6m3-9a8 8 0 0 1 0 12" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              Đọc to
            </button>
          </div>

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

          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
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
        </section>

        <aside className="flex flex-col rounded-[26px] border border-[#D8E5F7] bg-white p-5 shadow-[0_5px_18px_rgba(30,65,115,0.05)] sm:p-6">
          <div className="flex items-center gap-3">
            <RobotIcon />
            <div>
              <h2 className="text-xl font-black sm:text-2xl">Tí Bot đồng hành</h2>
              <p className="mt-1 flex items-center gap-2 font-bold text-[#218257]">
                <span className="h-2 w-2 rounded-full bg-[#218257]" />
                Cùng em học từng bước
              </p>
            </div>
          </div>

          <div className="mt-4 rounded-[22px] bg-[#EAF2FF] p-4">
            {botReply?.is_demo && <p className="mb-1 text-xs font-extrabold text-amber-800">Phản hồi thử nghiệm</p>}
            <p aria-live="polite" className="text-lg font-extrabold leading-7">{botMessage}</p>
            <p className="mt-2 text-base font-semibold leading-6 text-[#5A7192]">
              Em muốn tìm hiểu điều gì? Bấm một gợi ý bên dưới nào.
            </p>
          </div>

          <div className="mt-4">
            <h3 className="mb-3 flex items-center gap-2 font-black text-[#B96A00]">
              <svg viewBox="0 0 24 24" fill="none" className="h-6 w-6">
                <path d="M9 18h6m-5 4h4m-2-20a7 7 0 0 0-4 12.7c.6.4 1 1 1 1.8h6c0-.8.4-1.4 1-1.8A7 7 0 0 0 12 2Z" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              Tí Bot gợi ý từng bước
            </h3>

            <div className="grid grid-cols-3 gap-2">
              {([
                ['Quan sát', 'observe', 1],
                ['Nghĩ thử', 'reflect', 2],
                ['Gợi mở', 'deepen', 3],
              ] as const).map(([label, action, level]) => {
                const active = hintLevel >= level

                return (
                  <button
                    key={label}
                    type="button"
                    onClick={() => void tutor.act(action)}
                    disabled={!can(action)}
                    className={`flex min-h-12 items-center justify-center gap-1.5 rounded-xl px-2 text-sm font-extrabold transition disabled:cursor-not-allowed disabled:opacity-50 sm:text-base ${
                      active
                        ? 'bg-[#FFF3D5] text-[#B96A00]'
                        : 'bg-[#F1F5FC] text-[#5A7192] hover:bg-[#EAF2FF]'
                    }`}
                  >
                    <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full ${active ? 'bg-[#FFC957] text-[#8A4B00]' : 'bg-[#E1EAF7]'}`}>
                      {level}
                    </span>
                    {label}
                  </button>
                )
              })}
            </div>
          </div>

          <div className="mt-4 grid gap-2.5">
            <button
              type="button"
              onClick={() => void tutor.act('explain_concept')}
              disabled={!can('explain_concept')}
              className="flex min-h-[58px] items-center justify-center gap-3 rounded-2xl bg-[#FFF5DC] px-3 font-extrabold text-[#B96A00] transition hover:bg-[#FFECC0] disabled:opacity-50"
            >
              <span className="text-xl">ⓘ</span>
              Thiết bị ra là gì?
            </button>

            <button
              type="button"
              onClick={() => void tutor.act('give_example')}
              disabled={!can('give_example')}
              className="flex min-h-[58px] items-center justify-center gap-3 rounded-2xl bg-[#FFF5DC] px-3 font-extrabold text-[#B96A00] transition hover:bg-[#FFECC0] disabled:opacity-50"
            >
              <span className="text-xl">✧</span>
              Cho em ví dụ nhé
            </button>
            {learning?.last_hint_message_id && can('rephrase') && <button type="button" onClick={() => void tutor.act('rephrase', { source_message_id: learning.last_hint_message_id! })} className="flex min-h-[52px] items-center justify-center rounded-2xl border border-[#D8E5F7] px-3 font-bold text-[#2465DE]">Nói cách khác</button>}
            {can('recap') && <button type="button" onClick={() => void tutor.act('recap')} className="flex min-h-[52px] items-center justify-center rounded-2xl border border-[#D8E5F7] px-3 font-bold text-[#2465DE]">Tóm tắt bài học</button>}
          </div>
        </aside>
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
            onClick={() => void tutor.act('ready_for_practice')}
            disabled={!can('ready_for_practice')}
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
