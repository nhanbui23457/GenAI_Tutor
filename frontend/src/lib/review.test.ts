// @vitest-environment node
import { describe, expect, it } from 'vitest'
import type { LearningSession, LessonCatalogItem, PracticeTutorState } from './api'
import type { PracticeResult } from './progress'
import { buildReviewPlan } from './review'

const lesson = (id: string): LessonCatalogItem => ({
  id, code: id, title: `Bài ${id}`, lesson_number: 1, grade_level: 3,
  series_code: 'KNTT', series_name: 'Kết nối tri thức', topic_code: 'A', topic_title: 'Chủ đề A',
})

function result(lessonId: string, updatedAt: string, s: { first: number; eventually: number; revealed: number; done: boolean }): PracticeResult {
  return {
    session: { id: `s-${lessonId}-${updatedAt}`, current_lesson_id: lessonId, mode: 'practice', updated_at: updatedAt, started_at: updatedAt } as LearningSession,
    learning: {
      phase: s.done ? 'completed' : 'in_progress', practice_completion: s.done,
      summary: { correct_first_attempt_count: s.first, correct_eventually_count: s.eventually, revealed_count: s.revealed, total_attempts: 0 },
    } as PracticeTutorState,
  }
}

const catalog = ['a', 'b', 'c', 'd', 'e'].map(lesson)

describe('buildReviewPlan', () => {
  it('xếp bài vào cần luyện tập / đã vững', () => {
    const plan = buildReviewPlan([
      result('a', '2026-11-20', { first: 5, eventually: 5, revealed: 0, done: true }), // vững
      result('b', '2026-11-20', { first: 2, eventually: 5, revealed: 0, done: true }), // 40% đúng ngay
      result('c', '2026-11-20', { first: 4, eventually: 4, revealed: 1, done: true }), // xem đáp án
      result('d', '2026-11-20', { first: 1, eventually: 1, revealed: 0, done: false }), // chưa xong
    ], catalog)

    expect(plan.solid.map((r) => r.lesson.id)).toEqual(['a'])
    // Chưa xong trước, rồi xem đáp án nhiều, rồi tỉ lệ đúng ngay thấp.
    expect(plan.needsReview.map((r) => r.lesson.id)).toEqual(['d', 'c', 'b'])
    expect(plan.needsReview[2].reasons).toContain('Đúng ngay lần đầu 40%')
  })

  it('chỉ xét lần luyện tập mới nhất của mỗi bài', () => {
    const plan = buildReviewPlan([
      result('a', '2026-11-10', { first: 0, eventually: 3, revealed: 2, done: true }),
      result('a', '2026-11-22', { first: 3, eventually: 3, revealed: 0, done: true }),
    ], catalog)
    expect(plan.needsReview).toHaveLength(0)
    expect(plan.solid.map((r) => r.lesson.id)).toEqual(['a'])
  })

  it('bỏ qua bài không thuộc danh mục lớp đang xem', () => {
    const plan = buildReviewPlan([result('x', '2026-11-20', { first: 0, eventually: 0, revealed: 0, done: false })], catalog)
    expect(plan.needsReview).toHaveLength(0)
  })
})
