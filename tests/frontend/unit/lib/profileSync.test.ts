import { beforeEach, describe, expect, it, vi } from 'vitest'

const profile = vi.fn()
const saveProfile = vi.fn()
vi.mock('../../../../frontend/src/lib/api', () => ({ api: { profile: (...args: unknown[]) => profile(...args), saveProfile: (...args: unknown[]) => saveProfile(...args) } }))

const { chooseGrade, pullProfile, pushProfile } = await import('../../../../frontend/src/lib/profileSync')
const { readSavedGrade } = await import('../../../../frontend/src/lib/grades')

describe('profileSync', () => {
  beforeEach(() => {
    localStorage.clear()
    profile.mockReset()
    saveProfile.mockReset()
  })

  it('đọc lớp từ máy chủ và ghi vào trình duyệt', async () => {
    profile.mockResolvedValue({ name: 'An', grade_level: 4, school: 'TH A' })
    expect(await pullProfile('s1')).toBe(true)
    expect(readSavedGrade('s1')).toBe('4')
  })

  it('API lỗi (chưa có migration) thì giữ nguyên lớp trên trình duyệt', async () => {
    localStorage.setItem('genai-grade:s1', '3')
    profile.mockRejectedValue(new Error('503'))
    expect(await pullProfile('s1')).toBe(false)
    expect(readSavedGrade('s1')).toBe('3')
  })

  it('lưu tên kèm lớp và giữ nguyên trường đã có trên máy chủ', async () => {
    profile.mockResolvedValue({ name: 'An', grade_level: 3, school: 'TH A' })
    await pullProfile('s1')
    saveProfile.mockResolvedValue({ name: 'Bình', grade_level: 3, school: 'TH A' })
    expect(await pushProfile('s1', ' Bình ')).toBe(true)
    expect(saveProfile).toHaveBeenCalledWith({ name: 'Bình', grade_level: 3, school: 'TH A' })
  })

  it('chưa chọn lớp thì không gửi (máy chủ bắt buộc lớp 3–5)', async () => {
    expect(await pushProfile('s2', 'An')).toBe(false)
    expect(saveProfile).not.toHaveBeenCalled()
  })

  it('chọn lớp: ghi ngay, chỉ gửi lên máy chủ khi lớp thay đổi', () => {
    saveProfile.mockResolvedValue({ name: 'An', grade_level: 5, school: '' })
    chooseGrade('s3', 'An', '5')
    chooseGrade('s3', 'An', '5')
    expect(readSavedGrade('s3')).toBe('5')
    expect(saveProfile).toHaveBeenCalledTimes(1)
  })
})
