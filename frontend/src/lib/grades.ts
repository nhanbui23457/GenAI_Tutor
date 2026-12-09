export const SUPPORTED_GRADES = [3, 4, 5] as const

export function isSupportedGrade(value: unknown): value is '3' | '4' | '5' {
  return value === '3' || value === '4' || value === '5'
}

const GRADE_KEY_PREFIX = 'genai-grade:'
const STORAGE_NAMES = ['localStorage', 'sessionStorage'] as const

export function clearInvalidSavedGrades() {
  for (const name of STORAGE_NAMES) {
    try {
      const storage = window[name]
      // Only migrate this app's grade preferences; leave login and other data intact.
      for (const key of Object.keys(storage)) {
        if (key.startsWith(GRADE_KEY_PREFIX) && !isSupportedGrade(storage.getItem(key))) {
          storage.removeItem(key)
        }
      }
    } catch { /* The app also works when browser storage is unavailable. */ }
  }
}

export function readSavedGrade(studentId: string | undefined) {
  if (!studentId) return ''
  for (const name of STORAGE_NAMES) {
    try {
      const value = window[name].getItem(`${GRADE_KEY_PREFIX}${studentId}`)
      if (isSupportedGrade(value)) return value
    } catch { /* Ask for a valid selection if storage cannot be read. */ }
  }
  return ''
}

/** Phát khi lớp đã chọn thay đổi, để mọi chỗ đang hiển thị lớp cập nhật ngay (xem useSavedGrade). */
export const GRADE_CHANGED_EVENT = 'genai-grade-changed'

export function saveGrade(studentId: string | undefined, grade: string) {
  if (!studentId || !isSupportedGrade(grade)) return
  if (readSavedGrade(studentId) === grade) return
  try { localStorage.setItem(`${GRADE_KEY_PREFIX}${studentId}`, grade) } catch { /* Keep working without storage. */ }
  window.dispatchEvent(new Event(GRADE_CHANGED_EVENT))
}

/** Đổi lớp ở tab khác: localStorage báo qua sự kiện "storage". */
export function isGradeStorageKey(key: string | null) {
  return key === null || key.startsWith(GRADE_KEY_PREFIX)
}

/** Thẻ lớp học dùng chung cho trang chủ và popup chọn lớp. */
export const GRADE_OPTIONS = [
  { id: 3, title: 'Lớp 3', description: 'Rèn luyện kỹ năng tin học', icon: '💻', color: 'bg-[#FFF5DC]' },
  { id: 4, title: 'Lớp 4', description: 'Tư duy và sáng tạo', icon: '🚀', color: 'bg-[#E7F5ED]' },
  { id: 5, title: 'Lớp 5', description: 'Sẵn sàng chinh phục thử thách', icon: '🏆', color: 'bg-[#FDECF0]' },
] as const
