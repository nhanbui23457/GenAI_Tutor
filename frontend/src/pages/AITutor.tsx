import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import MarkdownMessage from '../components/ai/MarkdownMessage'
import { useTutor } from '../lib/useTutor'
import FreeChat from './FreeChat'

const suggestions = [
  'Máy tính gồm những bộ phận nào?',
  'Giải thích Internet là gì?',
  'Làm sao để sử dụng máy tính an toàn?',
  'Hãy đố em một câu hỏi Tin học!',
]

const createdAtFormatter = new Intl.DateTimeFormat('vi-VN', {
  day: '2-digit', month: '2-digit', year: 'numeric',
  hour: '2-digit', minute: '2-digit', hour12: false,
})

const createdAt = (value: string) => createdAtFormatter.format(new Date(value))

function ChatHistory({ onOpenFreeChat }: { onOpenFreeChat: () => void }) {
  const [grade, setGrade] = useState(3)
  const [selectedSeries, setSeries] = useState<'CD' | 'CTST' | 'KNTT'>('CD')
  const series = grade === 3 ? selectedSeries : 'CD'
  const {
    sessions, sessionCursor, active, messages, messageCursor, input, setInput, busy, error,
    notice, canSend, historyReady, createSession, selectSession, refreshHistory, moreSessions,
    olderMessages, renameSession, sendMessage,
  } = useTutor(true, grade, series)
  const [newTitle, setNewTitle] = useState('')
  const [rename, setRename] = useState<{ id: string; title: string } | null>(null)
  const historyRef = useRef<HTMLDivElement>(null)
  const lastMessageId = messages.at(-1)?.id
  useEffect(() => {
    // Appending a reply scrolls down; prepending older messages does not scroll to the bottom.
    if (historyRef.current) historyRef.current.scrollTop = historyRef.current.scrollHeight
  }, [lastMessageId])

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    void sendMessage(input)
  }

  return (
    <main className="w-full px-4 py-6 sm:px-7 lg:px-10 xl:px-12">
      <header className="mb-6">
        <p className="font-bold text-[#2465DE]">BẠN ĐỒNG HÀNH HỌC TẬP</p>
        <h1 className="mt-2 text-3xl font-black text-[#193456] sm:text-4xl">Gia sư AI</h1>
        <p className="mt-2 text-[#5A7192]">
          Trò chuyện và xem lại lịch sử cùng Tí Bot. Phản hồi thử nghiệm được ghi nhãn riêng.
        </p>
        <button type="button" onClick={onOpenFreeChat} className="mt-3 rounded-xl border border-[#D8E5F7] px-4 py-2 text-sm font-bold text-[#2465DE]">Mở giao diện chat</button>
      </header>

      <div className="mx-auto mb-4 flex max-w-5xl flex-wrap items-center gap-3">
        <label className="text-sm font-bold text-[#193456]">Lớp đang học
          <select aria-label="Lớp đang học" value={grade} disabled={busy} onChange={(event) => setGrade(Number(event.target.value))} className="mt-1 block rounded-xl border border-[#D8E5F7] bg-white p-3 disabled:opacity-50">
            {[3, 4, 5].map((value) => <option key={value} value={value}>Lớp {value}</option>)}
          </select>
        </label>
        <label className="text-sm font-bold text-[#193456]">Bộ sách
          <select aria-label="Bộ sách" value={series} disabled={busy} onChange={event => { const value = event.target.value; if (value === 'CD' || value === 'CTST' || value === 'KNTT') setSeries(value) }} className="mt-1 block rounded-xl border border-[#D8E5F7] bg-white p-3 disabled:opacity-50">
            <option value="CD">Cánh Diều</option>{grade === 3 && <><option value="CTST">Chân trời sáng tạo</option><option value="KNTT">Kết nối tri thức</option></>}
          </select>
        </label>
        <label className="w-full min-w-0 text-sm font-bold text-[#193456] sm:w-auto sm:flex-1">
          Phiên học
          <select aria-label="Phiên học" value={active?.id || ''} disabled={busy} onChange={(e) => void selectSession(e.target.value)} className="mt-1 block w-full rounded-xl border border-[#D8E5F7] bg-white p-3 disabled:opacity-50">
            <option value="" disabled>Chọn hoặc tạo phiên học</option>
            {active && !sessions.some((session) => session.id === active.id) && <option value={active.id}>{active.title} · Tạo lúc {createdAt(active.started_at)}</option>}
            {sessions.map((session) => <option key={session.id} value={session.id}>
              {session.title} · Tạo lúc {createdAt(session.started_at)}
            </option>)}
          </select>
        </label>
        <label className="w-full text-sm font-bold text-[#193456] sm:w-56">
          Tên phiên mới (tùy chọn)
          <input value={newTitle} onChange={(e) => setNewTitle(e.target.value)} maxLength={120} disabled={busy} placeholder="Cuộc trò chuyện mới" className="mt-1 block w-full rounded-xl border border-[#D8E5F7] p-3" />
        </label>
        <button type="button" disabled={busy} onClick={async () => { if (await createSession(newTitle || undefined)) setNewTitle('') }} className="rounded-xl bg-[#2465DE] px-4 py-3 font-bold text-white disabled:opacity-50">Phiên mới</button>
        {sessionCursor && <button type="button" disabled={busy} onClick={() => void moreSessions()} className="font-bold text-[#2465DE] disabled:opacity-50">Thêm phiên cũ</button>}
        <button type="button" disabled={busy} onClick={() => void refreshHistory()} className="font-bold text-[#2465DE] disabled:opacity-50">Tải lại lịch sử</button>
        {active && <button type="button" disabled={busy || !historyReady} onClick={() => setRename({ id: active.id, title: active.title })} className="font-bold text-[#2465DE] disabled:opacity-50">Đổi tên</button>}
      </div>
      {rename && rename.id === active?.id && <form onSubmit={async (e) => { e.preventDefault(); if (await renameSession(rename.title)) setRename(null) }} className="mx-auto mb-4 flex max-w-5xl flex-wrap items-end gap-3">
        <label className="min-w-0 flex-1 text-sm font-bold text-[#193456]">Tên cuộc trò chuyện
          <input autoFocus required maxLength={120} disabled={busy} value={rename.title} onChange={(e) => setRename({ ...rename, title: e.target.value })} className="mt-1 block w-full rounded-xl border border-[#D8E5F7] p-3" />
        </label>
        <button type="submit" disabled={busy || !rename.title.trim()} className="rounded-xl bg-[#2465DE] px-4 py-3 font-bold text-white disabled:opacity-50">Lưu tên</button>
        <button type="button" disabled={busy} onClick={() => setRename(null)} className="px-3 py-3 font-bold text-[#5A7192]">Hủy</button>
      </form>}
      {error && <p role="alert" className="mx-auto mb-3 max-w-5xl rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">{error}</p>}
      {notice && <p role="status" className="mx-auto mb-3 max-w-5xl rounded-xl bg-[#EAF2FF] p-3 text-sm">{notice}</p>}
      <section className="mx-auto flex h-[min(680px,75vh)] min-h-[500px] w-full max-w-5xl flex-col overflow-hidden rounded-3xl border border-[#D8E5F7] bg-white shadow-sm">
        <div className="flex items-center gap-3 border-b border-[#E7EEF8] bg-[#F8FAFF] p-4 sm:p-5">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EAF2FF] text-3xl">
            🤖
          </div>
          <div>
            <h2 className="font-black text-[#193456]">Tí Bot</h2>
            <p className="text-sm font-medium text-[#24734B]">Gia sư Tin học · Tuần 6</p>
            {active && <p className="text-xs text-[#5A7192]">Tạo lúc <time aria-label="Ngày giờ tạo cuộc trò chuyện" dateTime={active.started_at}>{createdAt(active.started_at)}</time></p>}
          </div>
        </div>

        <div ref={historyRef} aria-label="Lịch sử trò chuyện" aria-busy={busy} className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
          {messageCursor && <button type="button" disabled={busy || !historyReady} onClick={() => void olderMessages()} className="w-full text-sm font-bold text-[#2465DE] disabled:opacity-50">Tin nhắn cũ hơn</button>}
          {busy && <p role="status" className="text-sm text-[#5A7192]">Đang xử lý…</p>}
          {!busy && messages.length === 0 && <p className="text-sm text-[#5A7192]">{active ? 'Phiên này chưa có tin nhắn.' : 'Bấm “Phiên mới” để bắt đầu trò chuyện.'}</p>}
          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[88%] break-words whitespace-pre-wrap rounded-2xl px-4 py-3 leading-7 sm:max-w-[75%] ${
                  message.role === 'user'
                    ? 'rounded-br-md bg-[#2465DE] text-white'
                    : 'rounded-bl-md bg-[#F0F5FD] text-[#193456]'
                }`}
              >
                {message.is_demo && <span className="mb-1 block text-xs font-extrabold text-amber-800">Phản hồi thử nghiệm</span>}
                {message.role === 'assistant' ? (
                  <MarkdownMessage content={message.content} />
                ) : (
                  <span className="whitespace-pre-wrap">{message.content}</span>
                )}
              </div>
            </div>
          ))}
        </div>

        <div className="border-t border-[#E7EEF8] p-4 sm:p-5">
          <p className="mb-3 text-xs font-extrabold uppercase tracking-wide text-[#5A7192]">
            Gợi ý câu hỏi
          </p>
          <div className="mb-4 flex flex-wrap gap-2">
            {suggestions.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                disabled={!canSend}
                onClick={() => void sendMessage(suggestion)}
                className="rounded-full border border-[#D8E5F7] px-3 py-2 text-left text-xs font-bold text-[#2465DE] hover:bg-[#EAF2FF] disabled:opacity-50 sm:text-sm"
              >
                {suggestion}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="flex items-center gap-2">
            <input
              value={input}
              disabled={!canSend}
              maxLength={4000}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Nhập câu hỏi của em..."
              aria-label="Tin nhắn gửi gia sư AI"
              className="min-w-0 flex-1 rounded-xl border border-[#D8E5F7] px-4 py-3 outline-none focus:border-[#2465DE] focus:ring-2 focus:ring-[#2465DE]/20"
            />
            <button
              type="submit"
              disabled={!input.trim() || !canSend}
              className="rounded-xl bg-[#2465DE] px-4 py-3 font-bold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              Gửi
            </button>
          </form>
        </div>
      </section>
    </main>
  )
}

export default function AITutor() {
  const [searchParams, setSearchParams] = useSearchParams()
  const isFreeChatOpen = searchParams.get('view') === 'week6'
    || searchParams.has('session_id')
    || (searchParams.get('view') !== 'history' && !searchParams.has('session'))
  const setIsFreeChatOpen = (open: boolean) => {
    const next = new URLSearchParams(searchParams)
    if (open) {
      next.set('view', 'week6')
      next.delete('session')
    }
    else {
      next.set('view', 'history')
      next.delete('session_id')
      next.delete('chat_key')
    }
    setSearchParams(next, { replace: true })
  }
  return isFreeChatOpen
    ? <FreeChat onBack={() => setIsFreeChatOpen(false)} />
    : <ChatHistory onOpenFreeChat={() => setIsFreeChatOpen(true)} />
}
