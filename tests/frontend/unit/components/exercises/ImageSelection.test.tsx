import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import ImageSelection from '../../../../../frontend/src/components/exercises/ImageSelection'

// Trên web demo, giao diện (Vercel) và API (Render) khác tên miền: ảnh /api/v1/... phải trỏ về API.
vi.mock('../../../../../frontend/src/lib/api', () => ({
  apiUrl: (path: string) => (path.startsWith('/api/v1') ? `https://api.example.test${path}` : path),
}))

describe('ImageSelection', () => {
  it('ảnh tải lên (/api/v1/...) được lấy từ máy chủ API, emoji vẫn hiện như cũ', () => {
    render(<ImageSelection
      question={{ id: 'q1', type: 'image-selection', title: 'Chọn hình', answer: 'A', imageOptions: [
        { id: 'A', label: 'Hình A', emoji: '/api/v1/curriculum/images/abc.png' },
        { id: 'B', label: 'Bàn phím', emoji: '⌨️' },
      ] }}
      value="" onChange={() => {}} />)
    expect(screen.getByRole('img', { name: 'Hình A' })).toHaveAttribute('src', 'https://api.example.test/api/v1/curriculum/images/abc.png')
    expect(screen.getByText('⌨️')).toBeInTheDocument()
  })
})
