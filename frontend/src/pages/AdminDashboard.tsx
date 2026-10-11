import { useNavigate } from 'react-router-dom'

const managementItems = [
  {
    title: 'Quản lý bài học',
    description:
      'Tạo mới, chỉnh sửa và quản lý nội dung bài học cho học sinh.',
    path: '/admin/lessons',
    icon: '📚',
    color: 'bg-blue-50',
    iconColor: 'text-blue-600',
    buttonColor: 'bg-blue-600 hover:bg-blue-700',
    label: 'Quản lý bài học',
  },
  {
    title: 'Quản lý câu hỏi',
    description:
      'Quản lý ngân hàng câu hỏi và nội dung bài tập của các bài học.',
    path: '/admin/questions',
    icon: '📝',
    color: 'bg-emerald-50',
    iconColor: 'text-emerald-600',
    buttonColor: 'bg-emerald-600 hover:bg-emerald-700',
    label: 'Quản lý câu hỏi',
  },
  {
    title: 'Quản lý học sinh',
    description:
      'Xem danh sách học sinh và quản lý thông tin tài khoản.',
    path: '/students',
    icon: '👩‍🎓',
    color: 'bg-purple-50',
    iconColor: 'text-purple-600',
    buttonColor: 'bg-purple-600 hover:bg-purple-700',
    label: 'Quản lý học sinh',
  },
]

function AdminDashboard() {
  const navigate = useNavigate()

  return (
    <div className="min-h-screen bg-[#F3F7FE] px-4 py-8 sm:px-7 lg:px-10">
      <div className="mx-auto max-w-7xl">
        {/* Header */}
        <header className="mb-10">
          <div className="mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-600 text-3xl shadow-lg shadow-blue-200">
            🛠️
          </div>

          <p className="mb-2 text-sm font-extrabold uppercase tracking-widest text-blue-600">
            GENAI TUTOR
          </p>

          <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">
            Khu vực quản lý
          </h1>

          <p className="mt-3 max-w-2xl text-base leading-7 text-[#5A7192]">
            Xin chào, thầy cô! Hãy chọn chức năng quản lý bên dưới
            để bắt đầu công việc của mình.
          </p>
        </header>

        {/* Section title */}
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-extrabold text-[#193456]">
              Chức năng quản lý
            </h2>
            <p className="mt-1 text-sm text-[#5A7192]">
              Truy cập nhanh đến các khu vực quản trị.
            </p>
          </div>

          <span className="rounded-full border border-[#D8E5F7] bg-white px-4 py-2 text-sm font-bold text-[#5A7192]">
            3 chức năng
          </span>
        </div>

        {/* Three management cards */}
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
          {managementItems.map((item) => (
            <div
              key={item.path}
              className="group flex flex-col rounded-3xl border border-[#D8E5F7] bg-white p-6 shadow-sm transition duration-300 hover:-translate-y-1 hover:shadow-xl hover:shadow-blue-100/60 sm:p-7"
            >
              <div
                className={`flex h-16 w-16 items-center justify-center rounded-2xl ${item.color} text-3xl`}
              >
                {item.icon}
              </div>

              <h3 className="mt-6 text-xl font-black text-[#193456]">
                {item.title}
              </h3>

              <p className="mt-3 min-h-[72px] text-sm leading-6 text-[#5A7192]">
                {item.description}
              </p>

              <div className="my-6 h-px bg-[#EAF0FA]" />

              <button
                type="button"
                onClick={() => navigate(item.path)}
                className={`flex w-full items-center justify-center gap-2 rounded-xl px-5 py-3.5 font-extrabold text-white transition ${item.buttonColor}`}
              >
                {item.label}
                <span
                  className="text-lg transition-transform group-hover:translate-x-1"
                  aria-hidden="true"
                >
                  →
                </span>
              </button>
            </div>
          ))}
        </div>

        {/* Footer note */}
        <div className="mt-8 flex items-start gap-3 rounded-2xl border border-blue-100 bg-blue-50/80 p-5">
          <span className="text-xl" aria-hidden="true">
            💡
          </span>
          <div>
            <p className="font-extrabold text-[#193456]">
              Gợi ý sử dụng
            </p>
            <p className="mt-1 text-sm leading-6 text-[#5A7192]">
              Thầy cô có thể quản lý bài học, cập nhật câu hỏi và
              theo dõi thông tin học sinh tại các khu vực tương ứng.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

export default AdminDashboard