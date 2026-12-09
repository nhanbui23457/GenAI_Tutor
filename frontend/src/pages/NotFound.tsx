import { Link } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { homeFor } from '../lib/routes'

export default function NotFound() {
  const { student } = useAuth()
  return (
    <main className="flex min-h-[60vh] items-center justify-center px-4 py-12">
      <section className="w-full max-w-lg rounded-3xl border border-[#D8E5F7] bg-white p-8 text-center">
        <p className="text-6xl" aria-hidden="true">🧭</p>
        <p className="mt-4 font-bold text-[#2465DE]">LỖI 404</p>
        <h1 className="mt-2 text-3xl font-black text-[#193456]">Không tìm thấy trang</h1>
        <p className="mt-3 text-[#5A7192]">Đường dẫn này không tồn tại hoặc đã được đổi. Tí Bot đưa em về chỗ quen thuộc nhé!</p>
        <Link to={homeFor(student)} className="mt-6 inline-block rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white hover:bg-[#1954C5]">
          Về trang học tập
        </Link>
      </section>
    </main>
  )
}
