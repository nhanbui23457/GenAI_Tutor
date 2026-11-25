import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import LessonTutorChat, { type QuickReply } from '../components/ai/LessonTutorChat'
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
    return (await tutor.act('chat', { content: text })) === true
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
    <main className="mx-auto w-full max-w-[1100px] px-5 pb-10 pt-7 sm:px-8">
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
    </main>
  )
}
