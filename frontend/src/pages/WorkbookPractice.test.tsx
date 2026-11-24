import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { api, type WorkbookQuestion } from '../lib/api'
import WorkbookPractice from './WorkbookPractice'

vi.mock('../auth/useAuth', () => ({ useAuth: () => ({ student: { id: 'student-a' } }) }))
vi.mock('react-router-dom', async original => ({ ...await original<typeof import('react-router-dom')>(),
  useParams: () => ({ grade: '3', series: 'KNTT', lessonCode: 'B1' }) }))
vi.mock('../lib/api', async original => ({ ...await original<typeof import('../lib/api')>(),
  api: { workbook: vi.fn(), workbookEvent: vi.fn() } }))

beforeEach(() => vi.clearAllMocks())
afterEach(cleanup)

it('requires all short answers and keeps each field when another is changed', async () => {
  const q: WorkbookQuestion={id:'fill',title:'Điền từ',prompt:'Điền hai ô.',revision:'e'.repeat(64),context:[],images:[],source_title:'VBT',source_locator:'source',source_kind:'VBT',source_note:null,
    response_mode:'fill',options:[{id:'1',text:'Ô thứ nhất'},{id:'2',text:'Ô thứ hai'}],has_solution:true,
    progress:{version:0,attempts:0,status:'not_started',last_answer:null,is_correct:null,revealed:false,reveal_eligible:false,solution:null}}
  vi.mocked(api.workbook).mockResolvedValue([q])
  vi.mocked(api.workbookEvent).mockResolvedValue({replayed:false,progress:{...q.progress,version:1,attempts:1,status:'correct',is_correct:true,last_answer:{selected:['1:màn hình','2:chuột'],text:''},reveal_eligible:true}})
  render(<MemoryRouter><WorkbookPractice /></MemoryRouter>)
  fireEvent.change(await screen.findByLabelText('Ô thứ nhất'),{target:{value:'màn hình'}})
  expect(screen.getByRole('button',{name:'Nộp bài'})).toBeDisabled()
  fireEvent.change(screen.getByLabelText('Ô thứ hai'),{target:{value:'chuột'}})
  fireEvent.click(screen.getByRole('button',{name:'Nộp bài'}))
  expect(await screen.findByText('Đúng rồi!')).toBeInTheDocument()
  expect(api.workbookEvent).toHaveBeenCalledWith('fill',expect.objectContaining({selected:['1:màn hình','2:chuột']}))
})

it('keeps an old written answer visible while requiring a fresh choice for the revised question', async () => {
  const q: WorkbookQuestion = { id: 'question', title: 'Câu hỏi', prompt: 'Chọn thông tin phù hợp', revision: 'b'.repeat(64),
    context: [], images: [], source_title: 'VBT', source_locator: 'source', source_kind: 'VBT', source_note: null,
    response_mode: 'single_choice', options: [{ id: '1', text: 'Ý thứ nhất' }, { id: '2', text: 'Ý thứ hai' }], has_solution: true,
    progress: { version: 0, attempts: 0, status: 'not_started', last_answer: null, is_correct: null,
      revealed: false, reveal_eligible: false, solution: null,
      previous_submissions: [{ revision: 'a'.repeat(64), attempts: 1, is_correct: null,
        last_answer: { selected: [], text: 'Bài viết cũ của em' } }] } }
  vi.mocked(api.workbook).mockResolvedValue([q])
  vi.mocked(api.workbookEvent).mockResolvedValue({ replayed: false, progress: { ...q.progress, version: 1,
    attempts: 1, status: 'correct', is_correct: true, last_answer: { selected: ['2'], text: '' }, reveal_eligible: true } })
  render(<MemoryRouter><WorkbookPractice /></MemoryRouter>)
  expect(await screen.findByText('Bài làm ở phiên bản trước (1)')).toBeInTheDocument()
  fireEvent.click(screen.getByText('Bài làm ở phiên bản trước (1)'))
  expect(screen.getByText('Bài viết cũ của em')).toBeVisible()
  expect(screen.getByRole('button', { name: 'Nộp bài' })).toBeDisabled()
  expect(screen.getByRole('button', { name: 'Xem lời giải' })).toBeDisabled()
  fireEvent.click(screen.getByRole('radio', { name: '2. Ý thứ hai' }))
  fireEvent.click(screen.getByRole('button', { name: 'Nộp bài' }))
  expect(await screen.findByText('Đúng rồi!')).toBeInTheDocument()
  expect(api.workbookEvent).toHaveBeenCalledWith('question', expect.objectContaining({
    revision: q.revision, expected_version: 0, selected: ['2'], text: '', action: 'submit' }))
  expect(screen.getByText('Bài viết cũ của em')).toBeVisible()
})

