
import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import type { ReactNode } from 'react'

const mocks = vi.hoisted(() => ({
  sessions: vi.fn(),
  session: vi.fn(),
  messages: vi.fn(),
  streamMessage: vi.fn(),
  createSession: vi.fn(),
  closeSession: vi.fn(),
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
      streamMessage: mocks.streamMessage,
      createSession: mocks.createSession,
      closeSession: mocks.closeSession,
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
    vi.clearAllMocks()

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

  it('appends delta chunks to the pending assistant message', async () => {
    // Chỉ lần tải lịch sử sau khi gửi tin nhắn bị lỗi.
    // Nhờ đó có thể kiểm tra nội dung delta trước khi đồng bộ lịch sử.
    mocks.messages
      .mockResolvedValueOnce({ items: [], next_cursor: null })
      .mockRejectedValueOnce(new Error('History unavailable'))

    mocks.streamMessage.mockImplementation(
      async (
        _id: string,
        _content: string,
        onDelta: (text: string) => void,
      ) => {
        onDelta('Hello ')
        onDelta('world')
        return null
      },
    )

    const { result } = renderHook(() => useTutor(), { wrapper })

    await waitFor(() => {
      expect(result.current.canSend).toBe(true)
    })

    await act(async () => {
      await result.current.sendMessage('  Hi  ')
    })

    expect(result.current.messages).toHaveLength(2)
    expect(result.current.messages[0]).toMatchObject({
      role: 'user',
      content: 'Hi',
    })
    expect(result.current.messages[1]).toMatchObject({
      role: 'assistant',
      content: 'Hello world',
    })
    expect(result.current.notice).toContain('Lịch sử chưa đồng bộ')
    expect(result.current.busy).toBe(false)
    expect(result.current.canSend).toBe(true)
    expect(mocks.streamMessage).toHaveBeenCalledWith(
      'session-1',
      'Hi',
      expect.any(Function),
    )
  })

  it('replaces the pending assistant message with the final server message', async () => {
    const userMessage = makeMessage('user-1', 'user', 'Hi')
    const assistantMessage = makeMessage(
      'assistant-1',
      'assistant',
      'Hello from server',
    )

    mocks.streamMessage.mockImplementation(
      async (
        _id: string,
        _content: string,
        onDelta: (text: string) => void,
      ) => {
        onDelta('Hello')
        return assistantMessage
      },
    )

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
})
