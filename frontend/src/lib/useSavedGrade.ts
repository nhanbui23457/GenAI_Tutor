import { useCallback, useSyncExternalStore } from 'react'
import { GRADE_CHANGED_EVENT, isGradeStorageKey, readSavedGrade } from './grades'

/**
 * Lớp em đã chọn, tự cập nhật khi lớp đổi ở bất kỳ đâu (trang Hồ sơ, hộp chọn lớp,
 * mở trang một lớp, đồng bộ từ máy chủ, hoặc ở tab khác).
 * Dùng hook này thay cho readSavedGrade() trong lúc vẽ giao diện.
 */
export function useSavedGrade(studentId: string | undefined) {
  const subscribe = useCallback((notify: () => void) => {
    const onStorage = (event: StorageEvent) => { if (isGradeStorageKey(event.key)) notify() }
    window.addEventListener(GRADE_CHANGED_EVENT, notify)
    window.addEventListener('storage', onStorage)
    return () => {
      window.removeEventListener(GRADE_CHANGED_EVENT, notify)
      window.removeEventListener('storage', onStorage)
    }
  }, [])
  return useSyncExternalStore(subscribe, () => readSavedGrade(studentId), () => '')
}
