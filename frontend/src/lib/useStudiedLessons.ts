import { useEffect, useState } from 'react'
import { api, type LessonCatalogItem } from './api'
import { masteredLessonIds } from './progress'

/**
 * Bài nào em đã học xong (luyện tập làm hết câu, hoặc làm hết câu vở bài tập),
 * lấy từ một lần gọi GET /workbook/progress. null khi đang tải; lỗi thì coi như chưa có bài nào.
 */
export function useStudiedLessons(studentId: string | undefined, lessons: LessonCatalogItem[]) {
  const [result, setResult] = useState<{ key: string; ids: Set<string> } | null>(null)
  const idsKey = lessons.map((lesson) => lesson.id).sort().join(',')
  const key = `${studentId}|${idsKey}`

  useEffect(() => {
    if (!studentId || !idsKey) return
    const controller = new AbortController()
    api.learningProgress(controller.signal)
      .then((progress) => { if (!controller.signal.aborted) setResult({ key, ids: masteredLessonIds(progress, lessons) }) })
      .catch(() => { if (!controller.signal.aborted) setResult({ key, ids: new Set() }) })
    return () => controller.abort()
    // lessons đổi khi và chỉ khi idsKey đổi.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, studentId, idsKey])

  if (!studentId || !idsKey) return new Set<string>()
  return result?.key === key ? result.ids : null
}
