import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup } from '@testing-library/react'
import { api } from '../lib/api'
import LearningProgress from './LearningProgress'

vi.mock('../lib/api', async importOriginal => ({
  ...await importOriginal<typeof import('../lib/api')>(),
  api: { learningProgress: vi.fn() },
}))
afterEach(() => { cleanup(); vi.resetAllMocks() })
const counts = { total: 5, answered: 2, correct: 1, incorrect: 0, needs_review: 1, outdated: 0 }
const renderPage = () => render(<MemoryRouter><LearningProgress /></MemoryRouter>)

describe('saved learning progress', () => {
  it('displays server results and a link to the exact book lesson without invented stars', async () => {
    vi.mocked(api.learningProgress).mockResolvedValue({ totals: counts, practice_sessions: [], lessons: [{ ...counts,
      grade_level: 5, series_code: 'CD', lesson_code: 'E-B1', title: 'Soạn thảo văn bản', updated_at: '2026-11-23T01:00:00Z' }] })
    renderPage()
    const link = await screen.findByRole('link', { name: 'Soạn thảo văn bản' })
    expect(link.getAttribute('href')).toBe('/lessons/5/CD/E-B1/workbook')
    expect(screen.getByText('Đúng: 1 · Cần thử lại: 0 · Chờ đối chiếu: 1')).toBeTruthy()
    expect(screen.queryByText('6 sao')).toBeNull()
  })
  it('recovers from API failure and shows the empty account accurately', async () => {
    vi.mocked(api.learningProgress).mockRejectedValueOnce(new Error('Mất kết nối'))
      .mockResolvedValueOnce({ totals: { ...counts, answered: 0, correct: 0, needs_review: 0 }, practice_sessions: [], lessons: [] })
    renderPage()
    await screen.findByRole('alert')
    fireEvent.click(screen.getByRole('button', { name: 'Thử tải lại' }))
    await waitFor(() => expect(screen.queryByRole('alert')).toBeNull())
    expect(await screen.findByText(/Em chưa có bài làm được lưu/)).toBeTruthy()
  })
  it('opens the saved practice session so unfinished work can resume after login', async () => {
    vi.mocked(api.learningProgress).mockResolvedValue({ totals: counts, lessons: [], practice_sessions: [
      { session_id: 'saved-session', lesson_id: 'saved-lesson', title: 'Phiên đang làm', status: 'active',
        updated_at: '2026-11-23T01:00:00Z', total: 8, completed: 2, correct: 2, revealed: 0 },
    ] })
    renderPage()
    const link = await screen.findByRole('link', { name: 'Phiên đang làm' })
    expect(link.getAttribute('href')).toBe('/lessons/computer-parts/exercises/practice?session_id=saved-session&lesson_id=saved-lesson')
  })
})
