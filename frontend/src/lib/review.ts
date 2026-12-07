import type { LearningProgressData, LessonCatalogItem, PracticeSessionSummary } from './api'
import { lessonKey, practiceFinished } from './progress'

/*
 * Tìm bài học cần luyện tập từ GET /workbook/progress:
 * - Luyện tập cùng Tí Bot (phiên mới nhất của bài): chưa làm xong, phải xem đáp án, hoặc đúng dưới 70%.
 * - Vở bài tập: còn câu làm sai.
 * Điểm yếu theo kiến thức (GET /me/weak-points) hiển thị riêng ở trang Ôn luyện.
 */

export const CORRECT_TARGET = 0.7

export type LessonReview = {
  lesson: LessonCatalogItem
  /** Lý do cần luyện, mỗi lý do kèm chỗ để luyện lại. */
  reasons: { text: string; target: 'practice' | 'workbook' }[]
  /** Câu đúng / câu đã làm (gộp luyện tập + vở bài tập). */
  correct: number
  answered: number
  updatedAt: string | null
}

export type ReviewPlan = { needsReview: LessonReview[]; solid: LessonReview[] }

const newer = (a: string | null, b: string | null) => (!a ? b : !b ? a : a > b ? a : b)

export function buildReviewPlan(progress: LearningProgressData | null, catalog: LessonCatalogItem[]): ReviewPlan {
  if (!progress) return { needsReview: [], solid: [] }
  const byId = new Map(catalog.map((lesson) => [lesson.id, lesson]))
  const byKey = new Map(catalog.map((lesson) => [lessonKey(lesson.grade_level, lesson.series_code, lesson.code), lesson]))

  // Mỗi bài chỉ xét phiên luyện tập mới nhất (lần luyện lại gần đây phản ánh đúng hơn).
  const latest = new Map<string, PracticeSessionSummary>()
  for (const session of progress.practice_sessions) {
    if (!session.lesson_id || !byId.has(session.lesson_id)) continue
    const seen = latest.get(session.lesson_id)
    if (!seen || seen.updated_at < session.updated_at) latest.set(session.lesson_id, session)
  }

  const reviews = new Map<string, LessonReview>()
  const entry = (lesson: LessonCatalogItem) => {
    const existing = reviews.get(lesson.id)
    if (existing) return existing
    const created: LessonReview = { lesson, reasons: [], correct: 0, answered: 0, updatedAt: null }
    reviews.set(lesson.id, created)
    return created
  }

  for (const [lessonId, session] of latest) {
    const review = entry(byId.get(lessonId) as LessonCatalogItem)
    review.correct += session.correct
    review.answered += session.completed
    review.updatedAt = newer(review.updatedAt, session.updated_at)
    if (!practiceFinished(session)) review.reasons.push({ text: 'Chưa làm xong bài luyện tập', target: 'practice' })
    if (session.revealed > 0) review.reasons.push({ text: `Phải xem đáp án ${session.revealed} câu`, target: 'practice' })
    if (session.completed > 0 && session.correct / session.completed < CORRECT_TARGET) {
      review.reasons.push({ text: `Luyện tập đúng ${Math.round((session.correct / session.completed) * 100)}%`, target: 'practice' })
    }
  }

  for (const row of progress.lessons) {
    const lesson = byKey.get(lessonKey(row.grade_level, row.series_code, row.lesson_code))
    if (!lesson || row.answered === 0) continue
    const review = entry(lesson)
    review.correct += row.correct
    review.answered += row.correct + row.incorrect
    review.updatedAt = newer(review.updatedAt, row.updated_at)
    if (row.incorrect > 0) review.reasons.push({ text: `Còn ${row.incorrect} câu vở bài tập làm sai`, target: 'workbook' })
  }

  const all = [...reviews.values()]
  const rate = (r: LessonReview) => (r.answered ? r.correct / r.answered : 1)
  return {
    // Nhiều lý do hơn, tỉ lệ đúng thấp hơn → yếu hơn → lên trước.
    needsReview: all.filter((r) => r.reasons.length > 0).sort((a, b) => b.reasons.length - a.reasons.length || rate(a) - rate(b)),
    solid: all.filter((r) => r.reasons.length === 0).sort((a, b) => (b.updatedAt ?? '').localeCompare(a.updatedAt ?? '')),
  }
}
