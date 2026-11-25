import { describe, expect, it } from 'vitest'
import type { LearningSession, LessonCatalogItem, PracticeTutorState } from './api'
import { summarizeProgress } from './progress'

const now = new Date(2026, 10, 24, 15, 0)
const at = (daysAgo: number) => new Date(2026, 10, 24 - daysAgo, 9, 0).toISOString()

function session(id: string, mode: string, daysAgo: number, lesson: string | null = null): LearningSession {
  return { id, mode, current_lesson_id: lesson, status: 'completed', started_at: at(daysAgo), updated_at: at(daysAgo), ended_at: null, title: id }
}

function lesson(id: string, topic: string, series: 'CD' | 'KNTT' = 'KNTT'): LessonCatalogItem {
  return { id, code: id, title: id, lesson_number: 1, grade_level: 3, series_code: series, series_name: series, topic_code: topic, topic_title: topic }
}

function practice(completed: number, first: number, eventually: number, revealed: number, done: boolean): PracticeTutorState {
  return {
    phase: done ? 'completed' : 'in_progress', practice_completion: done, completed_count: completed,
    summary: { correct_first_attempt_count: first, correct_eventually_count: eventually, revealed_count: revealed, total_attempts: completed + 2 },
  } as PracticeTutorState
}

describe('summarizeProgress', () => {
  const catalog = [lesson('a', 'Máy tính'), lesson('b', 'Máy tính'), lesson('c', 'Internet'), lesson('x', 'Khác', 'CD')]
  const sessions = [
    session('s1', 'practice', 0, 'a'),
    session('s2', 'lesson', 1, 'a'),
    session('s3', 'lesson', 2, 'c'),
    session('s4', 'free_chat', 5),
  ]

  it('aggregates lessons, practice and topics for the most-studied series', () => {
    const result = summarizeProgress(sessions, [{ session: sessions[0], learning: practice(8, 5, 7, 1, true) }], catalog, now)
    expect(result.totalSessions).toBe(4)
    expect(result.lessonsStudied).toBe(2)
    expect(result.lessonsMastered).toBe(1)
    expect(result.totalLessons).toBe(3)
    expect(result.questionsDone).toBe(8)
    expect(result.practice).toEqual({ firstTry: 5, later: 2, revealed: 1, attempts: 10 })
    expect(result.firstTryRate).toBe(63)
    expect(result.topics).toEqual([
      { topic: 'Máy tính', studied: 1, mastered: 1, total: 2 },
      { topic: 'Internet', studied: 1, mastered: 0, total: 1 },
    ])
  })

  it('counts consecutive study days and buckets daily activity', () => {
    const result = summarizeProgress(sessions, [], catalog, now)
    expect(result.streak).toBe(3)
    expect(result.days).toHaveLength(14)
    expect(result.days.at(-1)?.count).toBe(1)
    expect(result.activeDays).toBe(4)
    expect(result.firstTryRate).toBeNull()
  })

  it('keeps a streak that ended yesterday and handles no data', () => {
    expect(summarizeProgress(sessions.slice(1), [], catalog, now).streak).toBe(2)
    const empty = summarizeProgress([], [], [], now)
    expect(empty.streak).toBe(0)
    expect(empty.topics).toEqual([])
    expect(empty.totalLessons).toBe(0)
  })
})
