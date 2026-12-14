// @vitest-environment jsdom
import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { useTutorSession } from '../../../../frontend/src/lib/useTutorSession'

const mock = vi.hoisted(() => ({
  createTutorSession: vi.fn(),
  getTutorState: vi.fn(),
  getTutorMessages: vi.fn(),
  sendTutorEvent: vi.fn(),
}))

vi.mock('../../../../frontend/src/lib/api', () => {
  class ApiError extends Error {
    status: number
    code?: string
    constructor(message: string, status = 0) { super(message); this.status = status }
  }
  return { ApiError, api: mock, errorMessage: (error: unknown) => (error instanceof Error ? error.message : 'Lỗi') }
})

const state = (version = 1) => ({
  contract_version: 'week6.v1', session_id: 's1', state_version: version, session_status: 'active', mode: 'free_chat',
  context: { grade_level: 3, series_code: null, lesson_id: null }, context_ready: true, can_send: true, pending_event: null,
  allowed_actions: ['chat', 'set_context'], learning: { context_revision: 0, last_context_message_id: null },
})

afterEach(() => {
  for (const fn of Object.values(mock)) fn.mockReset()
  sessionStorage.clear()
})

describe('useTutorSession', () => {
  it('UT-TS-01 (BUG-02): URL nhận session_id của phiên vừa tạo thì không khởi tạo lại, act() vẫn gửi được', async () => {
    mock.createTutorSession.mockResolvedValue(state())
    mock.getTutorMessages.mockResolvedValue([])
    mock.sendTutorEvent.mockResolvedValue({ messages: [], state_after: state(2) })

    const { result, rerender } = renderHook(({ resume }: { resume?: string }) => useTutorSession('free_chat', 'chat-key', 'Gia sư', resume), {
      initialProps: {} as { resume?: string },
    })
    await waitFor(() => expect(result.current.state?.session_id).toBe('s1'))

    // FreeChat ghi session_id lên URL → hook nhận resumeSessionId = 's1'.
    rerender({ resume: 's1' })
    let sent: boolean | undefined
    await act(async () => { sent = await result.current.act('chat', { content: 'Internet là gì?' }) })

    expect(sent).toBe(true)
    expect(mock.sendTutorEvent).toHaveBeenCalledTimes(1)
    expect(mock.createTutorSession).toHaveBeenCalledTimes(1)
    expect(mock.getTutorState).not.toHaveBeenCalled()
  })

  it('UT-TS-02: retry() vẫn tải lại phiên từ máy chủ', async () => {
    mock.createTutorSession.mockResolvedValue(state())
    mock.getTutorMessages.mockResolvedValue([])
    mock.getTutorState.mockResolvedValue(state(5))

    const { result } = renderHook(() => useTutorSession('free_chat', 'chat-key', 'Gia sư'))
    await waitFor(() => expect(result.current.state?.session_id).toBe('s1'))
    await act(async () => { await result.current.retry() })

    expect(mock.getTutorState).toHaveBeenCalledWith('s1')
    expect(result.current.state?.state_version).toBe(5)
    expect(result.current.busy).toBe(false)
  })

  it.each(['practice_outdated', 'data_revision_conflict'])('UT-TS-03: phiên luyện tập cũ báo %s → tự mở phiên mới với mã phiên khách mới', async (code) => {
    const { ApiError } = await import('../../../../frontend/src/lib/api')
    const outdated = new ApiError('Phiên cũ', 409)
    outdated.code = code
    mock.getTutorState.mockRejectedValue(outdated)
    const practice = { ...state(), session_id: 's-new', mode: 'practice', context: { grade_level: 3, series_code: 'CD', lesson_id: 'L1' },
      allowed_actions: ['practice_start'], learning: { phase: 'not_started' } }
    mock.createTutorSession.mockResolvedValue(practice)

    const { result } = renderHook(() => useTutorSession('practice', 'L1', 'Luyện tập', 's-old'))
    await waitFor(() => expect(result.current.state?.session_id).toBe('s-new'))

    expect(mock.getTutorState).toHaveBeenCalledWith('s-old')
    expect(mock.createTutorSession).toHaveBeenCalledTimes(1)
    const body = mock.createTutorSession.mock.calls[0][0]
    expect(body).toMatchObject({ mode: 'practice', current_lesson_id: 'L1' })
    expect(result.current.error).toBe('')
  })

  it('UT-TS-04: lỗi khác khi tải phiên luyện tập thì báo lỗi, không tự tạo phiên mới', async () => {
    const { ApiError } = await import('../../../../frontend/src/lib/api')
    mock.getTutorState.mockRejectedValue(new ApiError('Mất mạng', 0))
    const { result } = renderHook(() => useTutorSession('practice', 'L1', 'Luyện tập', 's-old'))
    await waitFor(() => expect(result.current.error).toBe('Mất mạng'))
    expect(mock.createTutorSession).not.toHaveBeenCalled()
  })
})
