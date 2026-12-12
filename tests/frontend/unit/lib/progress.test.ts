import { describe, expect, it } from 'vitest'
import type { LearningProgressData, LearningSession, LessonCatalogItem, LessonProgressRow, PracticeSessionSummary } from '../../../../frontend/src/lib/api'
import { masteredLessonIds, summarizeProgress } from '../../../../frontend/src/lib/progress'

const now = new Date(2026, 10, 24, 15, 0)
const at = (daysAgo: number) => new Date(2026, 10, 24 - daysAgo, 9, 0).toISOString()

function session(id: string, mode: string, daysAgo: number, lesson: string | null = null): LearningSession {
  return { id, mode, current_lesson_id: lesson, status: 'completed', started_at: at(daysAgo), updated_at: at(daysAgo), ended_at: null, title: id }
}

function lesson(id: string, topic: string, series: 'CD' | 'KNTT' = 'KNTT'): LessonCatalogItem {
  return { id, code: id.toUpperCase(), title: id, lesson_number: 1, grade_level: 3, series_code: series, series_name: series, topic_code: topic, topic_title: topic }
}

const practice = (id: string, lessonId: string, total: number, completed: number, correct: number, revealed: number): PracticeSessionSummary =>
  ({ session_id: id, lesson_id: lessonId, title: id, status: 'active', updated_at: at(0), total, completed, correct, revealed })

const workbookRow = (code: string, total: number, answered: number, correct: number, incorrect: number, needsReview = 0): LessonProgressRow =>
  ({ grade_level: 3, series_code: 'KNTT', lesson_code: code, title: code, total, answered, correct, incorrect, needs_review: needsReview, outdated: 0, updated_at: at(0) })

const progressOf = (practice_sessions: PracticeSessionSummary[], lessons: LessonProgressRow[] = []): LearningProgressData =>
  ({ practice_sessions, lessons, totals: { total: 0, answered: 0, correct: 0, incorrect: 0, needs_review: 0, outdated: 0 } })

describe('summarizeProgress', () => {
  const catalog = [lesson('a', 'Máy tính'), lesson('b', 'Máy tính'), lesson('c', 'Internet'), lesson('x', 'Khác', 'CD')]
  const sessions = [
    session('s1', 'practice', 0, 'a'),
    session('s2', 'lesson', 1, 'a'),
    session('s3', 'lesson', 2, 'c'),
    session('s4', 'free_chat', 5),
  ]

  it('gộp luyện tập và vở bài tập từ /workbook/progress', () => {
    const progress = progressOf([practice('s1', 'a', 8, 8, 6, 1)], [workbookRow('B', 4, 4, 3, 1), workbookRow('C', 5, 2, 1, 0, 1)])
    const result = summarizeProgress(sessions, progress, catalog, now)
    expect(result.totalSessions).toBe(4)
    // a, c học bài; b có làm vở bài tập → cũng tính đã học.
    expect(result.lessonsStudied).toBe(3)
    // a luyện tập xong, b làm hết câu vở bài tập.
    expect(result.lessonsMastered).toBe(2)
    expect(result.totalLessons).toBe(3)
    expect(result.questionsDone).toBe(8 + 4 + 2)
    expect(result.practice).toEqual({ completed: 8, correct: 6, revealed: 1, sessions: 1 })
    expect(result.workbook).toEqual({ answered: 6, correct: 4, incorrect: 1, needsReview: 1 })
    // Đúng (6 + 4) / đã chấm (8 + 4 + 1); câu chờ thầy cô xem không tính.
    expect(result.correctRate).toBe(77)
    expect(result.topics).toEqual([
      { topic: 'Máy tính', studied: 2, mastered: 2, total: 2 },
      { topic: 'Internet', studied: 1, mastered: 0, total: 1 },
    ])
  })

  it('đếm chuỗi ngày học và hoạt động theo ngày', () => {
    const result = summarizeProgress(sessions, null, catalog, now)
    expect(result.streak).toBe(3)
    expect(result.days).toHaveLength(14)
    expect(result.days.at(-1)?.count).toBe(1)
    expect(result.activeDays).toBe(4)
    expect(result.correctRate).toBeNull()
  })

  it('giữ chuỗi kết thúc hôm qua và xử lý khi chưa có dữ liệu', () => {
    expect(summarizeProgress(sessions.slice(1), null, catalog, now).streak).toBe(2)
    const empty = summarizeProgress([], null, [], now)
    expect(empty.streak).toBe(0)
    expect(empty.topics).toEqual([])
    expect(empty.totalLessons).toBe(0)
  })
})

describe('masteredLessonIds', () => {
  it('không tính phiên luyện tập làm dở hoặc vở bài tập làm chưa hết', () => {
    const catalog = [lesson('a', 'T'), lesson('b', 'T')]
    const ids = masteredLessonIds(progressOf([practice('s', 'a', 8, 5, 5, 0)], [workbookRow('B', 4, 3, 3, 0)]), catalog)
    expect([...ids]).toEqual([])
  })
})
