import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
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

const DEFAULT_TITLE = 'Gia sư của em'
const titleOf = (session: LearningSession) => (session.title === DEFAULT_TITLE ? 'Cuộc trò chuyện' : session.title)

/**
 * Trang "Gia sư của em": hỏi đáp tự do với Tí Bot (chế độ free_chat của Backend).
 * Cuộc trò chuyện đang mở nằm trên URL (chat_key, session_id). Mở /ai-tutor không kèm gì thì
 * vào cuộc gần nhất trong lịch sử; chưa có cuộc nào thì mở khung chat mới.
 * Đổi cuộc trò chuyện (đổi chat_key) thì dựng lại trang, không lẫn tin nhắn của cuộc trước.
 */
export default function FreeChat() {
  const [searchParams] = useSearchParams()
  const chatKey = searchParams.get('chat_key') ?? searchParams.get('session_id') ?? ''
  return <Conversation key={chatKey || 'chon-cuoc-tro-chuyen'} chatKey={chatKey} />
}

function Conversation({ chatKey }: { chatKey: string }) {
  const { student } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const navigate = useNavigate()
  // chatKey rỗng: đang chọn cuộc gần nhất, chưa mở phiên nào.
  const tutor = useTutorSession('free_chat', chatKey, DEFAULT_TITLE, searchParams.get('session_id') ?? undefined)
  const grade = Number(useSavedGrade(student?.id)) || null
  const firstName = student?.name?.trim().split(/\s+/).pop()
  const [sessions, setSessions] = useState<LearningSession[]>([])
  const [nextCursor, setNextCursor] = useState<string | null>(null)
  const [loadingSessions, setLoadingSessions] = useState(true)
  const [historyError, setHistoryError] = useState('')
  const [editing, setEditing] = useState<{ id: string; value: string } | null>(null)
  const [renaming, setRenaming] = useState(false)
  const [renameError, setRenameError] = useState('')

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

  // Chưa chọn cuộc trò chuyện: mở cuộc gần nhất (đầu danh sách), không có thì mở cuộc mới.
  const openOnUrl = useCallback((latestId: string | null) => {
    setSearchParams((current) => {
      const next = new URLSearchParams(current)
      next.set('chat_key', latestId ?? crypto.randomUUID())
      if (latestId) next.set('session_id', latestId)
      else next.delete('session_id')
      return next
    }, { replace: true })
  }, [setSearchParams])

  useEffect(() => {
    if (!student?.id) return
    let cancelled = false
    void api.tutorSessions().then((page) => {
      if (cancelled) return
      setHistoryError('')
      setSessions(page.items)
      setNextCursor(page.next_cursor)
      if (!chatKey) openOnUrl(page.items[0]?.id ?? null)
    }).catch((cause) => {
      if (cancelled) return
      setHistoryError(errorMessage(cause))
      // Không tải được lịch sử vẫn cho em hỏi: mở cuộc mới.
      if (!chatKey) openOnUrl(null)
    }).finally(() => {
      if (!cancelled) setLoadingSessions(false)
    })
    return () => { cancelled = true }
  }, [chatKey, openOnUrl, student?.id, tutor.state?.session_id])

  // Đổi cuộc trò chuyện ngay trong trang (đổi chat_key thì khung chat dựng lại), không tải lại
  // cả trang: tải lại thì phải chờ máy chủ kiểm tra đăng nhập lần nữa.
  function newConversation() {
    navigate(`${paths.aiTutor}?chat_key=${encodeURIComponent(crypto.randomUUID())}`)
  }

  function openConversation(id: string) {
    if (id === tutor.state?.session_id) return
    navigate(paths.aiTutorSession(id))
  }

  const conversations = sessions

  // Giữ phiên trên URL để tải lại trang vẫn mở đúng cuộc trò chuyện.
  useEffect(() => {
    if (!chatKey || tutor.state?.mode !== 'free_chat') return
    if (searchParams.get('session_id') === tutor.state.session_id && searchParams.get('chat_key') === chatKey) return
    const next = new URLSearchParams(searchParams)
    next.set('session_id', tutor.state.session_id)
    next.set('chat_key', chatKey)
    setSearchParams(next, { replace: true })
  }, [chatKey, searchParams, setSearchParams, tutor.state])

  function startRename(session: LearningSession) {
    setRenameError('')
    setEditing({ id: session.id, value: titleOf(session) })
  }

  async function saveRename(event: FormEvent) {
    event.preventDefault()
    if (!editing || renaming) return
    const title = Array.from(editing.value.trim()).slice(0, 120).join('')
    if (!title) return setRenameError('Em hãy nhập tên cho cuộc trò chuyện.')
    setRenaming(true)
    setRenameError('')
    try {
      await api.renameSession(editing.id, title)
      setSessions((list) => list.map((session) => (session.id === editing.id ? { ...session, title } : session)))
      setEditing(null)
      void loadSessions()
    } catch (cause) {
      setRenameError(errorMessage(cause))
    } finally {
      setRenaming(false)
    }
  }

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
              {editing?.id === session.id ? (
                <form onSubmit={(event) => void saveRename(event)} className="rounded-xl border border-[#2465DE] bg-[#F5F8FF] p-2">
                  <input autoFocus value={editing.value} maxLength={120} aria-label="Tên mới của cuộc trò chuyện" disabled={renaming}
                    onChange={(event) => setEditing({ id: session.id, value: event.target.value })}
                    onKeyDown={(event) => { if (event.key === 'Escape') setEditing(null) }}
                    className="w-full rounded-lg border border-[#C9D9F1] bg-white px-2.5 py-2 text-sm font-semibold text-[#193456] outline-none focus:border-[#2465DE]" />
                  {renameError && <p role="alert" className="mt-1.5 text-xs font-semibold text-red-700">{renameError}</p>}
                  <div className="mt-2 flex justify-end gap-2">
                    <button type="button" onClick={() => setEditing(null)} disabled={renaming} className="rounded-lg px-3 py-1.5 text-sm font-bold text-[#5A7192] hover:bg-white">Hủy</button>
                    <button type="submit" disabled={renaming || !editing.value.trim()} className="rounded-lg bg-[#2465DE] px-3 py-1.5 text-sm font-bold text-white hover:bg-[#1954C5] disabled:opacity-50">{renaming ? 'Đang lưu…' : 'Lưu'}</button>
                  </div>
                </form>
              ) : (
                <div className="relative">
                  <button type="button" onClick={() => openConversation(session.id)} aria-current={session.id === tutor.state?.session_id ? 'page' : undefined}
                    className={`w-full rounded-xl border py-3 pl-3 pr-11 text-left transition ${session.id === tutor.state?.session_id ? 'border-[#2465DE] bg-[#EAF2FF]' : 'border-transparent hover:bg-[#F5F8FF]'}`}>
                    <span className="block truncate font-bold text-[#193456]">{titleOf(session)}</span>
                    <span className="mt-1 block text-xs text-[#5A7192]">{new Date(session.updated_at).toLocaleString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' })}</span>
                  </button>
                  <button type="button" onClick={() => startRename(session)} aria-label="Đổi tên" title="Đổi tên cuộc trò chuyện"
                    className="absolute right-1.5 top-2 flex h-8 w-8 items-center justify-center rounded-lg text-base text-[#5A7192] transition hover:bg-white hover:text-[#2465DE]">
                    <span aria-hidden="true">✏️</span>
                  </button>
                </div>
              )}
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
