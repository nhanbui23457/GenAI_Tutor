import { describe, expect, it } from 'vitest'
import type { TutorAnswer } from '../../../../frontend/src/lib/api'
import { answerDigest, textKey } from '../../../../frontend/src/lib/instantCheck'

// Mã băm tham chiếu tính bằng backend/app/tutor_mock/domain.py answer_digest() với cùng mã câu.
// Trang và máy chủ phải băm ra giống hệt nhau, nếu không trang sẽ chấm sai ngay trên màn hình.
const SID = '6f1c2a7e-3b4d-4c5e-8f90-1a2b3c4d5e6f'
const CASES: Array<[TutorAnswer, string]> = [
  [{ kind: 'single_choice', option_id: 'B' }, '92fddf2fa9c0a34eb826d8353e3c3ea3ac92f1bbdd09798f2ebf2571d13fb72a'],
  [{ kind: 'boolean', value: false }, '55d7bb1e5da1c03709d9161a7d41e39969db688d939e3fec8427f04e99b59593'],
  // Thứ tự các cặp nối không quan trọng.
  [{ kind: 'matching', pairs: [{ left_id: 'L2', right_id: 'R1' }, { left_id: 'L1', right_id: 'R2' }] }, 'e7235eefca5ecc9c43c54ffe1ed68b1f891c2364acf821e7428b72d35128ef99'],
  [{ kind: 'matching', pairs: [{ left_id: 'L1', right_id: 'R2' }, { left_id: 'L2', right_id: 'R1' }] }, 'e7235eefca5ecc9c43c54ffe1ed68b1f891c2364acf821e7428b72d35128ef99'],
  [{ kind: 'ordering', item_ids: ['S1', 'S3', 'S2'] }, '6b66c92796a5f6ca5932e1dc20718da0122ff259c888cf4c8abb50d5561d953f'],
  // Điền chữ: bỏ khoảng trắng thừa, không phân biệt hoa thường.
  [{ kind: 'short_text', text: '  Bàn   PHÍM ' }, '59687c091cfba0151d91afe1690eb21374895c161c2d5144a2e86321060e95a8'],
  [{ kind: 'short_text', text: 'bàn phím' }, '59687c091cfba0151d91afe1690eb21374895c161c2d5144a2e86321060e95a8'],
]

describe('chấm ngay trên trang luyện tập', () => {
  it.each(CASES)('băm %j giống backend', async (answer, expected) => {
    expect(await answerDigest(SID, answer)).toBe(expected)
  })

  it('đáp án khác hoặc câu khác thì ra mã khác', async () => {
    expect(await answerDigest(SID, { kind: 'single_choice', option_id: 'A' })).not.toBe(CASES[0][1])
    expect(await answerDigest('00000000-0000-4000-8000-000000000000', CASES[0][0])).not.toBe(CASES[0][1])
  })

  it('chuẩn hoá chữ như backend', () => {
    expect(textKey('  Bàn \n  PHÍM  ')).toBe('bàn phím')
    expect(textKey('Bàn')).toBe('bàn') // chữ tổ hợp → NFC
  })
})
