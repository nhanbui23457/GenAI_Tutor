/*
 * Gợi ý mã khi admin thêm chủ đề / bài học, theo kiểu mã bộ sách đang dùng:
 *   chủ đề  — Chân trời sáng tạo A, B, C…; Kết nối tri thức 1, 2, 3…; Cánh Diều A, B, C1…
 *   bài học — Cánh Diều A1-B1, A1-B2… (mã chủ đề + số bài); hai bộ còn lại B1, B2… cho cả cuốn.
 * Mã bài không được trùng trong cả bộ sách (trang học sinh tìm bài theo lớp + bộ sách + mã),
 * mã chủ đề không được trùng trong bộ sách. So sánh không phân biệt hoa thường.
 */

export const sameCode = (a: string, b: string) => a.trim().toLowerCase() === b.trim().toLowerCase()

/** Mục đã dùng mã này (nếu có). */
export function findCode<T extends { code: string }>(items: T[], code: string): T | undefined {
  return code.trim() ? items.find((item) => sameCode(item.code, code)) : undefined
}

function firstFree(make: (n: number) => string, start: number, taken: string[]) {
  let n = Math.max(1, start)
  while (taken.some((code) => sameCode(code, make(n)))) n += 1
  return make(n)
}

/** Mã chủ đề kế tiếp trong một bộ sách. */
export function nextTopicCode(existing: string[]): string {
  const codes = existing.map((code) => code.trim()).filter(Boolean)
  if (codes.length && codes.every((code) => /^\d+$/.test(code))) {
    return firstFree(String, Math.max(...codes.map(Number)) + 1, codes)
  }
  const letters = codes.flatMap((code) => /^([A-Za-z])\d*$/.exec(code)?.[1].toUpperCase() ?? [])
  const last = letters.length ? Math.max(...letters.map((letter) => letter.charCodeAt(0))) : 'A'.charCodeAt(0) - 1
  for (let char = last + 1; char <= 'Z'.charCodeAt(0); char += 1) {
    const code = String.fromCharCode(char)
    if (!codes.some((item) => sameCode(item, code))) return code
  }
  return firstFree((n) => `CD${n}`, codes.length + 1, codes)
}

/**
 * Mã bài kế tiếp cho một chủ đề.
 * topicCode: mã chủ đề; topicLessons: mã bài trong chủ đề; editionLessons: mã bài trong cả bộ sách.
 */
export function nextLessonCode(topicCode: string, topicLessons: string[], editionLessons: string[]): string {
  const topic = topicCode.trim()
  const escaped = topic.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const ownPattern = new RegExp(`^${escaped}-B(\\d+)$`, 'i')
  const own = topicLessons.flatMap((code) => ownPattern.exec(code.trim())?.[1] ?? []).map(Number)
  const bookWide = editionLessons.flatMap((code) => /^B(\d+)[A-Za-z]?$/i.exec(code.trim())?.[1] ?? []).map(Number)
  const perTopic = editionLessons.some((code) => /^[^-\s]+-B\d+$/i.test(code.trim()))
  // Chủ đề đã có bài kiểu "A1-B3" → bài kế tiếp "A1-B4".
  if (topic && own.length) return firstFree((n) => `${topic}-B${n}`, Math.max(...own) + 1, editionLessons)
  // Bộ sách đánh số bài liên tục cho cả cuốn (B1…B16) → số kế tiếp của cả cuốn.
  if (bookWide.length && (!perTopic || !topic)) return firstFree((n) => `B${n}`, Math.max(...bookWide) + 1, editionLessons)
  if (topic && /^[A-Za-z0-9-]+$/.test(topic)) return firstFree((n) => `${topic}-B${n}`, 1, editionLessons)
  return firstFree((n) => `B${n}`, 1, editionLessons)
}
