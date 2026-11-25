import type { LessonCatalogItem } from './api'
import { isMastered, type PracticeResult } from './progress'

/*
 * Tìm bài cần ôn từ kết quả luyện tập thật (tổng kết của từng phiên luyện tập).
 * Backend chưa có điểm thành thạo theo kiến thức, nên đánh giá theo bài:
 * chưa làm xong, phải xem đáp án, hoặc tỉ lệ đúng ngay lần đầu thấp.
 */

export const FIRST_TRY_TARGET = 0.7

export type LessonReview = {
  lesson: LessonCatalogItem
  /** Phiên luyện tập gần nhất của bài. */
  sessionId: string
  finished: boolean
  answered: number
  firstTry: number
  revealed: number
  /** Tỉ lệ đúng ngay lần đầu, null khi chưa trả lời câu nào. */
  firstTryRate: number | null
  practicedAt: string
  reasons: string[]
}

export type ReviewPlan = {
  needsReview: LessonReview[]
  solid: LessonReview[]
}

export function reviewOf(lesson: LessonCatalogItem, result: PracticeResult): LessonReview {
  const { summary } = result.learning
  const later = Math.max(0, summary.correct_eventually_count - summary.correct_first_attempt_count)
  const answered = summary.correct_first_attempt_count + later + summary.revealed_count
  const firstTryRate = answered ? summary.correct_first_attempt_count / answered : null
  const finished = isMastered(result.learning)

  const reasons: string[] = []
  if (!finished) reasons.push('Chưa làm xong bài luyện tập')
  if (summary.revealed_count > 0) reasons.push(`Phải xem đáp án ${summary.revealed_count} câu`)
  if (firstTryRate !== null && firstTryRate < FIRST_TRY_TARGET) reasons.push(`Đúng ngay lần đầu ${Math.round(firstTryRate * 100)}%`)

  return {
    lesson,
    sessionId: result.session.id,
    finished,
    answered,
    firstTry: summary.correct_first_attempt_count,
    revealed: summary.revealed_count,
    firstTryRate,
    practicedAt: result.session.updated_at,
    reasons,
  }
}

/** Bài yếu hơn lên trước: chưa xong → xem đáp án nhiều → tỉ lệ đúng ngay thấp. */
function weaker(a: LessonReview, b: LessonReview) {
  return Number(a.finished) - Number(b.finished)
    || b.revealed - a.revealed
    || (a.firstTryRate ?? 0) - (b.firstTryRate ?? 0)
}

export function buildReviewPlan(
  practiceResults: PracticeResult[],
  catalog: LessonCatalogItem[],
): ReviewPlan {
  const byId = new Map(catalog.map((lesson) => [lesson.id, lesson]))

  // Mỗi bài chỉ xét phiên luyện tập mới nhất (lần luyện lại gần đây phản ánh đúng hơn).
  const latest = new Map<string, PracticeResult>()
  for (const result of practiceResults) {
    const id = result.session.current_lesson_id
    if (!id || !byId.has(id)) continue
    const seen = latest.get(id)
    if (!seen || seen.session.updated_at < result.session.updated_at) latest.set(id, result)
  }

  const reviews = [...latest.entries()].map(([id, result]) => reviewOf(byId.get(id) as LessonCatalogItem, result))
  return {
    needsReview: reviews.filter((review) => review.reasons.length > 0).sort(weaker),
    solid: reviews.filter((review) => review.reasons.length === 0).sort((a, b) => b.practicedAt.localeCompare(a.practicedAt)),
  }
}
