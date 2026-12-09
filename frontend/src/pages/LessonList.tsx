import { useEffect, useMemo, useState } from 'react'
import { Link, Navigate, useParams, useSearchParams } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { isSupportedGrade } from '../lib/grades'
import { chooseGrade } from '../lib/profileSync'
import { paths } from '../lib/routes'
import { groupTopics, TOPIC_THEMES, useGradeLessons } from '../lib/useGradeLessons'

export default function LessonList() {
  const { grade: gradeParam } = useParams<{ grade: string }>()
  const [searchParams, setSearchParams] = useSearchParams()
  const { student, accountName } = useAuth()
  const valid = isSupportedGrade(gradeParam)
  const grade = Number(gradeParam)
  const [search, setSearch] = useState('')
  const { lessons, seriesList, loading, error, retry } = useGradeLessons(grade, valid)

  // Mở một lớp cũng là chọn lớp đó: lần sau "Bài học của em" đưa thẳng về đây.
  useEffect(() => {
    if (valid) chooseGrade(student?.id, accountName, gradeParam)
  }, [gradeParam, student?.id, accountName, valid])

  const requestedSeries = searchParams.get('series')
  const series = seriesList.find((item) => item.code === requestedSeries)?.code ?? seriesList[0]?.code

  const topics = useMemo(() => {
    const keyword = search.trim().toLocaleLowerCase('vi')
    return groupTopics(lessons.filter((lesson) => lesson.series_code === series)).filter((topic) => !keyword
      || topic.title.toLocaleLowerCase('vi').includes(keyword)
      || topic.lessons.some((lesson) => lesson.title.toLocaleLowerCase('vi').includes(keyword)))
  }, [lessons, series, search])

  if (!valid) return <Navigate to={paths.home} replace />

  return (
    <div className="w-full px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      <section className="flex min-h-[130px] items-center justify-between gap-4 rounded-[26px] bg-[#EAF2FF] px-5 py-5 sm:px-7">
        <div>
          <p className="mb-2 text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">
            Tin học lớp {grade}
          </p>
          <h1 className="text-2xl font-black leading-tight tracking-tight text-[#193456] sm:text-[32px]">
            Hôm nay em muốn học gì?
          </h1>
          <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-xl">
            Tí Bot sẽ cùng em học từng bước nhé!
          </p>
        </div>
        <div className="hidden shrink-0 items-center gap-4 md:flex">
          <div className="rounded-2xl bg-white px-4 py-3 text-[17px] font-extrabold leading-7 text-[#2465DE]">
            Học điều mới,
            <br />
            khám phá mỗi ngày!
          </div>
          <div className="flex h-[88px] w-[88px] items-center justify-center rounded-3xl bg-white text-5xl">🤖</div>
        </div>
      </section>

      <section className="mt-7">
        <div className="mb-5 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-[25px] font-black tracking-tight text-[#193456] sm:text-[28px]">Các chủ đề của em</h2>
            <p className="mt-1 font-semibold text-[#5A7192]">Mỗi chủ đề có những bài học thú vị đang chờ em.</p>
          </div>
          <div className="flex flex-col gap-3 sm:flex-row">
            {seriesList.length > 1 && (
              <div role="tablist" aria-label="Bộ sách" className="flex rounded-xl border border-[#D8E5F7] bg-white p-1">
                {seriesList.map((item) => (
                  <button
                    key={item.code}
                    type="button"
                    role="tab"
                    aria-selected={item.code === series}
                    onClick={() => setSearchParams({ series: item.code }, { replace: true })}
                    className={`rounded-lg px-3 py-2 text-sm font-extrabold transition ${item.code === series ? 'bg-[#2465DE] text-white' : 'text-[#5A7192] hover:bg-[#EAF2FF]'}`}
                  >
                    {item.name}
                  </button>
                ))}
              </div>
            )}
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Tìm chủ đề hoặc bài học..."
              aria-label="Tìm chủ đề hoặc bài học"
              className="w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 font-medium text-[#193456] outline-none transition placeholder:text-[#91A3BD] focus:border-[#2465DE] focus:ring-2 focus:ring-[#2465DE]/20 sm:w-[280px]"
            />
          </div>
        </div>

        {loading && (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3" aria-busy="true" aria-label="Đang tải chủ đề">
            {Array.from({ length: 3 }, (_, i) => <div key={i} className="h-[190px] animate-pulse rounded-[24px] bg-white" />)}
          </div>
        )}

        {error && (
          <div role="alert" className="rounded-2xl bg-red-50 p-5 text-sm font-semibold text-red-800">
            {error}
            <button type="button" onClick={retry} className="ml-3 underline">Thử lại</button>
          </div>
        )}

        {!loading && !error && lessons.length === 0 && (
          <div className="rounded-2xl border border-dashed border-[#D8E5F7] bg-white px-5 py-12 text-center">
            <div className="text-4xl" aria-hidden="true">📚</div>
            <p className="mt-3 font-bold text-[#193456]">Lớp {grade} chưa có bài học trên hệ thống.</p>
            <p className="mt-1 text-sm text-[#5A7192]">Em hãy chọn lớp khác hoặc quay lại sau nhé.</p>
          </div>
        )}

        {!loading && lessons.length > 0 && topics.length === 0 && (
          <div className="rounded-2xl border border-dashed border-[#D8E5F7] bg-white px-5 py-12 text-center">
            <div className="text-4xl" aria-hidden="true">🔎</div>
            <p className="mt-3 font-bold text-[#193456]">Không tìm thấy chủ đề hoặc bài học phù hợp.</p>
            <button type="button" onClick={() => setSearch('')} className="mt-3 rounded-lg px-3 py-2 font-bold text-[#2465DE] transition hover:bg-[#EAF2FF]">
              Xóa từ khóa tìm kiếm
            </button>
          </div>
        )}

        {topics.length > 0 && (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {topics.map((topic, index) => {
              const look = TOPIC_THEMES[index % TOPIC_THEMES.length]
              return (
                <article
                  key={`${topic.seriesCode}:${topic.code}`}
                  className="flex flex-col rounded-[24px] border border-[#D8E5F7] bg-white p-5 shadow-[0_5px_15px_rgba(30,65,115,0.05)] sm:p-6"
                >
                  <div className="flex flex-1 items-center gap-5">
                    <div className={`flex h-24 w-24 shrink-0 items-center justify-center rounded-3xl text-5xl ${look.theme}`} aria-hidden="true">
                      {look.icon}
                    </div>
                    <div className="min-w-0">
                      <h3 className="text-2xl font-black leading-tight text-[#193456]">{topic.title}</h3>
                      <p className="mt-2 text-sm font-extrabold text-[#5A7192]">{topic.lessons.length} bài học</p>
                    </div>
                  </div>
                  <Link
                    to={paths.topic(grade, topic.code, seriesList.length > 1 ? topic.seriesCode : null)}
                    className="mt-5 block rounded-xl bg-[#2465DE] px-5 py-3 text-center font-extrabold text-white transition hover:bg-[#1954C5] focus:outline-none focus:ring-2 focus:ring-[#2465DE] focus:ring-offset-2"
                  >
                    Xem các bài học trong chủ đề
                  </Link>
                </article>
              )
            })}
          </div>
        )}
      </section>

      <footer className="mt-7 flex items-center justify-center gap-2.5 text-center text-sm font-bold text-[#5A7192] sm:text-base">
        <span aria-hidden="true">💙</span>
        <span>Không cần vội. Tí Bot luôn ở đây để giúp em từng bước.</span>
      </footer>
    </div>
  )
}
