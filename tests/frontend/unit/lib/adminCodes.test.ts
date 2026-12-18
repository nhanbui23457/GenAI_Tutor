import { describe, expect, it } from 'vitest'
import { findCode, nextLessonCode, nextTopicCode } from '../../../../frontend/src/lib/adminCodes'

describe('nextTopicCode', () => {
  it('UT-AC-01: theo kiểu mã của bộ sách (chữ cái, số, Cánh Diều chữ + số)', () => {
    expect(nextTopicCode(['', 'A', 'B', 'C', 'D', 'E', 'F'])).toBe('G')
    expect(nextTopicCode(['1', '2', '3', '4', '5', '6'])).toBe('7')
    expect(nextTopicCode(['A', 'A1', 'A2', 'B', 'C1', 'C2', 'D', 'E1', 'F', 'F1', 'F2', 'Test01'])).toBe('G')
    expect(nextTopicCode([])).toBe('A')
  })

  it('UT-AC-02: không bao giờ gợi ý mã đã có (không phân biệt hoa thường)', () => {
    expect(nextTopicCode(['A', 'g'])).toBe('H')
    expect(nextTopicCode(['1', '2', '3'])).toBe('4')
  })
})

describe('nextLessonCode', () => {
  const cd = ['A1-B1', 'A1-B2', 'A1-B3', 'A1-B4', 'A1-B5', 'A2-B1', 'A2-B2', 'F1-B1']
  it('UT-AC-03: Cánh Diều — mã chủ đề + số bài kế tiếp trong chủ đề', () => {
    expect(nextLessonCode('A1', cd.slice(0, 5), cd)).toBe('A1-B6')
    expect(nextLessonCode('G', [], cd)).toBe('G-B1')
  })

  it('UT-AC-04: Chân trời sáng tạo / Kết nối tri thức — số bài liên tục cho cả cuốn', () => {
    const ctst = ['B1', 'B2', 'B3', 'B10', 'B11A', 'B11B', 'B15']
    expect(nextLessonCode('A', ['B1', 'B2', 'B3'], ctst)).toBe('B16')
    expect(nextLessonCode('3', [], ctst)).toBe('B16')
  })

  it('UT-AC-05: bỏ qua mã đã dùng ở chủ đề khác trong cùng bộ sách', () => {
    expect(nextLessonCode('A3', ['A3-B1'], ['A3-B1', 'a3-b2'])).toBe('A3-B3')
  })
})

describe('findCode', () => {
  it('UT-AC-06: tìm mục trùng mã, không phân biệt hoa thường và khoảng trắng', () => {
    const items = [{ code: 'A1-B1', title: 'Bài 1' }]
    expect(findCode(items, ' a1-b1 ')?.title).toBe('Bài 1')
    expect(findCode(items, 'A1-B2')).toBeUndefined()
    expect(findCode(items, '')).toBeUndefined()
  })
})
