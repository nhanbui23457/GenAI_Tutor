import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import type { LearningSession } from '../lib/api'
import { useSavedGrade } from '../lib/useSavedGrade'
import { paths } from '../lib/routes'
import { practiceFinished, useProgressDashboard, type DayActivity, type ProgressSummary } from '../lib/progress'

const card = 'rounded-3xl border border-[#D8E5F7] bg-white p-5 sm:p-7'

// Đã kiểm tra bằng validator của dataviz (CVD, chroma, độ sáng); số liệu luôn hiển thị kèm chữ.
const PRACTICE_COLORS = { practiceCorrect: '#2465DE', revealed: '#D98E04', workbookCorrect: '#22A06B', workbookIncorrect: '#E5534B', needsReview: '#8DA0BC' }

const MODE_INFO: Record<string, { label: string; icon: string; badge: string }> = {
  lesson: { label: 'Học bài', icon: '📘', badge: 'bg-[#EAF2FF] text-[#2465DE]' },
  practice: { label: 'Luyện tập', icon: '✏️', badge: 'bg-[#FFF5DC] text-[#9A6B00]' },
  free_chat: { label: 'Hỏi gia sư AI', icon: '💬', badge: 'bg-[#F0ECFC] text-[#6B4FC8]' },
}

const dateFormat = new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit' })
const weekdayFormat = new Intl.DateTimeFormat('vi-VN', { weekday: 'long', day: '2-digit', month: '2-digit' })

function relativeDay(value: string) {
  const date = new Date(value)
  const today = new Date()
  const diff = Math.round((new Date(today.getFullYear(), today.getMonth(), today.getDate()).getTime()
    - new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime()) / 86400000)
  if (diff === 0) return `Hôm nay, ${date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}`
  if (diff === 1) return 'Hôm qua'
  if (diff < 7) return `${diff} ngày trước`
  return dateFormat.format(date)
}

function sessionLink(session: LearningSession) {
  const lessonId = session.current_lesson_id
  if (session.mode === 'lesson' && lessonId) return paths.lesson(lessonId, session.id)
  if (session.mode === 'practice' && lessonId) {
    return session.status === 'active' ? paths.practicePlay(lessonId, session.id) : paths.practiceResult(lessonId, session.id)
  }
  return session.mode === 'free_chat' ? paths.aiTutorSession(session.id) : paths.aiTutor
}

function StatTile({ label, value, unit, hint, icon, tone }: { label: string; value: string | number; unit: string; hint: string; icon: string; tone: string }) {
  return (
    <article className={`flex min-w-0 flex-col items-center rounded-3xl p-4 text-center lg:p-5 ${tone}`} aria-label={`${label}: ${value} ${unit}. ${hint}`}>
      <div className="flex max-w-full items-center justify-center gap-3">
        <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-white text-2xl shadow-[0_2px_6px_rgba(30,65,115,0.08)]" aria-hidden="true">{icon}</span>
        <p className="min-w-0 truncate text-[26px] font-black leading-none text-[#193456]">
          {value}{unit.startsWith('/') ? '' : ' '}{unit}
        </p>
      </div>
      <p className="mt-3 text-sm font-extrabold leading-snug text-[#193456]">{hint}</p>
    </article>
  )
}

