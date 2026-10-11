import { useNavigate } from 'react-router-dom'

const grades = [
  {
    id: 1,
    title: 'Lớp 1',
    description: 'Khám phá thế giới máy tính',
    icon: '🌱',
    color: 'bg-[#EAF2FF]',
    accent: 'text-[#2465DE]',
  },
  {
    id: 2,
    title: 'Lớp 2',
    description: 'Học hỏi thêm điều mới',
    icon: '📘',
    color: 'bg-[#F0ECFC]',
    accent: 'text-[#6352B8]',
  },
  {
    id: 3,
    title: 'Lớp 3',
    description: 'Rèn luyện kỹ năng tin học',
    icon: '💻',
    color: 'bg-[#FFF5DC]',
    accent: 'text-[#B56A00]',
  },
  {
    id: 4,
    title: 'Lớp 4',
    description: 'Tư duy và sáng tạo',
    icon: '🚀',
    color: 'bg-[#E7F5ED]',
    accent: 'text-[#218257]',
  },
  {
    id: 5,
    title: 'Lớp 5',
    description: 'Sẵn sàng chinh phục thử thách',
    icon: '🏆',
    color: 'bg-[#FDECF0]',
    accent: 'text-[#C23D68]',
  },
]

function RobotMascot() {
  return (
    <svg
      viewBox="0 0 100 100"
      className="h-[88px] w-[88px] shrink-0"
      fill="none"
      role="img"
      aria-label="Tí Bot"
    >
      <circle cx="50" cy="9" r="7" fill="#FFC957" />

      <path
        d="M50 16v6"
        stroke="#83C9FF"
        strokeWidth="4"
        strokeLinecap="round"
      />

      <rect
        x="5"
        y="38"
        width="15"
        height="27"
        rx="7"
        fill="#83C9FF"
      />

      <rect
        x="80"
        y="38"
        width="15"
        height="27"
        rx="7"
        fill="#83C9FF"
      />

      <rect
        x="16"
        y="22"
        width="68"
        height="60"
        rx="20"
        fill="#2465DE"
      />

      <rect
        x="22"
        y="28"
        width="56"
        height="47"
        rx="15"
        fill="white"
      />

      <rect
        x="26"
        y="32"
        width="48"
        height="39"
        rx="12"
        fill="#2465DE"
      />

      <circle cx="41" cy="49" r="4" fill="white" />
      <circle cx="59" cy="49" r="4" fill="white" />

      <path
        d="M38 60c6 6 18 6 24 0"
        stroke="white"
        strokeWidth="3"
        strokeLinecap="round"
      />

      <rect
        x="30"
        y="80"
        width="40"
        height="8"
        rx="4"
        fill="#83C9FF"
      />

      <circle cx="50" cy="92" r="5" fill="#FFC957" />
    </svg>
  )
}

export default function Home() {
  const navigate = useNavigate()

  return (
    <div className="w-full px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      {/* Lời chào */}
      <section className="flex min-h-[130px] items-center justify-between gap-4 rounded-[26px] bg-[#EAF2FF] px-5 py-5 sm:px-7">
        <div>
          <p className="mb-2 text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">
            GenAI Tutor · Tin học tiểu học
          </p>

          <h1 className="text-2xl font-black leading-tight tracking-tight text-[#193456] sm:text-[32px]">
            Chào Minh! Em học lớp mấy?
          </h1>

          <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-xl">
            Chọn lớp để cùng Tí Bot khám phá nhé!
          </p>
        </div>

        <div className="hidden items-center gap-4 md:flex">
          <div className="rounded-2xl bg-white px-4 py-3 text-[17px] font-extrabold leading-7 text-[#2465DE]">
            Mỗi bước nhỏ,
            <br />
            một khám phá mới!
          </div>

          <RobotMascot />
        </div>
      </section>

      {/* Danh sách lớp */}
      <section className="mt-7">
        <div className="mb-5">
          <h2 className="text-[25px] font-black tracking-tight text-[#193456] sm:text-[28px]">
            Chọn lớp học
          </h2>

          <p className="mt-1 font-semibold text-[#5A7192]">
            Mỗi lớp có những chủ đề thú vị đang chờ em.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {grades.map((grade) => (
            <button
              key={grade.id}
              type="button"
              onClick={() => navigate(`/lessons/${grade.id}`)}
              className="group flex min-h-[190px] items-center gap-5 rounded-[24px] border border-[#D8E5F7] bg-white p-5 text-left shadow-[0_5px_15px_rgba(30,65,115,0.05)] transition duration-200 hover:-translate-y-1 hover:border-[#2465DE] hover:shadow-md focus:outline-none focus:ring-2 focus:ring-[#2465DE] focus:ring-offset-2 sm:p-6"
            >
              <div
                className={`flex h-24 w-24 shrink-0 items-center justify-center rounded-3xl text-5xl ${grade.color}`}
              >
                {grade.icon}
              </div>

              <div className="min-w-0 flex-1">
                <h3 className="text-2xl font-black text-[#193456]">
                  {grade.title}
                </h3>

                <p className="mt-2 text-sm font-semibold leading-6 text-[#5A7192] sm:text-base">
                  {grade.description}
                </p>

                <span
                  className={`mt-4 inline-flex items-center gap-2 text-sm font-extrabold ${grade.accent}`}
                >
                  Xem chủ đề
                  <span
                    aria-hidden="true"
                    className="transition-transform group-hover:translate-x-1"
                  >
                    →
                  </span>
                </span>
              </div>
            </button>
          ))}
        </div>
      </section>

      {/* Lời nhắn cuối trang */}
      <footer className="mt-7 flex items-center justify-center gap-2.5 text-center text-sm font-bold text-[#5A7192] sm:text-base">
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className="h-6 w-6 shrink-0 text-[#2465DE]"
          aria-hidden="true"
        >
          <path
            d="M20.8 4.8a5.4 5.4 0 0 0-7.6 0L12 6l-1.2-1.2a5.4 5.4 0 0 0-7.6 7.6l1.2 1.2L12 21l7.6-7.4 1.2-1.2a5.4 5.4 0 0 0 0-7.6Z"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinejoin="round"
          />
        </svg>

        <span>
          Không cần vội. Tí Bot luôn ở đây để giúp em từng bước.
        </span>
      </footer>
    </div>
  )
}