
import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import type { ReactNode } from 'react'

const mocks = vi.hoisted(() => ({
  sessions: vi.fn(),
  session: vi.fn(),
  messages: vi.fn(),
  createSession: vi.fn(),
  closeSession: vi.fn(),
  resumeSession: vi.fn(),
  renameSession: vi.fn(),
  streamMessage: vi.fn(),
  createTutorSession: vi.fn(),
  getTutorState: vi.fn(),
  sendTutorEvent: vi.fn(),
}))

vi.mock('./api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./api')>()

  return {
    ...actual,
    api: {
      ...actual.api,
      sessions: mocks.sessions,
      session: mocks.session,
      messages: mocks.messages,
      createSession: mocks.createSession,
      closeSession: mocks.closeSession,
      resumeSession: mocks.resumeSession,
      renameSession: mocks.renameSession,
      streamMessage: mocks.streamMessage,
      createTutorSession: mocks.createTutorSession,
      getTutorState: mocks.getTutorState,
      sendTutorEvent: mocks.sendTutorEvent,
    },
  }
})

import { ApiError, type LearningSession, type Message } from './api'
import { useTutor } from './useTutor'

const testSession: LearningSession = {
  id: 'session-1',
  current_lesson_id: null,
  mode: 'free_chat',
  status: 'active',
  started_at: '2026-01-01T00:00:00Z',
  ended_at: null,
  title: 'Local test',
  updated_at: '2026-01-01T00:00:00Z',
}

function makeMessage(
  id: string,
  role: 'user' | 'assistant',
  content: string,
): Message {
  return {
    id,
    session_id: 'session-1',
    role,
    content,
    created_at: '2026-01-01T00:00:00Z',
    is_demo: false,
  }
}

function wrapper({ children }: { children: ReactNode }) {
  return <MemoryRouter>{children}</MemoryRouter>
}

