import { useCallback, useEffect, useState } from 'react'
import { api, errorMessage, type LearningProgressData, type LearningSession, type LessonCatalogItem, type LessonProgressRow, type PracticeSessionSummary } from './api'

/*
 * Dashboard tiến độ. Số liệu luyện tập và vở bài tập lấy sẵn từ GET /workbook/progress
 * (máy chủ tổng hợp: 20 phiên luyện tập gần nhất + tiến độ vở bài tập theo bài).
 * Lịch sử phiên học (/learning-sessions) chỉ còn dùng cho biểu đồ hoạt động và chuỗi ngày học.
 */

const MAX_SESSION_PAGES = 5
export const ACTIVITY_DAYS = 14

export type DayActivity = { key: string; date: Date; count: number }
export type TopicProgress = { topic: string; studied: number; mastered: number; total: number }

export type ProgressSummary = {
  totalSessions: number
  lessonsStudied: number
  lessonsMastered: number
  totalLessons: number
  /** Câu đã làm: luyện tập cùng Tí Bot + vở bài tập. */
  questionsDone: number
  /** Tỉ lệ câu đúng trên câu đã chấm (luyện tập + vở bài tập), null khi chưa có câu nào. */
  correctRate: number | null
  practice: { completed: number; correct: number; revealed: number; sessions: number }
  workbook: { answered: number; correct: number; incorrect: number; needsReview: number }
  streak: number
  activeDays: number
  days: DayActivity[]
  topics: TopicProgress[]
  seriesName: string | null
  recent: LearningSession[]
  practiceSessions: PracticeSessionSummary[]
}

