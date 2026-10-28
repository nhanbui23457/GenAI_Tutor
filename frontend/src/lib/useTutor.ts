import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, ApiError, errorMessage, type LearningSession, type Message } from './api'

function unique<T extends { id: string }>(items: T[]) {
  return [...new Map(items.map((item) => [item.id, item])).values()]
}

export function useTutor() {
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
  const [needsReview, setNeedsReview] = useState(false)
  const [historyReady, setHistoryReady] = useState(false)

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
          setSessions((previous) => unique([...previous, session]))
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
    if (locked.current) return
    locked.current = true
    setBusy(true)
    setError('')
    setNotice('')
    try {
      await action()
    } catch (cause) {
      setError(errorMessage(cause))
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
    setSessions((previous) => unique([...previous, session]))
    setMessages(page.items)
    setMessageCursor(page.next_cursor)
    setHistoryReady(true)
    setNeedsReview(false)
    setSearchParams({ session: id }, { replace: true })
  }

  const selectSession = (id: string) => run(async () => {
    setInput('')
    setMessages([])
    setActive(sessions.find((session) => session.id === id) || null)
    await readHistory(id)
  })

  const createSession = () => run(async () => {
    const session = await api.createSession()
    setSessions((previous) => [session, ...previous])
    setActive(session)
    setMessages([])
    setMessageCursor(null)
    setInput('')
    setNeedsReview(false)
    setHistoryReady(true)
    setSearchParams({ session: session.id }, { replace: true })
  })

  const refreshHistory = () => run(async () => {
    if (active) {
      await readHistory(active.id)
      if (needsReview) {
        setInput('')
        setNotice('Đã tải lại lịch sử. Em hãy kiểm tra tin đã lưu trước khi nhập và gửi tiếp.')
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
    const page = await api.sessions(sessionCursor)
    setSessions((previous) => unique([...previous, ...page.items]))
    setSessionCursor(page.next_cursor)
  })

  const olderMessages = () => run(async () => {
    if (!active || !messageCursor) return
    const page = await api.messages(active.id, messageCursor)
    setMessages((previous) => unique([...page.items, ...previous]))
    setMessageCursor(page.next_cursor)
  })

  const closeSession = () => run(async () => {
    if (!active) return
    const session = await api.closeSession(active.id)
    setActive(session)
    setSessions((previous) => previous.map((item) => item.id === session.id ? session : item))
  })

  const canSend = !busy && historyReady && active?.status === 'active' && !needsReview
  
  const sendMessage = async (content: string) => {
    const question = content.trim()

    if (!question || !active || !canSend) return

    if ([...question].length > 4000) {
      setError('Tin nhắn không được dài quá 4.000 ký tự.')
      return
    }

    const sessionId = active.id
    const pendingUserId = `pending-user-${Date.now()}`
    const pendingAssistantId = `pending-assistant-${Date.now()}`
    const createdAt = new Date().toISOString()

    const pendingUser: Message = {
      id: pendingUserId,
      session_id: sessionId,
      role: 'user',
      content: question,
      created_at: createdAt,
      is_demo: false,
    }

    const pendingAssistant: Message = {
      id: pendingAssistantId,
      session_id: sessionId,
      role: 'assistant',
      content: '',
      created_at: createdAt,
      is_demo: false,
    }

    await run(async () => {
      setInput('')
      setMessages((previous) =>
        unique([...previous, pendingUser, pendingAssistant]),
      )

      try {
        const finalMessage = await api.streamMessage(
          sessionId,
          question,
          (delta) => {
            setMessages((previous) =>
              previous.map((message) =>
                message.id === pendingAssistantId
                  ? { ...message, content: message.content + delta }
                  : message,
              ),
            )
          },
        )

        if (finalMessage) {
          setMessages((previous) =>
            previous.map((message) =>
              message.id === pendingAssistantId
                ? finalMessage
                : message,
            ),
          )
        }

        // Đồng bộ ID và nội dung chính thức từ máy chủ.
        try {
          const page = await api.messages(sessionId)
          setMessages(page.items)
          setMessageCursor(page.next_cursor)
        } catch {
          // Không coi lỗi tải lại lịch sử là lỗi gửi tin nhắn.
          setNotice(
            'Câu trả lời đã nhận được. Lịch sử chưa đồng bộ, em có thể tải lại sau.',
          )
        }
      } catch (cause) {
        if (cause instanceof ApiError && cause.uncertain) {
          setNeedsReview(true)
          throw new Error(
            'Luồng trả lời bị gián đoạn. Tin nhắn có thể đã được lưu. Hãy bấm “Tải lại lịch sử” để kiểm tra trước khi gửi lại.',
            { cause },
          )
        }

        setMessages((previous) =>
          previous.filter(
            (message) =>
              message.id !== pendingUserId &&
              message.id !== pendingAssistantId,
          ),
        )
        setInput(question)

        if (
          cause instanceof ApiError &&
          (cause.status === 404 || cause.status === 409)
        ) {
          setHistoryReady(false)
        }

        throw cause
      }
    })
  }

  return {
    sessions, sessionCursor, active, messages, messageCursor, input, setInput, busy, error, notice,
    needsReview, canSend, historyReady, createSession, selectSession, refreshHistory, moreSessions,
    olderMessages, closeSession, sendMessage,
  }
}
