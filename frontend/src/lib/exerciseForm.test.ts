// @vitest-environment node
import { describe, expect, it } from 'vitest'
import type { AdminExercise } from './api'
import { blankForm, fromExercise, isWorkbookRow, toExerciseInput, validateForm, type QuestionForm } from './exerciseForm'

const base = { ...blankForm(), prompt: 'Đề bài', explanation: 'Vì sao' }
const asRow = (form: QuestionForm, extra: Partial<AdminExercise> = {}): AdminExercise => ({
  ...toExerciseInput(form, 'lesson-1'), id: 'x', source_type: 'ai', review_status: 'draft', is_active: true, is_reusable: false,
  created_at: '', updated_at: '', ...extra,
} as AdminExercise)

describe('exerciseForm', () => {
  it('trắc nghiệm: bỏ lựa chọn trống, giữ đúng đáp án', () => {
    const input = toExerciseInput({ ...base, options: ['A1', '', 'C1'], correct: 2 }, 'l')
    expect(input.question_payload).toEqual({ options: [{ id: 'A', text: 'A1' }, { id: 'B', text: 'C1' }] })
    expect(input.answer_key).toEqual({ kind: 'single_choice', option_id: 'B' })
    expect(input.response_mode).toBe('single_choice')
  })

  it('sắp xếp: đáp án theo thứ tự nhập, hiển thị bị xáo', () => {
    const input = toExerciseInput({ ...base, type: 'ordering', items: ['B1', 'B2', 'B3', 'B4'] }, 'l')
    expect(input.answer_key).toEqual({ kind: 'ordering', item_ids: ['S1', 'S2', 'S3', 'S4'] })
    const shown = (input.question_payload.items as { id: string }[]).map((i) => i.id)
    expect(shown).not.toEqual(['S1', 'S2', 'S3', 'S4'])
    expect([...shown].sort()).toEqual(['S1', 'S2', 'S3', 'S4'])
  })

  it.each<QuestionForm>([
    { ...base, type: 'true_false', truth: false },
    { ...base, type: 'fill_answer', answer: 'Bàn phím' },
    { ...base, type: 'image', options: ['🖥️', '⌨️'], correct: 1 },
    { ...base, type: 'drag_drop', items: ['T1', 'T2', 'T3'] },
    { ...base, type: 'matching', pairs: [{ left: 'Chuột', right: 'Chọn' }, { left: 'Loa', right: 'Âm thanh' }] },
  ])('đọc ngược lại đúng form: $type', (form) => {
    expect(fromExercise(asRow(form))).toEqual({ ...form, hints: ['', '', ''], knowledgeUnitId: '' })
  })

  it('câu vở bài tập chỉ xem, không mở form sửa', () => {
    const row = asRow({ ...base, options: ['A', 'B'] }, { question_payload: { catalog: 'workbook.v1', options: [] } })
    expect(isWorkbookRow(row)).toBe(true)
    expect(fromExercise(row)).toBeNull()
  })

  it('kiểm tra form: thiếu đề, thiếu đáp án, gợi ý nhập dở', () => {
    expect(validateForm({ ...base, prompt: ' ' })).toBe('Hãy nhập đề bài.')
    expect(validateForm({ ...base, options: ['A', '', '', ''], correct: 2 })).toMatch('ít nhất 2')
    expect(validateForm({ ...base, options: ['A', 'B', '', ''], correct: 2 })).toMatch('đáp án đúng')
    expect(validateForm({ ...base, options: ['A', 'B'], hints: ['g1', '', ''] })).toMatch('đủ 3 gợi ý')
    expect(validateForm({ ...base, options: ['A', 'B'] })).toBe('')
  })
})
