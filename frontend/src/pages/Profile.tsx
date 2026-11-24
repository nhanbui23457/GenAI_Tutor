import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { isSupportedGrade, readSavedGrade, SUPPORTED_GRADES } from '../lib/grades'
import { api, errorMessage, type StudentProfile } from '../lib/api'

export default function Profile() {
  const { student, refreshStudent } = useAuth()
  const [name, setName] = useState(student?.name || '')
  const [grade, setGrade] = useState<string>(() => readSavedGrade(student?.id))
  const [school, setSchool] = useState('')
  const [editing, setEditing] = useState(!grade)
  const [saved, setSaved] = useState(false)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [persisted, setPersisted] = useState<StudentProfile | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    api.profile(controller.signal).then(profile => {
      if (controller.signal.aborted) return
      setPersisted(profile)
      setName(profile.name)
      setSchool(profile.school)
      if (profile.grade_level) setGrade(String(profile.grade_level))
    }).catch(cause => { if (!controller.signal.aborted) setError(errorMessage(cause)) })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [attempt])

  async function saveProfile() {
    if (!isSupportedGrade(grade) || !name.trim() || busy || loading || !persisted) return
    setBusy(true)
    setError('')
    setSaved(false)
    try {
      const profile = await api.saveProfile({ name: name.trim(), grade_level: Number(grade), school: school.trim() })
      setPersisted(profile)
      setName(profile.name)
      setSchool(profile.school)
      try { localStorage.setItem(`genai-grade:${student?.id}`, grade) } catch { /* Server save is authoritative. */ }
      setEditing(false)
      setSaved(true)
      try { await refreshStudent() } catch { setError('Hồ sơ đã lưu. Tên trên thanh tài khoản sẽ cập nhật khi tải lại trang.') }
    } catch (cause) { setError(errorMessage(cause)) }
    finally { setBusy(false) }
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
      {loading && <p role="status">Đang tải hồ sơ…</p>}
      {error && <div role="alert" className="rounded-xl bg-red-50 p-4 text-red-800">{error}{!persisted && <button className="ml-3 underline" onClick={() => { setError(''); setLoading(true); setAttempt(value => value + 1) }}>Thử tải lại</button>}</div>}

      <section className="overflow-hidden rounded-3xl border border-[#D8E5F7] bg-white">
        <div className="h-32 bg-gradient-to-r from-[#DDEAFF] to-[#EFF4FF]" />
        <div className="px-5 pb-7 sm:px-8">
          <div className="-mt-12 flex flex-wrap items-end justify-between gap-4">
            <div className="flex h-24 w-24 items-center justify-center rounded-3xl border-4 border-white bg-[#EAF2FF] text-5xl">
              🧑‍🎓
            </div>
            <button
              onClick={() => {
                if (editing && persisted) {
                  setName(persisted.name)
                  setSchool(persisted.school)
                  setGrade(persisted.grade_level ? String(persisted.grade_level) : readSavedGrade(student?.id))
                }
                setEditing(!editing)
                setSaved(false)
              }}
              disabled={busy || loading || !persisted}
              className="rounded-xl border border-[#D8E5F7] px-4 py-2.5 font-bold text-[#2465DE] hover:bg-[#EAF2FF]"
            >
              {editing ? 'Hủy chỉnh sửa' : '✏️ Chỉnh sửa hồ sơ'}
            </button>
          </div>

          <h2 className="mt-4 text-2xl font-black text-[#193456]">{name}</h2>
          <p className="mt-1 text-[#5A7192]">Học sinh · {grade ? `Lớp ${grade}` : 'Chưa chọn lớp'}</p>
          {!grade && <p role="status" className="mt-2 text-sm text-[#5A7192]">Vui lòng chọn lại lớp 3, lớp 4 hoặc lớp 5.</p>}
          <p className="mt-1 break-words text-[#5A7192]">{student?.email}</p>
          <p className="mt-2 text-sm text-[#5A7192]">Tên, lớp và trường được lưu theo tài khoản. Email dùng để đăng nhập.</p>

          {saved && (
            <p className="mt-3 rounded-xl bg-[#E7F5ED] p-3 font-semibold text-[#24734B]">
              Hồ sơ đã được lưu trên máy chủ.
            </p>
          )}

          <div className="mt-7 grid grid-cols-1 gap-5 sm:grid-cols-2">
            <label className="block">
              <span className="mb-2 block text-sm font-bold text-[#5A7192]">Họ và tên</span>
              <input
                value={name}
                disabled={!editing || busy || loading || !persisted}
                onChange={event => setName(event.target.value)}
                maxLength={80}
                aria-label="Họ và tên"
                className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 text-[#193456] outline-none focus:border-[#2465DE] disabled:bg-[#F7F9FD]"
              />
            </label>

            <label className="block">
              <span className="mb-2 block text-sm font-bold text-[#5A7192]">Lớp</span>
              <select
                value={grade}
                disabled={!editing || busy || loading || !persisted}
                aria-label="Lớp của em"
                onChange={(e) => setGrade(e.target.value)}
                className="w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 text-[#193456] outline-none focus:border-[#2465DE] disabled:bg-[#F7F9FD]"
              >
                <option value="" disabled>Chọn lớp</option>
                {SUPPORTED_GRADES.map((n) => (
                  <option key={n} value={n}>Lớp {n}</option>
                ))}
              </select>
            </label>

            <label className="block sm:col-span-2">
              <span className="mb-2 block text-sm font-bold text-[#5A7192]">Trường học</span>
              <input
                value={school}
                disabled={!editing || busy || loading || !persisted}
                maxLength={160}
                aria-label="Trường học"
                onChange={(e) => setSchool(e.target.value)}
                className="w-full rounded-xl border border-[#D8E5F7] px-4 py-3 text-[#193456] outline-none focus:border-[#2465DE] disabled:bg-[#F7F9FD]"
              />
            </label>
          </div>

          {editing && (
            <button
              onClick={() => void saveProfile()}
              disabled={!isSupportedGrade(grade) || !name.trim() || busy || loading || !persisted}
              className="mt-5 rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              {busy ? 'Đang lưu…' : 'Lưu thay đổi'}
            </button>
          )}
        </div>
      </section>

      <section>
        <h2 className="mb-4 text-xl font-black text-[#193456]">Thành tích của em</h2>
        <Link to="/progress" className="inline-block rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white">Xem kết quả bài làm đã lưu</Link>
      </section>
    </main>
  )
}
