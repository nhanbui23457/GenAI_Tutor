import { useEffect, useState } from 'react'
import { api, errorMessage, type LessonCatalogItem, type StudyDetail } from './api'

/*
 * Nội dung một bài từ GET /curriculum/:grade/:series/:code: nội dung giáo viên soạn (content_md),
 * ảnh bìa, các đoạn SGK đã duyệt, file sách, và bài đã luyện tập được chưa (practice_lesson_id).
 * Mỗi bài tải một lần, dùng chung giữa trang học bài và trang luyện tập.
 */

const cache = new Map<string, Promise<StudyDetail>>()
const keyOf = (lesson: Pick<LessonCatalogItem, 'grade_level' | 'series_code' | 'code'>) => `${lesson.grade_level}:${lesson.series_code}:${lesson.code}`

function load(lesson: LessonCatalogItem) {
  const key = keyOf(lesson)
  let pending = cache.get(key)
  if (!pending) {
    pending = api.studyLesson(lesson.grade_level, lesson.series_code, lesson.code)
    pending.catch(() => cache.delete(key))
    cache.set(key, pending)
  }
  return pending
}

export function useStudyLesson(lesson: LessonCatalogItem | null) {
  const [result, setResult] = useState<{ key: string; study: StudyDetail | null; error: string } | null>(null)
  const key = lesson ? keyOf(lesson) : ''

  useEffect(() => {
    if (!lesson) return
    let alive = true
    load(lesson)
      .then((study) => { if (alive) setResult({ key, study, error: '' }) })
      .catch((cause) => { if (alive) setResult({ key, study: null, error: errorMessage(cause) }) })
    return () => { alive = false }
  }, [lesson, key])

  const current = result?.key === key ? result : null
  const study = current?.study ?? null
  return {
    study,
    loading: !!lesson && !current,
    error: current?.error ?? '',
    /** null khi chưa biết (đang tải / lỗi); false khi bài chưa đủ câu đã duyệt để luyện với Tí Bot. */
    practiceAvailable: study ? study.practice_lesson_id === lesson?.id : null,
  }
}
