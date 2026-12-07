/*
 * Tách nội dung bài học (Markdown) thành các khung theo mẫu soạn bài của admin
 * (xem TEMPLATE trong components/admin/LessonContentEditor.tsx):
 *   ## 🎯 Hôm nay em học gì?  → goal
 *   ## 📖 Nội dung chính      → main
 *   ## ⭐ Ghi nhớ             → remember
 *   ## ✍️ Luyện tập / Thực hành → practice
 *   ## (tiêu đề khác)        → other
 * Phần trước tiêu đề "##" đầu tiên là intro. Bỏ qua "##" nằm trong khối code ```.
 */

export type SectionKind = 'goal' | 'main' | 'remember' | 'practice' | 'other'
export type LessonSection = { kind: SectionKind; title: string; icon: string; body: string }

const RULES: { kind: SectionKind; test: RegExp }[] = [
  { kind: 'goal', test: /🎯|học gì|mục tiêu/i },
  { kind: 'remember', test: /⭐|🌟|ghi nhớ|tóm tắt|cần nhớ/i },
  { kind: 'practice', test: /✍️|✏️|luyện tập|thực hành|vận dụng/i },
  { kind: 'main', test: /📖|nội dung|kiến thức|khám phá/i },
]

// Emoji ở đầu tiêu đề, tách ra để hiện thành biểu tượng của khung.
const LEADING_EMOJI = /^((?:\p{Extended_Pictographic}|\p{Emoji_Presentation})(?:️|‍(?:\p{Extended_Pictographic}|\p{Emoji_Presentation}))*)\s*/u

const DEFAULT_ICON: Record<SectionKind, string> = { goal: '🎯', main: '📖', remember: '⭐', practice: '✍️', other: '📌' }

export const kindOf = (title: string): SectionKind => RULES.find((rule) => rule.test.test(title))?.kind ?? 'other'

export function splitLessonSections(markdown: string): { intro: string; sections: LessonSection[] } {
  const lines = markdown.replace(/\r\n?/g, '\n').split('\n')
  const intro: string[] = []
  const sections: { title: string; lines: string[] }[] = []
  let fence = false
  for (const line of lines) {
    if (/^\s*(```|~~~)/.test(line)) fence = !fence
    const heading = !fence && /^##\s+(.+?)\s*#*\s*$/.exec(line)
    if (heading) sections.push({ title: heading[1], lines: [] })
    else (sections.length ? sections[sections.length - 1].lines : intro).push(line)
  }
  return {
    intro: intro.join('\n').trim(),
    sections: sections.map(({ title, lines: body }) => {
      const kind = kindOf(title)
      const emoji = LEADING_EMOJI.exec(title)
      return { kind, icon: emoji?.[1] ?? DEFAULT_ICON[kind], title: emoji ? title.slice(emoji[0].length) : title, body: body.join('\n').trim() }
    }),
  }
}
