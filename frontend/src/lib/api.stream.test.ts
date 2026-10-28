
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { api, tokenStore, type Message } from './api'

const encoder = new TextEncoder()

function createMessage(): Message {
  return {
    id: 'message-1',
    session_id: 'session-1',
    role: 'assistant',
    content: 'Hello world',
    created_at: '2026-01-01T00:00:00Z',
    is_demo: true,
  }
}

function streamResponse(
  events: string[],
  contentType = 'text/event-stream',
) {
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const event of events) {
        controller.enqueue(encoder.encode(event))
      }
      controller.close()
    },
  })

  return new Response(body, {
    status: 200,
    headers: { 'Content-Type': contentType },
  })
}

function sse(data: unknown) {
  return `data: ${JSON.stringify(data)}\n\n`
}

describe('api.streamMessage', () => {
  beforeEach(() => {
    sessionStorage.clear()

    tokenStore.save({
      access_token: 'test-token',
      token_type: 'bearer',
      expires_in: 3600,
      student: {
        id: 'student-1',
        email: 'test@example.com',
        name: 'Test Student',
        avatar_url: null,
        created_at: '2026-01-01T00:00:00Z',
      },
    })

    vi.stubGlobal('fetch', vi.fn())
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('receives delta events and returns the final message', async () => {
    const message = createMessage()

    vi.mocked(fetch).mockResolvedValueOnce(
      streamResponse([
        sse({ type: 'delta', content: 'Hello ' }),
        sse({ type: 'delta', content: 'world' }),
        sse({ type: 'done', message }),
      ]),
    )

    const onDelta = vi.fn()

    const result = await api.streamMessage(
      'session-1',
      'Hi',
      onDelta,
    )

    expect(onDelta).toHaveBeenCalledTimes(2)
    expect(onDelta).toHaveBeenNthCalledWith(1, 'Hello ')
    expect(onDelta).toHaveBeenNthCalledWith(2, 'world')
    expect(result).toEqual(message)

    expect(fetch).toHaveBeenCalledWith(
      '/api/v1/learning-sessions/session-1/messages/stream',
      expect.objectContaining({
        method: 'POST',
        headers: expect.objectContaining({
          Accept: 'text/event-stream',
          Authorization: 'Bearer test-token',
        }),
      }),
    )
  })

  it('supports a stream split across network chunks', async () => {
    const message = createMessage()
    const event = sse({ type: 'delta', content: 'Hello' })

    vi.mocked(fetch).mockResolvedValueOnce(
      streamResponse([
        event.slice(0, 12),
        event.slice(12),
        sse({ type: 'done', message }),
      ]),
    )

    const onDelta = vi.fn()

    const result = await api.streamMessage(
      'session-1',
      'Hi',
      onDelta,
    )

    expect(onDelta).toHaveBeenCalledWith('Hello')
    expect(result).toEqual(message)
  })

  it('returns null when the stream completes without a message', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      streamResponse([
        sse({ type: 'delta', content: 'Answer' }),
        'data: [DONE]\n\n',
      ]),
    )

    const onDelta = vi.fn()

    const result = await api.streamMessage(
      'session-1',
      'Hi',
      onDelta,
    )

    expect(onDelta).toHaveBeenCalledWith('Answer')
    expect(result).toBeNull()
  })

  it('throws ApiError when the stream sends an error event', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      streamResponse([
        sse({ type: 'error', message: 'AI service unavailable' }),
      ]),
    )

    await expect(
      api.streamMessage('session-1', 'Hi', vi.fn()),
    ).rejects.toMatchObject({
      name: 'ApiError',
      message: 'AI service unavailable',
      uncertain: true,
    })
  })

  it('rejects a response that is not SSE', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      streamResponse(['Not an SSE stream'], 'application/json'),
    )

    await expect(
      api.streamMessage('session-1', 'Hi', vi.fn()),
    ).rejects.toMatchObject({
      name: 'ApiError',
      message: 'Máy chủ chưa trả về dữ liệu Stream SSE hợp lệ.',
      uncertain: true,
    })
  })

  it('rejects malformed JSON in a stream event', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      streamResponse(['data: {invalid json}\n\n']),
    )

    await expect(
      api.streamMessage('session-1', 'Hi', vi.fn()),
    ).rejects.toMatchObject({
      name: 'ApiError',
      message: 'Dữ liệu Stream không đúng định dạng JSON.',
      uncertain: true,
    })
  })

  it('rejects a stream that ends before completion', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      streamResponse([
        sse({ type: 'delta', content: 'Partial answer' }),
      ]),
    )

    await expect(
      api.streamMessage('session-1', 'Hi', vi.fn()),
    ).rejects.toMatchObject({
      name: 'ApiError',
      message: 'Luồng kết thúc trước khi máy chủ xác nhận hoàn tất.',
      uncertain: true,
    })
  })

  it('does not send a request without an access token', async () => {
    tokenStore.clear()

    await expect(
      api.streamMessage('session-1', 'Hi', vi.fn()),
    ).rejects.toMatchObject({
      name: 'ApiError',
      status: 401,
    })

    expect(fetch).not.toHaveBeenCalled()
  })
})
