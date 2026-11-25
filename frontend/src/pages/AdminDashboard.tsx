import { useAuth } from '../auth/useAuth'
import { groupTopics, useGradeLessons } from '../lib/useGradeLessons'

const today = new Intl.DateTimeFormat('vi-VN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
const number = new Intl.NumberFormat('vi-VN')

type GradeRow = { grade: number; topics: number; lessons: number; loading: boolean; error: string; retry: () => void }

function useGradeRow(grade: number): GradeRow {
  const { lessons, loading, error, retry } = useGradeLessons(grade)
  return { grade, topics: groupTopics(lessons).length, lessons: lessons.length, loading, error, retry }
}

const icons = {
  grade: 'M3 10 12 5l9 5-9 5-9-5Zm4 2.5V17c3 2.5 7 2.5 10 0v-4.5',
  topics: 'M4 6h16M4 12h16M4 18h10',
  lessons: 'M4 5.5A2.5 2.5 0 0 1 6.5 3H12v16H6.5A2.5 2.5 0 0 0 4 21.5v-16ZM20 5.5A2.5 2.5 0 0 0 17.5 3H12v16h5.5a2.5 2.5 0 0 1 2.5 2.5v-16Z',
}

// Mỗi lớp một màu, dùng chung cho nhãn trong bảng.
const gradeColor: Record<number, string> = {
  3: 'bg-sky-100 text-sky-700',
  4: 'bg-violet-100 text-violet-700',
  5: 'bg-pink-100 text-pink-700',
}

/** Ô tổng có màu riêng; số và nhãn trên cùng một dòng, ví dụ "3 lớp đang hỗ trợ". */
function Metric({ label, value, loading, icon, tone }: {
  label: string; value: number; loading: boolean; icon: string; tone: { card: string; badge: string; text: string }
}) {
  return (
    <div className={`flex items-center gap-3 rounded-2xl p-4 ${tone.card}`}>
      <span className={`hidden h-11 w-11 shrink-0 items-center justify-center rounded-xl sm:flex ${tone.badge}`}>
        <svg viewBox="0 0 24 24" fill="none" className="h-6 w-6" aria-hidden="true">
          <path d={icon} stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
      <p className="flex flex-wrap items-baseline gap-x-1.5">
        {loading
          ? <span className="inline-block h-6 w-8 animate-pulse rounded-lg bg-white/70" />
          : <span className={`text-lg font-extrabold tabular-nums ${tone.text}`}>{number.format(value)}</span>}
        <span className={`text-lg font-bold ${tone.text}`}>{label}</span>
      </p>
    </div>
  )
}

/** Ô số trong bảng: căn phải, cùng cỡ chữ cho cả chủ đề và bài học. */
function Cell({ row, value }: { row: GradeRow; value: number }) {
  if (row.loading) return <td className="px-5 py-3 text-right"><span className="ml-auto block h-5 w-8 animate-pulse rounded bg-slate-100" /></td>
  if (row.error) return <td className="px-5 py-3 text-right text-slate-400">—</td>
  return <td className="px-5 py-3 text-right text-base font-bold tabular-nums text-slate-800">{number.format(value)}</td>
}

export default function AdminDashboard() {
  const { student } = useAuth()
  // Số lớp cố định (3, 4, 5) nên gọi hook riêng từng lớp, không gọi trong vòng lặp.
  const rows = [useGradeRow(3), useGradeRow(4), useGradeRow(5)]
  const loading = rows.some((row) => row.loading)
  const total = rows.reduce((sum, row) => ({ topics: sum.topics + row.topics, lessons: sum.lessons + row.lessons }), { topics: 0, lessons: 0 })
  const failed = rows.filter((row) => row.error)

  return (
    <div className="mx-auto max-w-5xl px-4 py-6 sm:px-8 sm:py-10">
      <header className="rounded-2xl bg-gradient-to-r from-indigo-500 to-violet-500 px-6 py-5 text-white shadow-lg shadow-indigo-200">
        <p className="text-sm font-semibold capitalize text-indigo-100">{today.format(new Date())}</p>
        <h1 className="mt-1 text-2xl font-extrabold">Xin chào, {student?.name ?? 'quản trị viên'}! 👋</h1>
      </header>

      <section className="mt-8 grid grid-cols-3 gap-3 sm:gap-4" aria-label="Số liệu tổng">
        <Metric label="lớp đang hỗ trợ" value={rows.length} loading={false} icon={icons.grade}
          tone={{ card: 'bg-amber-50', badge: 'bg-amber-400 text-white', text: 'text-amber-700' }} />
        <Metric label="chủ đề" value={total.topics} loading={loading} icon={icons.topics}
          tone={{ card: 'bg-emerald-50', badge: 'bg-emerald-500 text-white', text: 'text-emerald-700' }} />
        <Metric label="bài học" value={total.lessons} loading={loading} icon={icons.lessons}
          tone={{ card: 'bg-sky-50', badge: 'bg-sky-500 text-white', text: 'text-sky-700' }} />
      </section>

      <section className="mt-10" aria-labelledby="by-grade">
        <h2 id="by-grade" className="text-lg font-extrabold text-slate-900">Nội dung theo lớp</h2>
        <div className="mt-4 overflow-hidden rounded-2xl border-2 border-slate-100 bg-white shadow-sm">
          <table className="w-full">
            <thead className="bg-slate-50 text-left text-base font-bold text-slate-600">
              <tr>
                <th scope="col" className="px-5 py-3">Lớp</th>
                <th scope="col" className="px-5 py-3 text-right">Chủ đề</th>
                <th scope="col" className="px-5 py-3 text-right">Bài học</th>
              </tr>
            </thead>
            <tbody className="divide-y-2 divide-slate-50">
              {rows.map((row) => (
                <tr key={row.grade} className="transition hover:bg-slate-50/70">
                  <th scope="row" className="px-5 py-3 text-left">
                    <span className={`inline-block rounded-full px-3 py-0.5 text-base font-bold ${gradeColor[row.grade]}`}>Lớp {row.grade}</span>
                  </th>
                  <Cell row={row} value={row.topics} />
                  <Cell row={row} value={row.lessons} />
                </tr>
              ))}
            </tbody>
            <tfoot className="bg-indigo-50">
              <tr>
                <th scope="row" className="px-5 py-3 text-left text-base font-extrabold text-indigo-900">Tổng cộng</th>
                <td className="px-5 py-3 text-right text-base font-extrabold tabular-nums text-indigo-700">{loading ? '…' : number.format(total.topics)}</td>
                <td className="px-5 py-3 text-right text-base font-extrabold tabular-nums text-indigo-700">{loading ? '…' : number.format(total.lessons)}</td>
              </tr>
            </tfoot>
          </table>
        </div>

        {failed.length > 0 && (
          <p role="alert" className="mt-4 rounded-xl bg-rose-50 px-4 py-3 text-base text-rose-700">
            Không tải được dữ liệu {failed.map((row) => `lớp ${row.grade}`).join(', ')} — tổng cộng chưa tính phần này.{' '}
            <button type="button" onClick={() => failed.forEach((row) => row.retry())} className="font-bold underline">Thử lại</button>
          </p>
        )}
      </section>
    </div>
  )
}
