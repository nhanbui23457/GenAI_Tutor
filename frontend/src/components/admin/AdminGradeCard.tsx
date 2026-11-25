import { GRADE_OPTIONS } from '../../lib/grades'
import { groupTopics, useGradeLessons } from '../../lib/useGradeLessons'

const number = new Intl.NumberFormat('vi-VN')

/** Thẻ chọn lớp ở bước đầu của các trang quản lý, kèm số chủ đề/bài học thật. */
export default function AdminGradeCard({ option, action, onOpen }: {
  option: (typeof GRADE_OPTIONS)[number]
  action: string
  onOpen: () => void
}) {
  const { lessons, loading, error, retry } = useGradeLessons(option.id)

  return (
    <article className="flex flex-col rounded-3xl border border-[#E0EAF8] bg-white p-5 transition hover:-translate-y-0.5 hover:shadow-md sm:p-6">
      <div className={`flex h-16 w-16 items-center justify-center rounded-2xl text-3xl ${option.color}`}>{option.icon}</div>
      <h3 className="mt-4 text-xl font-black text-[#193456]">{option.title}</h3>
      <p className="mt-1 flex-1 text-sm leading-6 text-[#5A7192] sm:text-base">{option.description}</p>
      <div className="mt-4 flex flex-wrap gap-2 text-sm font-bold text-[#526987]">
        {loading ? <span className="h-9 w-40 animate-pulse rounded-lg bg-[#F1F5FC]" />
          : error ? <button type="button" onClick={retry} className="rounded-lg bg-red-50 px-3 py-2 text-red-600">Không tải được · Thử lại</button>
            : <>
              <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{number.format(groupTopics(lessons).length)} chủ đề</span>
              <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{number.format(lessons.length)} bài học</span>
            </>}
      </div>
      <button type="button" onClick={onOpen} className="mt-5 rounded-xl bg-[#2465DE] px-4 py-3 font-extrabold text-white transition hover:bg-blue-700">
        {action}
      </button>
    </article>
  )
}
