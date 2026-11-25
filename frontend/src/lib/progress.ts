import { useCallback, useEffect, useState } from 'react'
import { api, errorMessage, type LearningSession, type LessonCatalogItem, type PracticeTutorState } from './api'

// Backend chưa có API tiến độ riêng: dashboard tổng hợp từ phiên học,
// trạng thái luyện tập và danh mục bài học mà Backend đã trả về.

const MAX_SESSION_PAGES = 5
const MAX_PRACTICE_STATES = 8
export const ACTIVITY_DAYS = 14

export type PracticeResult = {
  session: LearningSession
  learning: PracticeTutorState
}

export type DayActivity = { key: string; date: Date; count: number }

export type TopicProgress = { topic: string; studied: number; mastered: number; total: number }

export type ProgressSummary = {
  totalSessions: number
  lessonsStudied: number
  lessonsMastered: number
  totalLessons: number
  questionsDone: number
  firstTryRate: number | null
  practice: { firstTry: number; later: number; revealed: number; attempts: number }
  streak: number
  activeDays: number
  days: DayActivity[]
  topics: TopicProgress[]
  seriesName: string | null
  recent: LearningSession[]
  practiceResults: PracticeResult[]
}

export const dayKey = (date: Date) =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`

function startOfDay(date: Date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate())
}

export function isMastered(learning: PracticeTutorState) {
  return learning.practice_completion || learning.phase === 'completed'
}

export function summarizeProgress(
  sessions: LearningSession[],
  practiceResults: PracticeResult[],
  catalog: LessonCatalogItem[],
  now = new Date(),
): ProgressSummary {
  const curriculum = sessions.filter((s) => s.current_lesson_id && (s.mode === 'lesson' || s.mode === 'practice'))
  const studiedIds = new Set(curriculum.map((s) => s.current_lesson_id as string))
  const masteredIds = new Set(
    practiceResults.filter((r) => r.session.current_lesson_id && isMastered(r.learning)).map((r) => r.session.current_lesson_id as string),
  )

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

  const practice = { firstTry: 0, later: 0, revealed: 0, attempts: 0 }
  let questionsDone = 0
  for (const { learning } of practiceResults) {
    questionsDone += learning.completed_count
    practice.firstTry += learning.summary.correct_first_attempt_count
    practice.later += Math.max(0, learning.summary.correct_eventually_count - learning.summary.correct_first_attempt_count)
    practice.revealed += learning.summary.revealed_count
    practice.attempts += learning.summary.total_attempts
  }
  const answered = practice.firstTry + practice.later + practice.revealed

  const counts = new Map<string, number>()
  for (const session of sessions) {
    const key = dayKey(new Date(session.started_at))
    counts.set(key, (counts.get(key) ?? 0) + 1)
  }
  const activeKeys = new Set(sessions.flatMap((s) => [dayKey(new Date(s.started_at)), dayKey(new Date(s.updated_at))]))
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
    questionsDone,
    firstTryRate: answered ? Math.round((practice.firstTry / answered) * 100) : null,
    practice,
    streak,
    activeDays: days.filter((d) => d.count > 0).length,
    days,
    topics: [...topicMap.values()],
    seriesName: lessons[0]?.series_name ?? null,
    recent: sessions.slice(0, 6),
    practiceResults,
  }
}

export function useProgressDashboard(grade: number) {
  const [summary, setSummary] = useState<ProgressSummary | null>(null)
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
        const result = await api.sessions(cursor, signal)
        sessions.push(...result.items)
        cursor = result.next_cursor
        if (!cursor) break
      }

      const practiceSessions = sessions.filter((s) => s.mode === 'practice').slice(0, MAX_PRACTICE_STATES)
      const [catalogResult, ...stateResults] = await Promise.allSettled([
        api.lessons(grade, undefined, signal),
        ...practiceSessions.map((s) => api.getTutorState(s.id, signal)),
      ])
      const catalog = catalogResult.status === 'fulfilled' ? (catalogResult.value as LessonCatalogItem[]) : []
      const practiceResults: PracticeResult[] = []
      let missing = catalogResult.status === 'rejected'
      stateResults.forEach((result, index) => {
        if (result.status === 'rejected') { missing = true; return }
        const state = result.value as Awaited<ReturnType<typeof api.getTutorState>>
        if (state.mode === 'practice') practiceResults.push({ session: practiceSessions[index], learning: state.learning })
      })
      return { sessions, practiceResults, catalog, missing }
    }

    load()
      .then(({ sessions, practiceResults, catalog, missing }) => {
        if (signal.aborted) return
        setSummary(summarizeProgress(sessions, practiceResults, catalog))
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
  return { summary, loading, error, partial, reload }
}
