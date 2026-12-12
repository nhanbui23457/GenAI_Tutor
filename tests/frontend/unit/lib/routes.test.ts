// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest'
import type { Student } from '../../../../frontend/src/lib/api'
import { afterLoginPath, homeFor, paths } from '../../../../frontend/src/lib/routes'

const student: Student = { id: 's1', email: 'em@example.com', name: 'Em', avatar_url: null, created_at: '2026-01-01T00:00:00Z', role: 'student' }
const admin: Student = { ...student, id: 'a1', role: 'admin' }

afterEach(() => { localStorage.clear(); sessionStorage.clear() })

describe('homeFor', () => {
  it('UT-RT-01: admin luôn về /admin', () => {
    expect(homeFor(admin)).toBe('/admin')
  })
  it('UT-RT-02: học sinh chưa chọn lớp về trang chủ', () => {
    expect(homeFor(student)).toBe('/')
  })
  it('UT-RT-03: học sinh đã chọn lớp về trang lớp đó', () => {
    localStorage.setItem('genai-grade:s1', '4')
    expect(homeFor(student)).toBe('/lessons/4')
  })
  it('UT-RT-04: lớp lưu sai (ngoài 3–5) bị bỏ qua', () => {
    localStorage.setItem('genai-grade:s1', '9')
    expect(homeFor(student)).toBe('/')
  })
})

describe('afterLoginPath', () => {
  it('UT-RT-05: học sinh quay lại trang đang xem dở', () => {
    expect(afterLoginPath('/progress?tab=1', student)).toBe('/progress?tab=1')
  })
  it('UT-RT-06: admin luôn vào /admin dù from là trang khác', () => {
    expect(afterLoginPath('/progress', admin)).toBe('/admin')
  })
  it.each([
    ['//evil.example.com', 'URL ngoài dạng //'],
    ['https://evil.example.com', 'URL tuyệt đối'],
    ['/login', 'trang đăng nhập'],
    ['/register?x=1', 'trang đăng ký'],
    ['/admin/students', 'khu quản trị'],
    [42, 'giá trị không phải chuỗi'],
  ])('UT-RT-07: học sinh không bị đưa tới %s (%s)', (from: unknown, _why: string) => {
    void _why
    expect(afterLoginPath(from, student)).toBe('/')
  })
})

describe('paths', () => {
  it('UT-RT-08: mã hóa tham số và bỏ query rỗng', () => {
    expect(paths.lesson('a/b')).toBe('/learn/a%2Fb')
    expect(paths.grade(3, null)).toBe('/lessons/3')
    expect(paths.topic(3, 'A1', 'CD')).toBe('/lessons/3/A1?series=CD')
    expect(paths.practiceResult('l1', 's1')).toBe('/learn/l1/practice/result?session=s1')
  })
})
