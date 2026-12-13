// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import QuestionManager from '../../../../frontend/src/pages/QuestionManager'

const mock = vi.hoisted(() => ({
  uploadLessonImage: vi.fn(async () => ({ path: 'lesson-images/abc.png', url: '/api/v1/curriculum/images/abc.png' })),
  exercises: vi.fn(async () => [
    { id: 'practice', lesson_id: 'lesson-1', source_type: 'ai', source_locator: null,
      question_type: 'multiple_choice', response_mode: 'single_choice', cognitive_level: 'recognition',
      prompt_text: 'Câu luyện tập riêng', question_payload: { options: [{ id: 'A', text: 'Đúng' }, { id: 'B', text: 'Sai' }] },
      answer_key: { kind: 'single_choice', option_id: 'A' }, explanation: 'Giải thích', review_status: 'draft',
      is_active: true, is_reusable: false, created_at: '', updated_at: '' },
    { id: 'deleted', lesson_id: 'lesson-1', source_type: 'ai', source_locator: null,
      question_type: 'multiple_choice', response_mode: 'single_choice', cognitive_level: 'recognition',
      prompt_text: 'Câu luyện tập đã xóa', question_payload: { options: [{ id: 'A', text: 'Đúng' }, { id: 'B', text: 'Sai' }] },
      answer_key: { kind: 'single_choice', option_id: 'A' }, explanation: 'Giải thích', review_status: 'rejected',
      is_active: false, is_reusable: false, created_at: '', updated_at: '' },
    { id: 'manual', lesson_id: 'lesson-1', source_type: 'vbt', source_locator: 'admin_workbook',
      question_type: 'multiple_choice', response_mode: 'single_choice', cognitive_level: 'recognition',
      prompt_text: 'Câu Vở bài tập riêng', question_payload: { catalog: 'workbook.v1', options: [{ id: 'A', text: 'Đúng' }, { id: 'B', text: 'Sai' }] },
      answer_key: { kind: 'single_choice', option_id: 'A' }, explanation: 'Giải thích', review_status: 'approved',
      is_active: true, is_reusable: false, created_at: '', updated_at: '' },
  ]),
  workbookQuestions: vi.fn(async () => [{ id: 'manual', title: 'Câu Vở bài tập', prompt: 'Câu Vở bài tập riêng',
    images: [], source_title: 'Admin', grade_level: 3, series_code: 'CD', lesson_code: 'A1-B1',
    revision: 'revision', knowledge_unit_id: null, manual: true, graded: true, has_solution: true },
    { id: 'source-1', title: 'Câu nguồn', prompt: 'Câu Vở bài tập nguồn', images: [], source_title: 'Sách',
      grade_level: 3, series_code: 'CD', lesson_code: 'A1-B1', revision: 'revision',
      knowledge_unit_id: null, manual: false, graded: true, has_solution: false }]),
  updateWorkbookSourceQuestion: vi.fn(async () => ({ id: 'source-1', prompt: 'Đã sửa' })),
  workbookSourceQuestion: vi.fn(async () => ({ id: 'source-1', prompt_text: 'Câu Vở bài tập nguồn',
    rule: { mode: 'single_choice', options: [{ id: 'A', text: 'Đúng' }, { id: 'B', text: 'Sai' }], answer: ['A'] },
    solution_text: null, revision: 'revision' })),
  deleteWorkbookSourceQuestion: vi.fn(async () => undefined),
  updateExercise: vi.fn(async () => ({ id: 'practice' })),
}))

vi.mock('../../../../frontend/src/lib/upload', () => ({ uploadLessonImage: mock.uploadLessonImage }))

vi.mock('../../../../frontend/src/lib/api', () => ({
  apiUrl: (url: string) => url,
  api: { admin: { exercises: mock.exercises, workbookQuestions: mock.workbookQuestions,
    knowledgeUnits: vi.fn(async () => [{ id: 'unit-1', code: 'KU1', title: 'Máy tính', grade_level: 3 }]),
    updateExercise: mock.updateExercise, updateWorkbookSourceQuestion: mock.updateWorkbookSourceQuestion,
    hints: vi.fn(async (id: string) => ({ exercise_id: id, hints: ['Gợi ý 1', 'Gợi ý 2', 'Gợi ý 3'] })),
    workbookSourceQuestion: mock.workbookSourceQuestion,
    deleteWorkbookSourceQuestion: mock.deleteWorkbookSourceQuestion }, workbookImage: (path: string) => path },
  errorMessage: (error: unknown) => String(error),
}))
vi.mock('../../../../frontend/src/lib/useGradeLessons', () => ({
  TOPIC_THEMES: [{ icon: '📘', theme: 'bg-blue-50' }],
  groupTopics: (lessons: unknown[]) => [{ code: 'A1', title: 'Chủ đề A1', seriesCode: 'CD', lessons }],
  useGradeLessons: () => ({ lessons: [{ id: 'lesson-1', code: 'A1-B1', title: 'Bài 1', lesson_number: 1,
    grade_level: 3, series_code: 'CD', series_name: 'Cánh diều', topic_code: 'A1', topic_title: 'Chủ đề A1' }],
    loading: false, error: '', retry: vi.fn() }),
}))

afterEach(cleanup)

