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