export const dayKey = (date: Date) =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`

function startOfDay(date: Date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate())
}

export const lessonKey = (grade: number, series: string, code: string) => `${grade}:${series}:${code}`

/** Phiên luyện tập đã làm hết câu. */
export const practiceFinished = (session: PracticeSessionSummary) => session.total > 0 && session.completed >= session.total

/** Bài đã luyện xong: có phiên luyện tập làm hết câu, hoặc đã làm hết câu vở bài tập. */
export function masteredLessonIds(progress: LearningProgressData | null, catalog: LessonCatalogItem[]) {
  const ids = new Set<string>()
  if (!progress) return ids
  for (const session of progress.practice_sessions) if (session.lesson_id && practiceFinished(session)) ids.add(session.lesson_id)
  const byKey = new Map(catalog.map((lesson) => [lessonKey(lesson.grade_level, lesson.series_code, lesson.code), lesson.id]))
  for (const row of progress.lessons) {
    const id = byKey.get(lessonKey(row.grade_level, row.series_code, row.lesson_code))
    if (id && row.total > 0 && row.answered >= row.total) ids.add(id)
  }
  return ids
}

export function summarizeProgress(
  sessions: LearningSession[],
  progress: LearningProgressData | null,
  catalog: LessonCatalogItem[],
  now = new Date(),
): ProgressSummary {
  const curriculum = sessions.filter((s) => s.current_lesson_id && (s.mode === 'lesson' || s.mode === 'practice'))
  const studiedIds = new Set(curriculum.map((s) => s.current_lesson_id as string))

  // Bài có làm vở bài tập cũng tính là đã học.
  const workbookRows = new Map<string, LessonProgressRow>()
  for (const row of progress?.lessons ?? []) workbookRows.set(lessonKey(row.grade_level, row.series_code, row.lesson_code), row)
  for (const lesson of catalog) {
    if ((workbookRows.get(lessonKey(lesson.grade_level, lesson.series_code, lesson.code))?.answered ?? 0) > 0) studiedIds.add(lesson.id)
  }
  const masteredIds = masteredLessonIds(progress, catalog)

  // Bộ sách: bộ có nhiều bài em đã học nhất, nếu chưa học thì lấy bộ đầu tiên của danh mục.
  const seriesHits = new Map<string, number>()
  for (const lesson of catalog) if (studiedIds.has(lesson.id)) seriesHits.set(lesson.series_code, (seriesHits.get(lesson.series_code) ?? 0) + 1)
  const series = [...seriesHits.entries()].sort((a, b) => b[1] - a[1])[0]?.[0] ?? catalog[0]?.series_code
  const lessons = catalog.filter((lesson) => lesson.series_code === series)

  const topicMap = new Map<string, TopicProgress>()
  for (const lesson of lessons) {
    const topic = topicMap.get(lesson.topic_title) ?? { topic: lesson.topic_title, studied: 0, mastered: 0, total: 0 }
    topic.total += 1
    if (studiedIds.has(lesson.id)) topic.studied += 1
    if (masteredIds.has(lesson.id)) topic.mastered += 1
    topicMap.set(lesson.topic_title, topic)
  }

  const practiceSessions = progress?.practice_sessions ?? []
  const practice = { completed: 0, correct: 0, revealed: 0, sessions: practiceSessions.length }
  for (const session of practiceSessions) {
    practice.completed += session.completed
    practice.correct += session.correct
    practice.revealed += session.revealed
  }
  // Vở bài tập: chỉ tính các bài thuộc lớp đang xem.
  const workbook = { answered: 0, correct: 0, incorrect: 0, needsReview: 0 }
  for (const lesson of catalog) {
    const row = workbookRows.get(lessonKey(lesson.grade_level, lesson.series_code, lesson.code))
    if (!row) continue
    workbook.answered += row.answered
    workbook.correct += row.correct
    workbook.incorrect += row.incorrect
    workbook.needsReview += row.needs_review
  }
  // Câu tự luận (cần thầy cô xem) không tính vào tỉ lệ đúng.
  const graded = practice.completed + workbook.correct + workbook.incorrect
  const correct = practice.correct + workbook.correct

  const counts = new Map<string, number>()
  for (const session of sessions) {
    const key = dayKey(new Date(session.started_at))
    counts.set(key, (counts.get(key) ?? 0) + 1)
  }
  const activeKeys = new Set(sessions.flatMap((s) => [dayKey(new Date(s.started_at)), dayKey(new Date(s.updated_at))]))
  for (const row of progress?.lessons ?? []) if (row.updated_at) activeKeys.add(dayKey(new Date(row.updated_at)))
  const today = startOfDay(now)
  const days: DayActivity[] = Array.from({ length: ACTIVITY_DAYS }, (_, index) => {
    const date = new Date(today)
    date.setDate(today.getDate() - (ACTIVITY_DAYS - 1 - index))
    return { key: dayKey(date), date, count: counts.get(dayKey(date)) ?? 0 }
  })

  // Chuỗi ngày học liên tiếp: được tính tới hôm nay, hoặc tới hôm qua nếu hôm nay chưa học.
  let streak = 0
  const cursor = new Date(today)
  if (!activeKeys.has(dayKey(cursor))) cursor.setDate(cursor.getDate() - 1)
  while (activeKeys.has(dayKey(cursor))) {
    streak += 1
    cursor.setDate(cursor.getDate() - 1)
  }

  return {
    totalSessions: sessions.length,
    lessonsStudied: studiedIds.size,
    lessonsMastered: masteredIds.size,
    totalLessons: lessons.length,
    questionsDone: practice.completed + workbook.answered,
    correctRate: graded ? Math.round((correct / graded) * 100) : null,
    practice,
    workbook,
    streak,
    activeDays: days.filter((d) => d.count > 0).length,
    days,
    topics: [...topicMap.values()],
    seriesName: lessons[0]?.series_name ?? null,
    recent: sessions.slice(0, 6),
    practiceSessions,
  }
}

export function useProgressDashboard(grade: number) {
  const [data, setData] = useState<{ summary: ProgressSummary; progress: LearningProgressData | null; catalog: LessonCatalogItem[] } | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [partial, setPartial] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller

    async function load() {
      const sessions: LearningSession[] = []
      let cursor: string | null = null
      for (let page = 0; page < MAX_SESSION_PAGES; page += 1) {
        // Mở trang Gia sư mà chưa hỏi câu nào không tính là phiên học.
        const result = await api.sessions(cursor, signal, true)
        sessions.push(...result.items)
        cursor = result.next_cursor
        if (!cursor) break
      }
      const [catalogResult, progressResult] = await Promise.allSettled([api.lessons(grade, undefined, signal), api.learningProgress(signal)])
      const catalog = catalogResult.status === 'fulfilled' ? catalogResult.value : []
      const progress = progressResult.status === 'fulfilled' ? progressResult.value : null
      return { sessions, catalog, progress, missing: catalogResult.status === 'rejected' || progressResult.status === 'rejected' }
    }

    load()
      .then(({ sessions, catalog, progress, missing }) => {
        if (signal.aborted) return
        setData({ summary: summarizeProgress(sessions, progress, catalog), progress, catalog })
        setPartial(missing)
      })
      .catch((cause) => { if (!signal.aborted) setError(errorMessage(cause)) })
      .finally(() => { if (!signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [grade, reloadKey])

  const reload = useCallback(() => {
    setLoading(true)
    setError('')
    setReloadKey((key) => key + 1)
  }, [])
  return { summary: data?.summary ?? null, progress: data?.progress ?? null, catalog: data?.catalog ?? [], loading, error, partial, reload }
}