function ActivityChart({ days }: { days: DayActivity[] }) {
  const [hovered, setHovered] = useState<number | null>(null)
  const max = Math.max(1, ...days.map((d) => d.count))
  const active = hovered === null ? null : days[hovered]

  return (
    <div>
      <div className="relative mt-6 h-44">
        {[0.5, 1].map((ratio) => (
          <div key={ratio} className="absolute inset-x-0 border-t border-dashed border-[#E7EEF8]" style={{ bottom: `${ratio * 100}%` }}>
            <span className="absolute -top-2.5 right-0 bg-white pl-1 text-xs text-[#8DA0BC]">{Math.round(max * ratio)}</span>
          </div>
        ))}
        <div className="absolute inset-0 right-6 flex items-end gap-1.5 border-b border-[#D8E5F7] sm:gap-2" onMouseLeave={() => setHovered(null)}>
          {days.map((day, index) => (
            <button
              key={day.key}
              type="button"
              onMouseEnter={() => setHovered(index)}
              onFocus={() => setHovered(index)}
              onBlur={() => setHovered(null)}
              aria-label={`${weekdayFormat.format(day.date)}: ${day.count} phiên học`}
              className="group flex h-full flex-1 items-end justify-center focus:outline-none"
            >
              <span
                className={`block w-full max-w-7 rounded-t-[4px] transition ${day.count ? 'bg-[#2465DE]' : 'bg-[#E7EEF8]'} ${hovered === index ? 'opacity-100' : hovered === null ? 'opacity-100' : 'opacity-50'} group-focus-visible:ring-2 group-focus-visible:ring-[#2465DE] group-focus-visible:ring-offset-2`}
                style={{ height: day.count ? `${(day.count / max) * 100}%` : '3px' }}
              />
            </button>
          ))}
          {active && hovered !== null && (
            <div
              role="status"
              className={`pointer-events-none absolute top-0 z-10 -translate-y-full whitespace-nowrap rounded-xl bg-[#193456] px-3 py-2 text-xs text-white shadow-lg ${hovered < 2 ? '' : hovered > days.length - 3 ? '-translate-x-full' : '-translate-x-1/2'}`}
              style={{ left: `${((hovered < 2 ? hovered : hovered > days.length - 3 ? hovered + 1 : hovered + 0.5) / days.length) * 100}%` }}
            >
              <p className="font-semibold capitalize">{weekdayFormat.format(active.date)}</p>
              <p className="mt-0.5 text-[#C9D8F0]">{active.count} phiên học</p>
            </div>
          )}
        </div>
      </div>
      <div className="mr-6 mt-2 flex justify-between text-xs font-semibold text-[#8DA0BC]">
        <span>{dateFormat.format(days[0].date)}</span>
        <span>{dateFormat.format(days[Math.floor(days.length / 2)].date)}</span>
        <span>Hôm nay</span>
      </div>
      <table className="sr-only">
        <caption>Số phiên học mỗi ngày trong {days.length} ngày gần đây</caption>
        <thead><tr><th>Ngày</th><th>Số phiên</th></tr></thead>
        <tbody>{days.map((d) => <tr key={d.key}><td>{dateFormat.format(d.date)}</td><td>{d.count}</td></tr>)}</tbody>
      </table>
    </div>
  )
}

function PracticeBreakdown({ summary }: { summary: ProgressSummary }) {
  const { practice, workbook } = summary
  const rows = [
    { key: 'practiceCorrect', label: 'Luyện tập: làm đúng', value: practice.correct },
    { key: 'revealed', label: 'Luyện tập: xem đáp án', value: practice.revealed },
    { key: 'workbookCorrect', label: 'Vở bài tập: làm đúng', value: workbook.correct },
    { key: 'workbookIncorrect', label: 'Vở bài tập: còn sai', value: workbook.incorrect },
    { key: 'needsReview', label: 'Vở bài tập: chờ thầy cô xem', value: workbook.needsReview },
  ] as const
  const total = rows.reduce((sum, row) => sum + row.value, 0)

  if (!total) {
    return (
      <div className="mt-6 rounded-2xl bg-[#F5F8FF] p-5 text-center">
        <p className="text-3xl" aria-hidden="true">🎯</p>
        <p className="mt-2 font-bold text-[#193456]">Chưa có câu luyện tập nào</p>
        <p className="mt-1 text-sm text-[#5A7192]">Học xong một bài rồi làm luyện tập hoặc vở bài tập để bắt đầu nhé!</p>
      </div>
    )
  }

  return (
    <div className="mt-5">
      {summary.correctRate !== null && (
        <div className="flex items-end gap-2">
          <span className="text-4xl font-black text-[#193456]">{summary.correctRate}%</span>
          <span className="pb-1.5 text-sm font-semibold text-[#5A7192]">câu làm đúng</span>
        </div>
      )}
      <div className="mt-4 flex h-4 gap-[2px] overflow-hidden rounded-full" role="img" aria-label={rows.map((r) => `${r.label}: ${r.value} câu`).join(', ')}>
        {rows.filter((r) => r.value).map((r) => (
          <div key={r.key} title={`${r.label}: ${r.value} câu`} style={{ width: `${(r.value / total) * 100}%`, background: PRACTICE_COLORS[r.key] }} />
        ))}
      </div>
      <ul className="mt-5 space-y-3">
        {rows.filter((r) => r.value).map((r) => (
          <li key={r.key} className="flex items-center justify-between gap-3 text-sm">
            <span className="flex items-center gap-2.5 text-[#5A7192]">
              <span className="h-3 w-3 rounded-[4px]" style={{ background: PRACTICE_COLORS[r.key] }} aria-hidden="true" />
              {r.label}
            </span>
            <span className="font-bold text-[#193456]">{r.value} câu</span>
          </li>
        ))}
      </ul>
      <p className="mt-5 border-t border-[#E7EEF8] pt-4 text-sm text-[#5A7192]">
        Gồm <b className="text-[#193456]">{practice.sessions}</b> phiên luyện tập gần nhất và <b className="text-[#193456]">{workbook.answered}</b> câu vở bài tập đã làm.
      </p>
    </div>
  )
}

