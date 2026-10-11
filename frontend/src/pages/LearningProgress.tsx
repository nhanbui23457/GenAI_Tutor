import { useNavigate } from 'react-router-dom'

const subjects = [
  { name: 'Tin học lớp 1', completed: 8, total: 12, score: 90, stars: 24 },
  { name: 'Tin học lớp 2', completed: 5, total: 10, score: 85, stars: 16 },
  { name: 'Tin học lớp 3', completed: 3, total: 12, score: 78, stars: 9 },
]

const activities = [
  { title: 'Các bộ phận của máy tính', detail: 'Hoàn thành bài học', score: '+3 ⭐', date: 'Hôm nay' },
  { title: 'Làm quen chuột và bàn phím', detail: 'Hoàn thành bài tập', score: '+5 ⭐', date: 'Hôm qua' },
  { title: 'Thông tin và dữ liệu', detail: 'Đạt điểm tốt', score: '+4 ⭐', date: 'Gần đây' },
]

export default function LearningProgress() {
  const navigate = useNavigate()
  const totalCompleted = subjects.reduce((sum, item) => sum + item.completed, 0)
  const totalLessons = subjects.reduce((sum, item) => sum + item.total, 0)
  const totalStars = subjects.reduce((sum, item) => sum + item.stars, 0)

  return (
    <main className="w-full space-y-7 px-4 py-7 sm:px-7 lg:px-10 xl:px-12">
      <header>
        <p className="font-bold text-[#2465DE]">HÀNH TRÌNH CỦA EM</p>
        <h1 className="mt-2 text-3xl font-black text-[#193456] sm:text-4xl">
          Tiến độ học tập
        </h1>
        <p className="mt-2 text-[#5A7192]">
          Theo dõi những gì em đã học và thành tích đạt được nhé!
        </p>
      </header>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          { label: 'Bài đã hoàn thành', value: totalCompleted, icon: '📚' },
          { label: 'Tổng số bài học', value: totalLessons, icon: '🎯' },
          { label: 'Tổng số sao', value: totalStars, icon: '⭐' },
          { label: 'Điểm trung bình', value: '84/100', icon: '🏆' },
        ].map((item) => (
          <article key={item.label} className="rounded-3xl border border-[#D8E5F7] bg-white p-5">
            <div className="flex items-center justify-between">
              <span className="text-sm font-bold text-[#5A7192]">{item.label}</span>
              <span className="text-2xl">{item.icon}</span>
            </div>
            <p className="mt-4 text-3xl font-black text-[#193456]">{item.value}</p>
          </article>
        ))}
      </section>

      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 sm:p-7">
        <h2 className="text-xl font-black text-[#193456]">Tiến độ theo lớp</h2>
        <div className="mt-6 space-y-6">
          {subjects.map((item) => {
            const percent = Math.round((item.completed / item.total) * 100)
            return (
              <div key={item.name}>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-bold text-[#193456]">{item.name}</h3>
                  <span className="text-sm font-bold text-[#2465DE]">
                    {item.completed}/{item.total} bài · {percent}%
                  </span>
                </div>
                <div className="mt-3 h-3 overflow-hidden rounded-full bg-[#EAF2FF]">
                  <div
                    className="h-full rounded-full bg-[#2465DE] transition-all"
                    style={{ width: `${percent}%` }}
                  />
                </div>
                <div className="mt-2 flex justify-between text-sm text-[#5A7192]">
                  <span>Điểm: {item.score}/100</span>
                  <span>⭐ {item.stars}</span>
                </div>
              </div>
            )
          })}
        </div>
      </section>

      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 sm:p-7">
        <h2 className="text-xl font-black text-[#193456]">Hoạt động gần đây</h2>
        <div className="mt-4 divide-y divide-[#E7EEF8]">
          {activities.map((item) => (
            <div key={item.title} className="flex flex-wrap items-center justify-between gap-3 py-4">
              <div>
                <p className="font-bold text-[#193456]">{item.title}</p>
                <p className="mt-1 text-sm text-[#5A7192]">{item.detail} · {item.date}</p>
              </div>
              <span className="rounded-xl bg-[#FFF5DC] px-3 py-2 font-extrabold text-[#9A6B00]">
                {item.score}
              </span>
            </div>
          ))}
        </div>
      </section>

      <button
        onClick={() => navigate('/')}
        className="rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white hover:bg-blue-700"
      >
        Tiếp tục học
      </button>
    </main>
  )
}