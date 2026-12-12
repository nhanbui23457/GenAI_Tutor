
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { api, tokenStore, type Message } from '../../../../frontend/src/lib/api'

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
        role: 'student',
      },
    })

    vi.stubGlobal('fetch', vi.fn())
  })

  afterEach(() => {
    vi.useRealTimers()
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
  it('does not POST when already aborted', async () => {
    const abort = new AbortController()
    abort.abort()
    await expect(api.streamMessage('session-1', 'Hi', vi.fn(), abort.signal)).rejects.toMatchObject({ uncertain: false })
    expect(fetch).not.toHaveBeenCalled()
  })

  it('marks abort after dispatch but before headers as uncertain without retry', async () => {
    vi.mocked(fetch).mockImplementationOnce((_url, options) => new Promise((_resolve, reject) => {
      options?.signal?.addEventListener('abort', () => reject(new DOMException('Abort', 'AbortError')))
    }))
    const abort = new AbortController()
    const request = api.streamMessage('session-1', 'Hi', vi.fn(), abort.signal)
    const rejected = expect(request).rejects.toMatchObject({ uncertain: true })
    abort.abort()
    await rejected
    expect(fetch).toHaveBeenCalledTimes(1)
  })

  it.each(['abort', 'logout', 'timeout'] as const)('cancels a silent reader on %s without another POST', async (reason) => {
    if (reason === 'timeout') vi.useFakeTimers()
    const cancel = vi.fn()
    const body = new ReadableStream<Uint8Array>({ cancel })
    vi.mocked(fetch).mockResolvedValueOnce(new Response(body, { headers: { 'Content-Type': 'text/event-stream' } }))
    const abort = new AbortController()
    const onDelta = vi.fn()
    const request = api.streamMessage('session-1', 'Hi', onDelta, abort.signal)
    const rejected = expect(request).rejects.toMatchObject(reason === 'logout' ? { status: 401 } : { uncertain: true })
    await Promise.resolve()
    await Promise.resolve()
    if (reason === 'logout') tokenStore.clear()
    else if (reason === 'abort') abort.abort()
    else await vi.advanceTimersByTimeAsync(20001)
    await rejected
    expect(cancel).toHaveBeenCalledTimes(1)
    expect(onDelta).not.toHaveBeenCalled()
    expect(fetch).toHaveBeenCalledTimes(1)
  })

  function nextLogin() {
    tokenStore.save({ access_token: 'next-test-token', token_type: 'bearer', expires_in: 3600,
      student: { id: 'next-student', email: 'next@example.com', name: 'Next', avatar_url: null,
        created_at: '2026-01-01T00:00:00Z', role: 'student' } })
  }

  it('does not deliver buffered delta/done after the account changes', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(streamResponse([
      sse({ type: 'delta', content: 'first' }) + sse({ type: 'delta', content: 'private late' }) + sse({ type: 'done', message: createMessage() }),
    ]))
    const onDelta = vi.fn(() => nextLogin())
    await expect(api.streamMessage('session-1', 'Hi', onDelta)).rejects.toMatchObject({ status: 401 })
    expect(onDelta).toHaveBeenCalledTimes(1)
    expect(tokenStore.get()).toBe('next-test-token')
    expect(fetch).toHaveBeenCalledTimes(1)
  })

  it('does not clear a new login when an old request returns 401', async () => {
    let resolve!: (response: Response) => void
    vi.mocked(fetch).mockImplementationOnce(() => new Promise<Response>((done) => { resolve = done }))
    const request = api.streamMessage('session-1', 'Hi', vi.fn())
    const rejected = expect(request).rejects.toMatchObject({ status: 401 })
    nextLogin()
    resolve(new Response('{}', { status: 401 }))
    await rejected
    expect(tokenStore.get()).toBe('next-test-token')
  })

  it('decodes UTF-8 split at every byte and CRLF event boundaries', async () => {
    const content = 'Tiếng Việt 😀'
    const bytes = encoder.encode(sse({ type: 'delta', content }).replaceAll('\n', '\r\n') + sse({ type: 'done', message: createMessage() }))
    const body = new ReadableStream<Uint8Array>({ start(controller) {
      for (const byte of bytes) controller.enqueue(Uint8Array.of(byte))
      controller.close()
    } })
    vi.mocked(fetch).mockResolvedValueOnce(new Response(body, { headers: { 'Content-Type': 'text/event-stream' } }))
    const onDelta = vi.fn()
    await api.streamMessage('session-1', 'Hi', onDelta)
    expect(onDelta).toHaveBeenCalledExactlyOnceWith(content)
  })

  it('releases an open stream after done', async () => {
    const cancel = vi.fn()
    const body = new ReadableStream<Uint8Array>({ start(controller) {
      controller.enqueue(encoder.encode(sse({ type: 'done', message: createMessage() })))
    }, cancel })
    vi.mocked(fetch).mockResolvedValueOnce(new Response(body, { headers: { 'Content-Type': 'text/event-stream' } }))
    expect(await api.streamMessage('session-1', 'Hi', vi.fn())).toEqual(createMessage())
    expect(cancel).toHaveBeenCalledTimes(1)
  })

  it('does not retry or fall back after a network error following delta', async () => {
    let pulls = 0
    const body = new ReadableStream<Uint8Array>({ pull(controller) {
      if (pulls++ === 0) controller.enqueue(encoder.encode(sse({ type: 'delta', content: 'partial' })))
      else controller.error(new TypeError('Disconnected'))
    } })
    vi.mocked(fetch).mockResolvedValueOnce(new Response(body, { headers: { 'Content-Type': 'text/event-stream' } }))
    const onDelta = vi.fn()
    await expect(api.streamMessage('session-1', 'Hi', onDelta)).rejects.toMatchObject({ uncertain: true })
    expect(onDelta).toHaveBeenCalledExactlyOnceWith('partial')
    expect(fetch).toHaveBeenCalledTimes(1)
  })

  it('preserves HTTP error code without pretending that a rejected request was saved', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ detail: { code: 'session_closed', message: 'Closed' } }), { status: 409 }))
    await expect(api.streamMessage('session-1', 'Hi', vi.fn())).rejects.toMatchObject({ status: 409, code: 'session_closed', uncertain: false })
  })

  it('discards a late JSON response from a previous account', async () => {
    vi.mocked(fetch).mockImplementationOnce(async () => {
      nextLogin()
      return new Response(JSON.stringify({ name: 'Private former account' }))
    })
    await expect(api.me()).rejects.toMatchObject({ status: 401 })
    expect(tokenStore.get()).toBe('next-test-token')
  })

  it('does not retry JSON POST when its response is lost', async () => {
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError('Disconnected'))
    await expect(api.send('session-1', 'Hi')).rejects.toMatchObject({ uncertain: true })
    expect(fetch).toHaveBeenCalledTimes(1)
  })

})