describe('useTutor', () => {
  beforeEach(() => {
    vi.resetAllMocks()
    sessionStorage.clear()

    mocks.sessions.mockResolvedValue({
      items: [testSession],
      next_cursor: null,
    })

    mocks.session.mockResolvedValue(testSession)

    mocks.messages.mockResolvedValue({
      items: [],
      next_cursor: null,
    })

    mocks.streamMessage.mockResolvedValue(null)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('updates the selected book before sending a history-screen question', async () => {
    const state = { session_id: testSession.id, state_version: 0, can_send: true, allowed_actions: ['chat', 'set_context'], pending_event: null, context: { grade_level: 3, series_code: 'CD' } }
    mocks.getTutorState.mockResolvedValue(state)
    mocks.sendTutorEvent.mockResolvedValueOnce({ state_after: { ...state, state_version: 1, context: { grade_level: 3, series_code: 'KNTT' } }, messages: [] })
      .mockResolvedValueOnce({ state_after: { ...state, state_version: 2 }, messages: [makeMessage('reply', 'assistant', 'Thử nghiệm')] })
    const { result } = renderHook(() => useTutor(true, 3, 'KNTT'), { wrapper })
    await waitFor(() => expect(result.current.canSend).toBe(true))
    await act(async () => { await result.current.sendMessage('Thông tin là gì?') })
    expect(mocks.sendTutorEvent).toHaveBeenNthCalledWith(1, testSession.id, expect.objectContaining({ action: 'set_context', context: { grade_level: 3, series_code: 'KNTT' }, expected_state_version: 0 }))
    expect(mocks.sendTutorEvent).toHaveBeenNthCalledWith(2, testSession.id, expect.objectContaining({ action: 'chat', expected_state_version: 1 }))
  })

  it('loads sessions and enables sending when history is ready', async () => {
    const { result } = renderHook(() => useTutor(), { wrapper })

    await waitFor(() => {
      expect(result.current.historyReady).toBe(true)
      expect(result.current.busy).toBe(false)
    })

    expect(result.current.active?.id).toBe('session-1')
    expect(result.current.canSend).toBe(true)
    expect(mocks.sessions).toHaveBeenCalled()
    expect(mocks.session).toHaveBeenCalledWith(
      'session-1',
      expect.any(AbortSignal),
    )
  })

  it('sends from the history screen through Week 6 while preserving a legacy conversation', async () => {
    const state = { session_id: 'week6-session', state_version: 0, can_send: true, allowed_actions: ['chat'], pending_event: null, context: { grade_level: 3, series_code: 'CD' } }
    mocks.getTutorState.mockRejectedValueOnce(new ApiError('Not found', 404)).mockResolvedValue(state)
    mocks.createTutorSession.mockResolvedValue(state)
    mocks.session.mockResolvedValueOnce(testSession).mockResolvedValueOnce(testSession)
      .mockResolvedValue({ ...testSession, id: state.session_id })
    mocks.sendTutorEvent.mockResolvedValue({ state_after: { ...state, state_version: 1 }, messages: [makeMessage('reply', 'assistant', 'Phản hồi thử nghiệm')] })
    const { result } = renderHook(() => useTutor(true), { wrapper })
    await waitFor(() => expect(result.current.canSend).toBe(true))
    await act(async () => { await result.current.sendMessage('Máy tính gồm những bộ phận nào?') })
    expect(mocks.streamMessage).not.toHaveBeenCalled()
    expect(mocks.createTutorSession).toHaveBeenCalledOnce()
    expect(mocks.sendTutorEvent).toHaveBeenCalledWith('week6-session', expect.objectContaining({ action: 'chat', expected_state_version: 0 }))
    expect(result.current.messages.at(-1)?.content).toBe('Phản hồi thử nghiệm')
    expect(result.current.notice).toContain('Hội thoại cũ vẫn được giữ')
  })

  it('replays the identical Week 6 event after an uncertain send instead of duplicating it', async () => {
    const state = { session_id: testSession.id, state_version: 2, can_send: true, allowed_actions: ['chat'], pending_event: null, context: { grade_level: 3, series_code: 'CD' } }
    mocks.getTutorState.mockResolvedValue(state)
    mocks.sendTutorEvent.mockRejectedValueOnce(new ApiError('Lost response', 0, true))
      .mockResolvedValueOnce({ state_after: { ...state, state_version: 3 }, messages: [makeMessage('reply', 'assistant', 'Đã nhận')] })
    const { result } = renderHook(() => useTutor(true), { wrapper })
    await waitFor(() => expect(result.current.canSend).toBe(true))
    await act(async () => { await result.current.sendMessage('Once') })
    expect(result.current.canSend).toBe(false)
    await act(async () => { await result.current.refreshHistory() })
    expect(mocks.sendTutorEvent).toHaveBeenCalledTimes(2)
    expect(mocks.sendTutorEvent.mock.calls[1]).toEqual(mocks.sendTutorEvent.mock.calls[0])
    expect(result.current.messages.at(-1)?.content).toBe('Đã nhận')
    expect(result.current.needsReview).toBe(false)
  })

  it('displays the full API response when history synchronization fails', async () => {
    const assistantMessage = makeMessage(
      'assistant-1',
      'assistant',
      'Hello from API',
    )

    mocks.streamMessage.mockImplementationOnce(async (_id, _content, onDelta) => {
      onDelta('Hello from API')
      return assistantMessage
    })

    mocks.messages
      .mockResolvedValueOnce({ items: [], next_cursor: null })
      .mockRejectedValueOnce(new Error('History unavailable'))

    const { result } = renderHook(() => useTutor(), { wrapper })

    await waitFor(() => {
      expect(result.current.canSend).toBe(true)
    })

    await act(async () => {
      await result.current.sendMessage('  Hi  ')
    })

    expect(result.current.messages.map(({ role, content }) => ({ role, content }))).toEqual([
      { role: 'user', content: 'Hi' },
      { role: 'assistant', content: 'Hello from API' },
    ])
    expect(result.current.notice).toContain('Lịch sử chưa đồng bộ')
    expect(result.current.busy).toBe(false)
    expect(mocks.streamMessage).toHaveBeenCalledWith('session-1', 'Hi', expect.any(Function))
  })

  it('synchronizes messages with the server history after sending', async () => {
    const userMessage = makeMessage('user-1', 'user', 'Hi')
    const assistantMessage = makeMessage(
      'assistant-1',
      'assistant',
      'Hello from server',
    )

    mocks.streamMessage.mockImplementationOnce(async (_id, _content, onDelta) => {
      onDelta('Hello from server')
      return assistantMessage
    })

    mocks.messages
      .mockResolvedValueOnce({ items: [], next_cursor: null })
      .mockResolvedValueOnce({
        items: [userMessage, assistantMessage],
        next_cursor: null,
      })

    const { result } = renderHook(() => useTutor(), { wrapper })

    await waitFor(() => {
      expect(result.current.canSend).toBe(true)
    })

    await act(async () => {
      await result.current.sendMessage('Hi')
    })

    expect(result.current.messages).toEqual([
      userMessage,
      assistantMessage,
    ])
    expect(result.current.messages[1].content).toBe('Hello from server')
    expect(result.current.busy).toBe(false)
  })

  it('keeps pending messages and requires history review after an uncertain error', async () => {
    mocks.streamMessage.mockRejectedValue(
      new ApiError('Connection interrupted', 0, true),
    )

    const { result } = renderHook(() => useTutor(), { wrapper })

    await waitFor(() => {
      expect(result.current.canSend).toBe(true)
    })

    await act(async () => {
      await result.current.sendMessage('My question')
    })

    expect(result.current.needsReview).toBe(true)
    expect(result.current.canSend).toBe(false)
    expect(result.current.messages).toHaveLength(2)
    expect(result.current.messages[0].content).toBe('My question')
    expect(result.current.messages[1].role).toBe('assistant')
    expect(result.current.error).toContain('Tải lại lịch sử')
    expect(result.current.busy).toBe(false)
  })

  it('removes pending messages and restores input after a definite error', async () => {
    mocks.streamMessage.mockRejectedValue(
      new ApiError('Invalid request', 400, false),
    )

    const { result } = renderHook(() => useTutor(), { wrapper })

    await waitFor(() => {
      expect(result.current.canSend).toBe(true)
    })

    await act(async () => {
      await result.current.sendMessage('Try again')
    })

    expect(result.current.messages).toHaveLength(0)
    expect(result.current.input).toBe('Try again')
    expect(result.current.needsReview).toBe(false)
    expect(result.current.error).toBe('Invalid request')
    expect(result.current.busy).toBe(false)
    expect(result.current.canSend).toBe(true)
  })
  it('reopens a closed session before one streamed send despite double click', async () => {
    mocks.session.mockResolvedValue({ ...testSession, status: 'completed' })
    let resolve!: (value: LearningSession) => void
    mocks.resumeSession.mockImplementationOnce(() => new Promise<LearningSession>((done) => { resolve = done }))
    const { result } = renderHook(() => useTutor(), { wrapper })
    await waitFor(() => expect(result.current.canSend).toBe(true))
    await act(async () => {
      const first = result.current.sendMessage('Continue')
      const second = result.current.sendMessage('Continue')
      expect(mocks.resumeSession).toHaveBeenCalledTimes(1)
      expect(mocks.streamMessage).not.toHaveBeenCalled()
      resolve(testSession)
      await Promise.all([first, second])
    })
    expect(mocks.streamMessage).toHaveBeenCalledExactlyOnceWith('session-1', 'Continue', expect.any(Function))
  })

  it('requires a manual send after reviewing uncertain resume and preserves the draft', async () => {
    mocks.session.mockResolvedValueOnce({ ...testSession, status: 'abandoned' }).mockResolvedValue(testSession)
    mocks.resumeSession.mockRejectedValueOnce(new ApiError('Resume response lost', 0, true))
    const { result } = renderHook(() => useTutor(), { wrapper })
    await waitFor(() => expect(result.current.canSend).toBe(true))
    await act(async () => { await result.current.sendMessage('Draft') })
    expect(result.current.input).toBe('Draft')
    expect(result.current.needsReview).toBe(true)
    expect(result.current.messages).toHaveLength(0)
    expect(mocks.streamMessage).not.toHaveBeenCalled()
    await act(async () => { await result.current.refreshHistory() })
    expect(result.current.input).toBe('Draft')
    expect(mocks.streamMessage).not.toHaveBeenCalled()
    await act(async () => { await result.current.sendMessage(result.current.input) })
    expect(mocks.streamMessage).toHaveBeenCalledTimes(1)
    expect(mocks.resumeSession).toHaveBeenCalledTimes(1)
  })

  it('replaces uncertain pending messages with stored history without another POST', async () => {
    mocks.streamMessage.mockRejectedValueOnce(new ApiError('Lost response', 0, true))
    const saved = makeMessage('saved-user', 'user', 'Once')
    mocks.messages.mockResolvedValueOnce({ items: [], next_cursor: null }).mockResolvedValue({ items: [saved], next_cursor: null })
    const { result } = renderHook(() => useTutor(), { wrapper })
    await waitFor(() => expect(result.current.canSend).toBe(true))
    await act(async () => { await result.current.sendMessage('Once') })
    await act(async () => { await result.current.sendMessage('Once') })
    expect(result.current.needsReview).toBe(true)
    expect(mocks.streamMessage).toHaveBeenCalledTimes(1)
    await act(async () => { await result.current.refreshHistory() })
    expect(result.current.messages).toEqual([saved])
    expect(result.current.input).toBe('')
    expect(mocks.streamMessage).toHaveBeenCalledTimes(1)
  })

  it('does not resend when session list refresh fails after a successful POST', async () => {
    mocks.sessions.mockResolvedValueOnce({ items: [testSession], next_cursor: null }).mockRejectedValueOnce(new Error('List unavailable'))
    const saved = makeMessage('saved-user', 'user', 'Once')
    mocks.streamMessage.mockResolvedValueOnce(null)
    mocks.messages.mockResolvedValueOnce({ items: [], next_cursor: null }).mockResolvedValue({ items: [saved], next_cursor: null })
    const { result } = renderHook(() => useTutor(), { wrapper })
    await waitFor(() => expect(result.current.canSend).toBe(true))
    await act(async () => { await result.current.sendMessage('Once') })
    expect(result.current.needsReview).toBe(false)
    expect(result.current.input).toBe('')
    expect(result.current.messages).toEqual([saved])
    expect(mocks.streamMessage).toHaveBeenCalledTimes(1)
  })

  it('restarts activity pagination after 409 without appending stale pages', async () => {
    const latest = { ...testSession, id: 'session-2', title: 'Latest' }
    mocks.sessions.mockResolvedValueOnce({ items: [testSession], next_cursor: 'old-cursor' })
      .mockRejectedValueOnce(new ApiError('Changed', 409, false, 'session_list_changed'))
      .mockResolvedValueOnce({ items: [latest], next_cursor: 'new-cursor' })
    const { result } = renderHook(() => useTutor(), { wrapper })
    await waitFor(() => expect(result.current.canSend).toBe(true))
    await act(async () => { await result.current.moreSessions() })
    expect(result.current.sessions).toEqual([latest])
    expect(result.current.sessionCursor).toBe('new-cursor')
    expect(result.current.active?.id).toBe('session-1')
  })

  it('renames the active session and keeps the original creation time', async () => {
    const renamed = { ...testSession, title: 'Renamed', updated_at: '2026-02-01T00:00:00Z' }
    mocks.renameSession.mockResolvedValueOnce(renamed)
    mocks.sessions.mockResolvedValueOnce({ items: [testSession], next_cursor: null })
      .mockResolvedValueOnce({ items: [renamed], next_cursor: null })
    const { result } = renderHook(() => useTutor(), { wrapper })
    await waitFor(() => expect(result.current.canSend).toBe(true))
    await act(async () => { expect(await result.current.renameSession('Renamed')).toBe(true) })
    expect(mocks.renameSession).toHaveBeenCalledExactlyOnceWith('session-1', 'Renamed')
    expect(result.current.active?.started_at).toBe(testSession.started_at)
    expect(result.current.active?.title).toBe('Renamed')
  })

  it('uses the matching cursor when TV3 history sync replaces the latest page', async () => {
    const old = makeMessage('older', 'user', 'Old')
    const latest = makeMessage('latest', 'user', 'Latest')
    const sent = makeMessage('sent', 'user', 'New')
    mocks.messages.mockResolvedValueOnce({ items: [latest], next_cursor: 'older-page' })
      .mockResolvedValueOnce({ items: [old], next_cursor: 'before-old' })
      .mockResolvedValueOnce({ items: [latest, sent], next_cursor: 'after-send-page' })
      .mockResolvedValueOnce({ items: [old], next_cursor: null })
    mocks.streamMessage.mockResolvedValueOnce(null)
    const { result } = renderHook(() => useTutor(), { wrapper })
    await waitFor(() => expect(result.current.canSend).toBe(true))
    await act(async () => { await result.current.olderMessages() })
    expect(result.current.messages).toEqual([old, latest])
    await act(async () => { await result.current.sendMessage('New') })
    expect(result.current.messageCursor).toBe('after-send-page')
    await act(async () => { await result.current.olderMessages() })
    expect(mocks.messages).toHaveBeenLastCalledWith('session-1', 'after-send-page')
    expect(result.current.messages).toEqual([old, latest, sent])
    expect(mocks.streamMessage).toHaveBeenCalledTimes(1)
  })

})
