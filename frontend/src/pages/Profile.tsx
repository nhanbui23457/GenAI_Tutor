import { useState } from 'react'

export default function Profile() {
  const [name, setName] = useState('Nguyễn Minh Anh')
  const [grade, setGrade] = useState('3')
  const [school, setSchool] = useState('Trường Tiểu học')
  const [editing, setEditing] = useState(false)
  const [saved, setSaved] = useState(false)

  function saveProfile() {
    setEditing(false)
    setSaved(true)
  }

  return (
    <main className="w-full space-y-7 px-4 py-7 sm:px-7 lg:px-10 xl:px-12">
      <header>
        <p className="font-bold text-[#2465DE]">GÓC CỦA EM</p>
        <h1 className="mt-2 text-3xl font-black text-[#193456] sm:text-4xl">
          Hồ sơ cá nhân
        </h1>
        <p className="mt-2 text-[#5A7192]">Quản lý thông tin và xem thành tích của em.</p>
      </header>

      <section className="overflow-hidden rounded-3xl border border-[#D8E5F7] bg-white">
        <div className="h-32 bg-gradient-to-r from-[#DDEAFF] to-[#EFF4FF]" />
        <div className="px-5 pb-7 sm:px-8">
          <div className="-mt-12 flex flex-wrap items-end justify-between gap-4">
            <div className="flex h-24 w-24 items-center justify-center rounded-3xl border-4 border-white bg-[#EAF2FF] text-5xl">
              🧑‍🎓
            </div>
            <button
              onClick={() => {
                setEditing(!editing)
                setSaved(false)
              }}
              className="rounded-xl border border-[#D8E5F7] px-4 py-2.5 font-bold text-[#2465DE] hover:bg-[#EAF2FF]"
            >
              {editing ? 'Hủy chỉnh sửa' : '✏️ Chỉnh sửa hồ sơ'}
            </button>
          </div>

          <h2 className="mt-4 text-2xl font-black text-[#193456]">{name}</h2>
          <p className="mt-1 text-[#5A7192]">Học sinh · Lớp {grade}</p>

          {saved && (
            <p className="mt-3 rounded-xl bg-[#E7F5ED] p-3 font-semibold text-[#24734B]">
              Thông tin đã được cập nhật trong phiên hiện tại.
            </p>
          )}

          <div className="mt-7 grid grid-cols-1 gap-5 sm:grid-cols-2">
            <label className="block">
              <span className="mb-2 block text-sm font-bold text-[#5A7192]">Họ và tên</span>
              <input
                value={name}
                disabled={!editing}
                onChange={(e) => setName(e.target.value)}
                className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 text-[#193456] outline-none focus:border-[#2465DE] disabled:bg-[#F7F9FD]"
              />
            </label>

            <label className="block">
              <span className="mb-2 block text-sm font-bold text-[#5A7192]">Lớp</span>
              <select
                value={grade}
                disabled={!editing}
                onChange={(e) => setGrade(e.target.value)}
                className="w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 text-[#193456] outline-none focus:border-[#2465DE] disabled:bg-[#F7F9FD]"
              >
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={n}>Lớp {n}</option>
                ))}
              </select>
            </label>

            <label className="block sm:col-span-2">
              <span className="mb-2 block text-sm font-bold text-[#5A7192]">Trường học</span>
              <input
                value={school}
                disabled={!editing}
                onChange={(e) => setSchool(e.target.value)}
                className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 text-[#193456] outline-none focus:border-[#2465DE] disabled:bg-[#F7F9FD]"
              />
            </label>
          </div>

          {editing && (
            <button
              onClick={saveProfile}
              className="mt-5 rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white hover:bg-blue-700"
            >
              Lưu thay đổi
            </button>
          )}
        </div>
      </section>

      <section>
        <h2 className="mb-4 text-xl font-black text-[#193456]">Thành tích của em</h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          {[
            { icon: '⭐', title: 'Ngôi sao', value: '49', color: 'bg-[#FFF5DC]' },
            { icon: '📚', title: 'Bài đã học', value: '16', color: 'bg-[#EAF2FF]' },
            { icon: '🏆', title: 'Huy hiệu', value: '4', color: 'bg-[#F0ECFC]' },
          ].map((item) => (
            <article key={item.title} className="flex items-center gap-4 rounded-2xl border border-[#D8E5F7] bg-white p-5">
              <div className={`flex h-14 w-14 items-center justify-center rounded-2xl text-3xl ${item.color}`}>
                {item.icon}
              </div>
              <div>
                <p className="text-sm font-bold text-[#5A7192]">{item.title}</p>
                <p className="mt-1 text-2xl font-black text-[#193456]">{item.value}</p>
              </div>
            </article>
          ))}
        </div>
      </section>
    </main>
  )
}