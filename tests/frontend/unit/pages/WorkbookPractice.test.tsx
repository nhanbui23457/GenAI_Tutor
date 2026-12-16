// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, expect, it, vi } from 'vitest'
import WorkbookPractice from '../../../../frontend/src/pages/WorkbookPractice'

const mock = vi.hoisted(() => ({
  workbook: vi.fn(),
  workbookSubmit: vi.fn(),
  workbookEvent: vi.fn(),
  workbookAiGrade: vi.fn(),
}))

vi.mock('../../../../frontend/src/auth/useAuth', () => ({ useAuth: () => ({ student: { id: 'student-1' } }) }))
vi.mock('../../../../frontend/src/lib/useLesson', () => {
  const lesson = { id: 'lesson-1', grade_level: 5, series_code: 'CD', code: 'E-B3', title: 'Bài tập' }
  return { useLesson: () => ({ lesson, loading: false, error: '' }), lessonLabel: () => 'Bài tập' }
})
vi.mock('../../../../frontend/src/components/ai/MarkdownMessage', () => ({ default: ({ content }: { content: string }) => <p>{content}</p> }))
vi.mock('../../../../frontend/src/lib/api', () => ({
  api: { workbook: mock.workbook, workbookSubmit: mock.workbookSubmit, workbookEvent: mock.workbookEvent, workbookAiGrade: mock.workbookAiGrade, workbookImage: (url: string) => url },
  ApiError: class ApiError extends Error { uncertain = false },
  errorMessage: (error: unknown) => String(error),
}))

afterEach(() => { cleanup(); vi.clearAllMocks() })

