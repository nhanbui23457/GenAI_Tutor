import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { homeFor, paths } from '../lib/routes'

const steps = [
  { icon: '🎒', title: 'Chọn lớp và bài học', text: 'Chọn lớp 3, 4 hoặc 5, rồi chọn bài trong từng chủ đề.' },
  { icon: '🤖', title: 'Học cùng Tí Bot', text: 'Tí Bot đặt câu hỏi gợi mở để em tự khám phá kiến thức.' },
  { icon: '✏️', title: 'Luyện tập', text: 'Nhận biết, thông hiểu, vận dụng; có gợi ý khi em cần.' },
  { icon: '📈', title: 'Xem tiến độ', text: 'Theo dõi số bài đã học, kết quả luyện tập và chuỗi ngày học.' },
]

export default function About() {
  const { student } = useAuth()
  // Khách bị đưa về đây từ một trang khác: đăng nhập xong sẽ quay lại trang đó.
  const from = (useLocation().state as { from?: string } | null)?.from
  const authState = from ? { from } : undefined
  return (
    <main className="w-full space-y-7 px-4 py-7 sm:px-7 lg:px-10 xl:px-12">
      <header>
        <p className="font-bold text-[#2465DE]">GIỚI THIỆU</p>
        <h1 className="mt-2 text-3xl font-black text-[#193456] sm:text-4xl">AI Tutor · Tin học tiểu học</h1>
        <p className="mt-2 max-w-3xl text-[#5A7192]">
          Gia sư AI giúp học sinh lớp 3–5 học môn Tin học theo phương pháp gợi mở (Socratic): Tí Bot không đưa ngay đáp án
          mà dẫn dắt từng bước để em tự tìm ra câu trả lời.
        </p>
      </header>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {steps.map((step, index) => (
          <article key={step.title} className="rounded-3xl border border-[#D8E5F7] bg-white p-5">
            <div className="flex items-center gap-3">
              <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#EAF2FF] text-2xl" aria-hidden="true">{step.icon}</span>
              <span className="text-sm font-extrabold text-[#5A7192]">Bước {index + 1}</span>
            </div>
            <h2 className="mt-4 text-lg font-black text-[#193456]">{step.title}</h2>
            <p className="mt-1 text-sm leading-6 text-[#5A7192]">{step.text}</p>
          </article>
        ))}
      </section>

      <div className="flex flex-wrap gap-3">
        {student ? (
          <Link to={homeFor(student)} className="rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white hover:bg-[#1954C5]">
            Bắt đầu học
          </Link>
        ) : <>
          <Link to={paths.login} state={authState} className="rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white hover:bg-[#1954C5]">
            Đăng nhập để bắt đầu học
          </Link>
          <Link to={paths.register} state={authState} className="rounded-xl border border-[#D8E5F7] bg-white px-5 py-3 font-bold text-[#2465DE] hover:bg-[#EAF2FF]">
            Tạo tài khoản
          </Link>
        </>}
      </div>
    </main>
  )
}
