import { useCallback, useEffect, useRef, useState } from 'react'
import { useAuth } from '../auth/useAuth'
import {
  ApiError,
  api,
  errorMessage,
  type TutorAction,
  type TutorSessionCreateBody,
  type TutorEventBody,
  type TutorMode,
  type TutorSessionState,
  type Message,
} from './api'

type StoredSession = {
  createBody: TutorSessionCreateBody
  sessionId: string | null
  pendingEvent: TutorEventBody | null
  messages: Message[]
}

function keyFor(owner: string, mode: TutorMode, lessonId: string) {
  return `week6.v2:${owner}:${mode}:${lessonId}`
}

function readStored(key: string): StoredSession | null {
  try {
    const raw = sessionStorage.getItem(key)
    if (!raw) return null
    const value = JSON.parse(raw) as StoredSession
    if (!value?.createBody?.tutor_config?.client_session_id) return null
    return {
      createBody: value.createBody,
      sessionId: value.sessionId ?? null,
      pendingEvent: value.pendingEvent ?? null,
      messages: Array.isArray(value.messages) ? value.messages : [],
    }
  } catch {
    return null
  }
}

function saveStored(key: string, value: StoredSession) {
  try {
    sessionStorage.setItem(key, JSON.stringify(value))
  } catch {
    // The live session still works if browser storage is unavailable.
  }
}

function appendMessages(previous: Message[], incoming: Message[]) {
  return [...new Map([...previous, ...incoming].map((message) => [message.id, message])).values()]
}