it('UT-WB-01: chỉ nộp cả bài khi đủ câu, Tí Bot chấm từng câu tự luận, mở lời giải sau khi nộp', async () => {
  const progress = { version: 0, attempts: 0, status: 'not_started', last_answer: null, is_correct: null,
    revealed: false, reveal_eligible: false, solution: null }
  const questions = ['q1', 'q2'].map((id, index) => ({
    id, title: `Câu ${index + 1}`, prompt: `Đề ${index + 1}`, revision: 'a'.repeat(64), context: [], images: [],
    source_title: 'Vở bài tập', source_locator: '', source_kind: 'VBT', source_note: null,
    response_mode: 'written', options: [], has_solution: index === 0, progress,
  }))
  mock.workbook.mockResolvedValue(questions)
  mock.workbookSubmit.mockImplementation(async (_grade, _series, _code, body) => ({
    replayed: false,
    progress: Object.fromEntries(body.answers.map((answer: { question_id: string; text: string }) => [answer.question_id, {
      ...progress, version: 1, attempts: 1, status: 'needs_review',
      last_answer: { selected: [], text: answer.text }, reveal_eligible: true,
    }])),
  }))
  const review = { score: 9, max_score: 10, verdict: 'correct', feedback: 'Em nêu đủ ý chính.', has_reference: true, graded_by: 'ai', graded_at: '2026-12-16T00:00:00Z' }
  const graded = { ...progress, version: 2, attempts: 1, status: 'correct', is_correct: true,
    last_answer: { selected: [], text: 'Trả lời câu 1' }, reveal_eligible: true, ai_review: review }
  // Câu 1 chấm được ngay; câu 2 lần đầu Tí Bot bận, bấm "chấm lại" thì được.
  let busyOnce = true
  mock.workbookAiGrade.mockImplementation(async (id: string) => {
    if (id === 'q2' && busyOnce) { busyOnce = false; throw new Error('Tí Bot chưa chấm được câu này.') }
    return { replayed: false, progress: id === 'q1' ? graded : { ...graded, status: 'incorrect', is_correct: false,
      last_answer: { selected: [], text: 'Trả lời câu 2' }, ai_review: { ...review, score: 5, verdict: 'partially_correct', feedback: 'Em còn thiếu một ý.', has_reference: false } } }
  })
  mock.workbookEvent.mockImplementation(async () => ({
    replayed: false,
    progress: { ...graded, version: 3, revealed: true, solution: { text: 'Lời giải câu 1', images: [] } },
  }))

  render(<MemoryRouter initialEntries={['/workbook/lesson-1']}>
    <Routes><Route path="/workbook/:lessonId" element={<WorkbookPractice />} /></Routes>
  </MemoryRouter>)
  await screen.findByText('Đề 1')
  expect((screen.getByRole('button', { name: 'Nộp bài' }) as HTMLButtonElement).disabled).toBe(true)
  fireEvent.change(screen.getByRole('textbox', { name: 'Bài làm của em' }), { target: { value: 'Trả lời câu 1' } })
  fireEvent.click(screen.getByRole('button', { name: 'Câu tiếp theo →' }))
  fireEvent.change(screen.getByRole('textbox', { name: 'Bài làm của em' }), { target: { value: 'Trả lời câu 2' } })
  fireEvent.click(screen.getByRole('button', { name: '← Câu trước' }))
  expect((screen.getByRole('textbox', { name: 'Bài làm của em' }) as HTMLTextAreaElement).value).toBe('Trả lời câu 1')
  expect(screen.queryByRole('button', { name: /Xem lời giải/ })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Nộp bài' }))
  await waitFor(() => expect(mock.workbookSubmit).toHaveBeenCalledTimes(1))
  expect(mock.workbookSubmit.mock.calls[0][3].answers.map((answer: { text: string }) => answer.text))
    .toEqual(['Trả lời câu 1', 'Trả lời câu 2'])
  await waitFor(() => expect((screen.getByRole('textbox', { name: 'Bài làm của em' }) as HTMLTextAreaElement)
    .closest('fieldset')?.disabled).toBe(true))
  // Tí Bot chấm lần lượt từng câu tự luận ngay sau khi nộp.
  await screen.findByText('🤖 Tí Bot chấm: 9/10 điểm — Đúng rồi, em giỏi lắm!')
  expect(screen.getByText('Em nêu đủ ý chính.')).toBeTruthy()
  await waitFor(() => expect(mock.workbookAiGrade).toHaveBeenCalledWith('q2'))
  expect(mock.workbookAiGrade.mock.calls.map(([id]) => id)).toEqual(['q1', 'q2'])
  fireEvent.click(await screen.findByRole('button', { name: /Xem lời giải/ }))
  await screen.findByText('Lời giải câu 1')
  expect(mock.workbookEvent).toHaveBeenCalledWith('q1', expect.objectContaining({ action: 'reveal' }))
  // Xem lời giải không làm mất điểm Tí Bot đã chấm, cũng không gọi chấm lại.
  expect(screen.getByText('🤖 Tí Bot chấm: 9/10 điểm — Đúng rồi, em giỏi lắm!')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Câu tiếp theo →' }))
  await screen.findByText('Error: Tí Bot chưa chấm được câu này.')
  fireEvent.click(screen.getByRole('button', { name: '🤖 Nhờ Tí Bot chấm lại' }))
  await screen.findByText('🤖 Tí Bot chấm: 5/10 điểm — Em đúng một phần.')
  expect(screen.getByText(/theo cách Tí Bot tự giải/)).toBeTruthy()
  expect(mock.workbookAiGrade).toHaveBeenCalledTimes(3)
  expect(screen.getByText('Câu này chưa có lời giải mẫu để xem. Bài làm của em đã được lưu để trao đổi với thầy cô.')).toBeTruthy()
  expect(screen.queryByRole('button', { name: /Xem lời giải/ })).toBeNull()
  expect(screen.getByText('✅ Bài đã nộp. Có 1/2 câu có lời giải để xem.')).toBeTruthy()
  expect(screen.getByText('🤖 Tí Bot đã chấm 2/2 câu tự luận.')).toBeTruthy()
})
