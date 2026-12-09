import { useEffect, useRef } from 'react'
import { GRADE_OPTIONS } from '../lib/grades'

/** Popup bắt buộc chọn lớp, hiện khi học sinh chưa có thông tin lớp. */
export default function GradePickerModal({ name, onSelect }: { name?: string; onSelect: (grade: string) => void }) {
  const firstButton = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    firstButton.current?.focus()
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => { document.body.style.overflow = previous }
  }, [])

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#193456]/45 px-4 py-6 backdrop-blur-[2px]">
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="grade-picker-title"
        className="w-full max-w-2xl rounded-[28px] border border-[#D8E5F7] bg-white p-6 shadow-xl sm:p-8"
      >
        <div className="flex items-center gap-4">
          <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-3xl bg-[#EAF2FF] text-4xl" aria-hidden="true">🤖</div>
          <div>
            <p className="text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">Chào mừng em!</p>
            <h2 id="grade-picker-title" className="mt-1 text-2xl font-black leading-tight text-[#193456] sm:text-[28px]">
              {name ? `${name} ơi, em học lớp mấy?` : 'Em học lớp mấy?'}
            </h2>
          </div>
        </div>
        <p className="mt-3 font-semibold text-[#5A7192]">Chọn lớp để Tí Bot gợi ý đúng bài học cho em. Em có thể đổi lại trong Hồ sơ cá nhân.</p>

        <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-3">
          {GRADE_OPTIONS.map((grade, index) => (
            <button
              key={grade.id}
              ref={index === 0 ? firstButton : undefined}
              type="button"
              onClick={() => onSelect(String(grade.id))}
              className="group flex items-center gap-4 rounded-[22px] border border-[#D8E5F7] bg-white p-4 text-left transition hover:-translate-y-0.5 hover:border-[#2465DE] hover:shadow-md focus:outline-none focus:ring-2 focus:ring-[#2465DE] focus:ring-offset-2 sm:flex-col sm:items-start sm:p-5"
            >
              <span className={`flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl text-3xl ${grade.color}`} aria-hidden="true">{grade.icon}</span>
              <span>
                <span className="block text-xl font-black text-[#193456]">{grade.title}</span>
                <span className="mt-1 block text-sm font-semibold leading-5 text-[#5A7192]">{grade.description}</span>
              </span>
            </button>
          ))}
        </div>
      </section>
    </div>
  )
}
