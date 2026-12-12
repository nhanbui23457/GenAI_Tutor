import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import MarkdownMessage from '../../../../../frontend/src/components/ai/MarkdownMessage'

describe('MarkdownMessage', () => {
  it('renders headings and bold text', () => {
    render(
      <MarkdownMessage content={'# Computer\n\nThis is **screen**.'} />,
    )

    expect(
      screen.getByRole('heading', { level: 1, name: 'Computer' }),
    ).toBeInTheDocument()
    expect(screen.getByText('screen')).toBeInTheDocument()
  })

  it('renders unordered lists', () => {
    render(
      <MarkdownMessage content={'- Screen\n- Keyboard\n- Mouse'} />,
    )

    expect(screen.getByRole('list')).toBeInTheDocument()
    expect(screen.getAllByRole('listitem')).toHaveLength(3)
  })

  it('renders Markdown tables', () => {
    render(
      <MarkdownMessage
        content={'| Part | Function |\n| --- | --- |\n| Mouse | Control |'}
      />,
    )

    expect(screen.getByRole('table')).toBeInTheDocument()
    expect(
      screen.getByRole('columnheader', { name: 'Part' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('cell', { name: 'Control' }),
    ).toBeInTheDocument()
  })

  it('renders inline code and links', () => {
    render(
      <MarkdownMessage
        content={'Use `keyboard`. [Learn more](https://example.com)'}
      />,
    )

    expect(screen.getByText('keyboard').tagName).toBe('CODE')
    expect(
      screen.getByRole('link', { name: 'Learn more' }),
    ).toHaveAttribute('href', 'https://example.com')
  })

  it('renders an empty message without crashing', () => {
    const { container } = render(<MarkdownMessage content="" />)
    expect(container.firstChild).toBeInTheDocument()
  })
})