describe('QuestionManager lesson question types', () => {
  it('cho chọn kiến thức chính khi sửa câu luyện tập', async () => {
    render(<MemoryRouter initialEntries={['/admin/questions?grade=3&topic=CD%3AA1&lesson=lesson-1']}><QuestionManager /></MemoryRouter>)
    fireEvent.click(screen.getByRole('button', { name: /Câu hỏi luyện tập/ }))
    const practice = (await screen.findByText('Câu luyện tập riêng')).closest('li') as HTMLElement
    fireEvent.click(within(practice).getByRole('button', { name: 'Sửa' }))
    fireEvent.change(screen.getByRole('combobox', { name: 'Kiến thức chính' }), { target: { value: 'unit-1' } })
    fireEvent.click(screen.getByRole('button', { name: 'Lưu câu hỏi' }))
    await waitFor(() => expect(mock.updateExercise).toHaveBeenCalledWith('practice', expect.objectContaining({
      primary_knowledge_unit_id: 'unit-1',
    })))
  })

  it('hiện bộ chọn ảnh cho đề và các lựa chọn dạng Chọn hình', async () => {
    render(<MemoryRouter initialEntries={['/admin/questions?grade=3&topic=CD%3AA1&lesson=lesson-1']}><QuestionManager /></MemoryRouter>)
    fireEvent.click(screen.getByRole('button', { name: /Câu hỏi Vở bài tập/ }))
    fireEvent.click(await screen.findByRole('button', { name: '+ Thêm câu hỏi Vở bài tập' }))
    fireEvent.click(screen.getByRole('button', { name: /Chọn hình/ }))
    const picker = screen.getByLabelText('Chọn ảnh cho lựa chọn A')
    fireEvent.change(picker, { target: { files: [new File(['image'], 'choice.png', { type: 'image/png' })] } })
    await waitFor(() => expect((screen.getByLabelText('Lựa chọn A') as HTMLInputElement).value).toBe('/api/v1/curriculum/images/abc.png'))
    expect(mock.uploadLessonImage).toHaveBeenCalled()
    fireEvent.click(screen.getByTitle('Chèn ảnh'))
    const promptImagePicker = screen.getByText(/Hoặc chọn ảnh từ máy/).closest('label')?.querySelector('input') as HTMLInputElement
    fireEvent.change(promptImagePicker, { target: { files: [new File(['image'], 'prompt.png', { type: 'image/png' })] } })
    await waitFor(() => expect(screen.getByRole('dialog').querySelectorAll('img[src="/api/v1/curriculum/images/abc.png"]').length).toBeGreaterThan(1))
    expect((screen.getByLabelText('Nội dung bài (Markdown)') as HTMLTextAreaElement).className).toContain('hidden')
  })

  it('cho chọn loại và chỉ hiện câu thuộc loại đã chọn', async () => {
    render(<MemoryRouter initialEntries={['/admin/questions?grade=3&topic=CD%3AA1&lesson=lesson-1']}><QuestionManager /></MemoryRouter>)
    expect(screen.getByRole('button', { name: /Câu hỏi luyện tập/ })).toBeTruthy()
    expect(screen.getByRole('button', { name: /Câu hỏi Vở bài tập/ })).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: /Câu hỏi luyện tập/ }))
    await waitFor(() => expect(screen.getByText('Câu luyện tập riêng')).toBeTruthy())
    expect(screen.queryByText('Câu Vở bài tập riêng')).toBeNull()
    expect(screen.queryByText('Câu luyện tập đã xóa')).toBeNull()
    expect(screen.queryByLabelText('Hiện câu đã xóa')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: '← Chọn loại câu hỏi' }))

    fireEvent.click(screen.getByRole('button', { name: /Câu hỏi Vở bài tập/ }))
    await waitFor(() => expect(screen.getAllByText('Câu Vở bài tập riêng').length).toBeGreaterThan(0))
    expect(screen.queryByText('Câu luyện tập riêng')).toBeNull()
    expect(screen.getByRole('button', { name: '+ Thêm câu hỏi Vở bài tập' })).toBeTruthy()
    const source = screen.getAllByText('Câu Vở bài tập nguồn')[0].closest('li') as HTMLElement
    expect(within(source).getByText('Chưa có lời giải')).toBeTruthy()
    fireEvent.click(within(source).getByRole('button', { name: 'Sửa' }))
    expect(screen.getByRole('heading', { name: 'Sửa câu hỏi' })).toBeTruthy()
    fireEvent.click(await screen.findByRole('radio', { name: 'Đáp án đúng B' }))
    fireEvent.click(screen.getByRole('button', { name: 'Lưu thay đổi' }))
    await waitFor(() => expect(mock.updateWorkbookSourceQuestion).toHaveBeenCalledWith('source-1', expect.objectContaining({
      rule: expect.objectContaining({ answer: ['B'] }),
    })))
    await waitFor(() => expect(screen.queryByRole('heading', { name: 'Sửa câu hỏi' })).toBeNull())
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    fireEvent.click(within(screen.getAllByText('Câu Vở bài tập nguồn')[0].closest('li') as HTMLElement).getByRole('button', { name: 'Xóa' }))
    await waitFor(() => expect(mock.deleteWorkbookSourceQuestion).toHaveBeenCalledWith('source-1'))
  })
})
