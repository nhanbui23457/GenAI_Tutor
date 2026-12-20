import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import type { TutorMessage, TutorSourceRef } from '../../lib/api'
import { useSpeechInput } from '../../lib/useSpeechInput'
import MarkdownMessage from './MarkdownMessage'

export type QuickReply = {
  key: string
  label: string
  icon: string
  disabled: boolean
  onSelect: () => Promise<unknown> | void
}

// Backend lưu lời của em cho mỗi nút bấm dưới dạng "Thao tác: <mã>"; đổi sang câu thân thiện.
const ACTION_TEXT: Record<string, string> = {
  observe: '👀 Gợi ý cho em quan sát',
  reflect: '🤔 Cho em nghĩ thử',
  deepen: '🔍 Gợi mở thêm nhé',
  explain_concept: '💡 Giải thích cho em',
  give_example: '✨ Cho em ví dụ nhé',
  rephrase: '🔁 Nói cách khác giúp em',
  recap: '📝 Tóm tắt bài học',
  ready_for_practice: '🚀 Em sẵn sàng làm bài',
  practice_start: '🚀 Bắt đầu luyện tập',
  request_hint: '💡 Gợi ý cho em',
  submit_answer: '✍️ Em gửi câu trả lời',
  retry_answer: '🔄 Em thử lại',
  reveal_answer: '👀 Cho em xem đáp án',
  next: '➡️ Sang câu tiếp theo',
}

// Thao tác backend trả lời bằng câu cố định, không gọi Tí Bot (LOCAL_ACTIONS trong
// backend/app/tutor_mock/orchestration.py): không có gì để em đọc trong khung chat.
const BACKEND_ACTIONS = new Set(['set_context', 'ready_for_practice', 'practice_start', 'next', 'go_to', 'finish_practice', 'retry_answer'])

function isBackendAction(content: string) {
  const match = /^Thao tác:\s*(\w+)$/.exec(content.trim())
  return !!match && BACKEND_ACTIONS.has(match[1])
}

function studentText(content: string) {
  const match = /^Thao tác:\s*(\w+)$/.exec(content.trim())
  return match ? ACTION_TEXT[match[1]] ?? content : content
}

/** "SGK Tin học 3 Cánh Diều, trang 12, 14–15": gộp các đoạn cùng sách, bỏ trang trùng. */
function sourceText(refs: TutorSourceRef[] = []) {
  const books = new Map<string, Set<number>>()
  for (const ref of refs) {
    if (!ref.book_title) continue
    const pages = books.get(ref.book_title) ?? new Set<number>()
    books.set(ref.book_title, pages)
    if (!ref.book_page_start) continue
    for (let page = ref.book_page_start; page <= (ref.book_page_end ?? ref.book_page_start); page += 1) pages.add(page)
  }
  return [...books].map(([title, pages]) => {
    const ranges: [number, number][] = []
    for (const page of [...pages].sort((a, b) => a - b)) {
      const last = ranges.at(-1)
      if (last && page === last[1] + 1) last[1] = page
      else ranges.push([page, page])
    }
    const text = ranges.map(([from, to]) => (from === to ? `${from}` : `${from}–${to}`)).join(', ')
    return text ? `${title}, trang ${text}` : title
  }).join('; ')
}

function MessageSources({ refs }: { refs?: TutorSourceRef[] }) {
  const text = sourceText(refs)
  if (!text) return null
  return <p className="mt-2 border-t border-[#E7EEF8] pt-2 text-xs font-bold leading-5 text-[#5B7193]"><span aria-hidden="true">📖 </span>Nguồn: {text}</p>
}

function BotAvatar() {
  return (
    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#2465DE] text-lg text-white" aria-hidden="true">
      🤖
    </span>
  )
}

/**
 * Khung trò chuyện với Tí Bot ở trang học bài: các nút gợi ý (chế độ học bài) và
 * ô nhập chữ hoặc giọng nói (gửi qua `onSend`).
 */