export function useTutorSession(mode: TutorMode, lessonId: string, title: string, resumeSessionId?: string, enabled = true) {
  const { student } = useAuth()
  const key = keyFor(student?.id ?? '', mode, lessonId)
  const [state, setState] = useState<TutorSessionState | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [busy, setBusy] = useState(() => Boolean(lessonId && enabled))
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const record = useRef<StoredSession | null>(null)
  const stateRef = useRef<TutorSessionState | null>(null)
  const activeKey = useRef(key)
  const locked = useRef(false)
  const mounted = useRef(true)

  const commitState = useCallback((next: TutorSessionState) => {
    stateRef.current = next
    if (mounted.current) setState(next)
  }, [])

  const commitMessages = useCallback((incoming: Message[]) => {
    const current = record.current?.messages ?? []
    const next = appendMessages(current, incoming)
    if (record.current) {
      record.current.messages = next
      saveStored(key, record.current)
    }
    if (mounted.current) setMessages(next)
  }, [key])

  const sendExact = useCallback(async (body: TutorEventBody) => {
    const currentRecord = record.current
    if (!currentRecord?.sessionId) return
    currentRecord.pendingEvent = body
    saveStored(key, currentRecord)
    try {
      const response = await api.sendTutorEvent(currentRecord.sessionId, body)
      commitMessages(response.messages)
      if ('state_after' in response) {
        currentRecord.pendingEvent = null
        saveStored(key, currentRecord)
        commitState(response.state_after)
        setNotice('')
      } else {
        const current = stateRef.current
        if (current) commitState({
          ...current,
          state_version: response.state_version,
          can_send: false,
          pending_event: response.event,
        })
        setNotice('Yêu cầu đang được xử lý. Bấm “Tiếp tục” để kiểm tra kết quả bằng đúng yêu cầu đã gửi.')
      }
      setError('')
      return true
    } catch (cause) {
      // 4xx means this exact payload was rejected. 409/5xx/timeouts keep it for safe replay.
      if (cause instanceof ApiError && cause.status >= 400 && cause.status < 500 && cause.status !== 409) {
        currentRecord.pendingEvent = null
        saveStored(key, currentRecord)
      }
      setError(cause instanceof ApiError && cause.status === 503 && cause.code === 'practice_content_not_approved'
        ? 'Nội dung luyện tập chưa được backend bật. Bài tập sẽ không chuyển sang chấm điểm giả lập.'
        : errorMessage(cause))
      return false
    }
  }, [commitMessages, commitState, key])

  const initialize = useCallback(async (force = false) => {
    if (activeKey.current !== key) {
      activeKey.current = key
      record.current = null
      stateRef.current = null
      setState(null)
      setMessages([])
      setError('')
      setNotice('')
    }
    if (!lessonId || !enabled) return
    // Writing the created session ID into the URL must not start another load
    // behind enabled buttons or replace the messages from a concurrent action.
    if (!force && stateRef.current && record.current?.sessionId === stateRef.current.session_id
      && (!resumeSessionId || resumeSessionId === stateRef.current.session_id)) return
    if (locked.current) return
    locked.current = true
    setBusy(true)
    try {
      let stored = record.current ?? readStored(key)
      if (!stored) {
        stored = {
          createBody: {
            mode,
            ...(mode === 'free_chat' ? {} : { current_lesson_id: lessonId }),
            title,
            tutor_config: { contract_version: 'week6.v1', client_session_id: crypto.randomUUID() },
          },
          sessionId: resumeSessionId ?? null,
          pendingEvent: null,
          messages: [],
        }
      } else if (resumeSessionId && stored.sessionId !== resumeSessionId) {
        stored = { ...stored, sessionId: resumeSessionId, pendingEvent: null, messages: [] }
      }
      record.current = stored
      saveStored(key, stored)

      let current: TutorSessionState
      if (stored.sessionId) current = await api.getTutorState(stored.sessionId)
      else {
        current = await api.createTutorSession(stored.createBody)
        stored = { ...stored, sessionId: current.session_id }
        record.current = stored
        saveStored(key, stored)
      }
      if (current.mode !== mode || (mode !== 'free_chat' && current.context.lesson_id !== lessonId)) {
        throw new Error('Phiên Backend không khớp với bài học đang mở.')
      }
      // PostgreSQL is authoritative, including after logout, cache loss, and
      // histories longer than the API's 50-message page. Never trust cached text.
      let history: Message[] = []
      let cursor: string | null = null
      do {
        const page = await api.messages(current.session_id, cursor)
        history = [...page.items, ...history]
        cursor = page.next_cursor
      } while (cursor)
      stored.messages = history
      saveStored(key, stored)
      commitState(current)
      setMessages(history)

      if (stored.pendingEvent) {
        await sendExact(stored.pendingEvent)
      } else if (current.pending_event) {
        setNotice('Backend có một yêu cầu đang chờ nhưng trình duyệt không còn payload gốc để phát lại. Hãy giữ nguyên phiên và tải lại sau khi khôi phục dữ liệu phiên.')
      }
    } catch (cause) {
      setError(cause instanceof ApiError && cause.status === 503 && cause.code === 'practice_content_not_approved'
        ? 'Nội dung luyện tập chưa được backend bật. Bài tập sẽ không chuyển sang chấm điểm giả lập.'
        : errorMessage(cause))
    } finally {
      locked.current = false
      setBusy(false)
    }
  }, [commitState, enabled, key, lessonId, mode, resumeSessionId, sendExact, title])

  useEffect(() => {
    mounted.current = true
    void initialize()
    return () => { mounted.current = false }
  }, [initialize])

  const act = useCallback(async (action: TutorAction, fields: Omit<TutorEventBody, 'contract_version' | 'client_event_id' | 'expected_state_version' | 'action'> = {}) => {
    const current = stateRef.current
    if (locked.current || !current) return false
    if (record.current?.pendingEvent) {
      setNotice('Đang phát lại yêu cầu đang chờ. Hãy bấm “Tiếp tục” để dùng lại đúng payload cũ.')
      return false
    }
    if (!current.can_send || !current.allowed_actions.includes(action)) return false
    const body: TutorEventBody = {
      contract_version: 'week6.v1',
      client_event_id: crypto.randomUUID(),
      expected_state_version: current.state_version,
      action,
      ...fields,
    }
    locked.current = true
    setBusy(true)
    setError('')
    setNotice('')
    try {
      if (record.current) {
        record.current.pendingEvent = body
        saveStored(key, record.current)
      }
      return await sendExact(body)
    } finally {
      locked.current = false
      setBusy(false)
    }
  }, [key, sendExact])

  const retry = useCallback(async () => {
    const pending = record.current?.pendingEvent
    if (pending) {
      if (locked.current) return
      locked.current = true
      setBusy(true)
      setError('')
      try {
        const sessionId = record.current?.sessionId
        if (sessionId) commitState(await api.getTutorState(sessionId))
        await sendExact(pending)
      } catch (cause) {
        setError(errorMessage(cause))
      }
      finally { locked.current = false; setBusy(false) }
      return
    }
    setBusy(true)
    setError('')
    await initialize(true)
  }, [commitState, initialize, sendExact])

  return { state, messages, busy, error, notice, act, retry }
}
