import { useEffect, useState } from 'react'
import { api, ApiError, errorMessage, type LessonCatalogItem } from './api'

/** Tải thông tin một bài học theo UUID trên URL (tên, lớp, chủ đề, bộ sách). */
export function useLesson(lessonId: string | undefined) {
  const [result, setResult] = useState<{ id: string; lesson: LessonCatalogItem | null; error: string; notFound: boolean } | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (!lessonId) return
    const controller = new AbortController()
    api.lesson(lessonId, controller.signal)
      .then((lesson) => { if (!controller.signal.aborted) setResult({ id: lessonId, lesson, error: '', notFound: false }) })
      .catch((cause) => {
        if (controller.signal.aborted) return
        const notFound = cause instanceof ApiError && (cause.status === 404 || cause.status === 422)
        setResult({ id: lessonId, lesson: null, notFound, error: notFound ? 'Không tìm thấy bài học này.' : errorMessage(cause) })
      })
    return () => controller.abort()
  }, [lessonId, attempt])

  const current = result?.id === lessonId ? result : null
  return {
    lesson: current?.lesson ?? null,
    loading: !!lessonId && !current,
    error: lessonId ? current?.error ?? '' : 'Thiếu mã bài học.',
    notFound: !lessonId || !!current?.notFound,
    retry: () => setAttempt((value) => value + 1),
  }
}

/** Tên hiển thị của bài; không lặp "Bài N." khi tên trong CSDL đã có sẵn tiền tố đó. */
export function lessonLabel(lesson: Pick<LessonCatalogItem, 'title' | 'lesson_number'>) {
  if (lesson.lesson_number == null || /^\s*bài\s*\d+/i.test(lesson.title)) return lesson.title
  return `Bài ${lesson.lesson_number}. ${lesson.title}`
}
