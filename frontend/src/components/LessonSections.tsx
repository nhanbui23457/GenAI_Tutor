import LessonContent from './LessonContent'
import { splitLessonSections, type SectionKind } from '../lib/lessonSections'

/*
 * Hiển thị nội dung bài học thành từng khung theo mẫu soạn bài:
 * mục tiêu (xanh), nội dung chính (trắng), ghi nhớ (vàng), luyện tập (xanh lá), mục khác (tím nhạt).
 * Bài không có tiêu đề "##" thì hiện nguyên như một khối Markdown.
 */
const FRAME: Record<SectionKind, { box: string; title: string; badge: string }> = {
  goal: { box: 'border-[#BFD5FB] bg-[#EAF2FF]', title: 'text-[#2465DE]', badge: 'bg-white' },
  main: { box: 'border-[#D8E5F7] bg-white', title: 'text-[#193456]', badge: 'bg-[#EAF2FF]' },
  remember: { box: 'border-amber-200 bg-[#FFF8E6]', title: 'text-[#B56A00]', badge: 'bg-white' },
  practice: { box: 'border-emerald-200 bg-[#E7F5ED]', title: 'text-[#218257]', badge: 'bg-white' },
  other: { box: 'border-[#E3DBF8] bg-[#F7F4FE]', title: 'text-[#6A45C9]', badge: 'bg-white' },
}

export default function LessonSections({ content }: { content: string }) {
  const { intro, sections } = splitLessonSections(content)
  if (!sections.length) return <LessonContent content={content} />
  return (
    <div className="space-y-4">
      {intro && <LessonContent content={intro} />}
      {sections.map((section, index) => {
        const frame = FRAME[section.kind]
        return (
          <section key={index} className={`rounded-[22px] border-2 p-5 sm:p-6 ${frame.box}`}>
            <h2 className={`mb-3 flex items-center gap-3 text-xl font-black sm:text-2xl ${frame.title}`}>
              <span className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl text-2xl shadow-sm ${frame.badge}`} aria-hidden="true">{section.icon}</span>
              {section.title}
            </h2>
            {section.body ? <LessonContent content={section.body} /> : <p className="font-semibold text-[#91A2BA]">(Chưa có nội dung)</p>}
          </section>
        )
      })}
    </div>
  )
}
