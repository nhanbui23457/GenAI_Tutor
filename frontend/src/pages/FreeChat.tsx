import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import MarkdownMessage from '../components/ai/MarkdownMessage'
import { useTutorSession } from '../lib/useTutorSession'

export default function FreeChat({ onBack }: { onBack: () => void }) {
  const [searchParams, setSearchParams] = useSearchParams()
  const [sessionKey, setSessionKey] = useState(() => searchParams.get('chat_key') ?? 'active')
  const [ignoreUrlSession, setIgnoreUrlSession] = useState(false)
  const [input, setInput] = useState('')
  const [grade, setGrade] = useState(3)
  const [series, setSeries] = useState('')
  const historyRef = useRef<HTMLDivElement>(null)
  const previousSessionId = useRef<string | null>(null)
  const resumeId = ignoreUrlSession ? undefined : searchParams.get('session_id') ?? undefined
  const tutor = useTutorSession('free_chat', sessionKey, 'Gia sư AI', resumeId)
  const lastMessageId = tutor.messages.at(-1)?.id

  useEffect(() => {
    if (tutor.state?.mode !== 'free_chat') return
    if (ignoreUrlSession) {
      if (tutor.state.session_id === previousSessionId.current) return
    }
    if (searchParams.get('session_id') === tutor.state.session_id && searchParams.get('chat_key') === sessionKey) {
      return
    }
    const next = new URLSearchParams(searchParams)
    next.set('session_id', tutor.state.session_id)
    next.set('chat_key', sessionKey)
    setSearchParams(next, { replace: true })
  }, [ignoreUrlSession, searchParams, sessionKey, setSearchParams, tutor.state])

  useEffect(() => {
    if (historyRef.current) historyRef.current.scrollTop = historyRef.current.scrollHeight
  }, [lastMessageId])

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const content = input.trim()
    if (!content || !tutor.state?.can_send || !tutor.state.allowed_actions.includes('chat')) return
    void tutor.act('chat', { content }).then((accepted) => {
      if (accepted) setInput((current) => current === content ? '' : current)
    })
  }

  const setContext = () => {
    if (!tutor.state?.can_send || !tutor.state.allowed_actions.includes('set_context')) return
    void tutor.act('set_context', { context: { grade_level: grade, ...(series ? { series_code: series } : {}) } })
  }

  function newSession() {
    const next = new URLSearchParams(searchParams)
    next.delete('session_id')
    const newKey = crypto.randomUUID()
    next.set('chat_key', newKey)
    setSearchParams(next, { replace: true })
    previousSessionId.current = tutor.state?.session_id ?? null
    setIgnoreUrlSession(true)
    setSessionKey(newKey)
    setInput('')
  }

  return (
    <main className="w-full px-4 py-6 sm:px-7 lg:px-10 xl:px-12">
      <header className="mx-auto mb-5 flex max-w-5xl flex-wrap items-center justify-between gap-3">
        <div><p className="font-bold text-[#2465DE]">BẠN ĐỒNG HÀNH HỌC TẬP</p><h1 className="mt-1 text-3xl font-black text-[#193456]">Gia sư AI</h1><p className="mt-1 text-sm text-[#5A7192]">Tin nhắn và ngữ cảnh được lưu bởi Backend.</p></div>
        <div className="flex gap-2"><button onClick={onBack} className="rounded-xl border border-[#D8E5F7] px-4 py-2 font-bold text-[#2465DE]">Quay lại chat</button><button onClick={newSession} disabled={tutor.busy} className="rounded-xl bg-[#2465DE] px-4 py-2 font-bold text-white disabled:opacity-50">Phiên mới</button></div>
      </header>
      {tutor.error && <div role="alert" className="mx-auto mb-3 max-w-5xl rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">{tutor.error}<button onClick={() => void tutor.retry()} className="ml-3 underline">Thử lại</button></div>}
      {tutor.notice && <div role="status" className="mx-auto mb-3 max-w-5xl rounded-xl bg-amber-50 p-3 text-sm text-amber-800">{tutor.notice}<button onClick={() => void tutor.retry()} className="ml-3 font-bold underline">Tiếp tục</button></div>}

      <section className="mx-auto mb-4 flex max-w-5xl flex-wrap items-end gap-3 rounded-2xl border border-[#D8E5F7] bg-white p-4">
        <label className="text-sm font-bold text-[#193456]">Lớp<select value={grade} onChange={(event) => setGrade(Number(event.target.value))} className="mt-1 block rounded-xl border border-[#D8E5F7] p-2">{[3, 4, 5].map((value) => <option key={value} value={value}>Lớp {value}</option>)}</select></label>
        <label className="text-sm font-bold text-[#193456]">Bộ sách<select value={series} onChange={(event) => setSeries(event.target.value)} className="mt-1 block rounded-xl border border-[#D8E5F7] p-2"><option value="">Chưa chọn</option><option value="CD">Cánh Diều</option><option value="CTST">Chân trời sáng tạo</option><option value="KNTT">Kết nối tri thức</option></select></label>
        <button type="button" onClick={setContext} disabled={tutor.busy || !tutor.state?.can_send || !tutor.state.allowed_actions.includes('set_context')} className="rounded-xl border border-[#D8E5F7] px-4 py-2 font-bold text-[#2465DE] disabled:opacity-50">Cập nhật ngữ cảnh</button>
        <p className="text-xs text-[#5A7192]">Ngữ cảnh hiện tại: {tutor.state?.context.grade_level ? `lớp ${tutor.state.context.grade_level} · ${tutor.state.context.series_code ?? 'chưa chọn bộ sách'}` : 'chưa đặt'}</p>
      </section>

      <section className="mx-auto flex h-[min(680px,75vh)] min-h-[500px] w-full max-w-5xl flex-col overflow-hidden rounded-3xl border border-[#D8E5F7] bg-white shadow-sm">
        <div className="flex items-center gap-3 border-b border-[#E7EEF8] bg-[#F8FAFF] p-4 sm:p-5"><div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EAF2FF] text-3xl">🤖</div><div><h2 className="font-black text-[#193456]">Tí Bot</h2><p className="text-sm font-medium text-[#24734B]">Gia sư Tin học · {tutor.state?.context_ready ? 'Đã có ngữ cảnh' : 'Có thể chọn ngữ cảnh'}</p></div></div>
        <div ref={historyRef} aria-label="Lịch sử trò chuyện" aria-busy={tutor.busy} className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
          {tutor.busy && <p role="status" className="text-sm text-[#5A7192]">Đang xử lý…</p>}
          {!tutor.busy && tutor.messages.length === 0 && <p className="text-sm text-[#5A7192]">Hãy gửi câu hỏi để bắt đầu trò chuyện.</p>}
          {tutor.messages.map((message) => <div key={message.id} className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}><div className={`max-w-[88%] break-words whitespace-pre-wrap rounded-2xl px-4 py-3 leading-7 sm:max-w-[75%] ${message.role === 'user' ? 'rounded-br-md bg-[#2465DE] text-white' : 'rounded-bl-md bg-[#F0F5FD] text-[#193456]'}`}>{message.role === 'assistant' ? <MarkdownMessage content={message.content} /> : message.content}</div></div>)}
        </div>
        <form onSubmit={submit} className="flex items-center gap-2 border-t border-[#E7EEF8] p-4 sm:p-5"><input value={input} onChange={(event) => setInput(event.target.value)} disabled={tutor.busy || !tutor.state?.can_send || !tutor.state.allowed_actions.includes('chat')} maxLength={4000} placeholder="Nhập câu hỏi của em…" aria-label="Tin nhắn gửi gia sư" className="min-w-0 flex-1 rounded-xl border border-[#D8E5F7] px-4 py-3 outline-none focus:border-[#2465DE] focus:ring-2 focus:ring-[#2465DE]/20" /><button type="submit" disabled={!input.trim() || tutor.busy || !tutor.state?.can_send || !tutor.state.allowed_actions.includes('chat')} className="rounded-xl bg-[#2465DE] px-4 py-3 font-bold text-white disabled:cursor-not-allowed disabled:opacity-50">Gửi</button></form>
      </section>
    </main>
  )
}
