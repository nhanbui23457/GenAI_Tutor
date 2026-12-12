import { describe, expect, it } from 'vitest'
import { splitLessonSections } from '../../../../frontend/src/lib/lessonSections'

describe('splitLessonSections', () => {
  it('tách theo mẫu soạn bài và nhận loại khung', () => {
    const md = 'Mở đầu\n\n## 🎯 Hôm nay em học gì?\nEm biết **A**\n\n## 📖 Nội dung chính\n1. Ý một\n\n> 💡 **Mẹo:** x\n\n## ⭐ Ghi nhớ\n- B\n\n## Trò chơi\nC'
    const { intro, sections } = splitLessonSections(md)
    expect(intro).toBe('Mở đầu')
    expect(sections.map((s) => s.kind)).toEqual(['goal', 'main', 'remember', 'other'])
    expect(sections[0]).toMatchObject({ icon: '🎯', title: 'Hôm nay em học gì?', body: 'Em biết **A**' })
    expect(sections[3]).toMatchObject({ icon: '📌', title: 'Trò chơi', body: 'C' })
  })

  it('không tách "##" trong khối code và giữ nội dung không có tiêu đề', () => {
    const { intro, sections } = splitLessonSections('Chỉ có chữ\n```\n## không phải tiêu đề\n```')
    expect(sections).toHaveLength(0)
    expect(intro).toContain('## không phải tiêu đề')
  })
})