export default function LearningProgress() {
  const navigate = useNavigate()
  const { student } = useAuth()
  const savedGrade = useSavedGrade(student?.id)
  const grade = Number(savedGrade || 3)
  const { summary, loading, error, partial, reload } = useProgressDashboard(grade)
  const firstName = student?.name?.trim().split(/\s+/).pop()

  return (
    <main className="mx-auto w-full max-w-[1440px] space-y-6 px-4 py-7 sm:px-7 lg:px-10 xl:px-12">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">
          Tiến độ học tập{firstName ? ` của ${firstName}` : ''}
        </h1>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={reload}
            disabled={loading}
            className="rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 font-bold text-[#2465DE] hover:bg-[#EAF2FF] disabled:opacity-50"
          >
            {loading ? 'Đang tải…' : '↻ Làm mới'}
          </button>
          <button
            type="button"
            onClick={() => navigate(savedGrade ? paths.grade(savedGrade) : paths.home)}
            className="rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white hover:bg-[#1954C5]"
          >
            Tiếp tục học →
          </button>
        </div>
      </header>

      {error && (
        <div role="alert" className="rounded-2xl bg-red-50 p-4 text-sm font-semibold text-red-800">
          {error}
          <button type="button" onClick={reload} className="ml-3 underline">Thử lại</button>
        </div>
      )}
      {partial && !error && (
        <p role="status" className="rounded-2xl bg-amber-50 p-4 text-sm text-amber-800">
          Một phần dữ liệu (danh mục bài học hoặc kết quả luyện tập) chưa tải được, số liệu có thể chưa đầy đủ.
        </p>
      )}

      {loading && !summary && (
        <div className="h-[160px] animate-pulse rounded-3xl bg-white" aria-busy="true" aria-label="Đang tải tiến độ" />
      )}

      {summary && <>
        <section className="grid grid-cols-2 gap-4 md:grid-cols-4" aria-label="Thống kê tổng quan">
          <StatTile
            label="Bài đã học"
            value={summary.lessonsStudied}
            unit={summary.totalLessons ? `/${summary.totalLessons} bài` : "bài"}
            hint={`Đã học · ${summary.lessonsMastered} bài luyện xong`}
            icon="📚"
            tone="bg-[#EAF2FF]"
          />
          <StatTile
            label="Câu đã luyện"
            value={summary.questionsDone}
            unit="câu"
            hint={summary.correctRate === null ? 'Luyện tập + vở bài tập' : `Đã làm · ${summary.correctRate}% câu đúng`}
            icon="✏️"
            tone="bg-[#FFF5DC]"
          />
          <StatTile
            label="Chuỗi ngày học"
            value={summary.streak}
            unit="ngày"
            hint={summary.streak ? 'Học liên tiếp, giữ vững nhé!' : 'Chuỗi ngày học liên tiếp'}
            icon="🔥"
            tone="bg-[#FFECE5]"
          />
          <StatTile
            label="Phiên học"
            value={summary.totalSessions}
            unit="phiên"
            hint={`Phiên học · ${summary.activeDays}/${summary.days.length} ngày có học`}
            icon="⏱️"
            tone="bg-[#E7F5ED]"
          />
        </section>

        <section className="grid grid-cols-1 gap-5 xl:grid-cols-3">
          <article className={`${card} xl:col-span-2`}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-xl font-black text-[#193456]">Số phiên học mỗi ngày</h2>
              <span className="text-sm font-semibold text-[#5A7192]">{summary.days.length} ngày gần đây</span>
            </div>
            <ActivityChart days={summary.days} />
          </article>

          <article className={card}>
            <h2 className="text-xl font-black text-[#193456]">Kết quả luyện tập</h2>
            <PracticeBreakdown summary={summary} />
          </article>
        </section>

        <section className="grid grid-cols-1 gap-5 xl:grid-cols-2">
          <article className={card}>
            <h2 className="text-xl font-black text-[#193456]">Tiến độ theo chủ đề</h2>
            {summary.topics.length ? (
              <ul className="mt-6 space-y-5">
                {summary.topics.map((topic) => {
                  const percent = Math.round((topic.studied / topic.total) * 100)
                  return (
                    <li key={topic.topic}>
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <h3 className="font-bold text-[#193456]">{topic.topic}</h3>
                        <span className="text-sm font-bold text-[#2465DE]">{topic.studied}/{topic.total} bài · {percent}%</span>
                      </div>
                      <div
                        className="mt-2.5 h-3 overflow-hidden rounded-full bg-[#EAF2FF]"
                        role="progressbar"
                        aria-valuenow={percent}
                        aria-valuemin={0}
                        aria-valuemax={100}
                        aria-label={`${topic.topic}: đã học ${topic.studied}/${topic.total} bài`}
                      >
                        <div className="h-full rounded-full bg-[#2465DE] transition-all" style={{ width: `${percent}%` }} />
                      </div>
                      {topic.mastered > 0 && <p className="mt-1.5 text-sm text-[#5A7192]">✅ {topic.mastered} bài đã luyện tập xong</p>}
                    </li>
                  )
                })}
              </ul>
            ) : (
              <p className="mt-4 text-sm text-[#5A7192]">Chưa có danh mục bài học cho lớp {grade}.</p>
            )}
          </article>

          <article className={card}>
            <h2 className="text-xl font-black text-[#193456]">Hoạt động gần đây</h2>
            {summary.recent.length ? (
              <ul className="mt-3 divide-y divide-[#E7EEF8]">
                {summary.recent.map((session) => {
                  const info = MODE_INFO[session.mode] ?? { label: session.mode, icon: '📄', badge: 'bg-[#F5F8FF] text-[#5A7192]' }
                  const result = summary.practiceSessions.find((r) => r.session_id === session.id)
                  return (
                    <li key={session.id}>
                      <Link to={sessionLink(session)} className="-mx-3 flex items-center gap-4 rounded-2xl px-3 py-3.5 transition hover:bg-[#F5F8FF]">
                        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-[#F5F8FF] text-xl" aria-hidden="true">{info.icon}</span>
                        <span className="min-w-0 flex-1">
                          <span className="block truncate font-bold text-[#193456]">{session.title || info.label}</span>
                          <span className="mt-0.5 block text-sm text-[#5A7192]">
                            {relativeDay(session.updated_at)}
                            {result && ` · ${result.completed}/${result.total} câu${practiceFinished(result) ? ' · Hoàn thành' : ''}`}
                          </span>
                        </span>
                        <span className={`shrink-0 rounded-xl px-3 py-1.5 text-xs font-extrabold ${info.badge}`}>
                          {session.status === 'active' ? 'Đang học' : info.label}
                        </span>
                      </Link>
                    </li>
                  )
                })}
              </ul>
            ) : (
              <div className="mt-6 rounded-2xl bg-[#F5F8FF] p-5 text-center">
                <p className="text-3xl" aria-hidden="true">🚀</p>
                <p className="mt-2 font-bold text-[#193456]">Em chưa có phiên học nào</p>
                <p className="mt-1 text-sm text-[#5A7192]">Chọn một bài học để bắt đầu hành trình nhé!</p>
              </div>
            )}
          </article>
        </section>
      </>}
    </main>
  )
}