it('requires every subquestion and replaces only the choice in its own group', async () => {
  const q: WorkbookQuestion = { id: 'grouped', title: 'Hai ý nhỏ', prompt: 'Chọn một phương án cho từng ý.', revision: 'c'.repeat(64),
    context: [], images: [], source_title: 'VBT', source_locator: 'source', source_kind: 'VBT', source_note: null,
    response_mode: 'multiple_choice', options: [
      { id: 'a-A', text: 'Phương án A', group: 'Ý a' }, { id: 'a-E', text: 'Phương án E', group: 'Ý a' },
      { id: 'b-A', text: 'Phương án A', group: 'Ý b' }, { id: 'b-D', text: 'Phương án D', group: 'Ý b' }], has_solution: true,
    progress: { version: 0, attempts: 0, status: 'not_started', last_answer: null, is_correct: null,
      revealed: false, reveal_eligible: false, solution: null } }
  vi.mocked(api.workbook).mockResolvedValue([q])
  vi.mocked(api.workbookEvent).mockResolvedValue({ replayed: false, progress: { ...q.progress, version: 1,
    attempts: 1, status: 'correct', is_correct: true, last_answer: { selected: ['b-D', 'a-E'], text: '' }, reveal_eligible: true } })
  render(<MemoryRouter><WorkbookPractice /></MemoryRouter>)
  const a = within(await screen.findByRole('group', { name: 'Ý a' }))
  const b = within(screen.getByRole('group', { name: 'Ý b' }))
  fireEvent.click(a.getByRole('radio', { name: 'Phương án A' }))
  expect(screen.getByRole('button', { name: 'Nộp bài' })).toBeDisabled()
  fireEvent.click(b.getByRole('radio', { name: 'Phương án D' }))
  fireEvent.click(a.getByRole('radio', { name: 'Phương án E' }))
  expect(a.getByRole('radio', { name: 'Phương án A' })).not.toBeChecked()
  expect(b.getByRole('radio', { name: 'Phương án D' })).toBeChecked()
  fireEvent.click(screen.getByRole('button', { name: 'Nộp bài' }))
  expect(await screen.findByText('Đúng rồi!')).toBeInTheDocument()
  expect(api.workbookEvent).toHaveBeenCalledWith('grouped', expect.objectContaining({ selected: ['b-D', 'a-E'], text: '' }))
  expect(screen.getByRole('button', { name: 'Xem lời giải' })).toBeEnabled()
})

it('matches columns with compact selectors and preserves another row when a pair is cleared', async () => {
  const q: WorkbookQuestion={id:'matching',title:'Nối cột',prompt:'Nối các bộ phận với chức năng.',revision:'d'.repeat(64),context:[],images:[],source_title:'VBT',source_locator:'source',source_kind:'VBT',source_note:null,
    response_mode:'matching',options:[{id:'1-a',text:'Hiện thông tin',group:'Bàn phím'},{id:'1-b',text:'Thu nhận thông tin',group:'Bàn phím'},
      {id:'2-a',text:'Hiện thông tin',group:'Màn hình'},{id:'2-b',text:'Thu nhận thông tin',group:'Màn hình'}],has_solution:true,
    progress:{version:0,attempts:0,status:'not_started',last_answer:null,is_correct:null,revealed:false,reveal_eligible:false,solution:null}}
  vi.mocked(api.workbook).mockResolvedValue([q])
  vi.mocked(api.workbookEvent).mockResolvedValue({replayed:false,progress:{...q.progress,version:1,attempts:1,status:'correct',is_correct:true,last_answer:{selected:['2-a','1-b'],text:''},reveal_eligible:true}})
  render(<MemoryRouter><WorkbookPractice /></MemoryRouter>)
  const keyboard=await screen.findByRole('combobox',{name:'Bàn phím'})
  const monitor=screen.getByRole('combobox',{name:'Màn hình'})
  fireEvent.change(keyboard,{target:{value:'1-b'}})
  expect(screen.getByRole('button',{name:'Nộp bài'})).toBeDisabled()
  fireEvent.change(monitor,{target:{value:'2-a'}})
  fireEvent.change(keyboard,{target:{value:''}})
  expect(monitor).toHaveValue('2-a')
  expect(screen.getByRole('button',{name:'Nộp bài'})).toBeDisabled()
  fireEvent.change(keyboard,{target:{value:'1-b'}})
  fireEvent.click(screen.getByRole('button',{name:'Nộp bài'}))
  expect(await screen.findByText('Đúng rồi!')).toBeInTheDocument()
  expect(api.workbookEvent).toHaveBeenCalledWith('matching',expect.objectContaining({selected:['2-a','1-b'],text:''}))
})
