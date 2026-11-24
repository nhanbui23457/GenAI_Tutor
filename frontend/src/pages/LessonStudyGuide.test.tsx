import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { api, type StudyDetail } from '../lib/api'
import LessonStudyGuide from './LessonStudyGuide'

vi.mock('../lib/api', async importOriginal => ({ ...await importOriginal<typeof import('../lib/api')>(), api: { studyLesson: vi.fn() } }))
const lesson: StudyDetail = { grade_level: 5, series_code: 'CD', lesson_code: 'A-B1', topic_code: 'A',
  title: 'Em có thể làm gì với máy tính?', section_count: 1, sections: [], practice_lesson_id: null,
  workbook_question_count: 4, workbook_auto_count: 0, workbook_source_kind: 'VBT',
  page_start: 5, page_end: 7, document_url: '/document', tutor_provider: 'fake' }
beforeEach(() => vi.mocked(api.studyLesson).mockReset())
afterEach(cleanup)

it('sends the requested explanation for the selected lesson and offers its workbook', async () => {
  vi.mocked(api.studyLesson).mockResolvedValue(lesson)
  const ask = vi.fn()
  render(<MemoryRouter><LessonStudyGuide grade={5} series="CD" code="A-B1" disabled={false} ask={ask} /></MemoryRouter>)
  fireEvent.click(await screen.findByRole('button', { name: 'Giải thích bài' }))
  expect(ask).toHaveBeenCalledOnce()
  expect(ask).toHaveBeenCalledWith(expect.stringContaining(lesson.title))
  expect(ask.mock.calls[0][0]).toContain('lớp 5')
  expect(screen.getByRole('link', { name: '3. Làm bài VBT' })).toHaveAttribute('href', '/lessons/5/CD/A-B1/workbook')
  expect(screen.getByText(/chưa phải lời giảng AI thật/)).toBeVisible()
})

it('prevents another request while the current event is in progress', async () => {
  vi.mocked(api.studyLesson).mockResolvedValue(lesson)
  const ask = vi.fn()
  render(<MemoryRouter><LessonStudyGuide grade={5} series="CD" code="A-B1" disabled ask={ask} /></MemoryRouter>)
  const button = await screen.findByRole('button', { name: 'Cho ví dụ' })
  expect(button).toBeDisabled()
  fireEvent.click(button)
  expect(ask).not.toHaveBeenCalled()
})

it('does not retain a lesson returned after the student changed scope', async () => {
  let resolveOld!: (value: StudyDetail) => void
  vi.mocked(api.studyLesson).mockReturnValueOnce(new Promise(resolve => { resolveOld = resolve }))
    .mockResolvedValueOnce({ ...lesson, grade_level: 3, series_code: 'KNTT', lesson_code: 'B1', title: 'Thông tin và quyết định' })
  const ask = vi.fn()
  const view = render(<MemoryRouter><LessonStudyGuide grade={5} series="CD" code="A-B1" disabled={false} ask={ask} /></MemoryRouter>)
  view.rerender(<MemoryRouter><LessonStudyGuide grade={3} series="KNTT" code="B1" disabled={false} ask={ask} /></MemoryRouter>)
  await screen.findByText('Học cùng Tí Bot · Thông tin và quyết định')
  resolveOld(lesson)
  await waitFor(() => expect(screen.queryByText('Học cùng Tí Bot · ' + lesson.title)).not.toBeInTheDocument())
  fireEvent.click(screen.getByRole('button', { name: 'Gợi mở cho em' }))
  expect(ask).toHaveBeenCalledWith(expect.stringContaining('Thông tin và quyết định'))
})

it('does not offer unsupported guidance when source sections are unavailable', async () => {
  vi.mocked(api.studyLesson).mockResolvedValue({ ...lesson, section_count: 0, workbook_question_count: 0 })
  render(<MemoryRouter><LessonStudyGuide grade={5} series="CD" code="A-B1" disabled={false} ask={vi.fn()} /></MemoryRouter>)
  expect(await screen.findByRole('button', { name: 'Ôn lại bài' })).toBeDisabled()
  expect(screen.queryByRole('link', { name: /Làm bài/ })).not.toBeInTheDocument()
})
