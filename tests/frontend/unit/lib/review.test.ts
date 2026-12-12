// @vitest-environment node
import { describe, expect, it } from 'vitest'
import type { LearningProgressData, LessonCatalogItem, LessonProgressRow, PracticeSessionSummary } from '../../../../frontend/src/lib/api'
import { buildReviewPlan } from '../../../../frontend/src/lib/review'

const lesson = (id: string): LessonCatalogItem => ({
  id, code: id.toUpperCase(), title: `Bài ${id}`, lesson_number: 1, grade_level: 3,
  series_code: 'KNTT', series_name: 'Kết nối tri thức', topic_code: 'A', topic_title: 'Chủ đề A',
})
const practice = (lessonId: string, updatedAt: string, total: number, completed: number, correct: number, revealed: number): PracticeSessionSummary =>
  ({ session_id: `s-${lessonId}-${updatedAt}`, lesson_id: lessonId, title: lessonId, status: 'active', updated_at: updatedAt, total, completed, correct, revealed })
const workbook = (code: string, answered: number, correct: number, incorrect: number): LessonProgressRow =>
  ({ grade_level: 3, series_code: 'KNTT', lesson_code: code, title: code, total: 5, answered, correct, incorrect, needs_review: 0, outdated: 0, updated_at: '2026-11-20' })
const progress = (sessions: PracticeSessionSummary[], lessons: LessonProgressRow[] = []): LearningProgressData =>
  ({ practice_sessions: sessions, lessons, totals: { total: 0, answered: 0, correct: 0, incorrect: 0, needs_review: 0, outdated: 0 } })

const catalog = ['a', 'b', 'c', 'd', 'e'].map(lesson)

describe('buildReviewPlan', () => {
  it('xếp bài vào cần luyện tập / đã vững', () => {
    const plan = buildReviewPlan(progress([
      practice('a', '2026-11-20', 8, 8, 8, 0), // vững
      practice('b', '2026-11-20', 8, 8, 4, 0), // đúng 50%
      practice('c', '2026-11-20', 8, 8, 7, 1), // xem đáp án
      practice('d', '2026-11-20', 8, 3, 1, 0), // chưa xong + đúng 33%
    ]), catalog)
    expect(plan.solid.map((r) => r.lesson.id)).toEqual(['a'])
    // d có 2 lý do → lên đầu; b (50%) yếu hơn c (88%).
    expect(plan.needsReview.map((r) => r.lesson.id)).toEqual(['d', 'b', 'c'])
    expect(plan.needsReview[1].reasons.map((r) => r.text)).toContain('Luyện tập đúng 50%')
  })

  it('vở bài tập còn câu sai → cần luyện, dẫn tới vở bài tập', () => {
    const plan = buildReviewPlan(progress([], [workbook('E', 3, 2, 1), workbook('A', 5, 5, 0)]), catalog)
    expect(plan.needsReview.map((r) => r.lesson.id)).toEqual(['e'])
    expect(plan.needsReview[0].reasons).toEqual([{ text: 'Còn 1 câu vở bài tập làm sai', target: 'workbook' }])
    expect(plan.solid.map((r) => r.lesson.id)).toEqual(['a'])
  })

  it('chỉ xét phiên luyện tập mới nhất của mỗi bài', () => {
    const plan = buildReviewPlan(progress([
      practice('a', '2026-11-10', 8, 8, 2, 3),
      practice('a', '2026-11-22', 8, 8, 8, 0),
    ]), catalog)
    expect(plan.needsReview).toHaveLength(0)
    expect(plan.solid.map((r) => r.lesson.id)).toEqual(['a'])
  })

  it('bỏ qua bài không thuộc danh mục lớp đang xem, và khi chưa có dữ liệu', () => {
    expect(buildReviewPlan(progress([practice('x', '2026-11-20', 8, 1, 0, 0)]), catalog).needsReview).toHaveLength(0)
    expect(buildReviewPlan(null, catalog)).toEqual({ needsReview: [], solid: [] })
  })
})
