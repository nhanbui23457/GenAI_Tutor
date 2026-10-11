import { useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

type Topic = {
  id: string
  title: string
  description: string
  icon: string
  theme: string
  lessonCount: number
  route?: string
}

const topicsByGrade: Record<number, Topic[]> = {
  1: [
    {
      id: 'computer-parts',
      title: 'Các bộ phận của máy tính',
      description: 'Nhận biết màn hình, thân máy, chuột và bàn phím.',
      icon: '🖥️',
      theme: 'bg-[#EAF2FF]',
      lessonCount: 3,
      route: '/lessons/computer-parts',
    },
    {
      id: 'information',
      title: 'Thông tin và dữ liệu',
      description: 'Làm quen với thông tin qua hình ảnh, âm thanh và chữ viết.',
      icon: '🧩',
      theme: 'bg-[#F0ECFC]',
      lessonCount: 3,
    },
    {
      id: 'mouse-keyboard',
      title: 'Làm quen chuột và bàn phím',
      description: 'Tìm hiểu các thao tác cơ bản với chuột và bàn phím.',
      icon: '⌨️',
      theme: 'bg-[#FFF5DC]',
      lessonCount: 4,
    },
    {
      id: 'safety',
      title: 'An toàn khi sử dụng máy tính',
      description: 'Học cách sử dụng máy tính an toàn và đúng cách.',
      icon: '🛡️',
      theme: 'bg-[#E7F5ED]',
      lessonCount: 2,
    },
  ],
  2: [
    {
      id: 'computer-use',
      title: 'Sử dụng máy tính',
      description: 'Luyện tập các thao tác sử dụng máy tính.',
      icon: '💻',
      theme: 'bg-[#EAF2FF]',
      lessonCount: 3,
    },
    {
      id: 'typing',
      title: 'Tập gõ bàn phím',
      description: 'Làm quen cách gõ và nhập văn bản.',
      icon: '⌨️',
      theme: 'bg-[#FFF5DC]',
      lessonCount: 4,
    },
    {
      id: 'digital-information',
      title: 'Thông tin quanh em',
      description: 'Nhận biết thông tin trong học tập và cuộc sống.',
      icon: '🧩',
      theme: 'bg-[#F0ECFC]',
      lessonCount: 3,
    },
  ],
  3: [
    {
      id: 'files-folders',
      title: 'Thư mục và tệp',
      description: 'Nhận biết và quản lý tệp, thư mục.',
      icon: '📁',
      theme: 'bg-[#FFF5DC]',
      lessonCount: 4,
    },
    {
      id: 'internet',
      title: 'Khám phá Internet',
      description: 'Tìm hiểu Internet và cách tìm kiếm thông tin.',
      icon: '🌐',
      theme: 'bg-[#EAF2FF]',
      lessonCount: 3,
    },
    {
      id: 'text-editing',
      title: 'Soạn thảo văn bản',
      description: 'Làm quen với việc tạo và chỉnh sửa văn bản.',
      icon: '📝',
      theme: 'bg-[#F0ECFC]',
      lessonCount: 4,
    },
    {
      id: 'digital-safety',
      title: 'An toàn trên môi trường số',
      description: 'Học cách bảo vệ thông tin khi trực tuyến.',
      icon: '🛡️',
      theme: 'bg-[#E7F5ED]',
      lessonCount: 3,
    },
  ],
  4: [
    {
      id: 'presentation',
      title: 'Tạo bài trình chiếu',
      description: 'Sắp xếp nội dung và hình ảnh trong bài trình chiếu.',
      icon: '📊',
      theme: 'bg-[#F0ECFC]',
      lessonCount: 4,
    },
    {
      id: 'documents',
      title: 'Soạn thảo văn bản',
      description: 'Định dạng văn bản rõ ràng, dễ đọc.',
      icon: '📝',
      theme: 'bg-[#EAF2FF]',
      lessonCount: 4,
    },
    {
      id: 'search-information',
      title: 'Tìm kiếm thông tin',
      description: 'Tìm thông tin phục vụ học tập.',
      icon: '🔎',
      theme: 'bg-[#FFF5DC]',
      lessonCount: 3,
    },
  ],
  5: [
    {
      id: 'algorithm',
      title: 'Làm quen với lập trình',
      description: 'Tìm hiểu trình tự và cách giải quyết vấn đề.',
      icon: '🧑‍💻',
      theme: 'bg-[#F0ECFC]',
      lessonCount: 5,
    },
    {
      id: 'digital-project',
      title: 'Tạo sản phẩm số',
      description: 'Kết hợp văn bản và hình ảnh để trình bày ý tưởng.',
      icon: '🎨',
      theme: 'bg-[#EAF2FF]',
      lessonCount: 4,
    },
    {
      id: 'online-safety',
      title: 'Văn hóa và an toàn số',
      description: 'Sử dụng công nghệ an toàn và có trách nhiệm.',
      icon: '🛡️',
      theme: 'bg-[#E7F5ED]',
      lessonCount: 3,
    },
  ],
}

export default function LessonList() {
  const navigate = useNavigate()
  const { grade: gradeParam } = useParams<{ grade: string }>()

  const grade = Number(gradeParam)
  const [search, setSearch] = useState('')

  const topics = topicsByGrade[grade]

  const filteredTopics = useMemo(() => {
    if (!topics) return []

    const keyword = search.trim().toLocaleLowerCase('vi')

    return topics.filter((topic) =>
      topic.title.toLocaleLowerCase('vi').includes(keyword),
    )
  }, [topics, search])

  if (!Number.isInteger(grade) || grade < 1 || grade > 5 || !topics) {
    return (
      <div className="w-full px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
        <section className="rounded-[26px] border border-[#D8E5F7] bg-white px-5 py-8 text-center sm:px-7">
          <div className="text-5xl">📚</div>

          <h1 className="mt-4 text-2xl font-black text-[#193456] sm:text-[32px]">
            Không tìm thấy lớp học
          </h1>

          <p className="mt-2 text-base font-semibold text-[#5A7192]">
            Vui lòng chọn lớp từ lớp 1 đến lớp 5.
          </p>

          <button
            type="button"
            onClick={() => navigate('/')}
            className="mt-5 rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white transition hover:bg-blue-700"
          >
            Quay lại chọn lớp
          </button>
        </section>
      </div>
    )
  }

  return (
    <div className="w-full px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      {/* Quay lại chọn lớp */}
      <button
        type="button"
        onClick={() => navigate('/')}
        className="mb-5 inline-flex items-center gap-2 rounded-xl px-3 py-2 font-bold text-[#2465DE] transition hover:bg-[#EAF2FF]"
      >
        <span aria-hidden="true">←</span>
        Chọn lớp khác
      </button>

      {/* Lời chào và tiêu đề */}
      <section className="flex min-h-[130px] items-center justify-between gap-4 rounded-[26px] bg-[#EAF2FF] px-5 py-5 sm:px-7">
        <div>
          <p className="mb-2 text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">
            GenAI Tutor · Tin học tiểu học
          </p>

          <h1 className="text-2xl font-black leading-tight tracking-tight text-[#193456] sm:text-[32px]">
            Chủ đề Tin học lớp {grade}
          </h1>

          <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-xl">
            Cùng Tí Bot khám phá các bài học nhé!
          </p>
        </div>

        <div className="hidden shrink-0 items-center gap-4 md:flex">
          <div className="rounded-2xl bg-white px-4 py-3 text-[17px] font-extrabold leading-7 text-[#2465DE]">
            Học điều mới,
            <br />
            khám phá mỗi ngày!
          </div>

          <div className="flex h-[88px] w-[88px] items-center justify-center rounded-3xl bg-white text-5xl">
            🤖
          </div>
        </div>
      </section>

      {/* Danh sách chủ đề */}
      <section className="mt-7">
        <div className="mb-5 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="text-[25px] font-black tracking-tight text-[#193456] sm:text-[28px]">
              Các chủ đề của em
            </h2>

            <p className="mt-1 font-semibold text-[#5A7192]">
              Mỗi chủ đề có những bài học thú vị đang chờ em.
            </p>
          </div>

          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Tìm chủ đề..."
            aria-label="Tìm chủ đề"
            className="w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 font-medium text-[#193456] outline-none transition placeholder:text-[#91A3BD] focus:border-[#2465DE] focus:ring-2 focus:ring-[#2465DE]/20 sm:w-[300px]"
          />
        </div>

        {filteredTopics.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#D8E5F7] bg-white px-5 py-12 text-center">
            <div className="text-4xl">🔎</div>

            <p className="mt-3 font-bold text-[#193456]">
              Không tìm thấy chủ đề phù hợp.
            </p>

            <button
              type="button"
              onClick={() => setSearch('')}
              className="mt-3 rounded-lg px-3 py-2 font-bold text-[#2465DE] transition hover:bg-[#EAF2FF]"
            >
              Xóa từ khóa tìm kiếm
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {filteredTopics.map((topic) => (
              <button
                key={topic.id}
                type="button"
                onClick={() => {
                  if (topic.route) {
                    navigate(topic.route)
                  } else {
                    navigate(`/lessons/${grade}/topics/${topic.id}`)
                  }
                }}
                className="group flex min-h-[190px] items-center gap-5 rounded-[24px] border border-[#D8E5F7] bg-white p-5 text-left shadow-[0_5px_15px_rgba(30,65,115,0.05)] transition duration-200 hover:-translate-y-1 hover:border-[#2465DE] hover:shadow-md focus:outline-none focus:ring-2 focus:ring-[#2465DE] focus:ring-offset-2 sm:p-6"
              >
                <div
                  className={`flex h-24 w-24 shrink-0 items-center justify-center rounded-3xl text-5xl ${topic.theme}`}
                >
                  {topic.icon}
                </div>

                <div className="min-w-0 flex-1">
                  <h3 className="text-2xl font-black leading-tight text-[#193456]">
                    {topic.title}
                  </h3>

                  <p className="mt-2 text-sm font-semibold leading-6 text-[#5A7192] sm:text-base">
                    {topic.description}
                  </p>

                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-extrabold text-[#5A7192]">
                      {topic.lessonCount} bài học
                    </span>

                    <span className="inline-flex items-center gap-2 text-sm font-extrabold text-[#2465DE]">
                      Khám phá
                      <span
                        aria-hidden="true"
                        className="transition-transform group-hover:translate-x-1"
                      >
                        →
                      </span>
                    </span>
                  </div>
                </div>
              </button>
            ))}
          </div>
        )}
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