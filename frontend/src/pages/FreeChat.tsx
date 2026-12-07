import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import LessonTutorChat, { type QuickReply } from '../components/ai/LessonTutorChat'
import { api, errorMessage, type LearningSession } from '../lib/api'
import { paths } from '../lib/routes'
import { useSavedGrade } from '../lib/useSavedGrade'
import { useTutorSession } from '../lib/useTutorSession'

const SUGGESTIONS = [
  { icon: '🖥️', text: 'Máy tính gồm những bộ phận nào?' },
  { icon: '🌐', text: 'Internet là gì?' },
  { icon: '🛡️', text: 'Làm sao dùng máy tính an toàn?' },
  { icon: '🎲', text: 'Đố em một câu hỏi Tin học!' },
]

/** Trang "Gia sư của em": hỏi đáp tự do với Tí Bot (chế độ free_chat của Backend). */
export default function FreeChat() {
  const { student } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const [sessionKey] = useState(() => searchParams.get('chat_key') ?? 'active')
  const tutor = useTutorSession('free_chat', sessionKey, 'Gia sư của em', searchParams.get('session_id') ?? undefined)
  const grade = Number(useSavedGrade(student?.id)) || null
  const firstName = student?.name?.trim().split(/\s+/).pop()
  const [sessions, setSessions] = useState<LearningSession[]>([])
  const [nextCursor, setNextCursor] = useState<string | null>(null)
  const [loadingSessions, setLoadingSessions] = useState(true)
  const [historyError, setHistoryError] = useState('')

  const loadSessions = useCallback(async (cursor?: string) => {
    try {
      const page = await api.tutorSessions(cursor)
      setHistoryError('')
      setSessions((current) => cursor
        ? [...new Map([...current, ...page.items].map((session) => [session.id, session])).values()]
        : page.items)
      setNextCursor(page.next_cursor)
    } catch (cause) {
      setHistoryError(errorMessage(cause))
    } finally {
      setLoadingSessions(false)
    }
  }, [])

  useEffect(() => {
    if (!student?.id) return
    let cancelled = false
    void api.tutorSessions().then((page) => {
      if (cancelled) return
      setHistoryError('')
      setSessions(page.items)
      setNextCursor(page.next_cursor)
    }).catch((cause) => {
      if (!cancelled) setHistoryError(errorMessage(cause))
    }).finally(() => {
      if (!cancelled) setLoadingSessions(false)
    })
    return () => { cancelled = true }
  }, [student?.id, tutor.state?.session_id])

  function newConversation() {
    window.location.assign(`/ai-tutor?chat_key=${encodeURIComponent(crypto.randomUUID())}`)
  }

  function openConversation(id: string) {
    if (id === tutor.state?.session_id) return
    window.location.assign(paths.aiTutorSession(id))
  }

  const conversations = sessions

  // Giữ phiên trên URL để tải lại trang vẫn mở đúng cuộc trò chuyện.
  useEffect(() => {
    if (tutor.state?.mode !== 'free_chat') return
    if (searchParams.get('session_id') === tutor.state.session_id && searchParams.get('chat_key') === sessionKey) return
    const next = new URLSearchParams(searchParams)
    next.set('session_id', tutor.state.session_id)
    next.set('chat_key', sessionKey)
    setSearchParams(next, { replace: true })
  }, [searchParams, sessionKey, setSearchParams, tutor.state])

  const canChat = !!tutor.state?.can_send && !tutor.busy

  // Lần hỏi đầu: đặt ngữ cảnh theo lớp em đã chọn, rồi gửi câu hỏi.
  async function ask(text: string) {
    const state = tutor.state
    if (!state || !state.can_send) return false
    if (!state.context_ready && grade && state.allowed_actions.includes('set_context')) {
      await tutor.act('set_context', { context: { grade_level: grade } })
    }
    const sent = await tutor.act('chat', { content: text })
    if (sent) {
      if (tutor.messages.length === 0 && text.trim()) {
        void api.renameSession(state.session_id, Array.from(text.trim()).slice(0, 120).join('')).catch(() => {}).finally(() => void loadSessions())
      } else {
        void loadSessions()
      }
    }
    return sent === true
  }

  function readAloud(text: string) {
    if (!('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = 'vi-VN'
    window.speechSynthesis.speak(utterance)
  }

  const quickReplies: QuickReply[] = tutor.messages.length === 0
    ? SUGGESTIONS.map((item) => ({ key: item.text, icon: item.icon, label: item.text, disabled: !canChat, onSelect: () => ask(item.text) }))
    : []

  return (
    <main className="mx-auto w-full max-w-[1400px] px-5 pb-10 pt-7 sm:px-8">
      <div className="grid min-w-0 gap-5 lg:grid-cols-[270px_minmax(0,1fr)]">
        <aside className="rounded-[26px] border border-[#D8E5F7] bg-white p-4 shadow-[0_5px_18px_rgba(30,65,115,0.05)] lg:max-h-[640px] lg:overflow-y-auto" aria-label="Các cuộc trò chuyện">
          <button type="button" onClick={newConversation} className="w-full rounded-2xl bg-[#2465DE] px-4 py-3 text-left font-extrabold text-white transition hover:bg-[#1954C5]">
            ＋ Cuộc trò chuyện mới
          </button>
          <h2 className="mb-2 mt-5 text-sm font-extrabold uppercase tracking-wide text-[#5A7192]">Cuộc trò chuyện trước</h2>
          {historyError && <p role="alert" className="mb-2 text-sm text-red-700">{historyError} <button type="button" onClick={() => void loadSessions()} className="underline">Thử lại</button></p>}
          {conversations.length === 0 && !loadingSessions && <p className="text-sm text-[#5A7192]">Chưa có cuộc trò chuyện nào.</p>}
          <ul className="space-y-2">
            {conversations.map((session) => <li key={session.id}>
              <button type="button" onClick={() => openConversation(session.id)} aria-current={session.id === tutor.state?.session_id ? 'page' : undefined}
                className={`w-full rounded-xl border px-3 py-3 text-left transition ${session.id === tutor.state?.session_id ? 'border-[#2465DE] bg-[#EAF2FF]' : 'border-transparent hover:bg-[#F5F8FF]'}`}>
                <span className="block truncate font-bold text-[#193456]">{session.title === 'Gia sư của em' ? 'Cuộc trò chuyện' : session.title}</span>
                <span className="mt-1 block text-xs text-[#5A7192]">{new Date(session.updated_at).toLocaleString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' })}</span>
              </button>
            </li>)}
          </ul>
          {nextCursor && <button type="button" disabled={loadingSessions} onClick={() => { setLoadingSessions(true); void loadSessions(nextCursor) }} className="mt-4 text-sm font-bold text-[#2465DE] disabled:opacity-50">Xem thêm</button>}
          {loadingSessions && <p role="status" className="mt-3 text-sm text-[#5A7192]">Đang tải cuộc trò chuyện…</p>}
        </aside>
        <div className="min-w-0">
      {(tutor.error || tutor.notice) && (
        <section className="mb-5 space-y-2">
          {tutor.error && <div role="alert" className="rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">{tutor.error}<button type="button" onClick={() => void tutor.retry()} className="ml-3 underline">Thử lại</button></div>}
          {tutor.notice && <div role="status" className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800">{tutor.notice}<button type="button" onClick={() => void tutor.retry()} className="ml-3 font-bold underline">Tiếp tục</button></div>}
        </section>
      )}

      <LessonTutorChat
        messages={tutor.messages}
        busy={tutor.busy}
        greeting={`Chào ${firstName ?? 'em'}! Tí Bot là gia sư Tin học của em. Em muốn hỏi gì nào? Em có thể gõ, nói, hoặc chọn một câu gợi ý bên dưới.`}
        quickReplies={quickReplies}
        onReadAloud={readAloud}
        onSend={ask}
        canSend={canChat}
      />
        </div>
      </div>
    </main>
  )
}
