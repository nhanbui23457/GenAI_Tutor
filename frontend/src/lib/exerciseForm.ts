import type { AdminExercise, AdminExerciseInput, CognitiveLevel, ExerciseQuestionType, ReviewStatus } from './api'

/*
 * Chuyển đổi giữa form câu hỏi của trang admin và định dạng câu hỏi của backend
 * (exercises.question_payload / answer_key, xem backend/app/tutor_mock/schemas.py):
 *   multiple_choice, scenario: { options:[{id,text}] }            + { kind:'single_choice', option_id }
 *   image:                     { image_options:[{id,label,media_ref}] } + single_choice
 *   true_false, fill_answer:   {}                                  + { kind:'boolean', value } / { kind:'short_text', text }
 *   ordering, drag_drop:       { items:[{id,text}] } (đã xáo)      + { kind:'ordering', item_ids }
 *   matching:                  { left_items, right_items } (phải đã xáo) + { kind:'matching', pairs:[{left_id,right_id}] }
 */

export type Pair = { left: string; right: string }
export type QuestionForm = {
  type: ExerciseQuestionType
  level: CognitiveLevel
  prompt: string
  options: string[]
  correct: number
  truth: boolean
  answer: string
  items: string[]
  pairs: Pair[]
  explanation: string
  hints: [string, string, string]
  knowledgeUnitId: string
}

export const RESPONSE_MODE: Record<ExerciseQuestionType, AdminExerciseInput['response_mode']> = {
  multiple_choice: 'single_choice', scenario: 'single_choice', image: 'single_choice', true_false: 'boolean',
  fill_answer: 'short_text', ordering: 'ordering', drag_drop: 'ordering', matching: 'matching',
}
export const usesOptions = (type: ExerciseQuestionType) => type === 'multiple_choice' || type === 'image' || type === 'scenario'
export const usesItems = (type: ExerciseQuestionType) => type === 'ordering' || type === 'drag_drop'
export const isImageChoice = (value: string) => /^(https?:\/\/|\/api\/v1\/)\S+$/i.test(value.trim())

export const blankForm = (): QuestionForm => ({
  type: 'multiple_choice', level: 'recognition', prompt: '', options: ['', '', '', ''], correct: 0, truth: true,
  answer: '', items: ['', '', ''], pairs: [{ left: '', right: '' }, { left: '', right: '' }], explanation: '', hints: ['', '', ''], knowledgeUnitId: '',
})

/** Xáo thứ tự hiển thị để học sinh không nhìn ra đáp án; luôn khác thứ tự đúng khi có thể. */
function shuffled<T>(values: T[]): T[] {
  if (values.length < 2) return values
  for (let tries = 0; tries < 10; tries += 1) {
    const copy = [...values]
    for (let i = copy.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1))
      ;[copy[i], copy[j]] = [copy[j], copy[i]]
    }
    if (copy.some((value, index) => value !== values[index])) return copy
  }
  return [...values].reverse()
}

/** Kiểm tra form trước khi gửi; trả chuỗi lỗi hoặc '' nếu hợp lệ. */
export function validateForm(q: QuestionForm): string {
  if (!q.prompt.trim()) return 'Hãy nhập đề bài.'
  if (usesOptions(q.type)) {
    if (q.options.filter((o) => o.trim()).length < 2) return 'Cần ít nhất 2 lựa chọn.'
    if (!q.options[q.correct]?.trim()) return 'Hãy chọn đáp án đúng (lựa chọn đó không được để trống).'
  }
  if (q.type === 'fill_answer' && !q.answer.trim()) return 'Hãy nhập đáp án đúng.'
  if (usesItems(q.type) && q.items.filter((i) => i.trim()).length < 2) return 'Cần ít nhất 2 bước / thẻ.'
  if (q.type === 'matching' && q.pairs.filter((p) => p.left.trim() && p.right.trim()).length < 2) return 'Cần ít nhất 2 cặp đầy đủ hai bên.'
  const hints = q.hints.filter((h) => h.trim()).length
  if (hints > 0 && hints < 3) return 'Nhập đủ 3 gợi ý (hoặc để trống cả 3).'
  return ''
}

