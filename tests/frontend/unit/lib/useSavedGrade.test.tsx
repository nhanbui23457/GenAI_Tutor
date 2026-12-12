import { act, renderHook } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'
import { saveGrade } from '../../../../frontend/src/lib/grades'
import { useSavedGrade } from '../../../../frontend/src/lib/useSavedGrade'

describe('useSavedGrade', () => {
  beforeEach(() => localStorage.clear())

  it('cập nhật ngay khi lớp được đổi ở nơi khác (vd. trang Hồ sơ)', () => {
    saveGrade('s1', '3')
    const { result } = renderHook(() => useSavedGrade('s1'))
    expect(result.current).toBe('3')

    act(() => saveGrade('s1', '5'))
    expect(result.current).toBe('5')
  })

  it('cập nhật khi tab khác đổi lớp (sự kiện storage)', () => {
    const { result } = renderHook(() => useSavedGrade('s1'))
    expect(result.current).toBe('')

    act(() => {
      localStorage.setItem('genai-grade:s1', '4')
      window.dispatchEvent(new StorageEvent('storage', { key: 'genai-grade:s1' }))
    })
    expect(result.current).toBe('4')
  })

  it('mỗi tài khoản một lớp riêng', () => {
    saveGrade('s1', '3')
    saveGrade('s2', '5')
    expect(renderHook(() => useSavedGrade('s1')).result.current).toBe('3')
    expect(renderHook(() => useSavedGrade('s2')).result.current).toBe('5')
  })
})