export default function LessonTutorChat({
  messages, busy, greeting, quickReplies, onReadAloud, onSend, canSend = false, toolbar, className = '',
}: {
  messages: TutorMessage[]
  busy: boolean
  greeting: string
  quickReplies: QuickReply[]
  onReadAloud: (text: string) => void
  /** Không truyền thì ẩn ô nhập (ví dụ chế độ luyện tập chỉ nhận nút). */
  onSend?: (text: string) => Promise<boolean>
  canSend?: boolean
  /** Nội dung thêm phía trên các nút trả lời nhanh (ví dụ 3 mức gợi ý). */
  toolbar?: ReactNode
  className?: string
}) {
  const scrollRef = useRef<HTMLDivElement>(null)
  const [asked, setAsked] = useState<string | null>(null)
  const [draft, setDraft] = useState('')
  const speech = useSpeechInput((text) => setDraft(text))
  const waiting = busy || asked !== null

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = draft.trim()
    if (!text || waiting || !canSend || !onSend) return
    speech.stop()
    setDraft('')
    setAsked(text)
    try {
      if (!(await onSend(text))) setDraft((current) => current || text)
    } finally {
      setAsked(null)
    }
  }
  // Ẩn các thao tác backend tự xử lý (lời "Thao tác: <mã>" và câu trả lời cố định
  // "Backend đã xử lý thao tác." đi kèm), ví dụ đặt ngữ cảnh hay nút "Em sẵn sàng làm bài".
  const hiddenEvents = new Set(messages.filter((m) => m.role === 'user' && isBackendAction(m.content)).map((m) => m.event_id))
  const visible = messages.filter((m) => !hiddenEvents.has(m.event_id))
  const lastId = visible.at(-1)?.id
  const lastBot = [...visible].reverse().find((message) => message.role === 'assistant')?.content ?? greeting

  useEffect(() => {
    const box = scrollRef.current
    if (box) box.scrollTo({ top: box.scrollHeight, behavior: 'smooth' })
  }, [lastId, waiting])

  async function choose(reply: QuickReply) {
    setAsked(`${reply.icon} ${reply.label}`)
    try { await reply.onSelect() } finally { setAsked(null) }
  }

  return (
    <aside className={`flex min-h-[560px] flex-col overflow-hidden rounded-[26px] border border-[#D8E5F7] bg-white shadow-[0_5px_18px_rgba(30,65,115,0.05)] lg:h-[640px] ${className}`}>
      <header className="flex items-center gap-3 border-b border-[#E7EEF8] px-5 py-4">
        <span className="relative">
          <span className="flex h-11 w-11 items-center justify-center rounded-full bg-[#2465DE] text-2xl" aria-hidden="true">🤖</span>
          <span className="absolute bottom-0 right-0 h-3 w-3 rounded-full border-2 border-white bg-[#22A06B]" />
        </span>
        <div className="min-w-0 flex-1">
          <h2 className="text-lg font-black text-[#193456]">Tí Bot</h2>
          <p className="text-sm font-bold text-[#218257]">{waiting ? 'Đang trả lời…' : 'Đang trò chuyện cùng em'}</p>
        </div>
        <button
          type="button"
          onClick={() => onReadAloud(lastBot)}
          aria-label="Đọc to tin nhắn mới nhất của Tí Bot"
          title="Đọc to"
          className="flex h-10 w-10 items-center justify-center rounded-full text-[#2465DE] transition hover:bg-[#EAF2FF]"
        >
          <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" aria-hidden="true">
            <path d="M11 5 6 9H3v6h3l5 4V5Zm4 4a4 4 0 0 1 0 6m3-9a8 8 0 0 1 0 12" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
      </header>

      <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto bg-[#F7FAFF] px-4 py-4" aria-live="polite" aria-label="Cuộc trò chuyện với Tí Bot">
        {visible.length === 0 && (
          <div className="flex items-end gap-2">
            <BotAvatar />
            <div className="max-w-[85%] rounded-2xl rounded-bl-md bg-white px-4 py-3 font-semibold leading-6 text-[#193456] shadow-sm">
              {greeting}
            </div>
          </div>
        )}

        {visible.map((message) => message.role === 'assistant' ? (
          <div key={message.id} className="flex items-end gap-2">
            <BotAvatar />
            <div className="max-w-[85%] rounded-2xl rounded-bl-md bg-white px-4 py-3 text-[#193456] shadow-sm">
              <MarkdownMessage content={message.content} />
              <MessageSources refs={message.tutor?.source_refs} />
            </div>
          </div>
        ) : (
          <div key={message.id} className="flex justify-end">
            <div className="max-w-[85%] rounded-2xl rounded-br-md bg-[#2465DE] px-4 py-3 font-semibold leading-6 text-white">
              {studentText(message.content)}
            </div>
          </div>
        ))}

        {asked && (
          <div className="flex justify-end">
            <div className="max-w-[85%] rounded-2xl rounded-br-md bg-[#2465DE] px-4 py-3 font-semibold leading-6 text-white">{asked}</div>
          </div>
        )}

        {waiting && (
          <div className="flex items-end gap-2" role="status" aria-label="Tí Bot đang trả lời">
            <BotAvatar />
            <div className="flex gap-1 rounded-2xl rounded-bl-md bg-white px-4 py-4 shadow-sm">
              {[0, 150, 300].map((delay) => (
                <span key={delay} className="h-2 w-2 animate-bounce rounded-full bg-[#8DA0BC]" style={{ animationDelay: `${delay}ms` }} />
              ))}
            </div>
          </div>
        )}
      </div>

      <footer className="border-t border-[#E7EEF8] bg-white px-4 py-3">
        {toolbar}
        {quickReplies.length > 0 && <p className="mb-2 text-xs font-extrabold uppercase tracking-wider text-[#8DA0BC]">Em muốn nói gì với Tí Bot?</p>}
        {quickReplies.length > 0 && <div className="flex flex-wrap gap-2">
          {quickReplies.map((reply) => (
            <button
              key={reply.key}
              type="button"
              onClick={() => void choose(reply)}
              disabled={reply.disabled || waiting}
              className="inline-flex items-center gap-1.5 rounded-full border border-[#D8E5F7] bg-white px-3.5 py-2 text-sm font-extrabold text-[#2465DE] transition hover:border-[#2465DE] hover:bg-[#EAF2FF] disabled:cursor-not-allowed disabled:opacity-40"
            >
              <span aria-hidden="true">{reply.icon}</span>
              {reply.label}
            </button>
          ))}
        </div>}

        {onSend && <form onSubmit={(event) => void send(event)} className="mt-3 flex items-center gap-2">
          <div className="relative min-w-0 flex-1">
            <input
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              disabled={!canSend}
              maxLength={4000}
              placeholder={speech.listening ? 'Tí Bot đang nghe em nói…' : 'Nhập câu hỏi của em…'}
              aria-label="Câu hỏi gửi Tí Bot"
              className={`w-full rounded-full border bg-[#F7FAFF] py-3 pl-4 outline-none transition focus:border-[#2465DE] focus:bg-white focus:ring-2 focus:ring-[#2465DE]/20 disabled:cursor-not-allowed disabled:opacity-60 ${speech.supported ? 'pr-12' : 'pr-4'} ${speech.listening ? 'border-[#E5484D]' : 'border-[#D8E5F7]'}`}
            />
            {speech.supported && (
              <button
                type="button"
                onClick={() => (speech.listening ? speech.stop() : speech.start())}
                disabled={!canSend || waiting}
                aria-label={speech.listening ? 'Dừng nghe' : 'Nói bằng giọng'}
                aria-pressed={speech.listening}
                title={speech.listening ? 'Dừng nghe' : 'Nói bằng giọng'}
                className={`absolute inset-y-1 right-1 flex w-10 items-center justify-center rounded-full transition disabled:cursor-not-allowed disabled:opacity-40 ${speech.listening ? 'animate-pulse bg-[#E5484D] text-white' : 'text-[#2465DE] hover:bg-[#EAF2FF]'}`}
              >
                <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true">
                  <rect x="9" y="3" width="6" height="11" rx="3" stroke="currentColor" strokeWidth="1.8" />
                  <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21m-3 0h6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
                </svg>
              </button>
            )}
          </div>
          <button
            type="submit"
            disabled={!draft.trim() || !canSend || waiting}
            aria-label="Gửi"
            title="Gửi"
            className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-[#2465DE] text-white transition hover:bg-[#1954C5] disabled:cursor-not-allowed disabled:opacity-40"
          >
            <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true">
              <path d="M4 12 20 4l-6 16-2.5-6.5L4 12Z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
            </svg>
          </button>
        </form>}
        {speech.error && <p role="alert" className="mt-2 text-xs font-semibold text-[#C2410C]">{speech.error}</p>}
      </footer>
    </aside>
  )
}
