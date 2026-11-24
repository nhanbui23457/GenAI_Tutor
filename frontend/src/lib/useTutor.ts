import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, ApiError, errorMessage, type LearningSession, type Message, type TutorEventBody } from './api'

function unique<T extends { id: string }>(items: T[]) {
  return [...new Map(items.map((item) => [item.id, item])).values()]
}

export function useTutor(week6 = false, gradeLevel = 3, seriesCode: 'CD' | 'CTST' | 'KNTT' = 'CD') {
  const [searchParams, setSearchParams] = useSearchParams()
  const initialId = useRef(searchParams.get('session'))
  const [sessions, setSessions] = useState<LearningSession[]>([])
  const [sessionCursor, setSessionCursor] = useState<string | null>(null)
  const [active, setActive] = useState<LearningSession | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [messageCursor, setMessageCursor] = useState<string | null>(null)
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(true)
  const locked = useRef(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [reviewReason, setReviewReason] = useState<'message' | 'resume' | null>(null)
  const needsReview = reviewReason !== null
  const [historyReady, setHistoryReady] = useState(false)
  const pendingKey = (id: string) => `week6.history.pending:${id}`

  async function createChat(title?: string) {
    if (!week6) return api.createSession(title)
    const state = await api.createTutorSession({
      mode: 'free_chat', title,
      tutor_config: { contract_version: 'week6.v1', client_session_id: crypto.randomUUID(), context: { grade_level: gradeLevel, series_code: seriesCode } },
    })
    return api.session(state.session_id)
  }

  async function replayChat(sessionId: string, body: TutorEventBody) {
    sessionStorage.setItem(pendingKey(sessionId), JSON.stringify(body))
    try {
      const response = await api.sendTutorEvent(sessionId, body)
      setMessages((previous) => unique([...previous, ...response.messages]))
      if (!('state_after' in response)) {
        setReviewReason('message')
        setNotice('Gia sư đang xử lý. Bấm “Tải lại lịch sử” để nhận kết quả.')
        return null
      }
      sessionStorage.removeItem(pendingKey(sessionId))
      setReviewReason(null)
      if (body.action === 'chat') setInput('')
      return response.state_after
    } catch (cause) {
      if (cause instanceof ApiError && cause.status >= 400 && cause.status < 500 && cause.status !== 409) {
        sessionStorage.removeItem(pendingKey(sessionId))
      } else {
        setReviewReason('message')
      }
      throw cause
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    async function initialize() {
      try {
        const page = await api.sessions(null, controller.signal)
        if (controller.signal.aborted) return
        setSessions(page.items)
        setSessionCursor(page.next_cursor)
        const id = initialId.current || page.items[0]?.id
        if (id) {
          const session = await api.session(id, controller.signal)
          const history = await api.messages(id, null, controller.signal)
          if (controller.signal.aborted) return
          setActive(session)
          setMessages(history.items)
          setMessageCursor(history.next_cursor)
          setHistoryReady(true)
        }
      } catch (cause) {
        if (!controller.signal.aborted) setError(errorMessage(cause))
      } finally {
        if (!controller.signal.aborted) {
          locked.current = false
          setBusy(false)
        }
      }
    }
    void initialize()
    return () => controller.abort()
  }, [])

  async function run(action: () => Promise<void>) {
    if (locked.current) return false
    locked.current = true
    setBusy(true)
    setError('')
    setNotice('')
    try {
      await action()
      return true
    } catch (cause) {
      setError(errorMessage(cause))
      return false
    } finally {
      locked.current = false
      setBusy(false)
    }
  }

  async function readHistory(id: string) {
    setHistoryReady(false)
    const session = await api.session(id)
    const page = await api.messages(id)
    setActive(session)
    setSessions((previous) => previous.map((item) => item.id === session.id ? session : item))
    setMessages(page.items)
    setMessageCursor(page.next_cursor)
    setHistoryReady(true)
    setReviewReason(null)
    setSearchParams({ session: id }, { replace: true })
  }

  const selectSession = (id: string) => run(async () => {
    setInput('')
    setMessages([])
    setActive(sessions.find((session) => session.id === id) || null)
    await readHistory(id)
  })

  async function refreshSessions() {
    // A mutation invalidates activity cursors. Replace all loaded pages.
    setSessionCursor(null)
    const page = await api.sessions()
    setSessions(page.items)
    setSessionCursor(page.next_cursor)
    setActive((previous) => page.items.find((item) => item.id === previous?.id) || previous)
  }

  const createSession = (title?: string) => run(async () => {
    const session = await createChat(title)
    setActive(session)
    setMessages([])
    setMessageCursor(null)
    setInput('')
    setReviewReason(null)
    setHistoryReady(true)
    setSearchParams({ session: session.id }, { replace: true })
    await refreshSessions()
  })

  const refreshHistory = () => run(async () => {
    await refreshSessions()
    if (active) {
      await readHistory(active.id)
      if (week6) {
        const saved = sessionStorage.getItem(pendingKey(active.id))
        if (saved) {
          await replayChat(active.id, JSON.parse(saved) as TutorEventBody)
          return
        }
      }
      if (reviewReason === 'message') {
        setInput('')
        setNotice('Đã tải lại lịch sử. Em hãy kiểm tra tin đã lưu trước khi nhập và gửi tiếp.')
      } else if (reviewReason === 'resume') {
        setNotice('Đã tải lại lịch sử. Tin nhắn đang soạn chưa được gửi; em có thể bấm Gửi để tiếp tục.')
      }
    } else {
      const page = await api.sessions()
      setSessions(page.items)
      setSessionCursor(page.next_cursor)
      if (page.items[0]) await readHistory(page.items[0].id)
    }
  })

  const moreSessions = () => run(async () => {
    if (!sessionCursor) return
    try {
      const page = await api.sessions(sessionCursor)
      setSessions((previous) => unique([...previous, ...page.items]))
      setSessionCursor(page.next_cursor)
    } catch (cause) {
      if (!(cause instanceof ApiError) || cause.code !== 'session_list_changed') throw cause
      await refreshSessions()
      setNotice('Danh sách đã có hoạt động mới và được tải lại từ đầu. Em có thể tải thêm phiên cũ.')
    }
  })

  const olderMessages = () => run(async () => {
    if (!active || !messageCursor) return
    const page = await api.messages(active.id, messageCursor)
    setMessages((previous) => unique([...page.items, ...previous]))
    setMessageCursor(page.next_cursor)
  })

  const renameSession = (title: string) => run(async () => {
    if (!active) return
    const session = await api.renameSession(active.id, title)
    setActive(session)
    await refreshSessions()
  })

  const canSend = !busy && historyReady && !!active && !needsReview
  const sendMessage = async (content: string) => {
    const question = content.trim()
    if (!question || !active || !canSend) return
    if ([...question].length > 4000) {
      setError('Tin nhắn không được dài quá 4.000 ký tự.')
      return
    }
    const sessionId = active.id
    await run(async () => {
      if (week6) {
        if (active.mode !== 'free_chat') throw new Error('Đây là lịch sử bài học hoặc luyện tập. Hãy bấm “Phiên mới” để trò chuyện.')
        let session = active
        let state
        try {
          state = await api.getTutorState(session.id)
        } catch (cause) {
          if (!(cause instanceof ApiError) || cause.status !== 404) throw cause
          // Verify ownership before replacing a legacy conversation with a new
          // Week 6 session. Keep its messages intact in the history selector.
          await api.session(session.id)
          session = await createChat(active.title)
          state = await api.getTutorState(session.id)
          setActive(session)
          setSessions((previous) => unique([session, ...previous]))
          setMessages([])
          setMessageCursor(null)
          setSearchParams({ session: session.id }, { replace: true })
          setNotice('Đã mở phiên chat Tuần 6. Hội thoại cũ vẫn được giữ trong danh sách phiên học.')
        }
        const saved = sessionStorage.getItem(pendingKey(session.id))
        if (saved || state.pending_event) {
          setReviewReason('message')
          throw new Error('Có tin nhắn đang chờ xử lý. Bấm “Tải lại lịch sử” trước khi gửi tiếp.')
        }
        if (!state.can_send || !state.allowed_actions.includes('chat')) {
          throw new Error('Phiên này không còn nhận tin nhắn. Hãy bấm “Phiên mới” để tiếp tục.')
        }
        if (state.context.grade_level !== gradeLevel || state.context.series_code !== seriesCode) {
          const updated = await replayChat(session.id, {
            contract_version: 'week6.v1', client_event_id: crypto.randomUUID(),
            expected_state_version: state.state_version, action: 'set_context', context: { grade_level: gradeLevel, series_code: seriesCode },
          })
          if (!updated) return
          state = updated
        }
        await replayChat(session.id, {
          contract_version: 'week6.v1', client_event_id: crypto.randomUUID(),
          expected_state_version: state.state_version, action: 'chat', content: question,
        })
        try { await refreshSessions() } catch { setNotice('Tin nhắn đã được gửi. Danh sách phiên chưa đồng bộ, em có thể tải lại sau.') }
        return
      }
      // Viewing history stays read-only. Reopen an old session only when the
      // user sends a message, and never send if the reopen result is uncertain.
      if (active.status !== 'active') {
        try {
          const session = await api.resumeSession(sessionId)
          setActive(session)
        } catch (cause) {
          if (cause instanceof ApiError && cause.uncertain) {
            setInput(question)
            setReviewReason('resume')
            throw new Error('Chưa xác định phiên đã được mở lại hay chưa. Tin nhắn chưa được gửi. Hãy bấm “Tải lại lịch sử” trước khi gửi tiếp.', { cause })
          }
          if (cause instanceof ApiError && (cause.status === 404 || cause.status === 409)) setHistoryReady(false)
          throw cause
        }
      }
      // Show the student's message and stream the assistant response into a Markdown-rendered bubble.
      const suffix = crypto.randomUUID()
      const pendingUser: Message = {
        id: `pending-user-${suffix}`, session_id: sessionId, role: 'user', content: question,
        created_at: new Date().toISOString(), is_demo: false,
      }
      const pendingAssistant: Message = { ...pendingUser, id: `pending-assistant-${suffix}`, role: 'assistant', content: '' }
      const withoutPending = (items: Message[]) => items.filter((item) => item.id !== pendingUser.id && item.id !== pendingAssistant.id)
      setInput('')
      setMessages((previous) => unique([...previous, pendingUser, pendingAssistant]))
      try {
        let streamedContent = ''
        const assistant = await api.streamMessage(sessionId, question, (delta) => {
          streamedContent += delta
          setMessages((previous) => previous.map((item) => item.id === pendingAssistant.id
            ? { ...item, content: streamedContent }
            : item))
        })
        if (assistant) {
          setMessages((previous) => unique([...withoutPending(previous), pendingUser, assistant]))
        }
        if (!assistant && !streamedContent.trim()) {
          setNotice('Tin nhắn đã được gửi nhưng hiện chưa có phản hồi từ gia sư AI.')
        }
      } catch (cause) {
        if (cause instanceof ApiError && cause.uncertain) {
          setReviewReason('message')
          throw new Error('Chưa xác định tin nhắn đã được lưu hay chưa. Hãy bấm “Tải lại lịch sử” và kiểm tra trước khi gửi tiếp.', { cause })
        }
        setMessages(withoutPending)
        setInput(question)
        if (cause instanceof ApiError && (cause.status === 404 || cause.status === 409)) setHistoryReady(false)
        throw cause
      }
      // A failed GET cannot turn the confirmed POST into an uncertain send.
      try {
        const page = await api.messages(sessionId)
        setMessages(page.items)
        setMessageCursor(page.next_cursor)
      } catch {
        setNotice('Tin nhắn đã được gửi. Lịch sử chưa đồng bộ, em có thể tải lại sau.')
      }
      try {
        await refreshSessions()
      } catch {
        setNotice('Tin nhắn đã được gửi. Danh sách phiên chưa đồng bộ, em có thể tải lại sau.')
      }
    })
  }

  return {
    sessions, sessionCursor, active, messages, messageCursor, input, setInput, busy, error, notice,
    needsReview, canSend, historyReady, createSession, selectSession, refreshHistory, moreSessions,
    olderMessages, renameSession, sendMessage,
  }
}
