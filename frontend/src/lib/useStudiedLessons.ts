import { useEffect, useState } from 'react'
import { api, type LearningSession } from './api'
import { isMastered } from './progress'

const MAX_PAGES = 5
const MAX_STATE_CHECKS = 20

/**
 * Tập UUID các bài đã học trong `lessonIds`: bài có phiên luyện tập đã làm xong.
 * Chỉ tải khi đã đăng nhập; khách nhận `null` (không biết trạng thái).
 */
export function useStudiedLessons(studentId: string | undefined, lessonIds: string[]) {
  const [result, setResult] = useState<{ key: string; ids: Set<string> } | null>(null)
  const idsKey = [...lessonIds].sort().join(',')
  const key = `${studentId}|${idsKey}`

  useEffect(() => {
    if (!studentId || !idsKey) return
    const wanted = new Set(idsKey.split(','))
    const controller = new AbortController()
    const { signal } = controller

    async function load() {
      const practice: LearningSession[] = []
      let cursor: string | null = null
      for (let page = 0; page < MAX_PAGES; page += 1) {
        const data: { items: LearningSession[]; next_cursor: string | null } = await api.sessions(cursor, signal)
        practice.push(...data.items.filter((s) => s.mode === 'practice' && s.current_lesson_id && wanted.has(s.current_lesson_id)))
        cursor = data.next_cursor
        if (!cursor) break
      }

      // Mỗi bài chỉ cần một phiên luyện tập đã xong; kiểm tra phiên mới nhất trước.
      const done = new Set<string>()
      const toCheck = practice.slice(0, MAX_STATE_CHECKS)
      const states = await Promise.allSettled(toCheck.map((s) => api.getTutorState(s.id, signal)))
      states.forEach((state, index) => {
        if (state.status === 'fulfilled' && state.value.mode === 'practice' && isMastered(state.value.learning)) {
          done.add(toCheck[index].current_lesson_id as string)
        }
      })
      return done
    }

    load()
      .then((ids) => { if (!signal.aborted) setResult({ key, ids }) })
      .catch(() => { /* Không đọc được lịch sử thì không hiện trạng thái, trang vẫn dùng được. */ })
    return () => controller.abort()
  }, [studentId, idsKey, key])

  return studentId && result?.key === key ? result.ids : null
}
