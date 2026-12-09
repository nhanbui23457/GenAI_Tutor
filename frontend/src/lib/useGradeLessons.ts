import { useEffect, useMemo, useState } from 'react'
import { api, errorMessage, type LessonCatalogItem } from './api'

export type Topic = { code: string; title: string; seriesCode: string; lessons: LessonCatalogItem[] }

// Một lớp chỉ tải một lần cho mọi chỗ đang dùng (Tổng quan, thẻ lớp, danh sách chủ đề…).
const cache = new Map<number, Promise<LessonCatalogItem[]>>()

function loadGrade(grade: number) {
  let pending = cache.get(grade)
  if (!pending) {
    pending = api.lessons(grade)
    pending.catch(() => cache.delete(grade))
    cache.set(grade, pending)
  }
  return pending
}

/** Gọi sau khi admin thêm / sửa / ẩn bài hoặc chủ đề, để lần sau tải danh sách mới. */
export function invalidateGradeLessons(grade?: number) {
  if (grade === undefined) cache.clear()
  else cache.delete(grade)
}

/** Danh sách bài của một lớp từ Backend, cùng các bộ sách có trong lớp đó. */
export function useGradeLessons(grade: number, enabled = true) {
  const [result, setResult] = useState<{ grade: number; lessons: LessonCatalogItem[]; error: string } | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (!enabled) return
    const controller = new AbortController()
    loadGrade(grade)
      .then((lessons) => { if (!controller.signal.aborted) setResult({ grade, lessons, error: '' }) })
      .catch((cause) => { if (!controller.signal.aborted) setResult({ grade, lessons: [], error: errorMessage(cause) }) })
    return () => controller.abort()
  }, [grade, enabled, attempt])

  const current = result?.grade === grade ? result : null
  const lessons = useMemo(() => current?.lessons ?? [], [current])
  const seriesList = useMemo(() => {
    const seen = new Map<string, string>()
    for (const lesson of lessons) seen.set(lesson.series_code, lesson.series_name)
    return [...seen.entries()].map(([code, name]) => ({ code, name }))
  }, [lessons])

  return {
    lessons,
    seriesList,
    loading: enabled && !current,
    error: current?.error ?? '',
    retry: () => { invalidateGradeLessons(grade); setResult(null); setAttempt((value) => value + 1) },
  }
}

/** Nhóm bài theo chủ đề; bài trong chủ đề sắp theo số bài. */
export function groupTopics(lessons: LessonCatalogItem[]): Topic[] {
  const topics = new Map<string, Topic>()
  for (const lesson of lessons) {
    const key = `${lesson.series_code}:${lesson.topic_code}`
    const topic = topics.get(key) ?? { code: lesson.topic_code, title: lesson.topic_title, seriesCode: lesson.series_code, lessons: [] }
    topic.lessons.push(lesson)
    topics.set(key, topic)
  }
  for (const topic of topics.values()) {
    topic.lessons.sort((a, b) => (a.lesson_number ?? 999) - (b.lesson_number ?? 999) || a.title.localeCompare(b.title, 'vi'))
  }
  return [...topics.values()]
}

export const TOPIC_THEMES = [
  { icon: '💻', theme: 'bg-[#FFF5DC]' },
  { icon: '📁', theme: 'bg-[#EAF2FF]' },
  { icon: '🌐', theme: 'bg-[#F0ECFC]' },
  { icon: '🛡️', theme: 'bg-[#E7F5ED]' },
  { icon: '📝', theme: 'bg-[#FDECF0]' },
]
