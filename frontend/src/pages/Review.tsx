import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { api, type LessonCatalogItem, type WeakPoint } from '../lib/api'
import { lessonKey, useProgressDashboard } from '../lib/progress'
import { buildReviewPlan, type LessonReview } from '../lib/review'
import { paths } from '../lib/routes'
import { lessonLabel } from '../lib/useLesson'
import { useSavedGrade } from '../lib/useSavedGrade'

/*
 * Ôn luyện:
 * - Kiến thức em còn yếu: GET /me/weak-points (máy chủ tính theo từng đơn vị kiến thức).
 * - Bài học cần luyện tập: từ GET /workbook/progress (luyện tập cùng Tí Bot + vở bài tập).
 */

const dateFormat = new Intl.DateTimeFormat('vi-VN', { day: 'numeric', month: 'numeric' })
const percent = (correct: number, total: number) => (total ? Math.round((correct / total) * 100) : 0)

function Meter({ value, label, detail }: { value: number; label: string; detail: string }) {
  const good = value >= 70
  return (
    <div className="mt-3">
      <div className="flex justify-between text-sm font-bold">
        <span className="text-[#526987]">{label}</span>
        <span className={good ? 'text-emerald-600' : 'text-amber-600'}>{detail}</span>
      </div>
      <div className="mt-1.5 h-2.5 overflow-hidden rounded-full bg-[#EAF2FF]" role="progressbar" aria-valuenow={value} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
        <div className={`h-full rounded-full ${good ? 'bg-emerald-500' : 'bg-amber-400'}`} style={{ width: `${value}%` }} />
      </div>
    </div>
  )
}

function ReviewCard({ review, rank }: { review: LessonReview; rank: number }) {
  const targets = new Set(review.reasons.map((reason) => reason.target))
  return (
    <article className="flex flex-col rounded-3xl border-2 border-amber-100 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md sm:p-6">
      <div className="flex items-start gap-3">
        <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl text-2xl ${rank === 0 ? 'bg-[#FFF1DF]' : 'bg-[#FFF8E6]'}`}>{rank === 0 ? '🎯' : '🔁'}</span>
        <div className="min-w-0 flex-1">
          <p className="text-sm font-bold text-[#5A7192]">{review.lesson.topic_title}</p>
          <h3 className="text-lg font-black leading-7 text-[#193456]">{lessonLabel(review.lesson)}</h3>
        </div>
      </div>

      <ul className="mt-3 flex flex-wrap gap-2">
        {review.reasons.map((reason) => (
          <li key={reason.text} className="rounded-full bg-amber-50 px-3 py-1 text-xs font-extrabold text-amber-700">{reason.text}</li>
        ))}
      </ul>

      {review.answered > 0 && <Meter value={percent(review.correct, review.answered)} label="Câu làm đúng" detail={`${review.correct}/${review.answered} câu`} />}

      <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[#F1E6C8] pt-4">
        <span className="text-sm font-semibold text-[#91A2BA]">{review.updatedAt ? `Làm lần cuối ${dateFormat.format(new Date(review.updatedAt))}` : ''}</span>
        <div className="flex gap-2">
          {targets.has('workbook') && (
            <Link to={paths.workbook(review.lesson.id)} className="rounded-xl border border-[#D8E5F7] px-4 py-2.5 font-extrabold text-[#2465DE] transition hover:bg-[#F4F8FF]">📒 Vở bài tập</Link>
          )}
          {targets.has('practice') && (
            <Link to={paths.practice(review.lesson.id)} className="rounded-xl bg-[#2465DE] px-5 py-2.5 font-extrabold text-white transition hover:bg-blue-700">Luyện lại →</Link>
          )}
        </div>
      </div>
    </article>
  )
}

/** Điểm yếu theo kiến thức; có câu vở bài tập gợi ý thì mở thẳng bài đó. */
function WeakPoints({ points, catalog }: { points: WeakPoint[]; catalog: LessonCatalogItem[] }) {
  const byKey = new Map(catalog.map((lesson) => [lessonKey(lesson.grade_level, lesson.series_code, lesson.code), lesson]))
  return (
    <section className="mt-7" aria-labelledby="weak-points">
      <h2 id="weak-points" className="text-2xl font-black text-[#193456]">🧠 Kiến thức em còn yếu <span className="text-[#91A2BA]">({points.length})</span></h2>
      <p className="mt-1 font-semibold text-[#5A7192]">Tính theo các câu em đã làm có gắn với từng phần kiến thức.</p>
      <ul className="mt-4 grid gap-3 lg:grid-cols-2">
        {points.map((point) => {
          const q = point.review_question
          const lesson = q ? byKey.get(lessonKey(q.grade_level, q.series_code, q.lesson_code)) : undefined
          const value = Math.round(point.mastery_score * 100)
          return (
            <li key={point.knowledge_unit_id} className="rounded-2xl border border-[#E0EAF8] bg-white p-4 shadow-sm">
              <div className="flex items-start justify-between gap-3">
                <p className="font-black text-[#193456]">{point.title}</p>
                <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-extrabold ${point.status === 'review' ? 'bg-red-50 text-red-600' : 'bg-amber-50 text-amber-700'}`}>
                  {point.status === 'review' ? 'Cần ôn lại' : 'Đang học'}
                </span>
              </div>
              <Meter value={value} label="Mức nắm vững" detail={`${point.correct_count}/${point.attempts_count} lần đúng`} />
              {lesson && <Link to={paths.workbook(lesson.id)} className="mt-3 inline-block font-extrabold text-[#2465DE] hover:underline">Luyện câu gợi ý →</Link>}
            </li>
          )
        })}
      </ul>
    </section>
  )
}

