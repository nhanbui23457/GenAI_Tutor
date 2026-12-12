// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { api, ApiError, AUTH_EXPIRED_EVENT, errorMessage, tokenStore } from '../../../../frontend/src/lib/api'

const student = { id: 's1', email: 'em@example.com', name: 'Em', avatar_url: null, created_at: '2026-01-01T00:00:00Z', role: 'student' as const }
const reply = (status: number, body: unknown) => new Response(body === null ? null : JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
const fetchMock = vi.fn<typeof fetch>()

beforeEach(() => { vi.stubGlobal('fetch', fetchMock) })
afterEach(() => { fetchMock.mockReset(); vi.unstubAllGlobals(); sessionStorage.clear() })

function login(expiresIn = 3600) {
  tokenStore.save({ access_token: 'token-1', token_type: 'bearer', expires_in: expiresIn, student })
}

describe('errorMessage', () => {
  it('UT-API-01: lấy message của Error, còn lại trả câu mặc định', () => {
    expect(errorMessage(new Error('Lỗi A'))).toBe('Lỗi A')
    expect(errorMessage('chuỗi')).toBe('Có lỗi xảy ra. Vui lòng thử lại.')
  })
})

describe('tokenStore', () => {
  it('UT-API-02: lưu token và thời điểm hết hạn vào sessionStorage, clear thì xóa', () => {
    login(60)
    expect(tokenStore.get()).toBe('token-1')
    expect(tokenStore.expiresAt()).toBeGreaterThan(Date.now())
    tokenStore.clear()
    expect(tokenStore.get()).toBeNull()
    expect(tokenStore.expiresAt()).toBe(0)
  })
})

describe('request', () => {
  it('UT-API-03: gửi Bearer token khi gọi API cần đăng nhập', async () => {
    login()
    fetchMock.mockResolvedValue(reply(200, student))
    await expect(api.me()).resolves.toEqual(student)
    const headers = new Headers(fetchMock.mock.calls[0][1]?.headers)
    expect(headers.get('Authorization')).toBe('Bearer token-1')
  })

  it('UT-API-04: chưa đăng nhập thì không gọi mạng, báo hết phiên', async () => {
    const expired = vi.fn()
    window.addEventListener(AUTH_EXPIRED_EVENT, expired)
    await expect(api.me()).rejects.toMatchObject({ status: 401 })
    expect(fetchMock).not.toHaveBeenCalled()
    expect(expired).toHaveBeenCalledTimes(1)
    window.removeEventListener(AUTH_EXPIRED_EVENT, expired)
  })

  it('UT-API-05: token đã quá hạn thì xóa token, không gọi mạng', async () => {
    login(-1)
    await expect(api.me()).rejects.toMatchObject({ status: 401 })
    expect(fetchMock).not.toHaveBeenCalled()
    expect(tokenStore.get()).toBeNull()
  })

  it('UT-API-06: máy chủ trả 401 thì đăng xuất', async () => {
    login()
    fetchMock.mockResolvedValue(reply(401, { detail: 'Unauthorized' }))
    await expect(api.me()).rejects.toThrow('Phiên đăng nhập đã hết hạn')
    expect(tokenStore.get()).toBeNull()
  })

  it('UT-API-07: 401 do nhập sai mật khẩu hiện tại thì KHÔNG đăng xuất', async () => {
    login()
    fetchMock.mockResolvedValue(reply(401, { detail: { code: 'current_password_invalid', message: 'Mật khẩu hiện tại không đúng.' } }))
    await expect(api.changePassword('sai', 'moi12345')).rejects.toThrow('Mật khẩu hiện tại không đúng.')
    expect(tokenStore.get()).toBe('token-1')
  })

  it('UT-API-08: đăng nhập sai hiện thông báo của máy chủ', async () => {
    fetchMock.mockResolvedValue(reply(401, { detail: { code: 'invalid_credentials', message: 'Email hoặc mật khẩu không đúng.' } }))
    await expect(api.login('em@example.com', 'sai')).rejects.toThrow('Email hoặc mật khẩu không đúng.')
  })

  it('UT-API-09: lỗi mạng đổi thành câu "Không kết nối được máy chủ"', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'))
    const error = await api.login('em@example.com', 'x').catch((cause: unknown) => cause)
    expect(error).toBeInstanceOf(ApiError)
    expect((error as ApiError).message).toMatch(/^Không kết nối được máy chủ/)
    expect((error as ApiError).uncertain).toBe(true)
  })

  it.each([
    [500, null, 'Dịch vụ tạm thời không khả dụng. Vui lòng thử lại sau.'],
    [422, { detail: [{ loc: ['body', 'email'] }] }, 'Thông tin chưa hợp lệ. Vui lòng kiểm tra các trường đã nhập.'],
    [409, { detail: 'Email đã được sử dụng.' }, 'Email đã được sử dụng.'],
    [418, {}, 'Không thể hoàn tất yêu cầu (418).'],
  ])('UT-API-10: mã %i hiện đúng câu báo lỗi', async (status, body, message) => {
    fetchMock.mockResolvedValue(reply(status, body))
    await expect(api.register('Em', 'em@example.com', '12345678')).rejects.toThrow(message)
  })

  it('UT-API-11: phản hồi 200 nhưng không phải JSON thì báo phản hồi không hợp lệ', async () => {
    fetchMock.mockResolvedValue(new Response('<html>', { status: 200 }))
    await expect(api.lessons(3)).rejects.toThrow('Phản hồi máy chủ không hợp lệ')
  })

  it('UT-API-12: bỏ phản hồi riêng tư nếu tài khoản đã đổi trong lúc chờ', async () => {
    login()
    fetchMock.mockImplementation(async () => { sessionStorage.setItem('genai-access-token', 'token-2'); return reply(200, student) })
    await expect(api.me()).rejects.toThrow('Phiên đăng nhập đã thay đổi.')
  })
})
