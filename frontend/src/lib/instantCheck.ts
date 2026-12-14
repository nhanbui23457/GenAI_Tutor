import type { TutorAnswer } from './api'

// Chấm ngay trên trang luyện tập. Backend chỉ gửi mã băm SHA-256 của đáp án đúng; trang băm
// câu trả lời của em theo CÙNG quy tắc với backend/app/tutor_mock/domain.py (answer_digest)
// rồi so sánh. Đổi quy tắc ở một bên thì phải đổi bên kia.

/** Giống text_key() phía backend: chuẩn hoá NFC, bỏ khoảng trắng thừa, chữ thường. */
export function textKey(text: string) {
  return text.normalize('NFC').trim().split(/\s+/).filter(Boolean).join(' ').toLowerCase()
}

const compare = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0)

export function canonicalAnswer(answer: TutorAnswer): unknown[] {
  switch (answer.kind) {
    case 'single_choice': return ['single_choice', answer.option_id]
    case 'boolean': return ['boolean', answer.value]
    case 'matching': return ['matching', answer.pairs.map((p) => [p.left_id, p.right_id]).sort((a, b) => compare(a[0], b[0]) || compare(a[1], b[1]))]
    case 'ordering': return ['ordering', [...answer.item_ids]]
    case 'short_text': return ['short_text', textKey(answer.text)]
  }
}

/** Trình duyệt không có Web Crypto (trang http không bảo mật) thì để máy chủ chấm như cũ. */
export const instantCheckSupported = () => typeof crypto !== 'undefined' && !!crypto.subtle

export async function answerDigest(sessionExerciseId: string, answer: TutorAnswer) {
  const body = JSON.stringify(canonicalAnswer(answer))
  const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(`${sessionExerciseId}|${body}`))
  return Array.from(new Uint8Array(hash), (byte) => byte.toString(16).padStart(2, '0')).join('')
}