export default function Review() {
  const { student } = useAuth()
  const grade = Number(useSavedGrade(student?.id) || 3)
  const { progress, catalog, loading, error, partial, reload } = useProgressDashboard(grade)
  const [weak, setWeak] = useState<WeakPoint[]>([])

  useEffect(() => {
    const controller = new AbortController()
    // Điểm yếu là phần thêm: lỗi thì chỉ ẩn mục này, không chặn cả trang.
    api.weakPoints(controller.signal).then(setWeak).catch(() => { if (!controller.signal.aborted) setWeak([]) })
    return () => controller.abort()
  }, [student?.id])

  const plan = buildReviewPlan(progress, catalog)
  const weakHere = weak.filter((point) => point.grade_level === grade)
  const nothingYet = !plan.needsReview.length && !plan.solid.length && !weakHere.length

  return (
    <div className="w-full px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      <section className="flex min-h-[130px] items-center justify-between gap-4 rounded-[26px] bg-[#FFF5DC] px-5 py-5 sm:px-7">
        <div>
          <p className="mb-2 text-sm font-extrabold uppercase tracking-wider text-amber-700">Tin học lớp {grade}</p>
          <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">Ôn luyện</h1>
          <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-lg">Luyện lại những phần em còn chưa chắc để nhớ lâu hơn nhé!</p>
        </div>
        <span className="hidden text-6xl sm:block" aria-hidden="true">💪</span>
      </section>

      {loading ? (
        <div className="mt-6 grid gap-5 sm:grid-cols-2 xl:grid-cols-3">{[0, 1, 2].map((i) => <div key={i} className="h-56 animate-pulse rounded-3xl bg-white" />)}</div>
      ) : error ? (
        <div role="alert" className="mt-6 rounded-3xl bg-red-50 p-8 text-center font-semibold text-red-600">
          {error} <button type="button" onClick={reload} className="ml-2 font-extrabold underline">Thử lại</button>
        </div>
      ) : (
        <>
          {partial && (
            <p role="status" className="mt-4 rounded-2xl bg-[#F1F5FC] px-4 py-3 text-sm font-semibold text-[#5A7192]">
              Một phần kết quả học tập chưa tải được, nên danh sách có thể chưa đầy đủ.
            </p>
          )}

          {nothingYet ? (
            <div className="mt-6 rounded-3xl border border-[#D8E5F7] bg-white p-10 text-center shadow-sm">
              <p className="text-5xl" aria-hidden="true">🌱</p>
              <h2 className="mt-3 text-2xl font-black text-[#193456]">Em chưa luyện tập bài nào</h2>
              <p className="mt-2 font-semibold text-[#5A7192]">Học một bài rồi làm luyện tập hoặc vở bài tập, Ôn luyện sẽ chỉ ra phần em cần luyện thêm.</p>
              <Link to={paths.grade(grade)} className="mt-5 inline-block rounded-2xl bg-[#2465DE] px-6 py-3 font-extrabold text-white transition hover:bg-blue-700">Chọn bài để học</Link>
            </div>
          ) : (
            <>
              {weakHere.length > 0 && <WeakPoints points={weakHere} catalog={catalog} />}

              <section className="mt-9" aria-labelledby="need-review">
                <h2 id="need-review" className="text-2xl font-black text-[#193456]">🎯 Bài học cần luyện tập <span className="text-[#91A2BA]">({plan.needsReview.length})</span></h2>
                {plan.needsReview.length ? (
                  <>
                    <p className="mt-1 font-semibold text-[#5A7192]">Bài em còn yếu nhất ở đầu. Em thử luyện lại bài 🎯 trước nhé!</p>
                    <div className="mt-4 grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
                      {plan.needsReview.map((review, index) => <ReviewCard key={review.lesson.id} review={review} rank={index} />)}
                    </div>
                  </>
                ) : (
                  <p className="mt-3 rounded-3xl bg-[#E7F5ED] p-6 text-lg font-bold text-emerald-700">🎉 Tuyệt vời! Em làm tốt tất cả các bài đã luyện. Không có bài nào cần luyện thêm.</p>
                )}
              </section>

              {plan.solid.length > 0 && (
                <section className="mt-9" aria-labelledby="solid">
                  <h2 id="solid" className="text-2xl font-black text-[#193456]">⭐ Bài em đã vững <span className="text-[#91A2BA]">({plan.solid.length})</span></h2>
                  <ul className="mt-4 flex flex-wrap gap-3">
                    {plan.solid.map((review) => (
                      <li key={review.lesson.id} className="flex items-center gap-2 rounded-2xl bg-[#E7F5ED] px-4 py-3 font-bold text-emerald-800">
                        <span aria-hidden="true">✅</span>{lessonLabel(review.lesson)}
                      </li>
                    ))}
                  </ul>
                </section>
              )}
            </>
          )}

          <p className="mt-9 text-sm font-semibold text-[#91A2BA]">
            💡 Bài cần luyện tập: chưa làm xong, phải xem đáp án hoặc đúng dưới 70% khi luyện tập; hoặc còn câu vở bài tập làm sai.
          </p>
        </>
      )}
    </div>
  )
}
