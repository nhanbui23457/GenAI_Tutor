import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import LessonTutorChat from '../../../../../frontend/src/components/ai/LessonTutorChat'
import type { TutorMessage, TutorSourceRef } from '../../../../../frontend/src/lib/api'

// jsdom không có Element.scrollTo (khung chat tự cuộn xuống tin mới nhất).
beforeAll(() => { Element.prototype.scrollTo = vi.fn() })
afterEach(cleanup)

let seq = 0
function message(role: TutorMessage['role'], content: string, eventId: string): TutorMessage {
  seq += 1
  return { id: `m${seq}`, session_id: 's1', role, content, created_at: `2026-12-15T00:00:0${seq % 10}Z`, is_demo: false, event_id: eventId, tutor: null }
}

function renderChat(messages: TutorMessage[], onReadAloud = vi.fn()) {
  render(<LessonTutorChat messages={messages} busy={false} greeting="Chào em!" quickReplies={[]} onReadAloud={onReadAloud} />)
  return onReadAloud
}

describe('LessonTutorChat', () => {
  it('UT-CH-01: ẩn thao tác "Em sẵn sàng làm bài" và câu "Backend đã xử lý thao tác.", hiện lời chào', () => {
    renderChat([
      message('user', 'Thao tác: ready_for_practice', 'e1'),
      message('assistant', 'Backend đã xử lý thao tác.', 'e1'),
    ])
    expect(screen.queryByText(/Em sẵn sàng làm bài/)).toBeNull()
    expect(screen.queryByText(/Backend đã xử lý thao tác/)).toBeNull()
    expect(screen.getByText('Chào em!')).toBeInTheDocument()
  })

  it('UT-CH-02: vẫn hiện câu hỏi và câu trả lời thật, chỉ ẩn thao tác đặt ngữ cảnh', () => {
    renderChat([
      message('user', 'Thao tác: set_context', 'e1'),
      message('assistant', 'Backend đã xử lý thao tác.', 'e1'),
      message('user', 'Chuột dùng để làm gì?', 'e2'),
      message('assistant', 'Chuột giúp em điều khiển con trỏ.', 'e2'),
    ])
    expect(screen.getByText('Chuột dùng để làm gì?')).toBeInTheDocument()
    expect(screen.getByText('Chuột giúp em điều khiển con trỏ.')).toBeInTheDocument()
    expect(screen.queryByText(/Backend đã xử lý thao tác/)).toBeNull()
    expect(screen.queryByText('Chào em!')).toBeNull()
  })

  it('UT-CH-03: nút đọc to đọc câu trả lời thật gần nhất, không đọc câu của thao tác ẩn', () => {
    const onReadAloud = renderChat([
      message('user', 'Chuột dùng để làm gì?', 'e1'),
      message('assistant', 'Chuột giúp em điều khiển con trỏ.', 'e1'),
      message('user', 'Thao tác: ready_for_practice', 'e2'),
      message('assistant', 'Backend đã xử lý thao tác.', 'e2'),
    ])
    fireEvent.click(screen.getByRole('button', { name: /Đọc to/ }))
    expect(onReadAloud).toHaveBeenCalledWith('Chuột giúp em điều khiển con trỏ.')
  })

  const answer = (source_refs: TutorSourceRef[]): TutorMessage => ({
    ...message('assistant', 'Chuột giúp em điều khiển con trỏ.', 'e1'),
    tutor: { response: { text_display: '', tts_text: '' }, source_refs },
  })

  it('UT-CH-04: hiện nguồn SGK dưới câu trả lời, gộp các trang cùng sách', () => {
    const book_title = 'SGK Tin học 3 Cánh Diều'
    renderChat([answer([
      { chunk_id: 'a', book_title, book_page_start: 12, book_page_end: 12 },
      { chunk_id: 'b', book_title, book_page_start: 10, book_page_end: 10 },
      { chunk_id: 'c', book_title, book_page_start: 12, book_page_end: 13 },
    ])])
    expect(screen.getByText(/Nguồn: SGK Tin học 3 Cánh Diều, trang 10, 12–13$/)).toBeInTheDocument()
  })

  it('UT-CH-05: không hiện dòng Nguồn khi câu trả lời không dùng SGK', () => {
    renderChat([
      answer([]),
      answer([{ chunk_id: 'cu', book_title: null }]),
      message('assistant', 'Câu trả lời cũ.', 'e2'),
    ])
    expect(screen.getByText('Câu trả lời cũ.')).toBeInTheDocument()
    expect(screen.queryByText(/Nguồn:/)).toBeNull()
  })
})