/** Form → body gửi POST /admin/exercises (hoặc phần nội dung cho PATCH). */
export function toExerciseInput(q: QuestionForm, lessonId: string): AdminExerciseInput {
  let question_payload: Record<string, unknown> = {}
  let answer_key: Record<string, unknown>
  if (usesOptions(q.type)) {
    const options = q.options.map((text, index) => ({ text: text.trim(), index })).filter((o) => o.text)
    const items = options.map((o, i) => ({ id: String.fromCharCode(65 + i), text: o.text, index: o.index }))
    const correct = items.find((item) => item.index === q.correct) as (typeof items)[number]
    question_payload = q.type === 'image'
      ? { image_options: items.map(({ id, text }) => ({ id, label: isImageChoice(text) ? `Hình ${id}` : text, media_ref: text })) }
      : { options: items.map(({ id, text }) => ({ id, text })) }
    answer_key = { kind: 'single_choice', option_id: correct.id }
  } else if (q.type === 'true_false') {
    answer_key = { kind: 'boolean', value: q.truth }
  } else if (q.type === 'fill_answer') {
    answer_key = { kind: 'short_text', text: q.answer.trim() }
  } else if (usesItems(q.type)) {
    const items = q.items.map((text) => text.trim()).filter(Boolean).map((text, i) => ({ id: `S${i + 1}`, text }))
    question_payload = { items: shuffled(items) }
    answer_key = { kind: 'ordering', item_ids: items.map((item) => item.id) }
  } else {
    const pairs = q.pairs.filter((p) => p.left.trim() && p.right.trim()).map((p, i) => ({ left: { id: `L${i + 1}`, text: p.left.trim() }, right: { id: `R${i + 1}`, text: p.right.trim() } }))
    question_payload = { left_items: pairs.map((p) => p.left), right_items: shuffled(pairs.map((p) => p.right)) }
    answer_key = { kind: 'matching', pairs: pairs.map((p) => ({ left_id: p.left.id, right_id: p.right.id })) }
  }
  return {
    lesson_id: lessonId, question_type: q.type, response_mode: RESPONSE_MODE[q.type], cognitive_level: q.level,
    prompt_text: q.prompt.trim(), question_payload, answer_key, explanation: q.explanation.trim() || null,
    primary_knowledge_unit_id: q.knowledgeUnitId || null,
  }
}

type Item = { id: string; text?: string; label?: string; media_ref?: string }
const list = (value: unknown): Item[] => (Array.isArray(value) ? value as Item[] : [])
const textOf = (item: Item | undefined) => item?.text ?? item?.label ?? ''

/** Câu Vở bài tập gồm câu nguồn và câu do admin biên soạn. */
export const isWorkbookRow = (row: AdminExercise) => row.source_type === 'vbt' || row.question_payload?.catalog === 'workbook.v1'

/** Dữ liệu backend → form. Câu Vở bài tập từ nguồn chỉ xem; câu admin tạo có thể sửa. */
export function fromExercise(row: AdminExercise): QuestionForm | null {
  if (isWorkbookRow(row) && row.source_locator !== 'admin_workbook') return null
  const p = row.question_payload ?? {}
  const a = row.answer_key ?? {}
  const base = { ...blankForm(), type: row.question_type, level: row.cognitive_level ?? 'recognition', prompt: row.prompt_text, explanation: row.explanation ?? '', hints: ['', '', ''] as [string, string, string], knowledgeUnitId: row.primary_knowledge_unit_id ?? '' }
  try {
    if (usesOptions(row.question_type)) {
      const items = list(row.question_type === 'image' ? p.image_options : p.options)
      const correct = items.findIndex((item) => item.id === a.option_id)
      if (items.length < 2 || correct < 0) return null
      return { ...base, options: items.map((item) => row.question_type === 'image' && isImageChoice(item.media_ref ?? '') ? item.media_ref! : textOf(item)), correct }
    }
    if (row.question_type === 'true_false') return typeof a.value === 'boolean' ? { ...base, truth: a.value } : null
    if (row.question_type === 'fill_answer') return typeof a.text === 'string' ? { ...base, answer: a.text } : null
    if (usesItems(row.question_type)) {
      const byId = new Map(list(p.items).map((item) => [item.id, textOf(item)]))
      const order = Array.isArray(a.item_ids) ? (a.item_ids as string[]) : []
      if (order.length < 2 || order.some((id) => !byId.has(id))) return null
      return { ...base, items: order.map((id) => byId.get(id) as string) }
    }
    const left = new Map(list(p.left_items).map((item) => [item.id, textOf(item)]))
    const right = new Map(list(p.right_items).map((item) => [item.id, textOf(item)]))
    const pairs = Array.isArray(a.pairs) ? (a.pairs as { left_id: string; right_id: string }[]) : []
    if (pairs.length < 1 || pairs.some((pair) => !left.has(pair.left_id) || !right.has(pair.right_id))) return null
    return { ...base, pairs: pairs.map((pair) => ({ left: left.get(pair.left_id) as string, right: right.get(pair.right_id) as string })) }
  } catch {
    return null
  }
}

/** Danh sách lựa chọn / mục để xem nhanh câu chỉ-xem (vd. câu vở bài tập). */
export function rawChoices(row: AdminExercise): string[] {
  const p = row.question_payload ?? {}
  return [...list(p.options), ...list(p.image_options), ...list(p.items), ...list(p.left_items), ...list(p.right_items)].map(textOf).filter(Boolean)
}

export const REVIEW_LABEL: Record<ReviewStatus, { label: string; color: string }> = {
  draft: { label: 'Bản nháp', color: 'bg-slate-100 text-slate-600' },
  pending_review: { label: 'Chờ duyệt', color: 'bg-amber-50 text-amber-700' },
  approved: { label: 'Đã duyệt', color: 'bg-emerald-50 text-emerald-700' },
  rejected: { label: 'Đã loại', color: 'bg-red-50 text-red-600' },
}
