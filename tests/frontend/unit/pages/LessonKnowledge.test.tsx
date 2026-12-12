// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, expect, it, vi } from 'vitest'
import LessonKnowledge from '../../../../frontend/src/pages/LessonKnowledge'

const mock = vi.hoisted(() => ({ ready: vi.fn(async () => true) }))

vi.mock('../../../../frontend/src/lib/useLesson', () => ({
  useLesson: () => ({
    lesson: { id: 'lesson-1', title: 'Bài học thử', grade_level: 5, series_code: 'CD', topic_code: 'A' },
    loading: false, error: '', notFound: false, retry: vi.fn(),
  }),
  lessonLabel: () => 'Bài học thử',
}))
vi.mock('../../../../frontend/src/lib/useStudyLesson', () => ({ useStudyLesson: () => ({ study: null, loading: true }) }))
vi.mock('../../../../frontend/src/lib/useTutorSession', () => ({
  hasStoredTutorSession: () => false,
  useTutorSession: (mode: string) => mode === 'lesson' ? {
    state: { session_id: 'old-session', mode: 'lesson', context: { lesson_id: 'lesson-1' },
      can_send: true, allowed_actions: ['ready_for_practice'],
      learning: { navigation_intent: { kind: 'start_practice', lesson_id: 'lesson-1' } } },
    busy: false, error: '', notice: '', messages: [], act: mock.ready, retry: vi.fn(),
  } : { state: null, busy: false, error: '', notice: '', messages: [], act: vi.fn(), retry: vi.fn() },
}))
vi.mock('../../../../frontend/src/lib/api', () => ({ apiUrl: (path: string) => path }))

afterEach(() => { cleanup(); mock.ready.mockClear() })

it('giữ trang kiến thức khi phiên cũ có ý định luyện tập, chỉ chuyển sau khi bấm nút', async () => {
  render(<MemoryRouter initialEntries={['/learn/lesson-1']}>
    <Routes>
      <Route path="/learn/:lessonId" element={<LessonKnowledge />} />
      <Route path="/learn/:lessonId/practice" element={<p>Trang làm bài</p>} />
    </Routes>
  </MemoryRouter>)

  expect(screen.getByRole('button', { name: /Em sẵn sàng làm bài/ })).toBeTruthy()
  expect(screen.queryByText('Trang làm bài')).toBeNull()
  expect(mock.ready).not.toHaveBeenCalled()

  fireEvent.click(screen.getByRole('button', { name: /Em sẵn sàng làm bài/ }))
  await waitFor(() => expect(mock.ready).toHaveBeenCalledWith('ready_for_practice'))
  await screen.findByText('Trang làm bài')
})
